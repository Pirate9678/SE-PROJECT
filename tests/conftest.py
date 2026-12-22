"""Shared test fixtures.

Tests run against a throwaway SQLite file so they never touch dev data.
"""

import os

os.environ["DATABASE_URL"] = "sqlite:///./test_job_tracker.db"
os.environ["SECRET_KEY"] = "test-secret"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(bind=engine)


def register_and_login(client: TestClient, email: str = "akshit@example.com") -> dict:
    """Create a user and return auth headers for them."""
    client.post(
        "/auth/register",
        json={"name": "Akshit Chauhan", "email": email, "password": "strong-password"},
    )
    response = client.post(
        "/auth/login", json={"email": email, "password": "strong-password"}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def auth_headers(client: TestClient) -> dict:
    return register_and_login(client)
