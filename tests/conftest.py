"""Shared fixtures. Every test gets a fresh app and an empty database."""

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """A test client for an app whose database lives in a temp folder."""
    monkeypatch.setenv("SPLITBILL_DB", str(tmp_path / "splitbill.db"))
    return TestClient(create_app())


@pytest.fixture
def group(client):
    """Create a group, by default Dev, Rhea and Asha, and return its id."""

    def create(participants=("Dev", "Rhea", "Asha"), name="Friday dinner"):
        body = {"name": name, "participants": list(participants)}
        response = client.post("/groups", json=body)
        assert response.status_code == 201
        return response.json()["id"]

    return create


@pytest.fixture
def expense(client):
    """Post an expense to a group and return the response."""

    def post(group_id, **body):
        body.setdefault("description", "dinner")
        return client.post(f"/groups/{group_id}/expenses", json=body)

    return post


@pytest.fixture
def transfers(client):
    """Read the transfers in a group's settlement."""

    def read(group_id):
        response = client.get(f"/groups/{group_id}/settlement")
        assert response.status_code == 200
        return response.json()["transfers"]

    return read
