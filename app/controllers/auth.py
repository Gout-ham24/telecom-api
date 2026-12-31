import time
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app import security
from app.database import SessionLocal
from app.models import User
from app.repositories import users
from app.services import auth

# This file receives requests and sends answers.

router = APIRouter(prefix="/auth", tags=["auth"])
bearer = HTTPBearer()
tries = defaultdict(list)


class EmailIn(BaseModel):
    email: str = Field(max_length=255, pattern=r"^\s*[^@\s]+@[^@\s]+\.[^@\s]+\s*$")

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str) -> str:
        return value.strip().lower()


class LoginIn(EmailIn):
    password: str = Field(min_length=8, max_length=128)


class ResetIn(BaseModel):
    code: str = Field(max_length=100)
    new_password: str = Field(min_length=8, max_length=128)


def get_db():
    with SessionLocal() as db:
        yield db


def limit(request: Request):
    # Allows 5 tries per minute for each computer and address.
    key = (request.client.host, request.url.path)
    recent = [t for t in tries[key] if time.monotonic() - t < 60]
    if len(recent) >= 5:
        raise HTTPException(429, "Too many tries. Wait one minute.")
    tries[key] = recent + [time.monotonic()]


def current_user(
    token: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)
) -> User:
    user_id = security.read_token(token.credentials)
    user = users.find_by_id(db, user_id) if user_id else None
    if not user:
        raise HTTPException(401, "Please log in again.")
    return user


@router.post("/register", status_code=202, dependencies=[Depends(limit)])
def register(data: LoginIn, db: Session = Depends(get_db)):
    auth.register(db, data.email, data.password)
    return {"message": "Request received. You can now try to log in."}


@router.post("/login", dependencies=[Depends(limit)])
def login(data: LoginIn, db: Session = Depends(get_db)):
    token = auth.login(db, data.email, data.password)
    if not token:
        raise HTTPException(401, "Wrong email or password.")
    return {"access_token": token, "token_type": "bearer"}


@router.post("/forgot-password", dependencies=[Depends(limit)])
def forgot_password(data: EmailIn, db: Session = Depends(get_db)):
    auth.forgot_password(db, data.email)
    return {"message": "If this email exists, a reset code was sent."}


@router.post("/reset-password", dependencies=[Depends(limit)])
def reset_password(data: ResetIn, db: Session = Depends(get_db)):
    if not auth.reset_password(db, data.code, data.new_password):
        raise HTTPException(400, "Code is wrong, used or expired.")
    return {"message": "Password changed."}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"email": user.email, "role": user.role}