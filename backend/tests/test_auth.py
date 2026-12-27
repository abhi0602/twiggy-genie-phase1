import hashlib

from fastapi.testclient import TestClient
from fastapi.security import HTTPAuthorizationCredentials

from app.main import app, get_current_user
from app.db.session import SessionLocal
from app.models import ApiToken, User


client = TestClient(app)


def create_token():
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": ["peanuts"],
            "city": "Mumbai",
            "budget": 500,
        },
    )
    return response


def test_eval_token_response():
    response = create_token()

    assert response.status_code == 200
    assert list(response.json().keys()) == ["token"]
    assert response.json()["token"]


def test_token_authentication_and_hash_storage():
    response = create_token()
    token = response.json()["token"]

    db = SessionLocal()
    try:
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials=token,
        )

        user = get_current_user(credentials, db)

        token_hash = hashlib.sha256(token.encode()).hexdigest()
        saved_token = db.get(ApiToken, token_hash)

        assert user is not None
        assert saved_token is not None
        assert saved_token.user_id == user.id
        assert user.city == "Mumbai"
        assert user.diet == "veg"
    finally:
        db.close()


def test_invalid_token_rejected():
    db = SessionLocal()
    try:
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials="invalid-token",
        )

        from fastapi import HTTPException

        try:
            get_current_user(credentials, db)
            assert False, "Invalid token should be rejected"
        except HTTPException as exc:
            assert exc.status_code == 401
    finally:
        db.close()


def test_invalid_diet_rejected():
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "invalid",
            "allergens": [],
            "city": "Mumbai",
            "budget": 500,
        },
    )

    assert response.status_code == 422


def test_each_request_creates_fresh_user():
    first = create_token().json()["token"]
    second = create_token().json()["token"]

    assert first != second

    db = SessionLocal()
    try:
        hashes = [
            hashlib.sha256(first.encode()).hexdigest(),
            hashlib.sha256(second.encode()).hexdigest(),
        ]

        first_record = db.get(ApiToken, hashes[0])
        second_record = db.get(ApiToken, hashes[1])

        assert first_record is not None
        assert second_record is not None
        assert first_record.user_id != second_record.user_id
    finally:
        db.close()

def test_signup_creates_user_and_hashed_token():
    import uuid

    email = f"{uuid.uuid4().hex}@example.com"
    response = client.post("/api/auth/signup", json={
        "full_name": "Test User",
        "email": email,
        "password": "TestPass123!",
        "city": "Mumbai",
        "diet": "veg",
        "allergens": ["peanuts"],
        "budget": 500,
    })

    assert response.status_code == 200
    data = response.json()
    assert data["token"]
    assert data["user"]["email"] == email
    assert data["user"]["diet"] == "veg"

    db = SessionLocal()
    try:
        user = db.execute(
            __import__("sqlalchemy").select(User).where(User.email == email)
        ).scalar_one()
        assert user.password_hash != "TestPass123!"
        assert user.password_hash.startswith("pbkdf2_sha256$")
        token_hash = hashlib.sha256(data["token"].encode()).hexdigest()
        assert db.get(ApiToken, token_hash) is not None
    finally:
        db.close()


def test_login_with_correct_password():
    import uuid

    email = f"{uuid.uuid4().hex}@example.com"
    client.post("/api/auth/signup", json={
        "full_name": "Login Test",
        "email": email,
        "password": "TestPass123!",
        "city": "Mumbai",
        "budget": 500,
    })

    response = client.post("/api/auth/login", json={
        "email": email,
        "password": "TestPass123!",
    })

    assert response.status_code == 200
    assert response.json()["user"]["email"] == email
    assert response.json()["token"]


def test_login_rejects_wrong_password():
    import uuid

    email = f"{uuid.uuid4().hex}@example.com"
    client.post("/api/auth/signup", json={
        "full_name": "Wrong Password Test",
        "email": email,
        "password": "TestPass123!",
        "city": "Mumbai",
        "budget": 500,
    })

    response = client.post("/api/auth/login", json={
        "email": email,
        "password": "WrongPass123!",
    })

    assert response.status_code == 401


def test_signup_rejects_duplicate_email():
    import uuid

    email = f"{uuid.uuid4().hex}@example.com"
    payload = {
        "full_name": "Duplicate Test",
        "email": email,
        "password": "TestPass123!",
        "city": "Mumbai",
        "budget": 500,
    }

    first = client.post("/api/auth/signup", json=payload)
    second = client.post("/api/auth/signup", json=payload)

    assert first.status_code == 200
    assert second.status_code == 409
