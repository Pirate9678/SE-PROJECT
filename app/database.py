"""Database setup.

SQLite is the default so the project runs with zero setup locally.
Set DATABASE_URL to a Postgres URL in production (docker compose does this).
"""

import os
from collections.abc import Generator

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./job_tracker.db")

# check_same_thread is only needed for SQLite, which FastAPI may touch
# from more than one thread.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that gives each request its own session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
