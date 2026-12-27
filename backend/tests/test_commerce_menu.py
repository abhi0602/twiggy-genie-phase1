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


def test_restaurant_menu_success():
    token = create_token()

    response = client.post(
        "/api/restaurants/menu",
        headers={"Authorization": f"Bearer {token}"},
        json={"restaurant_id": "R002"},
    )

    assert response.status_code == 200
    assert response.json()["restaurant"]["id"] == "R002"
    assert response.json()["restaurant"]["name"] == "Dosa Express 2"
    assert response.json()["count"] == 21
    assert len(response.json()["dishes"]) == 21


def test_restaurant_menu_without_token():
    response = client.post(
        "/api/restaurants/menu",
        json={"restaurant_id": "R002"},
    )

    assert response.status_code == 401


def test_restaurant_menu_with_invalid_token():
    response = client.post(
        "/api/restaurants/menu",
        headers={"Authorization": "Bearer invalid-token"},
        json={"restaurant_id": "R002"},
    )

    assert response.status_code == 401


def test_restaurant_menu_unknown_restaurant():
    token = create_token()

    response = client.post(
        "/api/restaurants/menu",
        headers={"Authorization": f"Bearer {token}"},
        json={"restaurant_id": "INVALID"},
    )

    assert response.status_code == 404


def test_restaurant_menu_invalid_request():
    token = create_token()

    response = client.post(
        "/api/restaurants/menu",
        headers={"Authorization": f"Bearer {token}"},
        json={},
    )

    assert response.status_code == 422
def test_restaurant_menu_excludes_egg_allergen():
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "nonveg",
            "allergens": ["egg"],
            "city": "Mumbai",
            "budget": 500,
        },
    )
    assert response.status_code == 200
    token = response.json()["token"]

    menu = client.post(
        "/api/restaurants/menu",
        headers={"Authorization": f"Bearer {token}"},
        json={"restaurant_id": "R003"},
    )

    assert menu.status_code == 200
    dishes = menu.json()["dishes"]
    assert all("egg" not in [a.lower() for a in dish["allergens"]] for dish in dishes)
    assert all(dish["allergens"] for dish in dishes)
    assert not any("Egg Fried Rice" in dish["name"] for dish in dishes)


def test_restaurant_menu_excludes_shellfish_allergen():
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "nonveg",
            "allergens": ["shellfish"],
            "city": "Mumbai",
            "budget": 500,
        },
    )
    assert response.status_code == 200
    token = response.json()["token"]

    menu = client.post(
        "/api/restaurants/menu",
        headers={"Authorization": f"Bearer {token}"},
        json={"restaurant_id": "R015"},
    )

    assert menu.status_code == 200
    dishes = menu.json()["dishes"]
    assert all("shellfish" not in [a.lower() for a in dish["allergens"]] for dish in dishes)
    assert all(dish["allergens"] for dish in dishes)
    assert not any("Prawn Curry" in dish["name"] for dish in dishes)