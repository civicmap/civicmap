"""Înregistrare, autentificare și utilizatorul curent: /api/auth."""

import re
from functools import wraps

from flask import Blueprint, abort, jsonify, request
from flask_jwt_extended import (
    create_access_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
    verify_jwt_in_request,
)
from sqlalchemy.exc import IntegrityError

from .extensions import db, jwt
from .models import ROLE_ADMIN, User

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD = 8
MAX_PASSWORD = 128


def credentials_problem(email, password):
    """Mesajul de eroare pentru email și parolă, sau None dacă sunt valide."""
    if not isinstance(email, str) or len(email) > 254 or not EMAIL_RE.match(email):
        return "Email invalid."
    if not isinstance(password, str) or not MIN_PASSWORD <= len(password) <= MAX_PASSWORD:
        return f"Parola trebuie să aibă între {MIN_PASSWORD} și {MAX_PASSWORD} caractere."
    return None


def admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        if get_jwt().get("role") != ROLE_ADMIN:
            abort(403, "Acces permis doar administratorilor.")
        return view(*args, **kwargs)

    return wrapper


def _body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "Corpul cererii trebuie să fie un obiect JSON.")
    email = data.get("email")
    return (email.strip().lower() if isinstance(email, str) else email), data.get("password")


@bp.post("/register")
def register():
    email, password = _body()
    problem = credentials_problem(email, password)
    if problem:
        abort(400, problem)

    user = User(email=email)
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        abort(409, "Există deja un cont cu acest email.")
    return jsonify(user=user.to_dict()), 201


@bp.post("/login")
def login():
    email, password = _body()
    user = db.session.scalar(db.select(User).filter_by(email=email)) if isinstance(email, str) else None
    # Același răspuns pentru email inexistent și parolă greșită.
    if user is None or not isinstance(password, str) or not user.check_password(password):
        abort(401, "Email sau parolă greșită.")
    token = create_access_token(identity=user.id, additional_claims={"role": user.role})
    return jsonify(access_token=token, user=user.to_dict())


@bp.get("/me")
@jwt_required()
def me():
    user = db.session.get(User, get_jwt_identity())
    if user is None:
        abort(401, "Utilizatorul nu mai există.")
    return jsonify(user=user.to_dict())


# Erorile de token în același format {"error": ...} ca restul API-ului.
@jwt.unauthorized_loader
def _missing_token(reason):
    return jsonify(error="Lipsește token-ul de autentificare."), 401


@jwt.invalid_token_loader
def _invalid_token(reason):
    return jsonify(error="Token invalid."), 401


@jwt.expired_token_loader
def _expired_token(header, payload):
    return jsonify(error="Token expirat."), 401
