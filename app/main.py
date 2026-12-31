"""Job Application Tracker API.

A small REST API for tracking job applications: sign up, log in, and
keep track of where you applied, what stage each application is at, and
when to follow up. Interactive docs live at /docs and a liveness
probe at /health.
"""

from fastapi import FastAPI

from app.database import Base, engine
from app.routers import applications, auth

# Create any missing tables on startup (no-op if they already exist).
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Job Application Tracker API",
    description="Track job applications, statuses and follow-ups.",
    version="1.0.0",
)

# Auth routes (signup/login) and the applications CRUD routes.
app.include_router(auth.router)
app.include_router(applications.router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Liveness probe: return ok when the API process is serving."""
    return {"status": "ok"}
