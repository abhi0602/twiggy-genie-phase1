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


def test_update_profile_location_success():
    token = create_token()

    response = client.put(
        "/api/profile/location",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "address": "Andheri West, Mumbai, Maharashtra",
            "latitude": 19.1364,
            "longitude": 72.8296,
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["address"] == "Andheri West, Mumbai, Maharashtra"
    assert data["latitude"] == 19.1364
    assert data["longitude"] == 72.8296


def test_update_profile_location_requires_authentication():
    response = client.put(
        "/api/profile/location",
        json={
            "address": "Andheri West, Mumbai, Maharashtra",
            "latitude": 19.1364,
            "longitude": 72.8296,
        },
    )

    assert response.status_code == 401


def test_update_profile_location_rejects_invalid_coordinates():
    token = create_token()

    response = client.put(
        "/api/profile/location",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "address": "Andheri West, Mumbai, Maharashtra",
            "latitude": 100,
            "longitude": 72.8296,
        },
    )

    assert response.status_code == 422