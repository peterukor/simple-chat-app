# ============================================================
# app/__init__.py - Application Factory
# ============================================================

import os
from flask import Flask
from flask_wtf.csrf import CSRFProtect
from dotenv import load_dotenv

csrf = CSRFProtect()


def create_app(test_config=None):
    """
    Create and configure the Flask app.
    Pass test_config to override settings during testing.
    """
    load_dotenv()

    app = Flask(__name__, instance_relative_config=True)

    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-change-before-deploying"),
        DATABASE=os.path.join(app.instance_path, "chat.db"),
        WTF_CSRF_ENABLED=True,
    )

    if test_config is not None:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)

    csrf.init_app(app)

    from . import database
    database.init_app(app)

    from .routes import home, chat
    app.register_blueprint(home.blueprint)
    app.register_blueprint(chat.blueprint)

    return app
