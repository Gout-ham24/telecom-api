from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.controllers.auth import current_user, get_db
from app.models import Circle, Plan, User
from app.repositories import catalog as repo
from app.services import catalog

router = APIRouter()

# Numbers in the address must stay in a safe range.
MAX_ID = 2_000_000_000


def admin_only(user: User = Depends(current_user)):
    if user.role != "admin":
        raise HTTPException(403, "Only an admin can do this.")


class CircleIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=80)


class CircleOut(CircleIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class PlanIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    circle_id: int = Field(gt=0, le=MAX_ID)
    name: str = Field(min_length=2, max_length=80)
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    data_mb: int = Field(ge=0, le=MAX_ID)
    validity_days: int = Field(gt=0, le=3650)


class PlanOut(PlanIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class PlanPage(BaseModel):
    total: int
    page: int
    size: int
    items: list[PlanOut]


@router.get("/circles", response_model=list[CircleOut], tags=["circles"])
def list_circles(
    page: int = Query(1, ge=1, le=10000),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return repo.list_circles(db, page, size)


@router.get("/circles/{circle_id}", response_model=CircleOut, tags=["circles"])
def get_circle(circle_id: int, db: Session = Depends(get_db)):
    return catalog.find(db, Circle, circle_id)


@router.post("/circles", response_model=CircleOut, status_code=201, tags=["circles"],
             dependencies=[Depends(admin_only)])
def add_circle(data: CircleIn, db: Session = Depends(get_db)):
    return catalog.create(db, Circle, data.model_dump())


@router.put("/circles/{circle_id}", response_model=CircleOut, tags=["circles"],
            dependencies=[Depends(admin_only)])
def edit_circle(circle_id: int, data: CircleIn, db: Session = Depends(get_db)):
    return catalog.update(db, Circle, circle_id, data.model_dump())


@router.delete("/circles/{circle_id}", status_code=204, tags=["circles"],
               dependencies=[Depends(admin_only)])
def delete_circle(circle_id: int, db: Session = Depends(get_db)):
    catalog.remove(db, Circle, circle_id)


@router.get("/plans", response_model=PlanPage, tags=["plans"])
def list_plans(
    search: str | None = Query(None, max_length=80),
    circle_id: int | None = Query(None, gt=0, le=MAX_ID),
    max_price: Decimal | None = Query(None, gt=0),
    page: int = Query(1, ge=1, le=10000),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    total, items = repo.search_plans(db, search, circle_id, max_price, page, size)
    return {"total": total, "page": page, "size": size, "items": items}


@router.get("/plans/{plan_id}", response_model=PlanOut, tags=["plans"])
def get_plan(plan_id: int, db: Session = Depends(get_db)):
    return catalog.find(db, Plan, plan_id)


@router.post("/plans", response_model=PlanOut, status_code=201, tags=["plans"],
             dependencies=[Depends(admin_only)])
def add_plan(data: PlanIn, db: Session = Depends(get_db)):
    return catalog.create(db, Plan, data.model_dump())


@router.put("/plans/{plan_id}", response_model=PlanOut, tags=["plans"],
            dependencies=[Depends(admin_only)])
def edit_plan(plan_id: int, data: PlanIn, db: Session = Depends(get_db)):
    return catalog.update(db, Plan, plan_id, data.model_dump())


@router.delete("/plans/{plan_id}", status_code=204, tags=["plans"],
               dependencies=[Depends(admin_only)])
def delete_plan(plan_id: int, db: Session = Depends(get_db)):
    catalog.remove(db, Plan, plan_id)