from __future__ import annotations

import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL", "postgresql+psycopg://app:app@localhost:5433/issue_tracker_test"
)

from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def migrate_test_db() -> None:
    from alembic.config import Config

    from alembic import command

    cfg = Config("alembic.ini")
    command.upgrade(cfg, "head")


@pytest.fixture(autouse=True)
def clean_db() -> Generator[None, None, None]:
    engine = create_engine(os.environ["DATABASE_URL"])
    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE ticket_root_causes, ticket_events, tickets, users, clients RESTART IDENTITY CASCADE"
            )
        )
    yield


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def created_client(client: TestClient) -> dict:
    res = client.post(
        "/clients",
        json={"name": "ACME Corp", "industry": "SaaS", "tier": "PREMIUM", "timezone": "UTC"},
    )
    return res.json()


@pytest.fixture
def created_user(client: TestClient) -> dict:
    res = client.post(
        "/users",
        json={
            "name": "John Engineer",
            "email": "john.engineer@example.com",
            "role": "ENGINEER",
            "team_name": "Tier1",
            "active": True,
        },
    )
    return res.json()


@pytest.fixture
def created_ticket(client: TestClient, created_client: dict, created_user: dict) -> dict:
    res = client.post(
        "/tickets",
        json={
            "client_id": created_client["id"],
            "title": "Payments failing for invoices",
            "description": "Sporadic gateway timeouts",
            "category": "INCIDENT",
            "priority": "P2",
            "assignee_id": created_user["id"],
        },
    )
    return res.json()
