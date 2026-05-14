# API And Runtime Notes

## Scope

This service exposes a Docker-only FastAPI API for managing a department tree and department employees. The documented startup path is `docker compose up --build`; no host Python environment is required.

## Module Boundaries

- `app/api/departments.py` defines the HTTP routes and binds request data to service calls.
- `app/services/department_service.py` owns department business rules, tree loading, move validation, and delete-mode behavior.
- `app/services/employee_service.py` owns employee creation and missing-department handling.
- `app/repositories/` isolates SQLAlchemy read and write queries from the service layer.
- `app/models/` defines SQLAlchemy models, database constraints, and delete cascade relationships.
- `app/schemas/` defines request and response contracts, trimmed string validation, and query parameter rules.
- `alembic/versions/` contains the schema bootstrap and compatibility migrations.

## Data Rules

- Department names are trimmed, must be 1..200 characters, and must be unique within the same parent, case-insensitively.
- Employee `full_name` and `position` are trimmed and must be 1..200 characters.
- Invalid non-string values for trimmed text fields fail request validation with HTTP `422`.
- `parent_id` may be `null` for root departments.
- Department move operations reject self-parenting and reject cycles with HTTP `409`.
- Employee creation in a missing department returns HTTP `404`.
- Reassign delete mode preserves descendant departments. The reassign target must exist and cannot be the department being deleted.

## API Behavior

### `POST /departments/`

- Request body: `name`, optional `parent_id`
- Returns: persisted department fields `id`, `name`, `parent_id`, `created_at`
- Missing `parent_id` target returns HTTP `404`
- Duplicate sibling name returns HTTP `409`

### `POST /departments/{id}/employees/`

- Request body: `full_name`, `position`, optional `hired_at`
- Returns: persisted employee fields `id`, `department_id`, `full_name`, `position`, `hired_at`, `created_at`
- Missing department returns HTTP `404`

### `GET /departments/{id}`

- Query parameters:
  - `depth`: default `1`, minimum `1`, maximum `5`
  - `include_employees`: default `true`
- Response shape:
  - `department`: current department fields
  - `employees`: current department employees, or an empty list when `include_employees=false`
  - `children`: recursive child nodes in the same shape until the requested depth is exhausted
- Ordering:
  - employees are ordered by `created_at`, then `id`
  - child departments are ordered by `created_at`, then `id`

### `PATCH /departments/{id}`

- Supports partial updates for `name` and `parent_id`
- Omitting `parent_id` keeps the current parent
- Passing `parent_id: null` moves the department to the root
- Missing new parent returns HTTP `404`
- Self-parenting and cycle creation return HTTP `409`
- Duplicate sibling name after the move or rename returns HTTP `409`

### `DELETE /departments/{id}`

- Query parameters:
  - `mode=cascade|reassign`
  - `reassign_to_department_id` is required for `mode=reassign`
- `mode=cascade` deletes the department subtree and its employees
- `mode=reassign` reassigns only the current department employees, moves direct child departments to the deleted department parent, and then deletes the requested department
- All successful deletes return HTTP `204 No Content`

## Persistence And Migrations

The migration chain has three revisions:

1. `0001_create_org_tables` creates the current department and employee tables.
2. `20260515_0001_create_org_structure` is a bridge revision kept for compatibility with persisted environments that were already stamped with `20260515_0001`.
3. `20260515_0002_reconcile_legacy_schema` upgrades legacy stamped volumes that still have the old table shape.

Legacy reconciliation performed by `20260515_0002`:

- adds missing `employees.position`
- backfills missing `position` values to `Unknown`
- adds missing `employees.hired_at`
- removes legacy `updated_at` columns from both tables
- restores length check constraints
- replaces the old department parent index with the case-insensitive unique sibling-name index

Downgrade is intentionally not supported for `20260515_0002`.

## Delete Cascade Implementation

- Database foreign keys use `ON DELETE CASCADE` for department-to-department and department-to-employee relationships.
- ORM relationships use `cascade="all, delete-orphan"` with `passive_deletes=True`.
- This keeps cascade delete behavior aligned between direct database deletes and ORM-managed deletes.

## Runtime Notes

- The image installs `docker/entrypoint.sh` as `/usr/local/bin/base-crud-entrypoint.sh` so the container entrypoint does not depend on the bind-mounted `/app` tree.
- The `app` container waits for PostgreSQL readiness through that installed entrypoint script.
- Startup runs `alembic upgrade head` before launching Uvicorn.
- PostgreSQL is not published to a host port in the default Compose flow.
- The API is exposed on `http://localhost:8000`.

## Test Coverage

- `tests/test_departments_api.py` covers recursive retrieval, trimming, employee creation, subtree-preserving reassign delete, and invalid-type request validation.
- `tests/test_alembic_migrations.py` covers upgrade from the legacy base revision and reconciliation of legacy databases already stamped at `20260515_0001`.
