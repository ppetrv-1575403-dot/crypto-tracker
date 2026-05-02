from typing import AsyncGenerator, Optional
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import SecurityService, RateLimiter
from app.services.crypto_service import CryptoService
from app.services.prediction_service import PredictionService
from app.services.portfolio_service import PortfolioService
from app.services.cache_service import CacheService
from app.models.portfolio import User


# Singleton services
_crypto_service: Optional[CryptoService] = None
_prediction_service: Optional[PredictionService] = None
_portfolio_service: Optional[PortfolioService] = None
_cache_service: Optional[CacheService] = None
_rate_limiter: Optional[RateLimiter] = None


async def get_crypto_service() -> CryptoService:
    """Get or create CryptoService instance."""
    global _crypto_service
    if _crypto_service is None:
        _crypto_service = CryptoService()
    return _crypto_service


async def get_prediction_service() -> PredictionService:
    """Get or create PredictionService instance."""
    global _prediction_service
    if _prediction_service is None:
        _prediction_service = PredictionService()
    return _prediction_service


async def get_portfolio_service(
    db: AsyncSession = Depends(get_db)
) -> PortfolioService:
    """Get PortfolioService instance."""
    return PortfolioService(db)


async def get_cache_service() -> CacheService:
    """Get or create CacheService instance."""
    global _cache_service
    if _cache_service is None:
        _cache_service = CacheService()
        await _cache_service.initialize()
    return _cache_service


async def get_rate_limiter() -> RateLimiter:
    """Get or create RateLimiter instance."""
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = RateLimiter()
    return _rate_limiter


async def check_rate_limit(
    request: Request,
    rate_limiter: RateLimiter = Depends(get_rate_limiter)
) -> None:
    """Check rate limit for current request."""
    client_ip = request.client.host if request.client else "unknown"
    
    is_allowed = await rate_limiter.is_allowed(client_ip)
    
    if not is_allowed:
        retry_after = await rate_limiter.get_reset_time(client_ip)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded",
            headers={"Retry-After": str(retry_after)}
        )


async def get_current_user_id(
    current_user: Optional[User] = Depends(
        SecurityService.get_optional_user
    )
) -> Optional[int]:
    """Get current user ID if authenticated."""
    return current_user.id if current_user else None


# Common dependencies
CommonDeps = Depends(check_rate_limit)