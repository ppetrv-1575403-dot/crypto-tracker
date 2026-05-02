from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool, QueuePool
from typing import AsyncGenerator, Optional

from app.core.config import get_settings

settings = get_settings()


class Base(DeclarativeBase):
    """Base model with common functionality."""
    
    def dict(self) -> dict:
        """Convert model to dictionary."""
        return {
            column.name: getattr(self, column.name)
            for column in self.__table__.columns
        }


# Engine factory with environment-specific configuration
def create_engine():
    """Create database engine based on environment."""
    if settings.ENVIRONMENT == "test":
        return create_async_engine(
            "sqlite+aiosqlite:///./test.db",
            echo=False,
            poolclass=NullPool
        )
    
    return create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DEBUG,
        pool_size=settings.DATABASE_POOL_SIZE,
        max_overflow=settings.DATABASE_MAX_OVERFLOW,
        poolclass=QueuePool,
        pool_pre_ping=True,  # ѕроверка соединени€ перед использованием
        pool_recycle=3600,   # ѕересоздание соединений каждый час
    )


engine = create_engine()
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for database sessions with error handling."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """Initialize database tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db():
    """Close database connections."""
    await engine.dispose()