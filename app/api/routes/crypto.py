from fastapi import APIRouter, Depends, Query, Path, HTTPException
from typing import List, Optional

from app.schemas.crypto import (
    CryptoCoin,
    CoinDetail,
    CoinHistory,
    SearchResult,
    MarketOverview,
    CryptoListResponse
)
from app.services.crypto_service import CryptoService
from app.api.dependencies import (
    get_crypto_service,
    get_cache_service,
    check_rate_limit
)

router = APIRouter()


@router.get(
    "/top",
    response_model=CryptoListResponse,
    dependencies=[Depends(check_rate_limit)]
)
async def get_top_cryptocurrencies(
    limit: int = Query(
        default=20,
        ge=1,
        le=250,
        description="Number of coins to return"
    ),
    page: int = Query(
        default=1,
        ge=1,
        description="Page number"
    ),
    crypto_service: CryptoService = Depends(get_crypto_service)
):
    """
    Get top cryptocurrencies by market cap.
    """
    coins = await crypto_service.get_top_coins(limit=limit, page=page)
    
    return CryptoListResponse(
        items=[CryptoCoin(**coin) for coin in coins],
        total=len(coins),  # Simplified, should get total from API
        page=page,
        per_page=limit,
        total_pages=1  # Simplified
    )


@router.get(
    "/search",
    response_model=List[SearchResult],
    dependencies=[Depends(check_rate_limit)]
)
async def search_cryptocurrencies(
    query: str = Query(..., min_length=1, max_length=100),
    crypto_service: CryptoService = Depends(get_crypto_service)
):
    """
    Search for cryptocurrencies by name or symbol.
    """
    results = await crypto_service.search_coins(query)
    return [SearchResult(**result) for result in results]


@router.get(
    "/{coin_id}",
    response_model=CoinDetail,
    dependencies=[Depends(check_rate_limit)]
)
async def get_cryptocurrency_detail(
    coin_id: str = Path(
        ...,
        min_length=1,
        max_length=100,
        description="CoinGecko coin ID (e.g., 'bitcoin')"
    ),
    crypto_service: CryptoService = Depends(get_crypto_service)
):
    """
    Get detailed information about a specific cryptocurrency.
    """
    try:
        coin_info = await crypto_service.get_coin_info(coin_id)
        return CoinDetail(**coin_info)
    except Exception as e:
        raise HTTPException(
            status_code=404,
            detail=f"Cryptocurrency not found: {coin_id}"
        )


@router.get(
    "/{coin_id}/history",
    response_model=CoinHistory,
    dependencies=[Depends(check_rate_limit)]
)
async def get_cryptocurrency_history(
    coin_id: str = Path(..., min_length=1, max_length=100),
    days: int = Query(
        default=7,
        ge=1,
        le=365,
        description="Number of days of history"
    ),
    crypto_service: CryptoService = Depends(get_crypto_service)
):
    """
    Get historical price data for a cryptocurrency.
    """
    history = await crypto_service.get_coin_history(coin_id, days)
    
    prices = [
        {"timestamp": p[0], "price": p[1]}
        for p in history.get("prices", [])
    ]
    
    return CoinHistory(
        prices=prices,
        market_caps=[
            {"timestamp": m[0], "price": m[1]}
            for m in history.get("market_caps", [])
        ],
        total_volumes=[
            {"timestamp": v[0], "price": v[1]}
            for v in history.get("total_volumes", [])
        ]
    )


@router.get(
    "/market/overview",
    response_model=MarketOverview,
    dependencies=[Depends(check_rate_limit)]
)
async def get_market_overview(
    crypto_service: CryptoService = Depends(get_crypto_service)
):
    """
    Get overall cryptocurrency market overview.
    """
    # Get top coins for market data
    top_coins = await crypto_service.get_top_coins(limit=100)
    
    # Calculate market overview
    total_market_cap = sum(
        coin.get("market_cap", 0) or 0 
        for coin in top_coins
    )
    total_volume = sum(
        coin.get("total_volume", 0) or 0 
        for coin in top_coins
    )
    
    # Find BTC and ETH dominance
    btc_data = next(
        (c for c in top_coins if c["symbol"] == "btc"), 
        None
    )
    eth_data = next(
        (c for c in top_coins if c["symbol"] == "eth"), 
        None
    )
    
    btc_dominance = (
        (btc_data["market_cap"] / total_market_cap * 100)
        if btc_data and total_market_cap > 0 
        else 0
    )
    
    eth_dominance = (
        (eth_data["market_cap"] / total_market_cap * 100)
        if eth_data and total_market_cap > 0 
        else 0
    )
    
    # Find top gainers and losers
    sorted_by_change = sorted(
        top_coins,
        key=lambda x: x.get("price_change_percentage_24h", 0) or 0,
        reverse=True
    )
    
    return MarketOverview(
        total_market_cap=total_market_cap,
        total_volume_24h=total_volume,
        btc_dominance=round(btc_dominance, 2),
        eth_dominance=round(eth_dominance, 2),
        active_cryptocurrencies=len(top_coins),
        market_cap_change_percentage_24h=0,  # Would need global market data
        top_gainers=[
            CryptoCoin(**coin) 
            for coin in sorted_by_change[:10]
        ],
        top_losers=[
            CryptoCoin(**coin) 
            for coin in sorted_by_change[-10:]
        ],
        trending=[
            CryptoCoin(**coin) 
            for coin in sorted_by_change[:5]
        ]
    )