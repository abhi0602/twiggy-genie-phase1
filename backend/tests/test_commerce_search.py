from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def create_token(city="Mumbai"):
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": city,
            "budget": 500,
        },
    )
    assert response.status_code == 200
    return response.json()["token"]


def test_restaurant_search_success():
    token = create_token()

    response = client.post(
        "/api/restaurants/search",
        headers={"Authorization": f"Bearer {token}"},
        json={"limit": 5},
    )

    assert response.status_code == 200
    assert response.json()["city"] == "Mumbai"
    assert response.json()["count"] == 5
    assert len(response.json()["restaurants"]) == 5


def test_restaurant_search_by_cuisine():
    token = create_token()

    response = client.post(
        "/api/restaurants/search",
        headers={"Authorization": f"Bearer {token}"},
        json={"cuisine": "North Indian", "limit": 10},
    )

    assert response.status_code == 200
    assert all(
        "North Indian" in item["cuisine"]
        for item in response.json()["restaurants"]
    )


def test_restaurant_search_by_name():
    token = create_token()

    response = client.post(
        "/api/restaurants/search",
        headers={"Authorization": f"Bearer {token}"},
        json={"query": "Chaat Darbar", "limit": 10},
    )

    assert response.status_code == 200
    assert response.json()["count"] >= 1
    assert all(
        "Chaat Darbar" in item["name"]
        or "Chaat Darbar" in item["cuisine"]
        for item in response.json()["restaurants"]
    )


def test_restaurant_search_without_token():
    response = client.post(
        "/api/restaurants/search",
        json={"limit": 5},
    )

    assert response.status_code == 401


def test_restaurant_search_with_invalid_token():
    response = client.post(
        "/api/restaurants/search",
        headers={"Authorization": "Bearer invalid-token"},
        json={"limit": 5},
    )

    assert response.status_code == 401


def test_restaurant_search_invalid_limit():
    token = create_token()

    response = client.post(
        "/api/restaurants/search",
        headers={"Authorization": f"Bearer {token}"},
        json={"limit": 100},
    )

    assert response.status_code == 422


def test_restaurant_search_different_city():
    token = create_token(city="Mumbai")

    response = client.post(
        "/api/restaurants/search",
        headers={"Authorization": f"Bearer {token}"},
        json={"city": "Delhi", "limit": 5},
    )

    assert response.status_code == 200
    assert response.json()["city"] == "Delhi"
    assert all(
        item["city"] == "Delhi"
        for item in response.json()["restaurants"]
    )


def test_restaurant_search_empty_results():
    token = create_token()

    response = client.post(
        "/api/restaurants/search",
        headers={"Authorization": f"Bearer {token}"},
        json={"query": "NonExistingRestaurantXYZ"},
    )

    assert response.status_code == 200
    assert response.json()["count"] == 0
    assert response.json()["restaurants"] == []
