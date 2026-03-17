# Analytix Platform

Internal analytics and reporting platform for the data team. Lets analysts build, schedule, and share SQL-based reports against uploaded datasets or connected databases.

## Quick Start

```bash
cp .env.example .env
docker-compose up -d
python scripts/seed_db.py
```

The API will be available at `http://localhost:5000`.

## Development Setup (without Docker)

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Start Postgres and Redis locally, then:
flask db upgrade
python scripts/seed_db.py
flask run
```

## Running Tests

```bash
pytest tests/ -v
```

## API Overview

| Endpoint | Description |
|---|---|
| `POST /api/v1/auth/login` | Authenticate and get JWT |
| `POST /api/v1/auth/register` | Create account |
| `GET /api/v1/reports` | List reports |
| `POST /api/v1/reports` | Create report |
| `POST /api/v1/reports/:id/run` | Execute report query |
| `POST /api/v1/datasets/upload` | Upload dataset file |
| `GET /api/v1/datasets/:id/preview` | Preview dataset rows |
| `GET /api/v1/workspaces` | List workspaces |
| `GET /api/v1/admin/stats` | System statistics (admin) |
| `GET /api/v1/admin/audit-log` | Audit trail (admin) |

## Architecture

- **Flask** REST API with blueprint-based routing
- **PostgreSQL** for relational storage
- **Redis** for caching and Celery broker
- **Celery** for scheduled report execution
- **Pandas** for dataset processing and file format support

## Project Structure

```
analytix-platform/
├── app/
│   ├── api/           # Route handlers
│   ├── models/        # SQLAlchemy models
│   ├── services/      # Business logic
│   ├── middleware/     # Auth, rate limiting
│   └── utils/         # Validators, helpers
├── migrations/        # Alembic migrations
├── scripts/           # DB seed, maintenance
├── tests/             # Pytest suite
├── config.py          # Environment configs
└── wsgi.py            # WSGI entry point
```

## Default Accounts (dev only)

| Username | Password | Role |
|---|---|---|
| admin | ChangeMe!2024$Secure | admin |
| analyst1 | AnalystPass!2024$Go | analyst |
