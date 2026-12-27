
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def create_token(diet="veg", allergens=None):
    response = client.post(
        "/api/eval/token",
        json={
            "diet": diet,
            "allergens": allergens or [],
            "city": "Mumbai",
            "budget": 500,
        },
    )
    assert response.status_code == 200
    return response.json()["token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_add_item_to_cart():
    token = create_token()
    response = client.post(
        "/api/cart/add",
        headers=auth_headers(token),
        json={"dish_id": "D0027", "quantity": 2},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["dish_id"] == "D0027"
    assert data["quantity"] == 2
    assert data["subtotal"] == 682.0


def test_veg_user_cannot_add_nonveg_dish():
    token = create_token()
    response = client.post(
        "/api/cart/add",
        headers=auth_headers(token),
        json={"dish_id": "D0026", "quantity": 1},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Only vegetarian dishes are allowed"


def test_allergen_restriction():
    token = create_token(allergens=["peanut"])
    response = client.post(
        "/api/cart/add",
        headers=auth_headers(token),
        json={"dish_id": "D0031", "quantity": 1},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Dish contains an allergen in your profile"


def test_missing_token():
    response = client.post(
        "/api/cart/add",
        json={"dish_id": "D0027", "quantity": 1},
    )

    assert response.status_code == 401


def test_invalid_dish():
    token = create_token()
    response = client.post(
        "/api/cart/add",
        headers=auth_headers(token),
        json={"dish_id": "INVALID", "quantity": 1},
    )

    assert response.status_code == 404


def test_quantity_accumulates():
    token = create_token()
    headers = auth_headers(token)

    first = client.post(
        "/api/cart/add",
        headers=headers,
        json={"dish_id": "D0027", "quantity": 1},
    )
    second = client.post(
        "/api/cart/add",
        headers=headers,
        json={"dish_id": "D0027", "quantity": 1},
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["quantity"] == 2


def test_cart_rejects_different_restaurant():
    token = create_token()
    headers = auth_headers(token)

    first = client.post(
        "/api/cart/add",
        headers=headers,
        json={"dish_id": "D0027", "quantity": 1},
    )
    second = client.post(
        "/api/cart/add",
        headers=headers,
        json={"dish_id": "D0176", "quantity": 1},
    )

    assert first.status_code == 200
    assert second.status_code == 400
    assert second.json()["detail"] == (
        "Cart already contains dishes from another restaurant"
    )


def test_closed_restaurant_rejected():
    token = create_token()
    response = client.post(
        "/api/cart/add",
        headers=auth_headers(token),
        json={"dish_id": "D0626", "quantity": 1},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Restaurant is currently closed"
def test_view_empty_cart():
    token = create_token()

    response = client.get(
        "/api/cart/view",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    data = response.json()
    assert data["item_count"] == 0
    assert data["items"] == []
    assert data["total_amount"] == 0.0


def test_view_populated_cart():
    token = create_token()
    headers = auth_headers(token)

    add_response = client.post(
        "/api/cart/add",
        headers=headers,
        json={"dish_id": "D0027", "quantity": 2},
    )
    assert add_response.status_code == 200

    response = client.get(
        "/api/cart/view",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert data["item_count"] == 1
    assert data["items"][0]["dish_id"] == "D0027"
    assert data["items"][0]["quantity"] == 2
    assert data["items"][0]["unit_price"] == 341.0
    assert data["items"][0]["subtotal"] == 682.0
    assert data["total_amount"] == 682.0


def test_user_cannot_view_another_users_cart():
    first_token = create_token()
    second_token = create_token()

    client.post(
        "/api/cart/add",
        headers=auth_headers(first_token),
        json={"dish_id": "D0027", "quantity": 2},
    )

    response = client.get(
        "/api/cart/view",
        headers=auth_headers(second_token),
    )

    assert response.status_code == 200
    data = response.json()
    assert data["item_count"] == 0
    assert data["items"] == []
    assert data["total_amount"] == 0.0


def test_view_cart_requires_authentication():
    response = client.get("/api/cart/view")

    assert response.status_code == 401

def test_jain_user_cannot_add_non_jain_dish():
    token = create_token(diet="jain")
    response = client.post(
        "/api/cart/add",
        headers=auth_headers(token),
        json={"dish_id": "D0056", "quantity": 1},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Only Jain-friendly dishes are allowed"


def test_eggetarian_user_can_add_egg_dish():
    token = create_token(diet="eggetarian")
    response = client.post(
        "/api/cart/add",
        headers=auth_headers(token),
        json={"dish_id": "D0056", "quantity": 1},
    )

    assert response.status_code == 200
    assert response.json()["dish_id"] == "D0056"

def test_jain_user_can_add_jain_friendly_dish():
    token = create_token(diet="jain")
    response = client.post(
        "/api/cart/add",
        headers=auth_headers(token),
        json={"dish_id": "D0003", "quantity": 1},
    )

    assert response.status_code == 200
    assert response.json()["dish_id"] == "D0003"


def test_eggetarian_user_cannot_add_nonveg_dish():
    token = create_token(diet="eggetarian")
    response = client.post(
        "/api/cart/add",
        headers=auth_headers(token),
        json={"dish_id": "D0026", "quantity": 1},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Only vegetarian and egg dishes are allowed"