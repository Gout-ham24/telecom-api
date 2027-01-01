import sys

from app.database import SessionLocal
from app.repositories import users

# Run: python -m app.make_admin EMAIL admin (or staff, or user)
# Only someone with access to the server can do this.

ROLES = ("admin", "staff", "user")

if len(sys.argv) != 3 or sys.argv[2] not in ROLES:
    sys.exit("Usage: python -m app.make_admin EMAIL admin|staff|user")

with SessionLocal() as db:
    user = users.find_by_email(db, sys.argv[1].strip().lower())
    if not user:
        sys.exit("No account with that email. Register first.")
    user.role = sys.argv[2]
    db.commit()
    print(f"Done. This account is now: {user.role}")