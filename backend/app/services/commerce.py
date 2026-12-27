
import math
import hashlib
import json
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, or_
from sqlalchemy.orm import Session

from app.models import (
    Restaurant,
    Dish,
    Cart,
    CartItem,
    User,
    Confirmation,
    Order,
    OrderItem,
)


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
    user: User | None = None,
):
    restaurant = db.get(Restaurant, restaurant_id)

    if restaurant is None:
        return None

    dishes = db.execute(
        select(Dish)
        .where(Dish.restaurant_id == restaurant_id)
        .order_by(Dish.name.asc())
    ).scalars().all()

    user_allergens = {
        str(item).strip().lower()
        for item in (user.allergens or [])
    } if user else set()

    safe_dishes = []

    for dish in dishes:
        if user:
            if user.diet == "veg" and dish.veg_type != "veg":
                continue

            if user.diet == "jain" and not dish.jain_friendly:
                continue

            if user.diet == "eggetarian" and dish.veg_type not in ("veg", "egg"):
                continue

            dish_allergens = {
                str(item).strip().lower()
                for item in (dish.allergens or [])
            }

            # Missing allergen information is not considered safe.
            if user_allergens and not dish_allergens:
                continue

            if user_allergens.intersection(dish_allergens):
                continue

        safe_dishes.append(dish)

    return {
        "restaurant": {
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "is_open": restaurant.is_open,
        },
        "count": len(safe_dishes),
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
            for dish in safe_dishes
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

    if user.diet == "veg" and dish.veg_type != "veg":
        raise ValueError("Only vegetarian dishes are allowed")

    if user.diet == "jain" and not dish.jain_friendly:
        raise ValueError("Only Jain-friendly dishes are allowed")

    if user.diet == "eggetarian" and dish.veg_type not in ("veg", "egg"):
        raise ValueError("Only vegetarian and egg dishes are allowed")

    user_allergens = {
        str(item).strip().lower()
        for item in (user.allergens or [])
    }

    dish_allergens = {
        str(item).strip().lower()
        for item in (dish.allergens or [])
    }

    if user_allergens.intersection(dish_allergens):
        raise ValueError("Dish contains an allergen in your profile")

    if user_allergens and not dish_allergens:
        raise ValueError("Dish allergen information is unavailable")

    cart = db.execute(
        select(Cart).where(Cart.user_id == user.id)
    ).scalar_one_or_none()

    if cart is None:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.flush()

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


def calculate_travel_minutes(
    restaurant_lat: float,
    restaurant_lng: float,
    user_lat: float,
    user_lng: float,
) -> int:
    earth_radius_km = 6371

    lat1 = math.radians(restaurant_lat)
    lat2 = math.radians(user_lat)

    delta_lat = math.radians(user_lat - restaurant_lat)
    delta_lng = math.radians(user_lng - restaurant_lng)

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lng / 2) ** 2
    )

    distance_km = 2 * earth_radius_km * math.asin(
        math.sqrt(a)
    )

    average_speed_kmph = 25
    travel_minutes = (distance_km / average_speed_kmph) * 60

    return math.ceil(travel_minutes)


