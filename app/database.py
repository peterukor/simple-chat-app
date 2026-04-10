# ============================================================
# app/database.py - Database Connection Helpers
# ============================================================

import sqlite3
import click
from flask import current_app, g


def get_db():
    """
    Get the database connection for the current request.
    Opens a new connection if one does not already exist for this request.
    """
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"],
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        # Row factory lets us access columns by name: row["username"]
        g.db.row_factory = sqlite3.Row

    return g.db


def close_db(error=None):
    """Close the database connection at the end of the request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create all tables by running schema.sql."""
    db = get_db()
    with current_app.open_resource("schema.sql") as schema_file:
        db.executescript(schema_file.read().decode("utf-8"))


@click.command("init-db")
def init_db_command():
    """Flask CLI command — run with:  flask init-db"""
    init_db()
    click.echo("Database initialized.")


def init_app(app):
    """Register database teardown and CLI command with the app."""
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
