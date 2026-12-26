import pytest
from fastapi.testclient import TestClient

import app.main as main


client = TestClient(main.app)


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
    assert response.status_code == 200
    return response.json()["token"]


def test_chat_requires_authentication():
    response = client.post(
        "/api/chat",
        json={"message": "Find restaurants"},
    )
    assert response.status_code == 401


def test_chat_rejects_invalid_token():
    response = client.post(
        "/api/chat",
        headers={"Authorization": "Bearer invalid-token"},
        json={"message": "Find restaurants"},
    )
    assert response.status_code == 401


def test_chat_returns_agent_reply(monkeypatch):
    async def fake_run_agent(message, token, user_id, conversation_id):
        assert message == "Find vegetarian restaurants"
        assert token
        assert user_id
        assert conversation_id == "test-conversation"
        return "I found some vegetarian restaurants."

    monkeypatch.setattr(main, "run_agent", fake_run_agent)

    token = create_token()
    response = client.post(
        "/api/chat",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "message": "Find vegetarian restaurants",
            "conversation_id": "test-conversation",
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "reply": "I found some vegetarian restaurants.",
        "conversation_id": "test-conversation",
    }


def test_chat_rejects_empty_message():
    token = create_token()
    response = client.post(
        "/api/chat",
        headers={"Authorization": f"Bearer {token}"},
        json={"message": ""},
    )
    assert response.status_code == 422


def test_order_confirmation_requires_explicit_instruction():
    from app.agent import explicit_order_confirmation

    assert explicit_order_confirmation("Confirm order") is True
    assert explicit_order_confirmation("Place the order") is True
    assert explicit_order_confirmation("yes") is False
    assert explicit_order_confirmation("Looks good") is False


def test_second_confirmation_requires_explicit_total_approval():
    from app.agent import explicit_second_confirmation

    assert explicit_second_confirmation(
        "I confirm the total above ₹2,000"
    ) is True
    assert explicit_second_confirmation(
        "I explicitly confirm the amount"
    ) is True
    assert explicit_second_confirmation("yes") is False
    assert explicit_second_confirmation("Confirm order") is False
