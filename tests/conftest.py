# ============================================================
# tests/conftest.py - Shared Test Setup
# ============================================================

import os
import tempfile
import pytest
from datetime import datetime, timezone

from app import create_app
from app.database import init_db, get_db

TEST_ROOM_CODE = "TESTAA"


@pytest.fixture
def app():
    """
    Create a test Flask app with a temporary database.
    Tables are created and seeded before each test session.
    """
    db_fd, db_path = tempfile.mkstemp()

    test_app = create_app({
        "TESTING":          True,
        "DATABASE":         db_path,
        "WTF_CSRF_ENABLED": False,
        "SECRET_KEY":       "test-secret",
    })

    with test_app.app_context():
        init_db()
        _seed_test_data(get_db())

    yield test_app

    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def client(app):
    """Plain test client — not in any room."""
    return app.test_client()


@pytest.fixture
def room_client(client):
    """Test client already in room TESTAA as user 'Alice'."""
    with client.session_transaction() as sess:
        sess["room_code"] = TEST_ROOM_CODE
        sess["username"]  = "Alice"
    return client


def _seed_test_data(db):
    """Insert a test room, two members, and one message."""
    now = datetime.now(timezone.utc).isoformat()

    db.execute(
        "INSERT INTO rooms (room_code, created_at) VALUES (?, ?)",
        (TEST_ROOM_CODE, now),
    )
    db.execute(
        "INSERT INTO room_members (room_code, username, joined_at) VALUES (?, ?, ?)",
        (TEST_ROOM_CODE, "Alice", now),
    )
    db.execute(
        "INSERT INTO room_members (room_code, username, joined_at) VALUES (?, ?, ?)",
        (TEST_ROOM_CODE, "Bob", now),
    )
    db.execute(
        "INSERT INTO messages (room_code, username, content, sent_at) VALUES (?, ?, ?, ?)",
        (TEST_ROOM_CODE, "Alice", "Hello Bob!", now),
    )
    db.commit()
