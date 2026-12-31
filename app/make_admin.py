import sys

from app.database import SessionLocal
from app.repositories import users

# Run from the project folder: python -m app.make_admin you@example.com
# Only someone with access to the server can do this.

if len(sys.argv) != 2:
    sys.exit("Usage: python -m app.make_admin EMAIL")

with SessionLocal() as db:
    user = users.find_by_email(db, sys.argv[1].strip().lower())
    if not user:
        sys.exit("No account with that email. Register first.")
    user.role = "admin"
    db.commit()
    print("Done. This account is now an admin.")