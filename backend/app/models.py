"""Modelele bazei de date. Țineți-le sincronizate de mână cu init.sql."""

import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import validates
from werkzeug.security import check_password_hash, generate_password_hash

from feature_layer.schema import STATUSES

from .extensions import db

ROLE_CITIZEN = "CETATEAN"
ROLE_ADMIN = "ADMIN"
MAX_NAME = 100
_STATUS_LIST = ", ".join(f"'{code}'" for code in STATUSES)


def _now():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"
    __table_args__ = (
        db.CheckConstraint(f"role IN ('{ROLE_CITIZEN}', '{ROLE_ADMIN}')", name="users_role_check"),
    )

    # Text, nu UUID nativ: la fel pe Postgres și SQLite, și la fel ca user_id din ArcGIS.
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(MAX_NAME), nullable=False)
    email = db.Column(db.String(254), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=ROLE_CITIZEN)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_now)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "created_at": self.created_at.isoformat(),
        }


class StatusHistory(db.Model):
    """O schimbare de status a unei raportări. Raportarea e în ArcGIS, deci fără FK spre ea."""

    __tablename__ = "status_history"
    __table_args__ = (
        db.CheckConstraint(f"old_status IN ({_STATUS_LIST})", name="status_history_old_status_check"),
        db.CheckConstraint(f"new_status IN ({_STATUS_LIST})", name="status_history_new_status_check"),
        db.Index("status_history_report_idx", "report_global_id", "changed_at"),
    )

    id = db.Column(db.Integer, primary_key=True)
    # GlobalID-ul raportării din ArcGIS, în formă canonică: fără acolade, cu litere mici.
    report_global_id = db.Column(db.String(36), nullable=False)
    # RESTRICT: istoricul e jurnal de audit, nu dispare odată cu utilizatorul.
    changed_by = db.Column(
        db.String(36), db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    old_status = db.Column(db.String(20))
    new_status = db.Column(db.String(20), nullable=False)
    note = db.Column(db.Text)
    changed_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_now)

    @validates("report_global_id")
    def _canonical_global_id(self, key, value):
        # ArcGIS dă GlobalID și ca "{ABC-...}"; uuid.UUID acceptă ambele forme și aruncă ValueError altfel.
        return str(uuid.UUID(value))
