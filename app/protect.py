import json
import logging
import os
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

# Safety rules that apply to every request.

MAX_BODY_BYTES = 100_000
# Requests allowed per minute from one computer.
RATE_LIMIT = int(os.getenv("RATE_LIMIT", "120"))

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("api")

counts = {}
current_minute = 0


def too_many(address: str) -> bool:
    global current_minute
    minute = int(time.monotonic() // 60)
    if minute != current_minute:
        current_minute = minute
        counts.clear()
    counts[address] = counts.get(address, 0) + 1
    return counts[address] > RATE_LIMIT


def error(status: int, message: str) -> JSONResponse:
    return JSONResponse({"detail": message}, status_code=status)


def add_protection(app: FastAPI) -> None:
    @app.middleware("http")
    async def guard(request: Request, call_next):
        request_id = uuid.uuid4().hex[:12]
        start = time.perf_counter()
        size = request.headers.get("content-length", "0")
        try:
            if too_many(request.client.host):
                response = error(429, "Too many requests. Wait one minute.")
            elif not size.isdigit() or int(size) > MAX_BODY_BYTES:
                response = error(413, "Request is too large.")
            else:
                response = await call_next(request)
        except OverflowError:
            response = error(422, "A number is too large.")
        except Exception:
            # The full error goes to our log, never to the user.
            log.exception("error request_id=%s", request_id)
            response = error(500, "Something went wrong.")

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.url.path.startswith("/auth"):
            response.headers["Cache-Control"] = "no-store"

        # One log line per request. No passwords, tokens or search words.
        log.info(json.dumps({
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "ms": round((time.perf_counter() - start) * 1000, 1),
        }))
        return response

    @app.exception_handler(RequestValidationError)
    async def bad_input(request: Request, exc: RequestValidationError):
        # Says which field is wrong, without sending the value back.
        problems = [
            {"field": ".".join(str(p) for p in e["loc"]), "problem": e["msg"]}
            for e in exc.errors()
        ]
        return JSONResponse({"detail": problems}, status_code=422)