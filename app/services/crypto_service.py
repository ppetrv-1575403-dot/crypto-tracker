import asyncio
import aiohttp
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
import logging
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)

from app.core.config import get_settings
from app.core.exceptions import ExternalAPIError, RateLimitError
from app.services.cache_service import cached

settings = get_settings()
logger = logging.getLogger(__name__)


class RateLimiter:
    """Token bucket rate limiter for API calls."""
    
    def __init__(self, rate: int, period: int = 60):
        self.rate = rate
        self.period = period
        self.tokens = rate
        self.last_refill = datetime.now()
        self._lock = asyncio.Lock()
    
    async def acquire(self) -> bool:
        """Try to acquire a token."""
        async with self._lock:
            now = datetime.now()
            time_passed = (now - self.last_refill).total_seconds()
            self.tokens = min(
                self.rate,
                self.tokens + time_passed * (self.rate / self.period)
            )
            self.last_refill = now
            
            if self.tokens >= 1:
                self.tokens -= 1
                return True
            return False


class CryptoService:
    """Service for interacting with CoinGecko API."""
    
    def __init__(self):
        self.base_url = settings.COINGECKO_API_URL
        self.api_key = settings.COINGECKO_API_KEY
        self.rate_limiter = RateLimiter(settings.COINGECKO_RATE_LIMIT)
        self._session: Optional[aiohttp.ClientSession] = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            headers = {}
            if self.api_key:
                headers["x-cg-demo-api-key"] = self.api_key
            
            self._session = aiohttp.ClientSession(
                timeout=timeout,
                headers=headers
            )
        return self._session
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((aiohttp.ClientError, asyncio.TimeoutError))
    )
    async def _make_request(self, endpoint: str, params: dict = None) -> dict:
        """Make API request with retry logic and rate limiting."""
        # Wait for rate limit token
        if not await self.rate_limiter.acquire():
            wait_time = 60 / settings.COINGECKO_RATE_LIMIT
            logger.warning(f"Rate limit reached, waiting {wait_time:.2f}s")
            await asyncio.sleep(wait_time)
        
        session = await self._get_session()
        url = f"{self.base_url}/{endpoint}"
        
        try:
            async with session.get(url, params=params) as response:
                if response.status == 429:
                    retry_after = int(response.headers.get("Retry-After", 60))
                    raise RateLimitError(f"Rate limited. Retry after {retry_after}s")
                
                if response.status != 200:
                    error_text = await response.text()
                    raise ExternalAPIError(
                        f"API error {response.status}: {error_text}"
                    )
                
                return await response.json()
                
        except aiohttp.ClientError as e:
            logger.error(f"Request failed: {e}")
            raise ExternalAPIError(f"Failed to fetch data: {str(e)}")
    
    @cached(ttl=60, key_prefix="top_coins")
    async def get_top_coins(
        self, 
        limit: int = 20, 
        page: int = 1
    ) -> List[Dict[str, Any]]:
        """Fetch top cryptocurrencies by market cap."""
        params = {
            "vs_currency": "usd",
            "order": "market_cap_desc",
            "per_page": limit,
            "page": page,
            "sparkline": "false",
            "price_change_percentage": "1h,24h,7d"
        }
        
        data = await self._make_request("coins/markets", params)
        
        # Transform and validate data
        return [
            {
                "id": coin["id"],
                "symbol": coin["symbol"],
                "name": coin["name"],
                "image": coin["image"],
                "current_price": coin["current_price"],
                "market_cap": coin["market_cap"],
                "market_cap_rank": coin["market_cap_rank"],
                "total_volume": coin["total_volume"],
                "price_change_24h": coin["price_change_percentage_24h"],
                "price_change_7d": coin.get("price_change_percentage_7d_in_currency"),
                "high_24h": coin.get("high_24h"),
                "low_24h": coin.get("low_24h")
            }
            for coin in data
            if coin.get("id") and coin.get("current_price")
        ]
    
    @cached(ttl=300, key_prefix="coin_history")
    async def get_coin_history(
        self, 
        coin_id: str, 
        days: int = 7
    ) -> Dict[str, Any]:
        """Get historical price data for a coin."""
        params = {
            "vs_currency": "usd",
            "days": days
        }
        
        data = await self._make_request(f"coins/{coin_id}/market_chart", params)
        
        return {
            "prices": data.get("prices", []),
            "market_caps": data.get("market_caps", []),
            "total_volumes": data.get("total_volumes", [])
        }
    
    @cached(ttl=3600, key_prefix="coin_info")
    async def get_coin_info(self, coin_id: str) -> Dict[str, Any]:
        """Get detailed coin information."""
        params = {
            "localization": "false",
            "tickers": "false",
            "community_data": "false",
            "developer_data": "false"
        }
        
        data = await self._make_request(f"coins/{coin_id}", params)
        
        return {
            "id": data["id"],
            "symbol": data["symbol"],
            "name": data["name"],
            "description": data.get("description", {}).get("en", ""),
            "homepage": data.get("links", {}).get("homepage", [""])[0],
            "genesis_date": data.get("genesis_date"),
            "market_data": {
                "current_price": data.get("market_data", {}).get("current_price", {}).get("usd"),
                "market_cap": data.get("market_data", {}).get("market_cap", {}).get("usd"),
                "total_volume": data.get("market_data", {}).get("total_volume", {}).get("usd"),
                "circulating_supply": data.get("market_data", {}).get("circulating_supply"),
                "max_supply": data.get("market_data", {}).get("max_supply"),
            }
        }
    
    async def search_coins(self, query: str) -> List[Dict[str, Any]]:
        """Search for coins by name or symbol."""
        data = await self._make_request("search", {"query": query})
        
        coins = data.get("coins", [])[:10]
        return [
            {
                "id": coin["id"],
                "name": coin["name"],
                "symbol": coin["symbol"],
                "market_cap_rank": coin.get("market_cap_rank"),
                "thumb": coin.get("thumb")
            }
            for coin in coins
        ]
    
    async def close(self):
        """Close aiohttp session."""
        if self._session and not self._session.closed:
            await self._session.close()