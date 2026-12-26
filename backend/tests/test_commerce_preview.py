from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def create_token():
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Mumbai",
            "budget": 500,
        },
    )
    assert response.status_code == 200
    return response.json()["token"]


def setup_cart():
    token = create_token()
    headers = {"Authorization": f"Bearer {token}"}

    profile = client.put(
        "/api/profile/location",
        headers=headers,
        json={
            "address": "Andheri West, Mumbai, Maharashtra",
            "latitude": 19.1364,
            "longitude": 72.8296,
        },
    )
    assert profile.status_code == 200

    cart = client.post(
        "/api/cart/add",
        headers=headers,
        json={"dish_id": "D0027", "quantity": 1},
    )
    assert cart.status_code == 200

    return headers


def test_preview_order_success():
    headers = setup_cart()

    response = client.post(
        "/api/order/preview",
        headers=headers,
        json={},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["total_amount"] == 341.0
    assert data["prep_minutes"] == 25
    assert data["travel_minutes"] >= 0
    assert data["eta_minutes"] == (
        data["prep_minutes"] + data["travel_minutes"]
    )
    assert data["confirmation_id"]
    assert data["delivery_address"] == (
        "Andheri West, Mumbai, Maharashtra"
    )


def test_preview_order_requires_location():
    token = create_token()
    headers = {"Authorization": f"Bearer {token}"}

    client.post(
        "/api/cart/add",
        headers=headers,
        json={"dish_id": "D0027", "quantity": 1},
    )

    response = client.post(
        "/api/order/preview",
        headers=headers,
        json={},
    )

    assert response.status_code == 400
    assert "delivery address" in response.json()["detail"]


def test_preview_order_requires_authentication():
    response = client.post(
        "/api/order/preview",
        json={},
    )

    assert response.status_code == 401