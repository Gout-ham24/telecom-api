from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.repositories import catalog

# Rules for circles and plans.


def find(db: Session, model, item_id: int):
    item = catalog.get(db, model, item_id)
    if not item:
        raise HTTPException(404, f"{model.__name__} not found.")
    return item


def save(db: Session, item):
    try:
        return catalog.save(db, item)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Name already used, or the circle does not exist.")


def create(db: Session, model, values: dict):
    return save(db, model(**values))


def update(db: Session, model, item_id: int, values: dict):
    item = find(db, model, item_id)
    for key, value in values.items():
        setattr(item, key, value)
    return save(db, item)


def remove(db: Session, model, item_id: int) -> None:
    item = find(db, model, item_id)
    try:
        catalog.delete(db, item)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "It is still in use, so it cannot be deleted.")