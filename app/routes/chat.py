# ============================================================
# app/routes/chat.py - Chat Room Routes
#
#   GET  /rooms/<code>           -> Show the chat room page
#   GET  /rooms/<code>/messages  -> Return new messages as JSON (polling)
#   POST /rooms/<code>/messages  -> Save and return a sent message as JSON
#   POST /rooms/<code>/leave     -> Leave the room, go back to home
# ============================================================

from datetime import datetime, timezone

from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for, flash
from app.database import get_db

blueprint = Blueprint("chat", __name__, url_prefix="/rooms")


def get_current_user():
    """
    Return the username and room_code stored in the session.
    Returns (None, None) if the user is not in a session.
    """
    return session.get("username"), session.get("room_code")


@blueprint.route("/<code>")
def room(code):
    """
    Show the chat room.

    Loads all existing messages so the page is not blank when it opens.
    The JavaScript will take over from there and poll for new messages.

    Redirects to home if the user does not belong to this room.
    """
    username, session_room = get_current_user()

    # Make sure the person in the session is actually supposed to be in this room
    if not username or session_room != code:
        flash("Please join the room first.", "warning")
        return redirect(url_for("home.index"))

    db = get_db()

    # Confirm the room exists in the database
    room_row = db.execute(
        "SELECT room_code FROM rooms WHERE room_code = ?", (code,)
    ).fetchone()

    if room_row is None:
        flash("That room does not exist.", "danger")
        return redirect(url_for("home.index"))

    # Load all messages so far (newest last — ascending order)
    messages = db.execute(
        "SELECT id, username, content, sent_at FROM messages WHERE room_code = ? ORDER BY id ASC",
        (code,),
    ).fetchall()

    # Load the current member list
    members = db.execute(
        "SELECT username FROM room_members WHERE room_code = ? ORDER BY joined_at ASC",
        (code,),
    ).fetchall()

    # The last message id tells the JS where to start polling from
    last_message_id = messages[-1]["id"] if messages else 0

    return render_template(
        "chat.html",
        code=code,
        username=username,
        messages=messages,
        members=members,
        last_message_id=last_message_id,
    )


@blueprint.route("/<code>/messages", methods=["GET"])
def get_messages(code):
    """
    Return any messages newer than the given 'since' id as JSON.
    Called by the JavaScript poller every 1.5 seconds.

    URL example:  /rooms/ABCXYZ/messages?since=12
    Returns:      { "messages": [...], "members": [...] }
    """
    # 'since' defaults to 0 so the first call returns everything
    since = request.args.get("since", 0, type=int)

    db = get_db()

    new_messages = db.execute(
        """
        SELECT id, username, content, sent_at
        FROM messages
        WHERE room_code = ? AND id > ?
        ORDER BY id ASC
        """,
        (code, since),
    ).fetchall()

    # Also return the current member list so the sidebar stays up to date
    members = db.execute(
        "SELECT username FROM room_members WHERE room_code = ? ORDER BY joined_at ASC",
        (code,),
    ).fetchall()

    return jsonify({
        "messages": [
            {
                "id":       row["id"],
                "username": row["username"],
                "content":  row["content"],
                "sent_at":  row["sent_at"],
            }
            for row in new_messages
        ],
        "members": [row["username"] for row in members],
    })


@blueprint.route("/<code>/messages", methods=["POST"])
def send_message(code):
    """
    Save a new message to the database and return it as JSON.
    Called by the JavaScript when the user clicks Send or presses Enter.
    """
    username, session_room = get_current_user()

    # Make sure the sender is actually in this room
    if not username or session_room != code:
        return jsonify({"success": False, "error": "You are not in this room."}), 403

    content = request.form.get("content", "").strip()

    if not content:
        return jsonify({"success": False, "error": "Message cannot be empty."}), 400

    if len(content) > 500:
        return jsonify({"success": False, "error": "Message is too long (max 500 characters)."}), 400

    now = datetime.now(timezone.utc).isoformat()
    db  = get_db()

    cursor = db.execute(
        "INSERT INTO messages (room_code, username, content, sent_at) VALUES (?, ?, ?, ?)",
        (code, username, content, now),
    )
    db.commit()

    return jsonify({
        "success": True,
        "message": {
            "id":       cursor.lastrowid,
            "username": username,
            "content":  content,
            "sent_at":  now,
        },
    })


@blueprint.route("/<code>/leave", methods=["POST"])
def leave_room(code):
    """
    Remove the user from the room's member list and clear their session.
    Posts a system message to tell everyone they left.
    """
    username, session_room = get_current_user()

    if username and session_room == code:
        db  = get_db()
        now = datetime.now(timezone.utc).isoformat()

        # Remove from the members table
        db.execute(
            "DELETE FROM room_members WHERE room_code = ? AND username = ?",
            (code, username),
        )

        # Announce that they left
        db.execute(
            "INSERT INTO messages (room_code, username, content, sent_at) VALUES (?, ?, ?, ?)",
            (code, "System", f"{username} left the room.", now),
        )

        db.commit()

    # Clear the session regardless of whether the DB update succeeded
    session.pop("room_code", None)
    session.pop("username",  None)

    return redirect(url_for("home.index"))
