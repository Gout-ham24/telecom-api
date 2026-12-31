import os
from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import security
from app.repositories import users

# This file holds the login rules.

RESET_MINUTES = 15
# Used when the email is unknown, so both cases take a similar time.
DUMMY_HASH = security.hash_password("not-a-real-password")


def now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def register(db: Session, email: str, password: str) -> None:
    password_hash = security.hash_password(password)
    if users.find_by_email(db, email):
        return
    try:
        users.add_user(db, email, password_hash)
    except IntegrityError:
        db.rollback()


def login(db: Session, email: str, password: str) -> str | None:
    user = users.find_by_email(db, email)
    saved_hash = user.password_hash if user else DUMMY_HASH
    if not security.check_password(password, saved_hash) or not user:
        return None
    return security.create_token(user.id)


def forgot_password(db: Session, email: str) -> None:
    user = users.find_by_email(db, email)
    if not user:
        return
    code = security.new_reset_code()
    users.cancel_old_codes(db, user.id)
    users.add_reset_code(
        db, user.id, security.hash_reset_code(code), now() + timedelta(minutes=RESET_MINUTES)
    )
    # For testing only. A real app would email this code.
    if os.getenv("APP_ENV", "dev") == "dev":
        print(f"Password reset code for {email}: {code}")


def reset_password(db: Session, code: str, new_password: str) -> bool:
    user_id = users.use_reset_code(db, security.hash_reset_code(code), now())
    if user_id is None:
        return False
    users.find_by_id(db, user_id).password_hash = security.hash_password(new_password)
    db.commit()
    return True