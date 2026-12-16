import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import StatusHistory, User

GLOBAL_ID = "3f2504e0-4f89-41d3-9a0c-0305e82c3301"


@pytest.fixture
def user(app):
    user = User(name="Admin", email="admin@example.com", password_hash="x")
    db.session.add(user)
    db.session.commit()
    return user


def add(**fields):
    db.session.add(StatusHistory(**fields))
    db.session.commit()


def test_status_history_canonical_global_id(user):
    entry = StatusHistory(
        report_global_id="{" + GLOBAL_ID.upper() + "}", changed_by=user.id, new_status="NOUA"
    )
    db.session.add(entry)
    db.session.commit()
    assert entry.report_global_id == GLOBAL_ID
    assert entry.old_status is None and entry.changed_at is not None

    with pytest.raises(ValueError):
        StatusHistory(report_global_id="nu-e-guid")


@pytest.mark.parametrize("fields", [{"new_status": "INEXISTENT"}, {"old_status": "INEXISTENT"}])
def test_status_history_rejects_unknown_status(user, fields):
    with pytest.raises(IntegrityError):
        add(**{"report_global_id": GLOBAL_ID, "changed_by": user.id, "new_status": "NOUA", **fields})


def test_status_history_requires_existing_user(app):
    with pytest.raises(IntegrityError):
        add(report_global_id=GLOBAL_ID, changed_by="nu-exista", new_status="NOUA")


def test_user_with_history_cannot_be_deleted(user):
    add(report_global_id=GLOBAL_ID, changed_by=user.id, old_status="NOUA", new_status="VALIDATA")
    with pytest.raises(IntegrityError):
        db.session.execute(db.delete(User).filter_by(id=user.id))
        db.session.commit()
