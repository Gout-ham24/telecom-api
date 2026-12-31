

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Circle, Plan

# Database work for circles and plans.


def list_circles(db: Session, page: int, size: int):
    query = select(Circle).order_by(Circle.id).offset((page - 1) * size).limit(size)
    return db.scalars(query).all()


def search_plans(db: Session, search, circle_id, max_price, page: int, size: int):
    query = select(Plan)
    if search:
        # autoescape treats % and _ as normal letters.
        query = query.where(Plan.name.icontains(search, autoescape=True))
    if circle_id is not None:
        query = query.where(Plan.circle_id == circle_id)
    if max_price is not None:
        query = query.where(Plan.price <= max_price)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    query = query.order_by(Plan.price, Plan.id).offset((page - 1) * size).limit(size)
    return total, db.scalars(query).all()


def get(db: Session, model, item_id: int):
    return db.get(model, item_id)


def save(db: Session, item):
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def delete(db: Session, item) -> None:
    db.delete(item)
    db.commit()