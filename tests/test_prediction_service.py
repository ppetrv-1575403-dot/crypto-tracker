import pytest
import numpy as np
from app.services.prediction_service import PredictionService, TechnicalIndicators


class TestTechnicalIndicators:
    """Tests for technical indicators."""
    
    def test_rsi_calculation(self):
        """Test RSI calculation."""
        # Create sample price data
        prices = np.array([100, 102, 101, 103, 105, 104, 106, 108, 107, 109, 110, 108, 107, 106])
        
        rsi = TechnicalIndicators.calculate_rsi(prices)
        
        assert isinstance(rsi, float)
        assert 0 <= rsi <= 100
    
    def test_rsi_with_insufficient_data(self):
        """Test RSI with insufficient data."""
        prices = np.array([100, 101])
        
        rsi = TechnicalIndicators.calculate_rsi(prices)
        
        assert rsi == 50.0
    
    def test_macd_calculation(self):
        """Test MACD calculation."""
        prices = np.array([100] * 30)  # Constant prices
        
        macd = TechnicalIndicators.calculate_macd(prices)
        
        assert "macd" in macd
        assert "signal" in macd
        assert "histogram" in macd
        assert macd["histogram"] == 0  # Should be 0 for constant prices
    
    def test_bollinger_bands(self):
        """Test Bollinger Bands calculation."""
        prices = np.array([100, 101, 102, 100, 99, 101, 102, 103, 100, 99,
                          98, 101, 102, 103, 104, 100, 99, 101, 102, 101])
        
        bands = TechnicalIndicators.calculate_bollinger_bands(prices)
        
        assert "upper" in bands
        assert "middle" in bands
        assert "lower" in bands
        assert bands["upper"] > bands["middle"] > bands["lower"]


class TestPredictionService:
    """Tests for prediction service."""
    
    @pytest.fixture
    def prediction_service(self):
        return PredictionService()
    
    @pytest.mark.asyncio
    async def test_predict_price_bullish(self, prediction_service):
        """Test bullish prediction."""
        # Create uptrend price data
        prices = [100 + i * 2 for i in range(100)]
        
        result = await prediction_service.predict_price(prices)
        
        assert "prediction" in result
        assert "confidence" in result
        assert isinstance(result["confidence"], int)
    
    @pytest.mark.asyncio
    async def test_predict_price_insufficient_data(self, prediction_service):
        """Test prediction with insufficient data."""
        prices = [100]
        
        result = await prediction_service.predict_price(prices)
        
        assert result["prediction"] == "neutral"
        assert result["confidence"] == 0
    
    @pytest.mark.asyncio
    async def test_predict_price_indicators(self, prediction_service):
        """Test that indicators are included in prediction."""
        prices = [100 + i * 0.5 + np.random.normal(0, 2) for i in range(200)]
        
        result = await prediction_service.predict_price(prices)
        
        assert "indicators" in result
        assert result["indicators"] is not None
        assert "rsi" in result["indicators"]
        assert "volatility" in result["indicators"]
    
    def test_calculate_trend_strength(self, prediction_service):
        """Test trend strength calculation."""
        # Strong uptrend
        prices_uptrend = np.array([100 + i for i in range(100)])
        strength_up = prediction_service._calculate_trend_strength(prices_uptrend)
        
        assert 0 <= strength_up <= 1
        assert strength_up > 0.8  # Should be strong trend
        
        # Random prices (weak trend)
        prices_random = np.random.normal(100, 10, 100)
        strength_random = prediction_service._calculate_trend_strength(prices_random)
        
        assert strength_random < 0.5  # Should be weak trend