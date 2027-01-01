# Telecom Recharge API

A FastAPI backend for a prepaid plan comparison and recharge app, built for a fictional mobile company. All data is made up and payments are pretend.

## Architecture

```mermaid
flowchart LR
    Client[Web or mobile app] --> Guard[Safety rules: limits, headers, logs]
    Guard --> Cache[Plan cache]
    Cache <--> Redis[(Redis)]
    Cache --> Controllers
    Controllers --> Services
    Services --> Repositories
    Repositories --> DB[(PostgreSQL)]
```

## Features

- Register, login (JWT) and password reset with one-time codes
- Roles: admin, staff and user
- Plans, circles, subscribers, recharges, data usage and complaints
- Search, filters and pagination
- Cleaning of messy data: ported-out numbers, MB and GB, duplicate complaints

## Run with Docker

1. Create a `.env` file with `DB_PASSWORD` and `SECRET_KEY` (long random values, letters and numbers).
2. Start and load the sample data:

```bash
docker compose up --build -d
docker compose exec api python -m app.load
```

3. Open http://localhost:8000/docs
4. Register, then give your account a role:

```bash
docker compose exec api python -m app.make_admin you@example.com admin
```

## Database design

- `users` are logins. `subscribers` are phone numbers, optionally linked to a user.
- Each `plan` belongs to one `circle`.
- `recharges`, `usage`, `complaints` and `plan_changes` belong to a subscriber.
- Money uses exact decimals. Data usage is always stored in MB.
- A duplicate complaint is kept and points to the first one.

## Security

- Passwords are hashed with Argon2. Login tokens expire after 30 minutes.
- Users can see only their own phone numbers.
- Input is validated, errors hide internal details and repeated tries are limited.
- Secrets come from the environment and are not in the code.

## Tests

```bash
pip install -r requirements.txt
python -m pytest --cov=app
```

20 tests, 79% coverage (1 Jan 2027).

## Load test

30 seconds on `GET /plans`, aiming for 200 requests per second, on one laptop. The rate limit was raised for this test.

| Setting | Requests per second | 95th percentile | Failed |
|---|---|---|---|
| Without cache | 20 | 15.9 s | 15.8% |
| With Redis cache | 197 | 31 ms | 0% |

## Known limits

- The speed target is met only with the cache.
- Reset codes are printed in the server log, not emailed.
- A login token stays valid until it expires, even after a password reset.
- Rate limits are kept in memory, for one server only.
- No database migrations and no HTTPS setup yet.
