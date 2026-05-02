from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List

from app.schemas.portfolio import (
    PortfolioItemCreate,
    PortfolioItemUpdate,
    PortfolioItemResponse,
    PortfolioSummary,
    PortfolioPerformance
)
from app.services.portfolio_service import PortfolioService
from app.services.crypto_service import CryptoService
from app.api.dependencies import (
    get_portfolio_service,
    get_crypto_service,
    get_current_user,
    check_rate_limit
)
from app.models.portfolio import User

router = APIRouter()


@router.get(
    "/",
    response_model=PortfolioSummary,
    dependencies=[Depends(check_rate_limit)]
)
async def get_portfolio(
    current_user: User = Depends(get_current_user),
    portfolio_service: PortfolioService = Depends(get_portfolio_service),
    crypto_service: CryptoService = Depends(get_crypto_service)
):
    """
    Get current user's portfolio with current prices.
    """
    portfolio_items = await portfolio_service.get_user_portfolio(
        current_user.id
    )
    
    # Get current prices for all coins in portfolio
    coin_ids = [item["coin_id"] for item in portfolio_items]
    current_prices = {}
    
    if coin_ids:
        # Fetch current prices - batch if possible
        for coin_id in set(coin_ids):
            try:
                coins = await crypto_service.get_top_coins(limit=250)
                coin_data = next(
                    (c for c in coins if c["id"] == coin_id),
                    None
                )
                if coin_data:
                    current_prices[coin_id] = coin_data["current_price"]
            except Exception:
                current_prices[coin_id] = 0
    
    # Calculate portfolio metrics
    total_value = 0
    total_cost_basis = 0
    
    enriched_items = []
    for item in portfolio_items:
        current_price = current_prices.get(item["coin_id"], 0)
        current_value = item["amount"] * current_price
        cost_basis = item["amount"] * item["buy_price"]
        profit_loss = current_value - cost_basis
        profit_loss_percent = (
            (profit_loss / cost_basis * 100) if cost_basis > 0 else 0
        )
        
        total_value += current_value
        total_cost_basis += cost_basis
        
        enriched_items.append(
            PortfolioItemResponse(
                **item,
                current_price=current_price,
                current_value=current_value,
                profit_loss=profit_loss,
                profit_loss_percent=profit_loss_percent
            )
        )
    
    total_profit_loss = total_value - total_cost_basis
    total_profit_loss_percent = (
        (total_profit_loss / total_cost_basis * 100)
        if total_cost_basis > 0
        else 0
    )
    
    return PortfolioSummary(
        total_value=total_value,
        total_cost_basis=total_cost_basis,
        total_profit_loss=total_profit_loss,
        total_profit_loss_percent=total_profit_loss_percent,
        items_count=len(enriched_items),
        items=enriched_items
    )


@router.post(
    "/",
    response_model=PortfolioItemResponse,
    status_code=201,
    dependencies=[Depends(check_rate_limit)]
)
async def add_portfolio_item(
    item: PortfolioItemCreate,
    current_user: User = Depends(get_current_user),
    portfolio_service: PortfolioService = Depends(get_portfolio_service)
):
    """
    Add a new item to portfolio.
    """
    try:
        new_item = await portfolio_service.add_item(
            user_id=current_user.id,
            item_data=item.model_dump()
        )
        return PortfolioItemResponse(**new_item)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put(
    "/{item_id}",
    response_model=PortfolioItemResponse,
    dependencies=[Depends(check_rate_limit)]
)
async def update_portfolio_item(
    item_id: int,
    item_update: PortfolioItemUpdate,
    current_user: User = Depends(get_current_user),
    portfolio_service: PortfolioService = Depends(get_portfolio_service)
):
    """
    Update a portfolio item.
    """
    updated_item = await portfolio_service.update_item(
        item_id=item_id,
        user_id=current_user.id,
        update_data=item_update.model_dump(exclude_unset=True)
    )
    
    if not updated_item:
        raise HTTPException(
            status_code=404,
            detail="Portfolio item not found"
        )
    
    return PortfolioItemResponse(**updated_item)


@router.delete(
    "/{item_id}",
    status_code=204,
    dependencies=[Depends(check_rate_limit)]
)
async def delete_portfolio_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    portfolio_service: PortfolioService = Depends(get_portfolio_service)
):
    """
    Delete a portfolio item.
    """
    success = await portfolio_service.delete_item(
        item_id=item_id,
        user_id=current_user.id
    )
    
    if not success:
        raise HTTPException(
            status_code=404,
            detail="Portfolio item not found"
        )


@router.get(
    "/performance",
    response_model=PortfolioPerformance,
    dependencies=[Depends(check_rate_limit)]
)
async def get_portfolio_performance(
    current_user: User = Depends(get_current_user),
    portfolio_service: PortfolioService = Depends(get_portfolio_service),
    crypto_service: CryptoService = Depends(get_crypto_service)
):
    """
    Get portfolio performance metrics.
    """
    items = await portfolio_service.get_user_portfolio(current_user.id)
    
    # This is a simplified version - in production, you'd track historical values
    return PortfolioPerformance(
        daily_change=0.0,
        daily_change_percent=0.0,
        weekly_change=0.0,
        weekly_change_percent=0.0,
        monthly_change=0.0,
        monthly_change_percent=0.0,
        best_performer=None,
        worst_performer=None
    )