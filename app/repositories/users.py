from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import PasswordReset, User

# This file only talks to the database.


def find_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def find_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def add_user(db: Session, email: str, password_hash: str) -> None:
    db.add(User(email=email, password_hash=password_hash))
    db.commit()


def cancel_old_codes(db: Session, user_id: int) -> None:
    db.execute(update(PasswordReset).where(PasswordReset.user_id == user_id).values(used=True))


def add_reset_code(db: Session, user_id: int, code_hash: str, expires_at: datetime) -> None:
    db.add(PasswordReset(user_id=user_id, code_hash=code_hash, expires_at=expires_at))
    db.commit()


def use_reset_code(db: Session, code_hash: str, now: datetime) -> int | None:
    # Marks the code as used in one step, so it cannot be used twice.
    return db.scalar(
        update(PasswordReset)
        .where(
            PasswordReset.code_hash == code_hash,
            PasswordReset.used.is_(False),
            PasswordReset.expires_at > now,
        )
        .values(used=True)
        .returning(PasswordReset.user_id)
    )