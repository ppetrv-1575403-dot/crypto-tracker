from fastapi import APIRouter, Depends, Path, Query, HTTPException
from typing import List, Optional

from app.schemas.crypto import PricePrediction
from app.services.prediction_service import PredictionService
from app.services.crypto_service import CryptoService
from app.api.dependencies import (
    get_prediction_service,
    get_crypto_service,
    check_rate_limit
)

router = APIRouter()


@router.get(
    "/{coin_id}",
    response_model=PricePrediction,
    dependencies=[Depends(check_rate_limit)]
)
async def get_price_prediction(
    coin_id: str = Path(
        ...,
        min_length=1,
        max_length=100,
        description="CoinGecko coin ID"
    ),
    days: int = Query(
        default=7,
        ge=1,
        le=90,
        description="Days of historical data to analyze"
    ),
    prediction_service: PredictionService = Depends(get_prediction_service),
    crypto_service: CryptoService = Depends(get_crypto_service)
):
    """
    Get AI-powered price prediction for a cryptocurrency.
    """
    # Get historical data
    try:
        history = await crypto_service.get_coin_history(coin_id, days)
    except Exception:
        raise HTTPException(
            status_code=404,
            detail=f"Cryptocurrency not found: {coin_id}"
        )
    
    prices = [point[1] for point in history.get("prices", [])]
    
    if not prices:
        raise HTTPException(
            status_code=400,
            detail="Insufficient historical data for prediction"
        )
    
    # Generate prediction
    prediction = await prediction_service.predict_price(prices)
    
    return PricePrediction(
        coin_id=coin_id,
        prediction=prediction["prediction"],
        confidence=prediction["confidence"],
        indicators=prediction.get("indicators"),
        moving_averages=prediction.get("moving_averages")
    )


@router.get(
    "/batch/predictions",
    response_model=List[PricePrediction],
    dependencies=[Depends(check_rate_limit)]
)
async def get_batch_predictions(
    coin_ids: str = Query(
        ...,
        description="Comma-separated list of coin IDs"
    ),
    prediction_service: PredictionService = Depends(get_prediction_service),
    crypto_service: CryptoService = Depends(get_crypto_service)
):
    """
    Get predictions for multiple cryptocurrencies at once.
    """
    coin_id_list = [cid.strip() for cid in coin_ids.split(",") if cid.strip()]
    
    if not coin_id_list:
        raise HTTPException(
            status_code=400,
            detail="No valid coin IDs provided"
        )
    
    if len(coin_id_list) > 10:
        raise HTTPException(
            status_code=400,
            detail="Maximum 10 coins per request"
        )
    
    predictions = []
    
    for coin_id in coin_id_list:
        try:
            history = await crypto_service.get_coin_history(coin_id, 7)
            prices = [point[1] for point in history.get("prices", [])]
            
            if prices:
                prediction = await prediction_service.predict_price(prices)
                predictions.append(
                    PricePrediction(
                        coin_id=coin_id,
                        **prediction
                    )
                )
        except Exception:
            # Skip failed predictions
            continue
    
    return predictions


@router.get(
    "/top/predictions",
    response_model=List[PricePrediction],
    dependencies=[Depends(check_rate_limit)]
)
async def get_top_predictions(
    prediction_service: PredictionService = Depends(get_prediction_service),
    crypto_service: CryptoService = Depends(get_crypto_service)
):
    """
    Get predictions for top 10 cryptocurrencies.
    """
    top_coins = await crypto_service.get_top_coins(limit=10)
    
    predictions = []
    
    for coin in top_coins:
        try:
            history = await crypto_service.get_coin_history(coin["id"], 7)
            prices = [point[1] for point in history.get("prices", [])]
            
            if prices:
                prediction = await prediction_service.predict_price(prices)
                predictions.append(
                    PricePrediction(
                        coin_id=coin["id"],
                        **prediction
                    )
                )
        except Exception:
            continue
    
    return predictions