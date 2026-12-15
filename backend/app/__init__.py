"""Aplicația Flask CivicMAP (T06)."""

import os
from datetime import timedelta

from dotenv import load_dotenv
from flask import Flask, jsonify
from sqlalchemy.engine import URL
from werkzeug.exceptions import HTTPException

from .extensions import db, jwt


def _database_url():
    return URL.create(
        "postgresql+psycopg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.environ.get("POSTGRES_HOST", "localhost"),
        port=int(os.environ.get("POSTGRES_PORT", 5432)),
        database=os.environ["POSTGRES_DB"],
    )


def create_app(test_config=None):
    app = Flask(__name__)
    app.json.ensure_ascii = False
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=8)

    if test_config is None:
        load_dotenv()
        if not os.environ.get("JWT_SECRET_KEY"):
            raise RuntimeError("Lipsește JWT_SECRET_KEY: copiați .env.example ca .env.")
        app.config["JWT_SECRET_KEY"] = os.environ["JWT_SECRET_KEY"]
        app.config["SQLALCHEMY_DATABASE_URI"] = _database_url()
    else:
        app.config.update(test_config)

    db.init_app(app)
    jwt.init_app(app)

    from . import auth, cli

    app.register_blueprint(auth.bp)
    cli.register(app)

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.description), error.code

    return app
