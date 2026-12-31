from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Complaint, Subscriber, Usage

# Database work for subscribers and their records.


def page_of(db: Session, query, order, page: int, size: int):
    query = query.order_by(order).offset((page - 1) * size).limit(size)
    return db.scalars(query).all()


def search_subscribers(db: Session, phone, status, circle_id, page: int, size: int):
    query = select(Subscriber)
    if phone:
        query = query.where(Subscriber.phone.contains(phone, autoescape=True))
    if status:
        query = query.where(Subscriber.status == status)
    if circle_id:
        query = query.where(Subscriber.circle_id == circle_id)
    return page_of(db, query, Subscriber.id, page, size)


def records(db: Session, model, subscriber_id: int, page: int, size: int):
    query = select(model).where(model.subscriber_id == subscriber_id)
    return page_of(db, query, model.id.desc(), page, size)


def total_usage_mb(db: Session, subscriber_id: int) -> int:
    query = select(func.sum(Usage.data_mb)).where(Usage.subscriber_id == subscriber_id)
    return db.scalar(query) or 0


def find_same_complaint(db: Session, subscriber_id: int, category: str, since: datetime):
    return db.scalar(
        select(Complaint)
        .where(
            Complaint.subscriber_id == subscriber_id,
            Complaint.category == category,
            Complaint.status != "resolved",
            Complaint.duplicate_of.is_(None),
            Complaint.created_at >= since,
        )
        .order_by(Complaint.id)
        .limit(1)
    )


def list_complaints(db: Session, status, page: int, size: int):
    query = select(Complaint)
    if status:
        query = query.where(Complaint.status == status)
    return page_of(db, query, Complaint.id.desc(), page, size)