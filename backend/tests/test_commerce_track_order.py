from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def create_placed_order():
    token_response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Mumbai",
            "budget": 5000,
        },
    )
    headers = {
        "Authorization": f"Bearer {token_response.json()['token']}"
    }

    client.put(
        "/api/profile/location",
        headers=headers,
        json={
            "address": "Andheri West, Mumbai, Maharashtra",
            "latitude": 19.1364,
            "longitude": 72.8296,
        },
    )

    client.post(
        "/api/cart/add",
        headers=headers,
        json={"dish_id": "D0027", "quantity": 1},
    )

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

    return headers, placed.json()


def test_track_order_success():
    headers, placed = create_placed_order()

    response = client.get(
        f"/api/orders/{placed['order_id']}/track",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert data["order_id"] == placed["order_id"]
    assert data["status"] == "PLACED"
    assert data["restaurant"]
    assert data["total_amount"] == 341.0
    assert data["eta_minutes"] >= 0
    assert data["delivery_address"] == "Andheri West, Mumbai, Maharashtra"
    assert len(data["items"]) == 1


def test_track_order_not_found():
    headers, _ = create_placed_order()

    response = client.get(
        "/api/orders/999999999/track",
        headers=headers,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found"


def test_user_cannot_track_another_users_order():
    owner_headers, placed = create_placed_order()

    other_token = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Mumbai",
            "budget": 5000,
        },
    ).json()["token"]

    other_headers = {
        "Authorization": f"Bearer {other_token}"
    }

    response = client.get(
        f"/api/orders/{placed['order_id']}/track",
        headers=other_headers,
    )

    assert response.status_code == 404


def test_track_order_requires_authentication():
    response = client.get("/api/orders/1/track")
    assert response.status_code == 401
