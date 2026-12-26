from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.dependencies import get_db, get_current_user
from app.models import User
from app.schemas.commerce import RestaurantSearchRequest, MenuRequest
from app.services.commerce import search_restaurants, get_menu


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


@router.post("/restaurants/menu")
def restaurant_menu(
    payload: MenuRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    menu = get_menu(
        db=db,
        restaurant_id=payload.restaurant_id,
    )

    if menu is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found",
        )

    return menu