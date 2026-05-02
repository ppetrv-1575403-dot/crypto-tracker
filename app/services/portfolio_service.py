from typing import List, Dict, Optional, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, update
from datetime import datetime
import logging

from app.models.portfolio import Portfolio
from app.core.exceptions import NotFoundError, ValidationError

logger = logging.getLogger(__name__)


class PortfolioService:
    """Service for managing user portfolios."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_user_portfolio(self, user_id: int) -> List[Dict[str, Any]]:
        """Get all portfolio items for a user."""
        query = select(Portfolio).where(Portfolio.user_id == user_id)
        result = await self.db.execute(query)
        items = result.scalars().all()
        
        return [
            {
                "id": item.id,
                "user_id": item.user_id,
                "coin_id": item.coin_id,
                "coin_symbol": item.coin_symbol,
                "coin_name": item.coin_name,
                "amount": item.amount,
                "buy_price": item.buy_price,
                "buy_currency": item.buy_currency,
                "notes": item.notes,
                "created_at": item.created_at,
                "updated_at": item.updated_at
            }
            for item in items
        ]
    
    async def get_item(
        self, 
        item_id: int, 
        user_id: int
    ) -> Optional[Dict[str, Any]]:
        """Get a specific portfolio item."""
        query = select(Portfolio).where(
            Portfolio.id == item_id,
            Portfolio.user_id == user_id
        )
        result = await self.db.execute(query)
        item = result.scalar_one_or_none()
        
        if not item:
            return None
        
        return {
            "id": item.id,
            "user_id": item.user_id,
            "coin_id": item.coin_id,
            "coin_symbol": item.coin_symbol,
            "coin_name": item.coin_name,
            "amount": item.amount,
            "buy_price": item.buy_price,
            "buy_currency": item.buy_currency,
            "notes": item.notes,
            "created_at": item.created_at,
            "updated_at": item.updated_at
        }
    
    async def add_item(
        self, 
        user_id: int, 
        item_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Add a new item to portfolio."""
        # Check for duplicate
        existing = await self.db.execute(
            select(Portfolio).where(
                Portfolio.user_id == user_id,
                Portfolio.coin_id == item_data["coin_id"]
            )
        )
        
        if existing.scalar_one_or_none():
            raise ValidationError(
                f"Coin {item_data['coin_id']} already exists in portfolio"
            )
        
        # Create new item
        new_item = Portfolio(
            user_id=user_id,
            coin_id=item_data["coin_id"],
            coin_symbol=item_data.get("coin_symbol", ""),
            coin_name=item_data.get("coin_name", ""),
            amount=item_data["amount"],
            buy_price=item_data["buy_price"],
            buy_currency=item_data.get("buy_currency", "USD"),
            notes=item_data.get("notes")
        )
        
        self.db.add(new_item)
        await self.db.commit()
        await self.db.refresh(new_item)
        
        return {
            "id": new_item.id,
            "user_id": new_item.user_id,
            "coin_id": new_item.coin_id,
            "coin_symbol": new_item.coin_symbol,
            "coin_name": new_item.coin_name,
            "amount": new_item.amount,
            "buy_price": new_item.buy_price,
            "buy_currency": new_item.buy_currency,
            "notes": new_item.notes,
            "created_at": new_item.created_at,
            "updated_at": new_item.updated_at
        }
    
    async def update_item(
        self,
        item_id: int,
        user_id: int,
        update_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Update a portfolio item."""
        # Check if item exists and belongs to user
        existing = await self.get_item(item_id, user_id)
        if not existing:
            return None
        
        # Update item
        update_values = {
            key: value 
            for key, value in update_data.items() 
            if value is not None
        }
        
        if update_values:
            update_values["updated_at"] = datetime.utcnow()
            
            stmt = (
                update(Portfolio)
                .where(
                    Portfolio.id == item_id,
                    Portfolio.user_id == user_id
                )
                .values(**update_values)
            )
            
            await self.db.execute(stmt)
            await self.db.commit()
        
        # Return updated item
        return await self.get_item(item_id, user_id)
    
    async def delete_item(self, item_id: int, user_id: int) -> bool:
        """Delete a portfolio item."""
        # Check if item exists
        existing = await self.get_item(item_id, user_id)
        if not existing:
            return False
        
        # Delete item
        stmt = delete(Portfolio).where(
            Portfolio.id == item_id,
            Portfolio.user_id == user_id
        )
        
        await self.db.execute(stmt)
        await self.db.commit()
        
        return True
    
    async def get_portfolio_stats(self, user_id: int) -> Dict[str, Any]:
        """Get portfolio statistics."""
        items = await self.get_user_portfolio(user_id)
        
        total_value = 0
        total_cost = 0
        unique_coins = set()
        
        for item in items:
            total_cost += item["amount"] * item["buy_price"]
            unique_coins.add(item["coin_id"])
        
        return {
            "total_items": len(items),
            "unique_coins": len(unique_coins),
            "total_cost_basis": total_cost,
            "oldest_item": min(
                (item["created_at"] for item in items),
                default=None
            ),
            "newest_item": max(
                (item["created_at"] for item in items),
                default=None
            )
        }
    
    async def close(self):
        """Close database session."""
        await self.db.close()