"""Shared pytest fixtures for InventPro tests."""

import os
from pathlib import Path
import sys

ROOT_DIR = str(Path(__file__).resolve().parent.parent)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

os.environ.setdefault("INVENTPRO_SKIP_AUTO_APP", "1")
os.environ.setdefault("INVENTPRO_NO_BROWSER", "1")

import pytest  # noqa: E402

from app import create_app  # noqa: E402


@pytest.fixture()
def app(tmp_path):
    """Create an isolated Flask app backed by a temporary SQLite database."""
    data_dir = tmp_path / "inventpro_data"
    test_app = create_app(
        {
            "TESTING": True,
            "DATA_DIR": str(data_dir),
            "BACKUPS_DIR": str(data_dir / "backups"),
            "DB_PATH": str(data_dir / "inventory_system.db"),
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{data_dir / 'inventory_system.db'}",
            "SECRET_KEY": "test-secret-key",
        }
    )
    yield test_app


@pytest.fixture()
def client(app):
    """Return a Flask test client for the isolated test app."""
    return app.test_client()


def register_user(client, username: str, password: str = "secret123"):
    """Register a user via POST /register."""
    return client.post(
        "/register",
        data={
            "username": username,
            "password": password,
            "confirm_password": password,
        },
        follow_redirects=True,
    )


def login_user(client, username: str, password: str = "secret123"):
    """Log in a user via POST /login."""
    return client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=True,
    )
