"""Înregistrare, autentificare și utilizatorul curent: /api/auth."""

import re
import secrets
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
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, jwt
from .models import MAX_NAME, ROLE_ADMIN, User

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD = 8
MAX_PASSWORD = 128
# Verificat la login pentru email inexistent, ca răspunsul să dureze cât unul cu parolă greșită.
DUMMY_HASH = generate_password_hash(secrets.token_hex(16))


def credentials_problem(email, password):
    """Mesajul de eroare pentru email și parolă, sau None dacă sunt valide."""
    if not isinstance(email, str) or len(email) > 254 or not EMAIL_RE.match(email):
        return "Email invalid."
    if not isinstance(password, str) or not MIN_PASSWORD <= len(password) <= MAX_PASSWORD:
        return f"Parola trebuie să aibă între {MIN_PASSWORD} și {MAX_PASSWORD} caractere."
    return None


def name_problem(name):
    """Mesajul de eroare pentru nume (deja fără spații la capete), sau None dacă e valid."""
    if not isinstance(name, str) or not 1 <= len(name) <= MAX_NAME:
        return f"Numele trebuie să aibă între 1 și {MAX_NAME} caractere."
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
    # Postgres refuză \x00 în text, iar eroarea ar ieși 500.
    if any(isinstance(value, str) and "\x00" in value for value in data.values()):
        abort(400, "Textul nu poate conține caracterul nul.")
    email = data.get("email")
    return (email.strip().lower() if isinstance(email, str) else email), data.get("password")


@bp.post("/register")
def register():
    email, password = _body()
    name = request.get_json().get("name")
    name = name.strip() if isinstance(name, str) else name
    problem = name_problem(name) or credentials_problem(email, password)
    if problem:
        abort(400, problem)

    user = User(name=name, email=email)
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
    password = password if isinstance(password, str) else ""
    # Hash-ul se verifică mereu: același răspuns și același timp pentru email inexistent
    # și parolă greșită, deci nu se poate afla ce conturi există.
    password_ok = check_password_hash(user.password_hash if user else DUMMY_HASH, password)
    if user is None or not password_ok:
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
