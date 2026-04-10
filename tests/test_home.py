# ============================================================
# tests/test_home.py - Tests for Home, Create, and Join Routes
# ============================================================

import pytest
from tests.conftest import TEST_ROOM_CODE


class TestHomePage:

    def test_home_page_loads(self, client):
        response = client.get("/")
        assert response.status_code == 200
        assert b"Create a Room" in response.data
        assert b"Join a Room" in response.data


class TestCreateRoom:

    def test_create_room_redirects_to_chat(self, client):
        """Creating a room should redirect to the new room's chat page."""
        response = client.post("/create", data={"username": "Peter"})
        assert response.status_code == 302
        assert "/rooms/" in response.headers["Location"]

    def test_create_room_sets_session(self, client):
        """After creating, the session should hold the username and room code."""
        with client:
            client.post("/create", data={"username": "Peter"})
            from flask import session
            assert session.get("username") == "Peter"
            assert session.get("room_code") is not None

    def test_create_room_without_username_fails(self, client):
        """Submitting with no username should redirect back to home with an error."""
        response = client.post("/create", data={"username": ""})
        assert response.status_code == 302
        assert response.headers["Location"] == "/"

    def test_create_room_long_username_fails(self, client):
        """A username longer than 20 characters should be rejected."""
        response = client.post("/create", data={"username": "A" * 21})
        assert response.status_code == 302
        assert response.headers["Location"] == "/"


class TestJoinRoom:

    def test_join_existing_room(self, client):
        """Joining with a valid code and a free username should succeed."""
        response = client.post("/join", data={
            "room_code": TEST_ROOM_CODE,
            "username":  "Charlie",
        })
        assert response.status_code == 302
        assert f"/rooms/{TEST_ROOM_CODE}" in response.headers["Location"]

    def test_join_nonexistent_room_fails(self, client):
        """Trying to join a room that doesn't exist should redirect home with an error."""
        response = client.post("/join", data={
            "room_code": "XXXXXX",
            "username":  "Dave",
        })
        assert response.status_code == 302
        assert response.headers["Location"] == "/"

    def test_join_with_taken_username_fails(self, client):
        """
        Trying to join with a username already taken in that room
        (Alice is seeded in TESTAA) should fail.
        """
        response = client.post("/join", data={
            "room_code": TEST_ROOM_CODE,
            "username":  "Alice",
        })
        assert response.status_code == 302
        assert response.headers["Location"] == "/"

    def test_join_full_room_fails(self, app, client):
        """A room that already has 8 members should reject a new joiner."""
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat()

        # Fill the test room up to 8 members (Alice and Bob already there = 2)
        with app.app_context():
            from app.database import get_db
            db = get_db()
            for i in range(6):
                db.execute(
                    "INSERT INTO room_members (room_code, username, joined_at) VALUES (?, ?, ?)",
                    (TEST_ROOM_CODE, f"Filler{i}", now),
                )
            db.commit()

        response = client.post("/join", data={
            "room_code": TEST_ROOM_CODE,
            "username":  "LateArrival",
        })
        assert response.status_code == 302
        assert response.headers["Location"] == "/"

    def test_join_with_wrong_code_length_fails(self, client):
        """A code that is not exactly 6 letters should be rejected."""
        response = client.post("/join", data={
            "room_code": "AB",
            "username":  "Dave",
        })
        assert response.status_code == 302
        assert response.headers["Location"] == "/"
