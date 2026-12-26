from sqlalchemy import select, or_
from sqlalchemy.orm import Session

from app.models import Restaurant, Dish, Cart, CartItem, User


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
def add_to_cart(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int = 1,
):
    dish = db.get(Dish, dish_id)

    if dish is None:
        raise ValueError("Dish not found")

    restaurant = db.get(Restaurant, dish.restaurant_id)

    if restaurant is None:
        raise ValueError("Restaurant not found")

    if not restaurant.is_open:
        raise ValueError("Restaurant is currently closed")

    # Diet restrictions
    if user.diet == "veg" and dish.veg_type != "veg":
        raise ValueError("Only vegetarian dishes are allowed")

    if user.diet == "jain" and not dish.jain_friendly:
        raise ValueError("Only Jain-friendly dishes are allowed")

    if user.diet == "eggetarian" and dish.veg_type not in ("veg", "egg"):
        raise ValueError("Only vegetarian and egg dishes are allowed")

    # Allergen restrictions
    user_allergens = {
        item.strip().lower()
        for item in (user.allergens or [])
    }

    dish_allergens = {
        item.strip().lower()
        for item in (dish.allergens or [])
    }

    if user_allergens.intersection(dish_allergens):
        raise ValueError("Dish contains an allergen in your profile")

    # Get or create user cart
    cart = db.execute(
        select(Cart).where(Cart.user_id == user.id)
    ).scalar_one_or_none()

    if cart is None:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.flush()

    # Prevent mixing dishes from different restaurants
    existing_items = db.execute(
        select(CartItem).where(CartItem.cart_id == cart.id)
    ).scalars().all()

    if existing_items:
        existing_restaurant_ids = {
            db.get(Dish, item.dish_id).restaurant_id
            for item in existing_items
        }

        if restaurant.id not in existing_restaurant_ids:
            raise ValueError(
                "Cart already contains dishes from another restaurant"
            )

    # Add quantity to existing item or create new item
    cart_item = db.execute(
        select(CartItem).where(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish.id,
        )
    ).scalar_one_or_none()

    if cart_item:
        cart_item.quantity += quantity
    else:
        cart_item = CartItem(
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=quantity,
        )
        db.add(cart_item)

    db.commit()
    db.refresh(cart_item)

    return {
        "message": "Item added to cart",
        "cart_id": cart.id,
        "dish_id": dish.id,
        "dish_name": dish.name,
        "quantity": cart_item.quantity,
        "unit_price": float(dish.price),
        "subtotal": round(float(dish.price) * cart_item.quantity, 2),
        "restaurant": restaurant.name,
    }
def view_cart(
    db: Session,
    user: User,
):
    cart = db.execute(
        select(Cart).where(Cart.user_id == user.id)
    ).scalar_one_or_none()

    if cart is None:
        return {
            "cart_id": None,
            "restaurant": None,
            "item_count": 0,
            "items": [],
            "total_amount": 0.0,
        }

    cart_items = db.execute(
        select(CartItem).where(CartItem.cart_id == cart.id)
    ).scalars().all()

    if not cart_items:
        return {
            "cart_id": cart.id,
            "restaurant": None,
            "item_count": 0,
            "items": [],
            "total_amount": 0.0,
        }

    items = []
    total_amount = 0.0
    restaurant = None

    for cart_item in cart_items:
        dish = db.get(Dish, cart_item.dish_id)
        restaurant = db.get(Restaurant, dish.restaurant_id)

        unit_price = float(dish.price)
        subtotal = round(unit_price * cart_item.quantity, 2)
        total_amount += subtotal

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": cart_item.quantity,
            "unit_price": unit_price,
            "subtotal": subtotal,
        })

    return {
        "cart_id": cart.id,
        "restaurant": restaurant.name,
        "item_count": len(items),
        "items": items,
        "total_amount": round(total_amount, 2),
    }