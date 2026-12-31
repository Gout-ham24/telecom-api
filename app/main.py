from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models  # noqa: F401  (loads the tables)
from app.cache import add_cache
from app.controllers import auth, catalog, telecom
from app.database import Base, engine
from app.protect import add_protection


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Creates missing tables when the app starts.
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Telecom Recharge API", lifespan=lifespan)
# The cache goes first, so the safety rules still run before it.
add_cache(app)
add_protection(app)
app.include_router(auth.router)
app.include_router(catalog.router)
app.include_router(telecom.router)


@app.get("/health")
def health():
    return {"status": "ok"}