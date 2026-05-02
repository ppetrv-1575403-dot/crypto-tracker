from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class CryptoPrice(BaseModel):
    """Current price information."""
    usd: float
    usd_24h_change: Optional[float] = None
    usd_24h_vol: Optional[float] = None
    usd_market_cap: Optional[float] = None
    last_updated_at: Optional[str] = None


class CryptoCoin(BaseModel):
    """Basic cryptocurrency information."""
    id: str
    symbol: str
    name: str
    image: str
    current_price: float
    market_cap: Optional[float] = None
    market_cap_rank: Optional[int] = None
    total_volume: Optional[float] = None
    high_24h: Optional[float] = None
    low_24h: Optional[float] = None
    price_change_24h: Optional[float] = None
    price_change_percentage_24h: Optional[float] = None
    price_change_percentage_7d: Optional[float] = None
    circulating_supply: Optional[float] = None
    max_supply: Optional[float] = None
    
    class Config:
        from_attributes = True


class CoinDetail(CryptoCoin):
    """Detailed coin information."""
    description: Optional[str] = None
    homepage: Optional[str] = None
    genesis_date: Optional[str] = None
    categories: List[str] = Field(default_factory=list)
    ath: Optional[float] = None
    ath_date: Optional[str] = None
    atl: Optional[float] = None
    atl_date: Optional[str] = None


class PriceHistory(BaseModel):
    """Price history data point."""
    timestamp: int
    price: float


class CoinHistory(BaseModel):
    """Historical price data."""
    prices: List[PriceHistory]
    market_caps: Optional[List[PriceHistory]] = None
    total_volumes: Optional[List[PriceHistory]] = None


class PredictionIndicator(BaseModel):
    """Technical analysis indicator."""
    name: str
    value: float
    signal: str  # "bullish", "bearish", "neutral"
    description: Optional[str] = None


class PricePrediction(BaseModel):
    """AI price prediction."""
    coin_id: str
    prediction: str  # "bullish", "bearish", "neutral"
    confidence: int  # 0-100
    timeframe: str = "24h"
    indicators: Optional[Dict[str, Any]] = None
    moving_averages: Optional[Dict[str, float]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        from_attributes = True


class MarketOverview(BaseModel):
    """Market overview data."""
    total_market_cap: float
    total_volume_24h: float
    btc_dominance: float
    eth_dominance: float
    active_cryptocurrencies: int
    market_cap_change_percentage_24h: float
    top_gainers: List[CryptoCoin] = Field(default_factory=list)
    top_losers: List[CryptoCoin] = Field(default_factory=list)
    trending: List[CryptoCoin] = Field(default_factory=list)


class SearchResult(BaseModel):
    """Search result item."""
    id: str
    name: str
    symbol: str
    market_cap_rank: Optional[int] = None
    thumb: Optional[str] = None


class CryptoListResponse(BaseModel):
    """Paginated response for crypto lists."""
    items: List[CryptoCoin]
    total: int
    page: int
    per_page: int
    total_pages: int