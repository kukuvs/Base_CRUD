# Base CRUD

Docker-only FastAPI service for managing departments and employees inside an organizational structure tree.

## Stack

- FastAPI
- SQLAlchemy 2.x
- Alembic
- PostgreSQL 16
- Docker Compose
- pytest

## Documentation

- [DOC/api-runtime.md](DOC/api-runtime.md) - API contract, module layout, runtime behavior, and migration notes

## Run

Start the application and PostgreSQL:

```bash
docker compose up --build
```

The API is available at `http://localhost:8000`.
PostgreSQL stays inside the Docker Compose network, so the default startup path does not require host port `5432`.

OpenAPI documentation:

- `http://localhost:8000/docs`
- `http://localhost:8000/openapi.json`

Startup behavior:

- the app container waits for PostgreSQL
- Alembic migrations are applied automatically with `alembic upgrade head`
- Uvicorn starts after the database is ready
- existing legacy volumes are reconciled to the current schema on startup by Alembic head migration

Stop the stack:

```bash
docker compose down
```

Remove containers and the PostgreSQL volume:

```bash
docker compose down -v
```

## Tests

Run tests inside the application container:

```bash
docker compose run --rm app pytest
```

For repository-managed local verification, sync the dev environment and run:

```bash
uv sync --extra dev
uv run pytest
uv run ruff check .
uv run pyright
uv pip check
```

`uv run pytest` delegates to `docker compose run --rm app pytest` when the default Compose-only database host (`APP_DB_HOST=db`) is active, so the Docker-backed test database remains the source of truth.

## Project Layout

- `app/api/` HTTP routes and FastAPI bindings
- `app/services/` department and employee business rules
- `app/repositories/` database query and write paths
- `app/models/` SQLAlchemy models and cascade relationships
- `app/schemas/` request and response contracts
- `alembic/` migration chain and schema reconciliation
- `tests/` API and migration coverage

## API Surface

- `POST /departments/` creates a department with sibling-name uniqueness under the same parent
- `POST /departments/{id}/employees/` creates an employee in an existing department
- `GET /departments/{id}` returns the department, ordered employees, and nested children up to `depth`
- `PATCH /departments/{id}` renames or moves a department, rejects self-parenting and cycles
- `DELETE /departments/{id}` deletes a department in `cascade` mode or reassigns its direct employees while preserving child departments in `reassign` mode
