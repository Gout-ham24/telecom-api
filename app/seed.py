import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

# Makes FAKE data with mistakes put in on purpose.
# Run: python -m app.seed

random.seed(42)  # Same data on every run.
DATA = Path("data")
CIRCLES = ["Gujarat", "Kerala", "Tamil Nadu"]
START = datetime(2026, 12, 1, 9, 0)


def write(name, header, rows):
    with open(DATA / name, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


def main():
    DATA.mkdir(exist_ok=True)
    plans = []
    for circle in CIRCLES:
        for price, mb, days in [(199, 1536, 28), (299, 2048, 28), (599, 2048, 84)]:
            plans.append([circle, f"{circle} {price}", price, mb, days])

    subscribers, ported, usage, recharges, changes, complaints = [], [], [], [], [], []
    for n in range(1, 201):
        phone = f"00000{n:05d}"  # Not a real number.
        circle = random.choice(CIRCLES)
        old, new = random.sample([p[1] for p in plans if p[0] == circle], 2)
        subscribers.append([phone, circle, new, "active"])
        day = START + timedelta(days=random.randint(0, 20))
        changes.append([phone, old, new, day.isoformat()])
        recharges.append([phone, new, day.isoformat()])
        # Mistake 1: left the network, but still marked active.
        if n % 20 == 0:
            ported.append([phone, day.date().isoformat()])
        # Mistake 2: usage is sometimes in MB and sometimes in GB.
        for extra in range(3):
            mb = random.randint(100, 3000)
            used_on = (day + timedelta(days=extra)).date().isoformat()
            if random.random() < 0.5:
                usage.append([phone, used_on, round(mb / 1024, 2), "GB"])
            else:
                usage.append([phone, used_on, mb, "MB"])
        # Mistake 3: the same complaint from the app and the call centre.
        if n % 5 == 0:
            complaints.append([phone, "network", "No signal at home", "app", day.isoformat()])
            if n % 10 == 0:
                later = (day + timedelta(hours=2)).isoformat()
                complaints.append([phone, "network", "Caller has no network", "call_centre", later])

    write("plans.csv", ["circle", "name", "price", "data_mb", "validity_days"], plans)
    write("subscribers.csv", ["phone", "circle", "plan", "status"], subscribers)
    write("port_outs.csv", ["phone", "ported_on"], ported)
    write("usage.csv", ["phone", "used_on", "amount", "unit"], usage)
    write("recharges.csv", ["phone", "plan", "created_at"], recharges)
    write("plan_changes.csv", ["phone", "old_plan", "new_plan", "changed_at"], changes)
    write("complaints.csv", ["phone", "category", "description", "source", "created_at"], complaints)
    print("Fake messy data saved in the data folder.")


if __name__ == "__main__":
    main()