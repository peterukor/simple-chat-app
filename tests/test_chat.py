# ============================================================
# tests/test_chat.py - Tests for the Chat Room Routes
# ============================================================

import json
import pytest
from tests.conftest import TEST_ROOM_CODE


class TestChatRoomPage:

    def test_room_page_requires_session(self, client):
        """Visiting a room without a session should redirect to home."""
        response = client.get(f"/rooms/{TEST_ROOM_CODE}")
        assert response.status_code == 302
        assert response.headers["Location"] == "/"

    def test_room_page_loads_for_member(self, room_client):
        """A user with a valid session should see the chat room."""
        response = room_client.get(f"/rooms/{TEST_ROOM_CODE}")
        assert response.status_code == 200
        assert b"Hello Bob!" in response.data   # seeded message should appear
        assert TEST_ROOM_CODE.encode() in response.data

    def test_room_page_wrong_room_redirects(self, room_client):
        """A session for TESTAA should not grant access to a different room."""
        response = room_client.get("/rooms/XXXXXX")
        assert response.status_code == 302
        assert response.headers["Location"] == "/"


class TestGetMessages:

    def test_get_all_messages(self, room_client):
        """GET /messages?since=0 should return the seeded message."""
        response = room_client.get(f"/rooms/{TEST_ROOM_CODE}/messages?since=0")
        assert response.status_code == 200
        data = json.loads(response.data)
        assert len(data["messages"]) >= 1
        assert data["messages"][0]["username"] == "Alice"
        assert data["messages"][0]["content"]  == "Hello Bob!"

    def test_get_messages_since_last(self, room_client):
        """GET /messages?since=<last_id> should return only newer messages."""
        # First get all messages to find the last id
        all_response = room_client.get(f"/rooms/{TEST_ROOM_CODE}/messages?since=0")
        all_data = json.loads(all_response.data)
        last_id  = all_data["messages"][-1]["id"]

        # Now request only messages after that id — should be empty
        new_response = room_client.get(f"/rooms/{TEST_ROOM_CODE}/messages?since={last_id}")
        new_data = json.loads(new_response.data)
        assert new_data["messages"] == []

    def test_get_messages_includes_member_list(self, room_client):
        """The polling response should include the current member list."""
        response = room_client.get(f"/rooms/{TEST_ROOM_CODE}/messages?since=0")
        data = json.loads(response.data)
        assert "members" in data
        assert "Alice" in data["members"]
        assert "Bob"   in data["members"]


class TestSendMessage:

    def test_send_message_succeeds(self, room_client):
        """Posting a message should save it and return it in the response."""
        response = room_client.post(
            f"/rooms/{TEST_ROOM_CODE}/messages",
            data={"content": "Hey everyone!"},
        )
        data = json.loads(response.data)
        assert data["success"] is True
        assert data["message"]["content"]  == "Hey everyone!"
        assert data["message"]["username"] == "Alice"

    def test_send_empty_message_fails(self, room_client):
        """An empty message should return an error."""
        response = room_client.post(
            f"/rooms/{TEST_ROOM_CODE}/messages",
            data={"content": "   "},
        )
        data = json.loads(response.data)
        assert data["success"] is False

    def test_send_too_long_message_fails(self, room_client):
        """A message over 500 characters should be rejected."""
        response = room_client.post(
            f"/rooms/{TEST_ROOM_CODE}/messages",
            data={"content": "x" * 501},
        )
        data = json.loads(response.data)
        assert data["success"] is False

    def test_send_without_session_fails(self, client):
        """Sending a message without being in the room should return 403."""
        response = client.post(
            f"/rooms/{TEST_ROOM_CODE}/messages",
            data={"content": "Hello"},
        )
        assert response.status_code == 403

    def test_sent_message_appears_in_poll(self, room_client):
        """After sending, polling should return the new message."""
        # Note the current last id
        before = room_client.get(f"/rooms/{TEST_ROOM_CODE}/messages?since=0")
        last_id = json.loads(before.data)["messages"][-1]["id"]

        # Send a new message
        room_client.post(
            f"/rooms/{TEST_ROOM_CODE}/messages",
            data={"content": "Checking the poll"},
        )

        # Poll for messages since the last id
        after = room_client.get(f"/rooms/{TEST_ROOM_CODE}/messages?since={last_id}")
        new_messages = json.loads(after.data)["messages"]
        assert any(m["content"] == "Checking the poll" for m in new_messages)


class TestLeaveRoom:

    def test_leave_room_clears_session(self, room_client):
        """After leaving, the session should no longer have a room_code."""
        with room_client:
            room_client.post(f"/rooms/{TEST_ROOM_CODE}/leave")
            from flask import session
            assert "room_code" not in session

    def test_leave_room_redirects_home(self, room_client):
        """Leaving should redirect to the home page."""
        response = room_client.post(f"/rooms/{TEST_ROOM_CODE}/leave")
        assert response.status_code == 302
        assert response.headers["Location"] == "/"

    def test_leave_removes_member_from_db(self, room_client, db):
        """After leaving, the user should no longer appear in room_members."""
        room_client.post(f"/rooms/{TEST_ROOM_CODE}/leave")
        row = db.execute(
            "SELECT id FROM room_members WHERE room_code = ? AND username = ?",
            (TEST_ROOM_CODE, "Alice"),
        ).fetchone()
        assert row is None
