"""Application CRUD endpoints.

Every query is scoped to the logged-in user, so nobody can read or
change another user's applications — even by guessing IDs.
"""

import csv
import io
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Application, ApplicationStatus, User
from app.schemas import ApplicationCreate, ApplicationOut, ApplicationUpdate, StatsOut

router = APIRouter(prefix="/applications", tags=["applications"])


def _get_own_application(db: Session, user: User, application_id: int) -> Application:
    application = db.scalar(
        select(Application).where(
            Application.id == application_id,
            Application.user_id == user.id,
        )
    )
    if application is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found",
        )
    return application


@router.post("", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def create_application(
    payload: ApplicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Application:
    application = Application(
        user_id=current_user.id,
        company=payload.company.strip(),
        role=payload.role.strip(),
        status=payload.status,
        applied_date=payload.applied_date or date.today(),
        follow_up_date=payload.follow_up_date,
        job_url=payload.job_url,
        location=payload.location,
        notes=payload.notes,
    )
    db.add(application)
    db.commit()
    db.refresh(application)
    return application


@router.get("", response_model=list[ApplicationOut])
def list_applications(
    status_filter: ApplicationStatus | None = Query(default=None, alias="status"),
    company: str | None = Query(default=None, description="Partial company name search"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Application]:
    query = select(Application).where(Application.user_id == current_user.id)
    if status_filter is not None:
        query = query.where(Application.status == status_filter)
    if company:
        query = query.where(Application.company.ilike(f"%{company}%"))

    query = (
        query.order_by(Application.applied_date.desc(), Application.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(query))


@router.get("/stats", response_model=StatsOut)
def application_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StatsOut:
    rows = db.execute(
        select(Application.status, func.count())
        .where(Application.user_id == current_user.id)
        .group_by(Application.status)
    ).all()
    by_status = {s.value: 0 for s in ApplicationStatus}
    for app_status, count in rows:
        by_status[app_status.value] = count

    total = sum(by_status.values())
    # A "response" is anything that moved past the applied/manual stage.
    responded = (
        by_status["screening"]
        + by_status["interview"]
        + by_status["offer"]
        + by_status["rejected"]
    )
    response_rate = round(responded / total * 100, 1) if total else 0.0

    week_ago = date.today() - timedelta(days=7)
    this_week = db.scalar(
        select(func.count())
        .select_from(Application)
        .where(
            Application.user_id == current_user.id,
            Application.applied_date >= week_ago,
        )
    )

    return StatsOut(
        total=total,
        by_status=by_status,
        response_rate=response_rate,
        applications_this_week=this_week or 0,
    )


@router.get("/export.csv")
def export_applications_csv(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StreamingResponse:
    applications = db.scalars(
        select(Application)
        .where(Application.user_id == current_user.id)
        .order_by(Application.applied_date.desc(), Application.id.desc())
    )

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["id", "company", "role", "status", "applied_date",
         "follow_up_date", "location", "job_url", "notes"]
    )
    for a in applications:
        writer.writerow(
            [a.id, a.company, a.role, a.status.value, a.applied_date,
             a.follow_up_date or "", a.location or "", a.job_url or "",
             a.notes or ""]
        )
    buffer.seek(0)

    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=applications.csv"},
    )


@router.get("/{application_id}", response_model=ApplicationOut)
def get_application(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Application:
    return _get_own_application(db, current_user, application_id)


@router.patch("/{application_id}", response_model=ApplicationOut)
def update_application(
    application_id: int,
    payload: ApplicationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Application:
    application = _get_own_application(db, current_user, application_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(application, field, value)
    db.commit()
    db.refresh(application)
    return application


@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    application = _get_own_application(db, current_user, application_id)
    db.delete(application)
    db.commit()
