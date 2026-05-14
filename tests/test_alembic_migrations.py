from pathlib import Path
import uuid

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy import inspect
from sqlalchemy import text
from sqlalchemy.engine import URL

from app.db.config import get_database_settings


def _build_admin_url(database_name: str) -> URL:
    settings = get_database_settings()
    return URL.create(
        "postgresql+psycopg",
        username=settings.db_user,
        password=settings.db_password,
        host=settings.db_host,
        port=settings.db_port,
        database=database_name,
    )


def _create_database(database_name: str) -> None:
    engine = create_engine(_build_admin_url("postgres"), isolation_level="AUTOCOMMIT")
    try:
        with engine.connect() as connection:
            connection.execute(text(f'CREATE DATABASE "{database_name}"'))
    finally:
        engine.dispose()


def _drop_database(database_name: str) -> None:
    engine = create_engine(_build_admin_url("postgres"), isolation_level="AUTOCOMMIT")
    try:
        with engine.connect() as connection:
            connection.execute(
                text(
                    """
                    SELECT pg_terminate_backend(pid)
                    FROM pg_stat_activity
                    WHERE datname = :database_name
                      AND pid <> pg_backend_pid()
                    """
                ),
                {"database_name": database_name},
            )
            connection.execute(text(f'DROP DATABASE IF EXISTS "{database_name}"'))
    finally:
        engine.dispose()


def _create_legacy_head_schema(database_name: str) -> None:
    engine = create_engine(_build_admin_url(database_name))
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    """
                    CREATE TABLE departments (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(255) NOT NULL,
                        parent_id INTEGER REFERENCES departments(id) ON DELETE CASCADE,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
            )
            connection.execute(text("CREATE INDEX ix_departments_parent_id ON departments (parent_id)"))
            connection.execute(
                text(
                    """
                    CREATE TABLE employees (
                        id SERIAL PRIMARY KEY,
                        department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
                        full_name VARCHAR(255) NOT NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
            )
            connection.execute(text("CREATE INDEX ix_employees_department_id ON employees (department_id)"))
            connection.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL PRIMARY KEY)"))
            connection.execute(text("INSERT INTO alembic_version (version_num) VALUES ('20260515_0001')"))
    finally:
        engine.dispose()


def test_alembic_upgrades_legacy_revision_to_head(monkeypatch) -> None:
    database_name = f"base_crud_migration_{uuid.uuid4().hex}"
    alembic_config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))

    _create_database(database_name)
    monkeypatch.setenv("APP_DB_NAME", database_name)

    try:
        command.upgrade(alembic_config, "0001_create_org_tables")
        command.upgrade(alembic_config, "head")

        engine = create_engine(_build_admin_url(database_name))
        try:
            inspector = inspect(engine)
            assert sorted(inspector.get_table_names()) == ["alembic_version", "departments", "employees"]

            with engine.connect() as connection:
                version = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
                assert version == "20260515_0002"
        finally:
            engine.dispose()
    finally:
        _drop_database(database_name)


def test_alembic_reconciles_stamped_legacy_head_schema(monkeypatch) -> None:
    database_name = f"base_crud_legacy_head_{uuid.uuid4().hex}"
    alembic_config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))

    _create_database(database_name)
    _create_legacy_head_schema(database_name)
    monkeypatch.setenv("APP_DB_NAME", database_name)

    try:
        command.upgrade(alembic_config, "head")

        engine = create_engine(_build_admin_url(database_name))
        try:
            inspector = inspect(engine)
            employee_columns = {column["name"] for column in inspector.get_columns("employees")}
            department_columns = {column["name"] for column in inspector.get_columns("departments")}
            department_indexes = {index["name"] for index in inspector.get_indexes("departments")}

            assert {"department_id", "full_name", "position", "hired_at", "created_at"} <= employee_columns
            assert "updated_at" not in employee_columns
            assert "updated_at" not in department_columns
            assert "uq_departments_parent_name_ci" in department_indexes
            assert "ix_departments_parent_id" not in department_indexes

            with engine.connect() as connection:
                version = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
                assert version == "20260515_0002"
        finally:
            engine.dispose()
    finally:
        _drop_database(database_name)
