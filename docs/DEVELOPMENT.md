# Development

## Running tests

Use pytest to run the test suite. For quick local runs without Postgres, set an in-memory SQLite DB:

export DATABASE_URL="sqlite+pysqlite:///:memory:"
python -m pytest -q

## Running the app locally

Use Uvicorn for local development:

export ENV=dev
uvicorn app.main:app --reload --port 8080

## Notes

When `ENV=dev`, the application creates a development admin user if none exist to simplify local testing. Do not use this in production.