def preview_order(db: Session, user: User):
    if not user.address or user.latitude is None or user.longitude is None:
        raise ValueError(
            "Please update your delivery address and location before previewing your order"
        )

    cart = db.scalar(
        select(Cart).where(Cart.user_id == user.id)
    )

    if cart is None:
        raise ValueError("Your cart is empty")

    cart_items = db.scalars(
        select(CartItem).where(CartItem.cart_id == cart.id)
    ).all()

    if not cart_items:
        raise ValueError("Your cart is empty")

    items = []
    total_amount = 0.0
    restaurant = None
    cart_hash_items = []
    max_prep_minutes = 0

    for item in cart_items:
        dish = db.get(Dish, item.dish_id)

        if dish is None:
            raise ValueError("Dish not found")

        current_restaurant = db.get(Restaurant, dish.restaurant_id)

        if current_restaurant is None or not current_restaurant.is_open:
            raise ValueError("Restaurant is closed")

        if restaurant is None:
            restaurant = current_restaurant
        elif restaurant.id != current_restaurant.id:
            raise ValueError("Cart contains multiple restaurants")

        if user.diet == "veg" and dish.veg_type != "veg":
            raise ValueError("Only vegetarian dishes are allowed")

        if user.diet == "jain" and not dish.jain_friendly:
            raise ValueError("Only Jain-friendly dishes are allowed")

        if user.diet == "eggetarian" and dish.veg_type not in ("veg", "egg"):
            raise ValueError("Only vegetarian and egg dishes are allowed")

        dish_allergens = {
            str(a).strip().lower() for a in (dish.allergens or [])
        }
        user_allergens = {
            str(a).strip().lower() for a in (user.allergens or [])
        }

        if dish_allergens.intersection(user_allergens):
            raise ValueError("Allergen restriction violated")

        if user_allergens and not dish_allergens:
            raise ValueError("Dish allergen information is unavailable")

        max_prep_minutes = max(
            max_prep_minutes,
            dish.prep_minutes,
        )

        unit_price = float(dish.price)
        subtotal = unit_price * item.quantity
        total_amount += subtotal

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": item.quantity,
            "unit_price": unit_price,
            "subtotal": round(subtotal, 2),
        })

        cart_hash_items.append({
            "dish_id": dish.id,
            "quantity": item.quantity,
            "unit_price": unit_price,
        })

    travel_minutes = calculate_travel_minutes(
        restaurant_lat=restaurant.lat,
        restaurant_lng=restaurant.lng,
        user_lat=user.latitude,
        user_lng=user.longitude,
    )

    eta_minutes = max_prep_minutes + travel_minutes

    canonical_cart = json.dumps(
        {
            "restaurant_id": restaurant.id,
            "items": sorted(cart_hash_items, key=lambda x: x["dish_id"]),
        },
        sort_keys=True,
    )

    cart_hash = hashlib.sha256(canonical_cart.encode()).hexdigest()

    confirmation_id = secrets.token_urlsafe(24)

    confirmation = Confirmation(
        id=confirmation_id,
        user_id=user.id,
        cart_hash=cart_hash,
        total_amount=total_amount,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
    )

    db.add(confirmation)
    db.commit()

    return {
        "confirmation_id": confirmation_id,
        "expires_in_minutes": 10,
        "restaurant": restaurant.name,
        "items": items,
        "total_amount": round(total_amount, 2),
        "prep_minutes": max_prep_minutes,
        "travel_minutes": travel_minutes,
        "eta_minutes": eta_minutes,
        "delivery_address": user.address,
    }


