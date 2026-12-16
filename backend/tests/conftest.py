import pytest
from sqlalchemy import event

from app import create_app
from app.extensions import db


@pytest.fixture
def app():
    # SQLite în memorie, schema din modele (nu din init.sql).
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "JWT_SECRET_KEY": "test-secret-key-de-cel-putin-32-octeti",
        }
    )
    with app.app_context():
        # SQLite ignoră FK-urile fără pragma; înainte de prima conexiune.
        event.listen(db.engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
        db.create_all()
        yield app


@pytest.fixture
def client(app):
    return app.test_client()
