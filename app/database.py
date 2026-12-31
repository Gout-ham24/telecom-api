import os

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# The database address comes from the environment, so no password is in the code.
# SQLite is only a fallback for quick local runs and tests.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./local.db")

options = {"pool_pre_ping": True}
if not DATABASE_URL.startswith("sqlite"):
    # Up to 50 connections, more than the 40 worker threads, so none has to wait.
    options.update(pool_size=20, max_overflow=30, pool_timeout=5)
engine = create_engine(DATABASE_URL, **options)
SessionLocal = sessionmaker(bind=engine)


# SQLite ignores table links unless we turn them on.
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, record):
        connection.execute("PRAGMA foreign_keys=ON")


class Base(DeclarativeBase):
    pass