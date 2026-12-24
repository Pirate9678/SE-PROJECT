# Job Application Tracker API

A REST API for tracking job applications — where you applied, what stage
each application is at, and when to follow up. I built this because I was
tracking my own applications in spreadsheets and wanted a proper backend
project to learn FastAPI, authentication and deployment with.

## Features

- Register / login with JWT authentication (passwords hashed with bcrypt)
- CRUD for job applications: company, role, status
  (`applied`, `screening`, `interview`, `offer`, `rejected`, `manual`),
  applied date, follow-up date, job URL, location and notes
- Users can only see and modify their own applications
- Filter by status, search by company name, pagination (`limit`/`offset`)
- Stats endpoint: total applications, breakdown by status, response rate,
  applications in the last 7 days
- Export all applications as CSV
- Interactive API docs (Swagger UI) at `/docs`

## Tech stack

- **Python 3.12 + FastAPI** — API framework, automatic OpenAPI docs
- **SQLAlchemy 2.0** — ORM; SQLite for local dev, PostgreSQL in production
- **Pydantic** — request/response validation
- **python-jose + passlib/bcrypt** — JWT tokens and password hashing
- **Docker + docker compose** — API and Postgres together
- **pytest** — test suite

## Architecture

```
app/
  main.py            FastAPI app, wires up the routers
  database.py        engine/session setup, get_db dependency
  models.py          SQLAlchemy models (User, Application)
  schemas.py         Pydantic request/response schemas
  auth.py            password hashing, JWT creation, get_current_user
  routers/
    auth.py          /auth/register, /auth/login, /auth/me
    applications.py  /applications CRUD, /stats, /export.csv
tests/
  test_auth.py
  test_applications.py
```

Requests flow: router → Pydantic validation → SQLAlchemy query scoped to
the logged-in user → response schema. Every application query includes
`user_id == current_user.id`, so one user can never read or change
another user's data.

## Running locally

```bash
git clone https://github.com/Pirate9678/SE-PROJECT.git
cd SE-PROJECT

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env   # optional; defaults work out of the box
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs to try the API. SQLite is used by
default, so no database setup is needed.

### Quick try with curl

```bash
# Register
curl -X POST localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name": "Akshit Chauhan", "email": "akshit@example.com", "password": "strong-password"}'

# Login and save the token
TOKEN=$(curl -s -X POST localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "akshit@example.com", "password": "strong-password"}' \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])")

# Add an application
curl -X POST localhost:8000/applications \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"company": "Zetheta", "role": "Data Analyst", "location": "Remote"}'

# List, stats, export
curl localhost:8000/applications -H "Authorization: Bearer $TOKEN"
curl localhost:8000/applications/stats -H "Authorization: Bearer $TOKEN"
curl localhost:8000/applications/export.csv -H "Authorization: Bearer $TOKEN"
```

## Running with Docker

```bash
docker compose up --build
```

This starts the API on port 8000 with PostgreSQL as the database.
Set a real `SECRET_KEY` before deploying anywhere public:

```bash
SECRET_KEY=$(openssl rand -hex 32) docker compose up --build
```

## Deploying (AWS EC2)

1. SSH into the instance and install Docker + the compose plugin.
2. Clone this repo.
3. Run `SECRET_KEY=<long-random-string> docker compose up -d --build`.
4. Open port 8000 in the security group.
5. Visit `http://<instance-ip>:8000/docs`.

For a production setup you'd put Nginx/Caddy in front for HTTPS and
move the database password into environment variables too.

## Tests

```bash
pytest -q
```

The suite covers the auth flow, CRUD, user isolation (one user cannot
access another's applications), filtering/pagination, stats maths, CSV
export and validation errors. Tests run against a throwaway SQLite
database.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./job_tracker.db` | SQLAlchemy database URL |
| `SECRET_KEY` | dev placeholder | JWT signing key — change in production |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | Token lifetime (24 hours) |

## What I'd add next

- Email/Telegram follow-up reminders (n8n workflow hitting this API)
- Alembic migrations instead of `create_all`
- Refresh tokens and password reset
- A small frontend
