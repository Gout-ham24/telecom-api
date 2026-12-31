from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.controllers.auth import current_user, get_db
from app.controllers.catalog import MAX_ID
from app.models import Complaint, PlanChange, Recharge, Subscriber, Usage, User
from app.repositories import telecom as repo
from app.services import telecom
from app.services.catalog import create, update

router = APIRouter()

Status = Literal["active", "inactive", "ported_out"]
ComplaintStatus = Literal["open", "in_progress", "resolved"]
Category = Literal["network", "recharge", "billing", "other"]


def staff_only(user: User = Depends(current_user)):
    if user.role not in telecom.STAFF:
        raise HTTPException(403, "Only staff can do this.")


def subscriber_for(
    subscriber_id: int = Path(gt=0, le=MAX_ID),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> Subscriber:
    return telecom.own_subscriber(db, user, subscriber_id)


def pages(page: int = Query(1, ge=1, le=10000), size: int = Query(20, ge=1, le=100)):
    return page, size


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int


class SubscriberIn(BaseModel):
    phone: str = Field(pattern=r"^[0-9]{10}$")
    circle_id: int = Field(gt=0, le=MAX_ID)
    user_id: int | None = Field(None, gt=0, le=MAX_ID)
    status: Status = "active"


class SubscriberOut(Out, SubscriberIn):
    plan_id: int | None


class RechargeIn(BaseModel):
    plan_id: int = Field(gt=0, le=MAX_ID)


class RechargeOut(Out):
    plan_id: int
    amount: Decimal
    created_at: datetime


class UsageIn(BaseModel):
    used_on: date
    amount: float = Field(ge=0, le=100000)
    unit: Literal["MB", "GB"]


class UsageOut(Out):
    used_on: date
    data_mb: int


class UsageList(BaseModel):
    total_mb: int
    items: list[UsageOut]


class ComplaintIn(BaseModel):
    category: Category
    description: str = Field(min_length=5, max_length=500)
    source: Literal["app", "call_centre"] = "app"


class ComplaintOut(Out):
    subscriber_id: int
    category: str
    description: str
    source: str
    status: str
    duplicate_of: int | None
    created_at: datetime


class StatusIn(BaseModel):
    status: ComplaintStatus


class PlanChangeOut(Out):
    old_plan_id: int | None
    new_plan_id: int
    changed_at: datetime


@router.get("/subscribers", response_model=list[SubscriberOut], tags=["subscribers"],
            dependencies=[Depends(staff_only)])
def list_subscribers(
    phone: str | None = Query(None, max_length=10),
    status: Status | None = None,
    circle_id: int | None = Query(None, gt=0, le=MAX_ID),
    paging=Depends(pages),
    db: Session = Depends(get_db),
):
    return repo.search_subscribers(db, phone, status, circle_id, *paging)


@router.post("/subscribers", response_model=SubscriberOut, status_code=201,
             tags=["subscribers"], dependencies=[Depends(staff_only)])
def add_subscriber(data: SubscriberIn, db: Session = Depends(get_db)):
    return create(db, Subscriber, data.model_dump())


@router.get("/subscribers/{subscriber_id}", response_model=SubscriberOut, tags=["subscribers"])
def get_subscriber(subscriber: Subscriber = Depends(subscriber_for)):
    return subscriber


@router.put("/subscribers/{subscriber_id}", response_model=SubscriberOut,
            tags=["subscribers"], dependencies=[Depends(staff_only)])
def edit_subscriber(data: SubscriberIn, subscriber: Subscriber = Depends(subscriber_for),
                    db: Session = Depends(get_db)):
    return update(db, Subscriber, subscriber.id, data.model_dump())


@router.post("/subscribers/{subscriber_id}/recharges", response_model=RechargeOut,
             status_code=201, tags=["recharges"])
def add_recharge(data: RechargeIn, subscriber: Subscriber = Depends(subscriber_for),
                 db: Session = Depends(get_db)):
    return telecom.recharge(db, subscriber, data.plan_id)


@router.get("/subscribers/{subscriber_id}/recharges", response_model=list[RechargeOut],
            tags=["recharges"])
def list_recharges(subscriber: Subscriber = Depends(subscriber_for), paging=Depends(pages),
                   db: Session = Depends(get_db)):
    return repo.records(db, Recharge, subscriber.id, *paging)


@router.get("/subscribers/{subscriber_id}/plan-changes", response_model=list[PlanChangeOut],
            tags=["recharges"])
def list_plan_changes(subscriber: Subscriber = Depends(subscriber_for), paging=Depends(pages),
                      db: Session = Depends(get_db)):
    return repo.records(db, PlanChange, subscriber.id, *paging)


@router.post("/subscribers/{subscriber_id}/usage", response_model=UsageOut, status_code=201,
             tags=["usage"], dependencies=[Depends(staff_only)])
def add_usage(data: UsageIn, subscriber: Subscriber = Depends(subscriber_for),
              db: Session = Depends(get_db)):
    return telecom.add_usage(db, subscriber.id, data.used_on, data.amount, data.unit)


@router.get("/subscribers/{subscriber_id}/usage", response_model=UsageList, tags=["usage"])
def list_usage(subscriber: Subscriber = Depends(subscriber_for), paging=Depends(pages),
               db: Session = Depends(get_db)):
    return {"total_mb": repo.total_usage_mb(db, subscriber.id),
            "items": repo.records(db, Usage, subscriber.id, *paging)}


@router.post("/subscribers/{subscriber_id}/complaints", response_model=ComplaintOut,
             status_code=201, tags=["complaints"])
def add_complaint(data: ComplaintIn, subscriber: Subscriber = Depends(subscriber_for),
                  user: User = Depends(current_user), db: Session = Depends(get_db)):
    # Only staff can record a call centre complaint.
    source = data.source if user.role in telecom.STAFF else "app"
    return telecom.add_complaint(db, subscriber.id, data.category, data.description, source)


@router.get("/subscribers/{subscriber_id}/complaints", response_model=list[ComplaintOut],
            tags=["complaints"])
def my_complaints(subscriber: Subscriber = Depends(subscriber_for), paging=Depends(pages),
                  db: Session = Depends(get_db)):
    return repo.records(db, Complaint, subscriber.id, *paging)


@router.get("/complaints", response_model=list[ComplaintOut], tags=["complaints"],
            dependencies=[Depends(staff_only)])
def all_complaints(status: ComplaintStatus | None = None, paging=Depends(pages),
                   db: Session = Depends(get_db)):
    return repo.list_complaints(db, status, *paging)


@router.patch("/complaints/{complaint_id}", response_model=ComplaintOut, tags=["complaints"],
              dependencies=[Depends(staff_only)])
def change_status(data: StatusIn, complaint_id: int = Path(gt=0, le=MAX_ID),
                  db: Session = Depends(get_db)):
    return update(db, Complaint, complaint_id, data.model_dump())