from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def create_placed_order():
    token = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Mumbai",
            "budget": 5000,
        },
    ).json()["token"]

    headers = {"Authorization": f"Bearer {token}"}

    location = client.put(
        "/api/profile/location",
        headers=headers,
        json={
            "address": "Andheri West, Mumbai, Maharashtra",
            "latitude": 19.1364,
            "longitude": 72.8296,
        },
    )
    assert location.status_code == 200

    cart = client.post(
        "/api/cart/add",
        headers=headers,
        json={"dish_id": "D0027", "quantity": 1},
    )
    assert cart.status_code == 200

    preview = client.post(
        "/api/order/preview",
        headers=headers,
        json={},
    )
    assert preview.status_code == 200

    placed = client.post(
        "/api/order/place",
        headers=headers,
        json={"confirmation_id": preview.json()["confirmation_id"]},
    )
    assert placed.status_code == 200

    return headers, placed.json()["order_id"]


def test_cancel_order_success():
    headers, order_id = create_placed_order()

    response = client.post(
        f"/api/orders/{order_id}/cancel",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"

    tracked = client.get(
        f"/api/orders/{order_id}/track",
        headers=headers,
    )
    assert tracked.status_code == 200
    assert tracked.json()["status"] == "CANCELLED"


def test_cancel_order_twice_rejected():
    headers, order_id = create_placed_order()

    first = client.post(
        f"/api/orders/{order_id}/cancel",
        headers=headers,
    )
    second = client.post(
        f"/api/orders/{order_id}/cancel",
        headers=headers,
    )

    assert first.status_code == 200
    assert second.status_code == 400
    assert "cannot be cancelled" in second.json()["detail"]


def test_cancel_order_not_found():
    headers, _ = create_placed_order()

    response = client.post(
        "/api/orders/999999999/cancel",
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Order not found"


def test_user_cannot_cancel_another_users_order():
    _, order_id = create_placed_order()

    other_token = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Mumbai",
            "budget": 5000,
        },
    ).json()["token"]

    response = client.post(
        f"/api/orders/{order_id}/cancel",
        headers={"Authorization": f"Bearer {other_token}"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Order not found"


def test_cancel_order_requires_authentication():
    response = client.post("/api/orders/1/cancel")
    assert response.status_code == 401
