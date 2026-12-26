from sqlalchemy import select, or_
from sqlalchemy.orm import Session

from app.models import Restaurant, Dish


def search_restaurants(
    db: Session,
    city: str,
    cuisine: str | None = None,
    query: str | None = None,
    limit: int = 10,
):
    statement = select(Restaurant).where(
        Restaurant.city.ilike(city.strip())
    )

    if cuisine:
        statement = statement.where(
            Restaurant.cuisine.ilike(f"%{cuisine.strip()}%")
        )

    if query:
        search_term = f"%{query.strip()}%"
        statement = statement.where(
            or_(
                Restaurant.name.ilike(search_term),
                Restaurant.cuisine.ilike(search_term),
            )
        )

    statement = statement.order_by(
        Restaurant.rating.desc(),
        Restaurant.name.asc(),
    ).limit(limit)

    restaurants = db.execute(statement).scalars().all()

    return [
        {
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "description": restaurant.description,
            "rating": restaurant.rating,
            "is_open": restaurant.is_open,
            "price_band": restaurant.price_band,
        }
        for restaurant in restaurants
    ]
def get_menu(
    db: Session,
    restaurant_id: str,
):
    restaurant = db.get(Restaurant, restaurant_id)

    if restaurant is None:
        return None

    dishes = db.execute(
        select(Dish)
        .where(Dish.restaurant_id == restaurant_id)
        .order_by(Dish.name.asc())
    ).scalars().all()

    return {
        "restaurant": {
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "is_open": restaurant.is_open,
        },
        "count": len(dishes),
        "dishes": [
            {
                "id": dish.id,
                "name": dish.name,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "spice_level": dish.spice_level,
                "allergens": dish.allergens,
                "price": float(dish.price),
                "prep_minutes": dish.prep_minutes,
                "rating": dish.rating,
            }
            for dish in dishes
        ],
    }