# ============================================================
# app/routes/home.py - Home, Create Room, Join Room
#
#   GET  /         -> Show the home page (create or join form)
#   POST /create   -> Create a new room, enter it
#   POST /join     -> Join an existing room by code
# ============================================================

import random
import string
from datetime import datetime, timezone

from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from app.database import get_db

blueprint = Blueprint("home", __name__)

MAX_MEMBERS = 8
CODE_LENGTH  = 6


def generate_room_code():
    """
    Generate a random 6-letter uppercase room code (e.g. "KXTRBA").
    Keeps generating until it finds one that is not already taken.
    """
    db = get_db()

    while True:
        # Pick 6 random uppercase letters
        code = "".join(random.choices(string.ascii_uppercase, k=CODE_LENGTH))

        # Check if this code is already in use
        existing = db.execute(
            "SELECT room_code FROM rooms WHERE room_code = ?", (code,)
        ).fetchone()

        if existing is None:
            # This code is free — use it
            return code


@blueprint.route("/")
def index():
    """Show the home page where users can create or join a room."""
    return render_template("home.html")


@blueprint.route("/create", methods=["POST"])
def create_room():
    """
    Create a new room and drop the creator straight into it.

    Steps:
      1. Read the username from the form.
      2. Generate a unique 6-letter room code.
      3. Save the room and the first member to the database.
      4. Store room_code and username in the session.
      5. Redirect to the chat room.
    """
    username = request.form.get("username", "").strip()

    if not username:
        flash("Please enter a username before creating a room.", "danger")
        return redirect(url_for("home.index"))

    if len(username) > 20:
        flash("Username must be 20 characters or fewer.", "danger")
        return redirect(url_for("home.index"))

    db   = get_db()
    code = generate_room_code()
    now  = datetime.now(timezone.utc).isoformat()

    # Save the room
    db.execute(
        "INSERT INTO rooms (room_code, created_at) VALUES (?, ?)",
        (code, now),
    )

    # Add the creator as the first member
    db.execute(
        "INSERT INTO room_members (room_code, username, joined_at) VALUES (?, ?, ?)",
        (code, username, now),
    )

    # Add a system message so the room has something to show straight away
    db.execute(
        "INSERT INTO messages (room_code, username, content, sent_at) VALUES (?, ?, ?, ?)",
        (code, "System", f"{username} created the room.", now),
    )

    db.commit()

    # Store who this person is so the chat page can identify them
    session["room_code"] = code
    session["username"]  = username

    return redirect(url_for("chat.room", code=code))


@blueprint.route("/join", methods=["POST"])
def join_room():
    """
    Join an existing room using a 6-letter code and a chosen username.

    Checks:
      - The room code exists.
      - The room is not already full (max 8 members).
      - The username is not already taken in this room.
    """
    username  = request.form.get("username", "").strip()
    room_code = request.form.get("room_code", "").strip().upper()

    if not username or not room_code:
        flash("Please enter both a room code and a username.", "danger")
        return redirect(url_for("home.index"))

    if len(room_code) != CODE_LENGTH:
        flash(f"Room code must be exactly {CODE_LENGTH} letters.", "danger")
        return redirect(url_for("home.index"))

    if len(username) > 20:
        flash("Username must be 20 characters or fewer.", "danger")
        return redirect(url_for("home.index"))

    db = get_db()

    # Check the room exists
    room = db.execute(
        "SELECT room_code FROM rooms WHERE room_code = ?", (room_code,)
    ).fetchone()

    if room is None:
        flash(f'No room found with the code "{room_code}". Check the code and try again.', "danger")
        return redirect(url_for("home.index"))

    # Check how many members are already in the room
    member_count = db.execute(
        "SELECT COUNT(*) AS count FROM room_members WHERE room_code = ?", (room_code,)
    ).fetchone()["count"]

    if member_count >= MAX_MEMBERS:
        flash("Sorry, this room is full (maximum 8 members).", "danger")
        return redirect(url_for("home.index"))

    # Check the username is not already taken in this room
    existing_member = db.execute(
        "SELECT id FROM room_members WHERE room_code = ? AND username = ?",
        (room_code, username),
    ).fetchone()

    if existing_member is not None:
        flash(f'The username "{username}" is already taken in this room. Please choose another.', "danger")
        return redirect(url_for("home.index"))

    # All checks passed — add the new member
    now = datetime.now(timezone.utc).isoformat()

    db.execute(
        "INSERT INTO room_members (room_code, username, joined_at) VALUES (?, ?, ?)",
        (room_code, username, now),
    )

    # Announce that this person joined
    db.execute(
        "INSERT INTO messages (room_code, username, content, sent_at) VALUES (?, ?, ?, ?)",
        (room_code, "System", f"{username} joined the room.", now),
    )

    db.commit()

    session["room_code"] = room_code
    session["username"]  = username

    return redirect(url_for("chat.room", code=room_code))
