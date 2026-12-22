"""Pydantic schemas for request/response validation."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import ApplicationStatus


# --- Auth ---


class UserRegister(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --- Applications ---


class ApplicationCreate(BaseModel):
    company: str = Field(min_length=1, max_length=150)
    role: str = Field(min_length=1, max_length=150)
    status: ApplicationStatus = ApplicationStatus.applied
    applied_date: date | None = None
    follow_up_date: date | None = None
    job_url: str | None = Field(default=None, max_length=500)
    location: str | None = Field(default=None, max_length=150)
    notes: str | None = None


class ApplicationUpdate(BaseModel):
    """All fields optional so clients can PATCH just what changed."""

    company: str | None = Field(default=None, min_length=1, max_length=150)
    role: str | None = Field(default=None, min_length=1, max_length=150)
    status: ApplicationStatus | None = None
    applied_date: date | None = None
    follow_up_date: date | None = None
    job_url: str | None = Field(default=None, max_length=500)
    location: str | None = Field(default=None, max_length=150)
    notes: str | None = None


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company: str
    role: str
    status: ApplicationStatus
    applied_date: date
    follow_up_date: date | None
    job_url: str | None
    location: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class StatsOut(BaseModel):
    total: int
    by_status: dict[str, int]
    response_rate: float  # percentage of applications that got any response
    applications_this_week: int
