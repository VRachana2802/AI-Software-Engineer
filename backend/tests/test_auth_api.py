import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_register_creates_user(client: AsyncClient):
    response = await client.post(
        "/api/auth/register",
        json={"email": "alice@example.com", "password": "password123", "full_name": "Alice"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "alice@example.com"
    assert body["full_name"] == "Alice"
    assert "hashed_password" not in body


async def test_register_rejects_duplicate_email(client: AsyncClient):
    payload = {"email": "bob@example.com", "password": "password123"}
    first = await client.post("/api/auth/register", json=payload)
    second = await client.post("/api/auth/register", json=payload)
    assert first.status_code == 201
    assert second.status_code == 409


async def test_register_rejects_short_password(client: AsyncClient):
    response = await client.post(
        "/api/auth/register", json={"email": "carol@example.com", "password": "short"}
    )
    assert response.status_code == 422


async def test_login_returns_tokens(client: AsyncClient):
    await client.post(
        "/api/auth/register", json={"email": "dave@example.com", "password": "password123"}
    )
    response = await client.post(
        "/api/auth/login", json={"email": "dave@example.com", "password": "password123"}
    )
    assert response.status_code == 200
    body = response.json()
    assert "access_token" in body
    assert "refresh_token" in body
    assert body["token_type"] == "bearer"


async def test_login_rejects_wrong_password(client: AsyncClient):
    await client.post(
        "/api/auth/register", json={"email": "erin@example.com", "password": "password123"}
    )
    response = await client.post(
        "/api/auth/login", json={"email": "erin@example.com", "password": "wrong-password"}
    )
    assert response.status_code == 401


async def test_login_rejects_unknown_email(client: AsyncClient):
    response = await client.post(
        "/api/auth/login", json={"email": "ghost@example.com", "password": "password123"}
    )
    assert response.status_code == 401


async def test_me_requires_authentication(client: AsyncClient):
    response = await client.get("/api/auth/me")
    assert response.status_code == 401


async def test_me_returns_current_user(client: AsyncClient, auth_headers: dict):
    response = await client.get("/api/auth/me", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "dev@example.com"


async def test_refresh_issues_new_tokens(client: AsyncClient, registered_user_tokens: dict):
    response = await client.post(
        "/api/auth/refresh", json={"refresh_token": registered_user_tokens["refresh_token"]}
    )
    assert response.status_code == 200
    body = response.json()
    assert "access_token" in body
    assert "refresh_token" in body


async def test_refresh_rejects_garbage_token(client: AsyncClient):
    response = await client.post("/api/auth/refresh", json={"refresh_token": "garbage"})
    assert response.status_code == 401


async def test_refresh_rejects_access_token_used_as_refresh(
    client: AsyncClient, registered_user_tokens: dict
):
    response = await client.post(
        "/api/auth/refresh", json={"refresh_token": registered_user_tokens["access_token"]}
    )
    assert response.status_code == 401
