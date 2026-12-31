import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

# Set SECRET_KEY in real use. Without it, a random key is made at each start,
# so old logins stop working after a restart.
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_urlsafe(48)
ALGORITHM = "HS256"
TOKEN_MINUTES = 30

hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return hasher.hash(password)


def check_password(password: str, password_hash: str) -> bool:
    try:
        return hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def create_token(user_id: int) -> str:
    # The token expires, so a stolen one does not work forever.
    expires = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_MINUTES)
    return jwt.encode({"sub": str(user_id), "exp": expires}, SECRET_KEY, algorithm=ALGORITHM)


def read_token(token: str) -> int | None:
    # Returns the user id, or None if the token is fake or expired.
    try:
        data = jwt.decode(
            token, SECRET_KEY, algorithms=[ALGORITHM], options={"require": ["sub", "exp"]}
        )
        return int(data["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None


def new_reset_code() -> str:
    return secrets.token_urlsafe(32)


def hash_reset_code(code: str) -> str:
    # Only this hash is saved in the database, never the code itself.
    return hashlib.sha256(code.encode()).hexdigest()