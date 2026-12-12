"""Pytest fixtures providing an isolated in-memory seeded DuckDB instance."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.db import Database, set_db
from app.main import create_app
from app.seed import seed_demo_data


@pytest.fixture()
def seeded_db():
    db = Database(":memory:")
    seed_demo_data(db, reset=True)
    set_db(db)
    yield db
    set_db(None)
    db.close()


@pytest.fixture()
def client(seeded_db):
    app = create_app()
    with TestClient(app) as tc:
        yield tc
