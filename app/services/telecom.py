from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Complaint, Plan, PlanChange, Recharge, Subscriber, Usage, User
from app.repositories import telecom
from app.services.auth import now
from app.services.catalog import find, save

# Rules for subscribers, recharges, usage and complaints.

DUPLICATE_HOURS = 48
STAFF = ("admin", "staff")


def own_subscriber(db: Session, user: User, subscriber_id: int) -> Subscriber:
    subscriber = find(db, Subscriber, subscriber_id)
    # A normal user gets "not found" for other people's numbers.
    if user.role not in STAFF and subscriber.user_id != user.id:
        raise HTTPException(404, "Subscriber not found.")
    return subscriber


def recharge(db: Session, subscriber: Subscriber, plan_id: int) -> Recharge:
    if subscriber.status != "active":
        raise HTTPException(409, "Only an active number can be recharged.")
    plan = find(db, Plan, plan_id)
    if plan.circle_id != subscriber.circle_id:
        raise HTTPException(409, "This plan is not sold in your circle.")
    if subscriber.plan_id != plan.id:
        db.add(PlanChange(subscriber_id=subscriber.id, old_plan_id=subscriber.plan_id,
                          new_plan_id=plan.id, changed_at=now()))
        subscriber.plan_id = plan.id
    # The price comes from the database, never from the user. Payment is pretend.
    return save(db, Recharge(subscriber_id=subscriber.id, plan_id=plan.id,
                             amount=plan.price, created_at=now()))


def add_usage(db: Session, subscriber_id: int, used_on: date, amount: float, unit: str):
    find(db, Subscriber, subscriber_id)
    # Everything is saved in MB. 1 GB is 1024 MB.
    data_mb = round(amount * 1024) if unit == "GB" else round(amount)
    return save(db, Usage(subscriber_id=subscriber_id, used_on=used_on, data_mb=data_mb))


def add_complaint(db: Session, subscriber_id: int, category: str, description: str, source: str):
    since = now() - timedelta(hours=DUPLICATE_HOURS)
    first = telecom.find_same_complaint(db, subscriber_id, category, since)
    return save(db, Complaint(subscriber_id=subscriber_id, category=category,
                              description=description, source=source, created_at=now(),
                              duplicate_of=first.id if first else None))