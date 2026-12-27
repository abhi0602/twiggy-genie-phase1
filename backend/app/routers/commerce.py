from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.dependencies import get_db, get_current_user
from app.models import User
from app.schemas.commerce import (
    RestaurantSearchRequest,
    MenuRequest,
    AddToCartRequest,
    ProfileLocationRequest,
    PlaceOrderRequest,
)

from app.services.commerce import (
    search_restaurants,
    get_menu,
    add_to_cart,
    view_cart,
    preview_order,
    place_order,
    track_order,
    cancel_order,
)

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
    user=current_user,
)

    if menu is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found",
        )

    return menu
@router.post("/cart/add")
def cart_add(
    payload: AddToCartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return add_to_cart(
            db=db,
            user=current_user,
            dish_id=payload.dish_id,
            quantity=payload.quantity,
        )
    except ValueError as error:
        message = str(error)
        status_code = 404 if "not found" in message.lower() else 400

        raise HTTPException(
            status_code=status_code,
            detail=message,
        )
@router.get("/cart/view")
def cart_view(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return view_cart(
        db=db,
        user=current_user,
    )
@router.post("/order/preview")
def order_preview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return preview_order(
            db=db,
            user=current_user,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )
@router.put("/profile/location")
def update_profile_location(
    payload: ProfileLocationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.address = payload.address.strip()
    current_user.latitude = payload.latitude
    current_user.longitude = payload.longitude

    db.commit()
    db.refresh(current_user)

    return {
        "message": "Delivery location updated successfully",
        "address": current_user.address,
        "latitude": current_user.latitude,
        "longitude": current_user.longitude,
    }


@router.post("/order/place")
def order_place(
    payload: PlaceOrderRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return place_order(
            db=db,
            user=current_user,
            confirmation_id=payload.confirmation_id,
            second_confirmation=payload.second_confirmation,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )



@router.get("/orders/{order_id}/track")
def order_track(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return track_order(
            db=db,
            user=current_user,
            order_id=order_id,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )



@router.post("/orders/{order_id}/cancel")
def order_cancel(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return cancel_order(
            db=db,
            user=current_user,
            order_id=order_id,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
