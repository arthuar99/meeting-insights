# Continuous Integration

This project uses GitHub Actions to run tests and build Docker images.

## Workflow location

The CI workflow is defined in `.github/workflows/ci.yml` and runs on pushes and pull requests targeting `main`.

## What it does

- Installs project dependencies from `requirements.txt`.
- Starts a Postgres service for tests.
- Runs the database initialization step to ensure tables exist.
- Executes the test suite with `pytest`.
- Optionally builds and pushes a multi-arch Docker image to GitHub Container Registry (when `GHCR_PAT` secret is provided).

## Triggering CI

Push your branch and open a pull request to trigger the workflow. Example:

git checkout -b feature/your-change
git add .
git commit -m "your message"
git push --set-upstream origin feature/your-change

The workflow will run automatically.
