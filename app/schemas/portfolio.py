from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime


class PortfolioItemBase(BaseModel):
    """Base portfolio item schema."""
    coin_id: str = Field(..., min_length=1, max_length=100)
    coin_symbol: str = Field(..., min_length=1, max_length=20)
    coin_name: str = Field(..., min_length=1, max_length=255)
    amount: float = Field(..., gt=0)
    buy_price: float = Field(..., gt=0)
    buy_currency: str = Field(default="USD")
    notes: Optional[str] = Field(None, max_length=500)


class PortfolioItemCreate(PortfolioItemBase):
    """Schema for creating portfolio item."""
    
    @validator('coin_id')
    def validate_coin_id(cls, v: str) -> str:
        """Validate and sanitize coin ID."""
        v = v.strip().lower()
        if not v:
            raise ValueError('Coin ID cannot be empty')
        return v
    
    @validator('amount')
    def validate_amount(cls, v: float) -> float:
        """Validate amount precision."""
        if v > 1_000_000_000:
            raise ValueError('Amount is too large')
        return round(v, 8)
    
    @validator('buy_price')
    def validate_buy_price(cls, v: float) -> float:
        """Validate buy price."""
        if v > 1_000_000:
            raise ValueError('Buy price is too large')
        return round(v, 8)


class PortfolioItemUpdate(BaseModel):
    """Schema for updating portfolio item."""
    amount: Optional[float] = Field(None, gt=0)
    buy_price: Optional[float] = Field(None, gt=0)
    notes: Optional[str] = Field(None, max_length=500)
    
    @validator('amount', 'buy_price')
    def round_values(cls, v: Optional[float]) -> Optional[float]:
        """Round values to 8 decimal places."""
        if v is not None:
            return round(v, 8)
        return v


class PortfolioItemResponse(PortfolioItemBase):
    """Schema for portfolio item response."""
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    # Calculated fields
    current_price: Optional[float] = None
    current_value: Optional[float] = None
    profit_loss: Optional[float] = None
    profit_loss_percent: Optional[float] = None
    
    class Config:
        from_attributes = True


class PortfolioSummary(BaseModel):
    """Portfolio summary schema."""
    total_value: float = Field(default=0.0)
    total_cost_basis: float = Field(default=0.0)
    total_profit_loss: float = Field(default=0.0)
    total_profit_loss_percent: float = Field(default=0.0)
    items_count: int = Field(default=0)
    items: List[PortfolioItemResponse] = Field(default_factory=list)


class PortfolioPerformance(BaseModel):
    """Portfolio performance metrics."""
    daily_change: float = Field(default=0.0)
    daily_change_percent: float = Field(default=0.0)
    weekly_change: float = Field(default=0.0)
    weekly_change_percent: float = Field(default=0.0)
    monthly_change: float = Field(default=0.0)
    monthly_change_percent: float = Field(default=0.0)
    best_performer: Optional[PortfolioItemResponse] = None
    worst_performer: Optional[PortfolioItemResponse] = None