import csv
from datetime import date, datetime, timedelta
from pathlib import Path

from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import (Circle, Complaint, Plan, PlanChange, Recharge, Subscriber, Usage)
from app.services.telecom import DUPLICATE_HOURS

# Cleans the CSV files and saves them in the database.
# Run: python -m app.load

DATA = Path("data")


def read(name):
    with open(DATA / name, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def to_mb(amount: str, unit: str) -> int:
    unit = unit.strip().upper()
    if unit not in ("MB", "GB"):
        raise ValueError(f"Unknown unit: {unit}")
    return round(float(amount) * (1024 if unit == "GB" else 1))


def load(db):
    report = {"ported_out_fixed": 0, "gb_converted": 0, "duplicates_marked": 0}
    circles = {c.name: c for c in db.scalars(select(Circle))}
    plans = {}
    for row in read("plans.csv"):
        if row["circle"] not in circles:
            circles[row["circle"]] = Circle(name=row["circle"])
            db.add(circles[row["circle"]])
            db.flush()
        plan = Plan(circle_id=circles[row["circle"]].id, name=row["name"],
                    price=row["price"], data_mb=int(row["data_mb"]),
                    validity_days=int(row["validity_days"]))
        db.add(plan)
        db.flush()
        plans[row["name"]] = plan

    ported = {row["phone"] for row in read("port_outs.csv")}
    subscribers = {}
    for row in read("subscribers.csv"):
        status = row["status"]
        if row["phone"] in ported and status == "active":
            status = "ported_out"
            report["ported_out_fixed"] += 1
        subscriber = Subscriber(phone=row["phone"], circle_id=circles[row["circle"]].id,
                                plan_id=plans[row["plan"]].id, status=status)
        db.add(subscriber)
        db.flush()
        subscribers[row["phone"]] = subscriber.id

    for row in read("usage.csv"):
        report["gb_converted"] += row["unit"] == "GB"
        db.add(Usage(subscriber_id=subscribers[row["phone"]],
                     used_on=date.fromisoformat(row["used_on"]),
                     data_mb=to_mb(row["amount"], row["unit"])))
    for row in read("recharges.csv"):
        plan = plans[row["plan"]]
        db.add(Recharge(subscriber_id=subscribers[row["phone"]], plan_id=plan.id,
                        amount=plan.price,
                        created_at=datetime.fromisoformat(row["created_at"])))
    for row in read("plan_changes.csv"):
        db.add(PlanChange(subscriber_id=subscribers[row["phone"]],
                          old_plan_id=plans[row["old_plan"]].id,
                          new_plan_id=plans[row["new_plan"]].id,
                          changed_at=datetime.fromisoformat(row["changed_at"])))

    first = {}
    for row in sorted(read("complaints.csv"), key=lambda r: r["created_at"]):
        created = datetime.fromisoformat(row["created_at"])
        key = (row["phone"], row["category"])
        original = first.get(key)
        is_copy = bool(original) and created - original.created_at <= timedelta(hours=DUPLICATE_HOURS)
        complaint = Complaint(subscriber_id=subscribers[row["phone"]], category=row["category"],
                              description=row["description"], source=row["source"],
                              created_at=created,
                              duplicate_of=original.id if is_copy else None)
        db.add(complaint)
        db.flush()
        if is_copy:
            report["duplicates_marked"] += 1
        else:
            first[key] = complaint

    # Everything is saved together, or nothing if there is an error.
    db.commit()
    return report


def main():
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        phone = read("subscribers.csv")[0]["phone"]
        if db.scalar(select(Subscriber).where(Subscriber.phone == phone)):
            print("Data is already loaded.")
            return
        print(load(db))


if __name__ == "__main__":
    main()