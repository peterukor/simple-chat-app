-- ============================================================
-- schema.sql - Database Tables for Simple Chat App
-- Run with:  flask init-db
-- ============================================================


-- A chat room identified by a 6-letter code
CREATE TABLE IF NOT EXISTS rooms (
    room_code  TEXT PRIMARY KEY,   -- e.g. "ABCXYZ" — generated when room is created
    created_at TEXT NOT NULL       -- ISO timestamp of when the room was made
);


-- The people currently in each room (max 8 per room)
CREATE TABLE IF NOT EXISTS room_members (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    room_code  TEXT NOT NULL,
    username   TEXT NOT NULL,
    joined_at  TEXT NOT NULL,

    -- Two people in the same room cannot have the same username
    UNIQUE (room_code, username),

    FOREIGN KEY (room_code) REFERENCES rooms (room_code)
);


-- Every message sent in any room
CREATE TABLE IF NOT EXISTS messages (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    room_code TEXT NOT NULL,
    username  TEXT NOT NULL,
    content   TEXT NOT NULL,
    sent_at   TEXT NOT NULL,       -- ISO timestamp

    FOREIGN KEY (room_code) REFERENCES rooms (room_code)
);
