import hashlib
import os

from fastapi import FastAPI, Request
from fastapi.responses import Response
from redis.asyncio import Redis
from redis.exceptions import RedisError

# Keeps answers of the busiest address (GET /plans) in Redis.

REDIS_URL = os.getenv("REDIS_URL", "")
ENABLED = bool(REDIS_URL) and os.getenv("CACHE", "on") != "off"
SECONDS = 60


def add_cache(app: FastAPI) -> None:
    if not ENABLED:
        return
    redis = Redis.from_url(REDIS_URL, socket_timeout=0.2, socket_connect_timeout=0.2)

    @app.middleware("http")
    async def cache(request: Request, call_next):
        path = request.url.path
        if request.method != "GET":
            response = await call_next(request)
            # A change to plans or circles makes all old answers invalid.
            if path.startswith(("/plans", "/circles")) and response.status_code < 300:
                try:
                    await redis.incr("plans:version")
                except RedisError:
                    pass
            return response
        if path != "/plans":
            return await call_next(request)

        # If Redis is down, the app still works using the database.
        try:
            version = int(await redis.get("plans:version") or 0)
            digest = hashlib.sha256(request.url.query.encode()).hexdigest()
            key = f"plans:{version}:{digest}"
            saved = await redis.get(key)
        except RedisError:
            return await call_next(request)
        if saved:
            return Response(saved, media_type="application/json", headers={"X-Cache": "HIT"})

        response = await call_next(request)
        if response.status_code != 200:
            return response
        body = b"".join([part async for part in response.body_iterator])
        try:
            await redis.set(key, body, ex=SECONDS)
        except RedisError:
            pass
        return Response(body, media_type="application/json", headers={"X-Cache": "MISS"})