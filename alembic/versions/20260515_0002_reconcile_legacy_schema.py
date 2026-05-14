"""reconcile legacy schema drift

Revision ID: 20260515_0002
Revises: 20260515_0001
Create Date: 2026-05-15 00:45:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260515_0002"
down_revision: str | None = "20260515_0001"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def _get_column_names(table_name: str) -> set[str]:
    inspector = sa.inspect(op.get_bind())
    return {name for column in inspector.get_columns(table_name) if (name := column["name"]) is not None}


def _get_check_constraint_names(table_name: str) -> set[str]:
    inspector = sa.inspect(op.get_bind())
    return {
        name
        for constraint in inspector.get_check_constraints(table_name)
        if (name := constraint["name"]) is not None
    }


def _get_index_names(table_name: str) -> set[str]:
    inspector = sa.inspect(op.get_bind())
    return {name for index in inspector.get_indexes(table_name) if (name := index["name"]) is not None}


def upgrade() -> None:
    employee_columns = _get_column_names("employees")
    if "position" not in employee_columns:
        op.add_column("employees", sa.Column("position", sa.String(length=200), nullable=True))
        op.execute("UPDATE employees SET position = 'Unknown' WHERE position IS NULL")
        op.alter_column(
            "employees",
            "position",
            existing_type=sa.String(length=200),
            nullable=False,
        )
    if "hired_at" not in employee_columns:
        op.add_column("employees", sa.Column("hired_at", sa.Date(), nullable=True))
    if "updated_at" in employee_columns:
        op.drop_column("employees", "updated_at")

    department_columns = _get_column_names("departments")
    if "updated_at" in department_columns:
        op.drop_column("departments", "updated_at")

    employee_checks = _get_check_constraint_names("employees")
    if "ck_employees_full_name_length" not in employee_checks:
        op.create_check_constraint(
            "ck_employees_full_name_length",
            "employees",
            "char_length(full_name) BETWEEN 1 AND 200",
        )
    if "ck_employees_position_length" not in employee_checks:
        op.create_check_constraint(
            "ck_employees_position_length",
            "employees",
            "char_length(position) BETWEEN 1 AND 200",
        )

    department_checks = _get_check_constraint_names("departments")
    if "ck_departments_name_length" not in department_checks:
        op.create_check_constraint(
            "ck_departments_name_length",
            "departments",
            "char_length(name) BETWEEN 1 AND 200",
        )

    department_indexes = _get_index_names("departments")
    if "ix_departments_parent_id" in department_indexes:
        op.drop_index("ix_departments_parent_id", table_name="departments")
    if "uq_departments_parent_name_ci" not in department_indexes:
        op.create_index(
            "uq_departments_parent_name_ci",
            "departments",
            [sa.text("coalesce(parent_id, -1)"), sa.text("lower(name)")],
            unique=True,
        )


def downgrade() -> None:
    raise NotImplementedError("Downgrade is not supported for legacy schema reconciliation.")
