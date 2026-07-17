"""Shared pytest fixtures: isolated in-memory DB per test, async HTTP client."""
import asyncio
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401 - ensure models are registered on Base.metadata
from app.db.session import Base, get_db
from app.main import app

# Re-export sample_git_repo (defined in tests/fixtures_git_repo.py) so it's
# available root-wide: agent node tests, graph tests, and API tests all use it.
from tests.fixtures_git_repo import sample_git_repo  # noqa: F401


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """A fresh in-memory SQLite database per test, so tests never share state."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, expire_on_commit=False)

    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """An HTTPX async client wired to the FastAPI app, with the DB dependency overridden."""

    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def registered_user_tokens(client: AsyncClient) -> dict:
    """Register + log in a test user, returning their access/refresh tokens."""
    await client.post(
        "/api/auth/register",
        json={"email": "dev@example.com", "password": "supersecret123", "full_name": "Dev User"},
    )
    response = await client.post(
        "/api/auth/login", json={"email": "dev@example.com", "password": "supersecret123"}
    )
    return response.json()


@pytest_asyncio.fixture
async def auth_headers(registered_user_tokens: dict) -> dict:
    return {"Authorization": f"Bearer {registered_user_tokens['access_token']}"}
