import numpy as np
from typing import List, Dict, Any, Optional
import asyncio
from concurrent.futures import ThreadPoolExecutor
import logging

from app.services.cache_service import cached
from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)

# Thread pool for CPU-intensive operations
executor = ThreadPoolExecutor(max_workers=4)


class TechnicalIndicators:
    """Technical analysis indicators."""
    
    @staticmethod
    def calculate_rsi(prices: np.ndarray, period: int = 14) -> float:
        """Calculate Relative Strength Index."""
        if len(prices) < period + 1:
            return 50.0
        
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        return 100.0 - (100.0 / (1.0 + rs))
    
    @staticmethod
    def calculate_macd(prices: np.ndarray) -> Dict[str, float]:
        """Calculate MACD indicator."""
        if len(prices) < 26:
            return {"macd": 0, "signal": 0, "histogram": 0}
        
        # EMA calculations
        ema_12 = TechnicalIndicators._ema(prices, 12)
        ema_26 = TechnicalIndicators._ema(prices, 26)
        
        macd_line = ema_12 - ema_26
        signal_line = TechnicalIndicators._ema(np.array([macd_line]), 9)
        histogram = macd_line - signal_line
        
        return {
            "macd": macd_line,
            "signal": signal_line,
            "histogram": histogram
        }
    
    @staticmethod
    def calculate_bollinger_bands(
        prices: np.ndarray, 
        period: int = 20, 
        std_dev: float = 2.0
    ) -> Dict[str, float]:
        """Calculate Bollinger Bands."""
        if len(prices) < period:
            return {"upper": 0, "middle": 0, "lower": 0}
        
        sma = np.mean(prices[-period:])
        std = np.std(prices[-period:])
        
        return {
            "upper": sma + (std_dev * std),
            "middle": sma,
            "lower": sma - (std_dev * std)
        }
    
    @staticmethod
    def _ema(data: np.ndarray, period: int) -> float:
        """Calculate Exponential Moving Average."""
        if len(data) < period:
            return data[-1] if len(data) > 0 else 0
        
        multiplier = 2 / (period + 1)
        ema = np.mean(data[:period])
        
        for price in data[period:]:
            ema = (price - ema) * multiplier + ema
        
        return ema


class PredictionService:
    """AI prediction service for cryptocurrency prices."""
    
    def __init__(self):
        self.indicators = TechnicalIndicators()
    
    async def predict_price(
        self, 
        prices: List[float]
    ) -> Dict[str, Any]:
        """Generate price prediction with confidence score."""
        if not prices or len(prices) < 24:
            return self._get_default_prediction()
        
        # Run CPU-intensive calculations in thread pool
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            executor,
            self._calculate_prediction,
            prices
        )
        
        return result
    
    def _calculate_prediction(self, prices: List[float]) -> Dict[str, Any]:
        """Calculate prediction (CPU-intensive)."""
        prices_array = np.array(prices)
        
        # Calculate technical indicators
        rsi = self.indicators.calculate_rsi(prices_array)
        macd = self.indicators.calculate_macd(prices_array)
        bollinger = self.indicators.calculate_bollinger_bands(prices_array)
        
        # Calculate moving averages
        ma_short = np.mean(prices_array[-12:])  # 12-period MA
        ma_medium = np.mean(prices_array[-26:])  # 26-period MA
        ma_long = np.mean(prices_array[-50:]) if len(prices_array) >= 50 else ma_medium
        
        # Volatility
        returns = np.diff(prices_array) / prices_array[:-1]
        volatility = np.std(returns) * np.sqrt(365)  # Annualized
        
        # Trend analysis
        trend_strength = self._calculate_trend_strength(prices_array)
        
        # Generate prediction
        signals = []
        
        # RSI signals
        if rsi < 30:
            signals.append(("bullish", 0.7))
        elif rsi > 70:
            signals.append(("bearish", 0.7))
        else:
            signals.append(("neutral", 0.5))
        
        # MACD signals
        if macd["histogram"] > 0 and macd["macd"] > macd["signal"]:
            signals.append(("bullish", 0.8))
        elif macd["histogram"] < 0 and macd["macd"] < macd["signal"]:
            signals.append(("bearish", 0.8))
        else:
            signals.append(("neutral", 0.5))
        
        # Moving average signals
        if ma_short > ma_medium > ma_long:
            signals.append(("bullish", 0.75))
        elif ma_short < ma_medium < ma_long:
            signals.append(("bearish", 0.75))
        else:
            signals.append(("neutral", 0.5))
        
        # Combine signals
        prediction = self._combine_signals(signals)
        
        return {
            "prediction": prediction["direction"],
            "confidence": prediction["confidence"],
            "indicators": {
                "rsi": round(rsi, 2),
                "macd": macd,
                "bollinger_bands": bollinger,
                "volatility": round(volatility * 100, 2),
                "trend_strength": round(trend_strength * 100, 2)
            },
            "moving_averages": {
                "ma_12": round(ma_short, 8),
                "ma_26": round(ma_medium, 8),
                "ma_50": round(ma_long, 8)
            }
        }
    
    def _calculate_trend_strength(self, prices: np.ndarray) -> float:
        """Calculate trend strength using linear regression."""
        if len(prices) < 2:
            return 0.0
        
        x = np.arange(len(prices))
        y = prices
        
        # Linear regression
        slope, intercept = np.polyfit(x, y, 1)
        
        # R-squared
        y_pred = slope * x + intercept
        ss_res = np.sum((y - y_pred) ** 2)
        ss_tot = np.sum((y - np.mean(y)) ** 2)
        
        if ss_tot == 0:
            return 0.0
        
        r_squared = 1 - (ss_res / ss_tot)
        
        # Normalize trend strength
        return max(0.0, min(1.0, r_squared))
    
    def _combine_signals(
        self, 
        signals: List[tuple]
    ) -> Dict[str, Any]:
        """Combine multiple signals into final prediction."""
        bullish_score = sum(
            confidence for direction, confidence in signals 
            if direction == "bullish"
        )
        bearish_score = sum(
            confidence for direction, confidence in signals 
            if direction == "bearish"
        )
        neutral_score = sum(
            confidence for direction, confidence in signals 
            if direction == "neutral"
        )
        
        total_score = bullish_score + bearish_score + neutral_score
        
        if total_score == 0:
            return {"direction": "neutral", "confidence": 0}
        
        # Normalize
        bullish_pct = bullish_score / total_score
        bearish_pct = bearish_score / total_score
        
        # Determine direction
        if bullish_pct > 0.5:
            direction = "bullish"
            confidence = int(bullish_pct * 100)
        elif bearish_pct > 0.5:
            direction = "bearish"
            confidence = int(bearish_pct * 100)
        else:
            direction = "neutral"
            confidence = 50
        
        return {
            "direction": direction,
            "confidence": min(95, max(5, confidence))
        }
    
    def _get_default_prediction(self) -> Dict[str, Any]:
        """Return default prediction when insufficient data."""
        return {
            "prediction": "neutral",
            "confidence": 0,
            "indicators": None,
            "message": "Insufficient data for prediction"
        }