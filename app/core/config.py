from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, validator
from typing import Optional, List
from functools import lru_cache
import secrets


class Settings(BaseSettings):
    """Application settings with validation."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Application
    APP_NAME: str = "CryptoTracker AI"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = Field(default=False)
    ENVIRONMENT: str = Field(default="development")
    SECRET_KEY: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    
    # Database
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://user:password@localhost:5432/crypto_tracker"
    )
    DATABASE_POOL_SIZE: int = Field(default=20)
    DATABASE_MAX_OVERFLOW: int = Field(default=10)
    
    # Redis
    REDIS_URL: str = Field(default="redis://localhost:6379/0")
    REDIS_CACHE_TTL: int = Field(default=300)  # 5 минут
    
    # External APIs
    COINGECKO_API_URL: str = "https://api.coingecko.com/api/v3"
    COINGECKO_API_KEY: Optional[str] = Field(default=None)
    COINGECKO_RATE_LIMIT: int = Field(default=30)  # запросов в минуту
    
    # Monetization
    GOOGLE_ADS_CLIENT_ID: Optional[str] = Field(default=None)
    BINANCE_REFERRAL_CODE: Optional[str] = Field(default=None)
    BYBIT_AFFILIATE_ID: Optional[str] = Field(default=None)
    
    # AI Settings
    PREDICTION_MODEL_PATH: Optional[str] = Field(default=None)
    PREDICTION_MIN_CONFIDENCE: float = Field(default=0.6)
    
    # CORS
    ALLOWED_HOSTS: List[str] = Field(default=["*"])
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = Field(default=100)
    RATE_LIMIT_PERIOD: int = Field(default=60)  # секунд
    
    @validator("DATABASE_URL")
    def validate_database_url(cls, v: str, values: dict) -> str:
        """Ensure we're not using SQLite in production."""
        if values.get("ENVIRONMENT") == "production" and "sqlite" in v:
            raise ValueError("SQLite is not allowed in production")
        return v
    
    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"
    
    @property
    def cors_origins(self) -> List[str]:
        if self.ALLOWED_HOSTS == ["*"]:
            return ["*"]
        return self.ALLOWED_HOSTS


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance."""
    return Settings()