import pytest
from unittest.mock import AsyncMock, patch
import aiohttp

from app.services.crypto_service import CryptoService
from app.core.exceptions import ExternalAPIError


@pytest.mark.asyncio
async def test_get_top_coins_success():
    """Test successful retrieval of top coins."""
    service = CryptoService()
    
    with patch.object(service, '_make_request') as mock_request:
        mock_request.return_value = [
            {
                "id": "bitcoin",
                "symbol": "btc",
                "name": "Bitcoin",
                "image": "http://image.url",
                "current_price": 50000.0,
                "market_cap": 1000000000000,
                "market_cap_rank": 1,
                "total_volume": 30000000000,
                "price_change_percentage_24h": 2.5,
                "high_24h": 51000,
                "low_24h": 49000
            }
        ]
        
        result = await service.get_top_coins(limit=10)
        
        assert len(result) == 1
        assert result[0]["id"] == "bitcoin"
        assert result[0]["current_price"] == 50000.0


@pytest.mark.asyncio
async def test_get_top_coins_api_error():
    """Test handling of API errors."""
    service = CryptoService()
    
    with patch.object(service, '_make_request',
                     side_effect=ExternalAPIError("API error")):
        with pytest.raises(ExternalAPIError):
            await service.get_top_coins()


@pytest.mark.asyncio
async def test_search_coins():
    """Test coin search functionality."""
    service = CryptoService()
    
    with patch.object(service, '_make_request') as mock_request:
        mock_request.return_value = {
            "coins": [
                {
                    "id": "bitcoin",
                    "name": "Bitcoin",
                    "symbol": "BTC",
                    "market_cap_rank": 1,
                    "thumb": "thumb_url"
                }
            ]
        }
        
        result = await service.search_coins("bitcoin")
        
        assert len(result) == 1
        assert result[0]["id"] == "bitcoin"
        assert result[0]["name"] == "Bitcoin"


@pytest.mark.asyncio
async def test_get_coin_history():
    """Test retrieval of coin price history."""
    service = CryptoService()
    
    with patch.object(service, '_make_request') as mock_request:
        mock_request.return_value = {
            "prices": [[1609459200000, 29000.0], [1609545600000, 29500.0]],
            "market_caps": [[1609459200000, 540000000000]],
            "total_volumes": [[1609459200000, 30000000000]]
        }
        
        result = await service.get_coin_history("bitcoin", days=7)
        
        assert "prices" in result
        assert len(result["prices"]) == 2
        assert result["prices"][0][1] == 29000.0


@pytest.mark.asyncio
async def test_rate_limiting():
    """Test rate limiting functionality."""
    from app.services.crypto_service import RateLimiter
    
    limiter = RateLimiter(rate=2, period=1)
    
    # First two requests should succeed
    assert await limiter.acquire() == True
    assert await limiter.acquire() == True
    
    # Third request should fail
    assert await limiter.acquire() == False


@pytest.mark.asyncio
async def test_caching():
    """Test that caching works correctly."""
    service = CryptoService()
    
    call_count = 0
    
    async def mock_request(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        return [{"id": "bitcoin", "name": "Bitcoin"}]
    
    with patch.object(service, '_make_request', side_effect=mock_request):
        # First call - should make request
        result1 = await service.get_top_coins()
        assert call_count == 1
        
        # Second call - should use cache
        result2 = await service.get_top_coins()
        assert call_count == 1  # Shouldn't increment
        assert result1 == result2