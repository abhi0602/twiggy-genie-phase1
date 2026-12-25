from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.dependencies import get_db, get_current_user
from app.models import User
from app.schemas.commerce import RestaurantSearchRequest
from app.services.commerce import search_restaurants


router = APIRouter(prefix="/api", tags=["Commerce"])


@router.post("/restaurants/search")
def restaurant_search(
    payload: RestaurantSearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    city = payload.city or current_user.city

    restaurants = search_restaurants(
        db=db,
        city=city,
        cuisine=payload.cuisine,
        query=payload.query,
        limit=payload.limit,
    )

    return {
        "city": city,
        "count": len(restaurants),
        "restaurants": restaurants,
    }