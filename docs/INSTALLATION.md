# Installation

## Prerequisites

- Docker and Docker Compose (for running in containers)
- Python 3.11+ and pip (for local development)

## Local setup (recommended for development)

1. Create and activate a virtual environment:

   python3 -m venv .venv
   source .venv/bin/activate

2. Install Python dependencies:

   python -m pip install --upgrade pip
   pip install -r requirements.txt

3. Copy the example env file and adjust values if needed:

   cp .env.example .env

4. Initialize the database (for local Postgres) or set DATABASE_URL for sqlite:

   # using local Postgres

   python init_database.py

## Development using Docker Compose

To run the service and its Postgres database using Docker:

docker compose up --build
