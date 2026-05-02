from sqlalchemy import (
    Column, Integer, String, Float, DateTime, 
    ForeignKey, Index, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime

from app.core.database import Base


class User(Base):
    """User model for portfolio ownership."""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())
    
    # Relationships
    portfolios = relationship("Portfolio", back_populates="user", cascade="all, delete-orphan")
    api_keys = relationship("ApiKey", back_populates="user", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("idx_user_email", "email"),
        Index("idx_user_username", "username"),
    )


class Portfolio(Base):
    """Enhanced portfolio model."""
    __tablename__ = "portfolios"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    coin_id = Column(String(100), index=True, nullable=False)
    coin_symbol = Column(String(20), nullable=False)
    coin_name = Column(String(255), nullable=False)
    amount = Column(Float, nullable=False)
    buy_price = Column(Float, nullable=False)
    buy_currency = Column(String(10), default="USD")
    notes = Column(String(500), nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="portfolios")
    
    __table_args__ = (
        UniqueConstraint("user_id", "coin_id", name="uq_user_coin"),
        Index("idx_portfolio_user", "user_id"),
        Index("idx_portfolio_coin", "coin_id"),
    )
    
    def calculate_profit_loss(self, current_price: float) -> dict:
        """Calculate profit/loss metrics."""
        current_value = self.amount * current_price
        cost_basis = self.amount * self.buy_price
        profit_loss = current_value - cost_basis
        profit_loss_percent = (profit_loss / cost_basis * 100) if cost_basis > 0 else 0
        
        return {
            "current_value": current_value,
            "cost_basis": cost_basis,
            "profit_loss": profit_loss,
            "profit_loss_percent": profit_loss_percent
        }


class ApiKey(Base):
    """API keys for external integrations."""
    __tablename__ = "api_keys"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    key_name = Column(String(100), nullable=False)
    api_key = Column(String(255), nullable=False)
    is_active = Column(Integer, default=1)
    last_used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="api_keys")