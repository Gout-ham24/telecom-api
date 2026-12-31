from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('admin', 'staff', 'user')"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    # We never save the real password, only its hash.
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(10), default="user")


class Circle(Base):
    __tablename__ = "circles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)


class Plan(Base):
    __tablename__ = "plans"
    __table_args__ = (CheckConstraint("price > 0"), CheckConstraint("validity_days > 0"))

    id: Mapped[int] = mapped_column(primary_key=True)
    circle_id: Mapped[int] = mapped_column(ForeignKey("circles.id"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    # Numeric is used for money because float can give rounding mistakes.
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    data_mb: Mapped[int]
    validity_days: Mapped[int]


class Subscriber(Base):
    __tablename__ = "subscribers"
    __table_args__ = (CheckConstraint("status IN ('active', 'inactive', 'ported_out')"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    # Links the phone number to a login, so a user can see only their own data.
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    phone: Mapped[str] = mapped_column(String(15), unique=True)
    circle_id: Mapped[int] = mapped_column(ForeignKey("circles.id"), index=True)
    plan_id: Mapped[int | None] = mapped_column(ForeignKey("plans.id"))
    status: Mapped[str] = mapped_column(String(12), default="active")


class Recharge(Base):
    __tablename__ = "recharges"

    id: Mapped[int] = mapped_column(primary_key=True)
    subscriber_id: Mapped[int] = mapped_column(ForeignKey("subscribers.id"), index=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("plans.id"))
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Usage(Base):
    __tablename__ = "usage"

    id: Mapped[int] = mapped_column(primary_key=True)
    subscriber_id: Mapped[int] = mapped_column(ForeignKey("subscribers.id"), index=True)
    used_on: Mapped[date]
    # Always stored in MB. GB values are converted before saving.
    data_mb: Mapped[int]


class Complaint(Base):
    __tablename__ = "complaints"
    __table_args__ = (CheckConstraint("source IN ('app', 'call_centre')"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    subscriber_id: Mapped[int] = mapped_column(ForeignKey("subscribers.id"), index=True)
    category: Mapped[str] = mapped_column(String(40))
    description: Mapped[str] = mapped_column(String(500))
    source: Mapped[str] = mapped_column(String(12))
    status: Mapped[str] = mapped_column(String(12), default="open")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    # A duplicate is not deleted. It points to the first complaint.
    duplicate_of: Mapped[int | None] = mapped_column(ForeignKey("complaints.id"))


class PlanChange(Base):
    __tablename__ = "plan_changes"

    id: Mapped[int] = mapped_column(primary_key=True)
    subscriber_id: Mapped[int] = mapped_column(ForeignKey("subscribers.id"), index=True)
    old_plan_id: Mapped[int | None] = mapped_column(ForeignKey("plans.id"))
    new_plan_id: Mapped[int] = mapped_column(ForeignKey("plans.id"))
    changed_at: Mapped[datetime] = mapped_column(server_default=func.now())


class PasswordReset(Base):
    __tablename__ = "password_resets"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    # Only the hash of the code is saved.
    code_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime]
    # A code works only once.
    used: Mapped[bool] = mapped_column(default=False)