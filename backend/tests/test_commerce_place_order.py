from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def setup_preview(quantity=1):
    token_response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Mumbai",
            "budget": 5000,
        },
    )
    assert token_response.status_code == 200
    headers = {
        "Authorization": f"Bearer {token_response.json()['token']}"
    }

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
        json={"dish_id": "D0027", "quantity": quantity},
    )
    assert cart.status_code == 200

    preview = client.post(
        "/api/order/preview",
        headers=headers,
        json={},
    )
    assert preview.status_code == 200

    return headers, preview.json()


def test_place_order_success_and_cart_cleared():
    headers, preview = setup_preview()

    response = client.post(
        "/api/order/place",
        headers=headers,
        json={"confirmation_id": preview["confirmation_id"]},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "PLACED"
    assert data["total_amount"] == 341.0
    assert data["order_id"] is not None

    cart = client.get("/api/cart/view", headers=headers)
    assert cart.status_code == 200
    assert cart.json()["item_count"] == 0


def test_confirmation_cannot_be_reused():
    headers, preview = setup_preview()

    payload = {"confirmation_id": preview["confirmation_id"]}

    first = client.post(
        "/api/order/place",
        headers=headers,
        json=payload,
    )
    assert first.status_code == 200

    second = client.post(
        "/api/order/place",
        headers=headers,
        json=payload,
    )
    assert second.status_code == 400
    assert "already been used" in second.json()["detail"]


def test_place_order_rejects_changed_cart():
    headers, preview = setup_preview()

    changed_cart = client.post(
        "/api/cart/add",
        headers=headers,
        json={"dish_id": "D0027", "quantity": 1},
    )
    assert changed_cart.status_code == 200

    response = client.post(
        "/api/order/place",
        headers=headers,
        json={"confirmation_id": preview["confirmation_id"]},
    )

    assert response.status_code == 400
    assert "Cart changed" in response.json()["detail"]


def test_large_order_requires_second_confirmation():
    headers, preview = setup_preview(quantity=6)

    assert preview["total_amount"] > 2000

    first_attempt = client.post(
        "/api/order/place",
        headers=headers,
        json={"confirmation_id": preview["confirmation_id"]},
    )
    assert first_attempt.status_code == 400
    assert "second confirmation" in first_attempt.json()["detail"]

    confirmed = client.post(
        "/api/order/place",
        headers=headers,
        json={
            "confirmation_id": preview["confirmation_id"],
            "second_confirmation": True,
        },
    )
    assert confirmed.status_code == 200
    assert confirmed.json()["total_amount"] > 2000


def test_place_order_requires_authentication():
    response = client.post(
        "/api/order/place",
        json={"confirmation_id": "invalid-confirmation-id-123"},
    )
    assert response.status_code == 401
