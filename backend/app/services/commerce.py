from sqlalchemy import select, or_
from sqlalchemy.orm import Session

from app.models import Restaurant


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