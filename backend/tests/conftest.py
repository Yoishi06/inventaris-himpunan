"""Pytest configuration and fixtures for the FastAPI backend tests.

Tests use SQLite (fast, no MySQL needed) while production uses MySQL.
SQLAlchemy async makes the code database-agnostic.
"""

import asyncio
import os
from typing import AsyncGenerator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

# Force SQLite for tests regardless of production DATABASE_URL
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_inventory.db"

from app.main import app  # noqa: E402
from app.database import Base, engine  # noqa: E402
from app.crud import create_user, get_user_by_email, get_user_by_nim  # noqa: E402
from app.schemas import MemberCreate  # noqa: E402


@pytest.fixture(scope="session")
def event_loop():
    """Create a single event loop for the whole test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session", autouse=True)
async def setup_database():
    """Create all tables before tests, drop after (session-scoped, auto-used)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def db() -> AsyncGenerator[AsyncSession, None]:
    """Provide a database session with rollback after each test."""
    TestAsyncSession = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with TestAsyncSession() as session:
        yield session
        await session.rollback()


@pytest.fixture
def client(setup_database):
    """FastAPI TestClient (sync) with initialized database."""
    return TestClient(app)


@pytest.fixture
async def admin_user(db: AsyncSession):
    """Create and return an admin user (idempotent)."""
    existing = await get_user_by_email(db, "admin@example.com")
    if existing:
        return existing
    return await create_user(
        db,
        MemberCreate(
            name="Admin HMTI",
            nim="admin",
            email="admin@example.com",
            password="admin123",
        ),
        role="admin",
    )


@pytest.fixture
async def member_user(db: AsyncSession):
    """Create and return a member user (idempotent)."""
    existing = await get_user_by_email(db, "member@example.com")
    if existing:
        return existing
    return await create_user(
        db,
        MemberCreate(
            name="Anggota",
            nim="2405551038",
            email="member@example.com",
            password="member123",
        ),
        role="member",
    )


@pytest.fixture
async def admin_token(client: TestClient, admin_user):
    """Login as admin and return the JWT token."""
    resp = client.post(
        "/api/v1/auth/login",
        json={"identity": "admin", "password": "admin123"},
    )
    assert resp.status_code == 200
    return resp.json()["token"]


@pytest.fixture
async def member_token(client: TestClient, member_user):
    """Login as member and return the JWT token."""
    resp = client.post(
        "/api/v1/auth/login",
        json={"identity": "2405551038", "password": "member123"},
    )
    assert resp.status_code == 200
    return resp.json()["token"]
