import pytest
import asyncio
from typing import AsyncGenerator, Generator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.core.database import Base, get_db
from app.core.config import get_settings

# Test database
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestingSessionLocal = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create a fresh database session for each test."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async with TestingSessionLocal() as session:
        yield session
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create a test client with database override."""
    async def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    
    app.dependency_overrides.clear()


@pytest.fixture
def mock_crypto_service(mocker):
    """Mock crypto service for testing."""
    mock = mocker.patch("app.services.crypto_service.CryptoService")
    mock_instance = mock.return_value
    
    mock_instance.get_top_coins.return_value = [
        {
            "id": "bitcoin",
            "symbol": "btc",
            "name": "Bitcoin",
            "image": "https://example.com/btc.png",
            "current_price": 50000.0,
            "market_cap": 1000000000000,
            "market_cap_rank": 1,
            "total_volume": 30000000000,
            "price_change_percentage_24h": 2.5,
            "price_change_percentage_7d": 5.0
        },
        {
            "id": "ethereum",
            "symbol": "eth",
            "name": "Ethereum",
            "image": "https://example.com/eth.png",
            "current_price": 3000.0,
            "market_cap": 360000000000,
            "market_cap_rank": 2,
            "total_volume": 15000000000,
            "price_change_percentage_24h": -1.5,
            "price_change_percentage_7d": 3.0
        }
    ]
    
    return mock_instance


@pytest.fixture
def mock_prediction_service(mocker):
    """Mock prediction service for testing."""
    mock = mocker.patch("app.services.prediction_service.PredictionService")
    mock_instance = mock.return_value
    
    mock_instance.predict_price.return_value = {
        "prediction": "bullish",
        "confidence": 75,
        "indicators": {
            "rsi": 55.5,
            "volatility": 2.5
        }
    }
    
    return mock_instance