def place_order(
    db: Session,
    user: User,
    confirmation_id: str,
    second_confirmation: bool = False,
):
    now = datetime.now(timezone.utc)

    confirmation = db.scalar(
        select(Confirmation)
        .where(
            Confirmation.id == confirmation_id,
            Confirmation.user_id == user.id,
        )
        .with_for_update()
    )

    if confirmation is None:
        raise ValueError("Invalid confirmation ID")

    if confirmation.used_at is not None:
        raise ValueError("This confirmation has already been used")

    if confirmation.expires_at <= now:
        raise ValueError("Confirmation has expired")

    if not user.address or user.latitude is None or user.longitude is None:
        raise ValueError("Delivery location is missing from your profile")

    cart = db.scalar(select(Cart).where(Cart.user_id == user.id))

    if cart is None:
        raise ValueError("Your cart is empty")

    cart_items = db.scalars(
        select(CartItem).where(CartItem.cart_id == cart.id)
    ).all()

    if not cart_items:
        raise ValueError("Your cart is empty")

    restaurant = None
    items = []
    hash_items = []
    total_amount = 0.0
    max_prep_minutes = 0

    for cart_item in cart_items:
        dish = db.get(Dish, cart_item.dish_id)

        if dish is None:
            raise ValueError("Dish not found")

        current_restaurant = db.get(Restaurant, dish.restaurant_id)

        if current_restaurant is None or not current_restaurant.is_open:
            raise ValueError("Restaurant is closed")

        if restaurant is None:
            restaurant = current_restaurant
        elif restaurant.id != current_restaurant.id:
            raise ValueError("Cart contains multiple restaurants")

        if user.diet == "veg" and dish.veg_type != "veg":
            raise ValueError("Only vegetarian dishes are allowed")

        if user.diet == "jain" and not dish.jain_friendly:
            raise ValueError("Only Jain-friendly dishes are allowed")

        if user.diet == "eggetarian" and dish.veg_type not in ("veg", "egg"):
            raise ValueError("Only vegetarian and egg dishes are allowed")

        dish_allergens = {
            str(a).strip().lower() for a in (dish.allergens or [])
        }
        user_allergens = {
            str(a).strip().lower() for a in (user.allergens or [])
        }

        if dish_allergens.intersection(user_allergens):
            raise ValueError("Allergen restriction violated")

        if user_allergens and not dish_allergens:
            raise ValueError("Dish allergen information is unavailable")

        unit_price = float(dish.price)
        total_amount += unit_price * cart_item.quantity
        max_prep_minutes = max(max_prep_minutes, dish.prep_minutes)

        hash_items.append({
            "dish_id": dish.id,
            "quantity": cart_item.quantity,
            "unit_price": unit_price,
        })

        items.append({
            "dish": dish,
            "quantity": cart_item.quantity,
            "unit_price": unit_price,
        })

    canonical_cart = json.dumps(
        {
            "restaurant_id": restaurant.id,
            "items": sorted(hash_items, key=lambda x: x["dish_id"]),
        },
        sort_keys=True,
    )

    current_cart_hash = hashlib.sha256(
        canonical_cart.encode()
    ).hexdigest()

    if current_cart_hash != confirmation.cart_hash:
        raise ValueError(
            "Cart changed after preview. Please preview your order again"
        )

    total_amount = round(total_amount, 2)

    if total_amount > 2000 and not second_confirmation:
        raise ValueError(
            "A second confirmation is required for orders above ₹2,000"
        )

    if round(float(confirmation.total_amount), 2) != total_amount:
        raise ValueError(
            "Order total changed. Please preview your order again"
        )

    travel_minutes = calculate_travel_minutes(
        restaurant_lat=restaurant.lat,
        restaurant_lng=restaurant.lng,
        user_lat=user.latitude,
        user_lng=user.longitude,
    )

    eta_minutes = max_prep_minutes + travel_minutes

    order = Order(
        confirmation_id=confirmation.id,
        user_id=user.id,
        restaurant_id=restaurant.id,
        status="PLACED",
        delivery_address=user.address,
        total_amount=total_amount,
        eta_minutes=eta_minutes,
    )

    db.add(order)
    db.flush()

    for item in items:
        db.add(OrderItem(
            order_id=order.id,
            dish_id=item["dish"].id,
            dish_name=item["dish"].name,
            quantity=item["quantity"],
            unit_price=item["unit_price"],
        ))

    confirmation.used_at = now

    for cart_item in cart_items:
        db.delete(cart_item)

    db.commit()
    db.refresh(order)

    return {
        "order_id": order.id,
        "status": order.status,
        "restaurant": restaurant.name,
        "items": [
            {
                "dish_name": item["dish"].name,
                "quantity": item["quantity"],
                "unit_price": item["unit_price"],
            }
            for item in items
        ],
        "total_amount": total_amount,
        "eta_minutes": eta_minutes,
        "delivery_address": order.delivery_address,
    }


def track_order(db: Session, user: User, order_id: int):
    order = db.scalar(
        select(Order).where(
            Order.id == order_id,
            Order.user_id == user.id,
        )
    )

    if order is None:
        raise ValueError("Order not found")

    restaurant = db.get(Restaurant, order.restaurant_id)

    return {
        "order_id": order.id,
        "status": order.status,
        "restaurant": restaurant.name if restaurant else None,
        "items": [
            {
                "dish_name": item.dish_name,
                "quantity": item.quantity,
                "unit_price": float(item.unit_price),
            }
            for item in order.items
        ],
        "total_amount": float(order.total_amount),
        "delivery_address": order.delivery_address,
        "eta_minutes": order.eta_minutes,
        "created_at": (
            order.created_at.isoformat()
            if order.created_at else None
        ),
    }


def cancel_order(db: Session, user: User, order_id: int):
    order = db.scalar(
        select(Order).where(
            Order.id == order_id,
            Order.user_id == user.id,
        ).with_for_update()
    )

    if order is None:
        raise ValueError("Order not found")

    if order.status != "PLACED":
        raise ValueError(
            f"Order cannot be cancelled in {order.status} status"
        )

    order.status = "CANCELLED"
    db.commit()
    db.refresh(order)

    return {
        "order_id": order.id,
        "status": order.status,
        "message": "Order cancelled successfully",
    }
