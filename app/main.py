from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models  # noqa: F401  (loads the tables)
from app.database import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Creates missing tables when the app starts.
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Telecom Recharge API", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}