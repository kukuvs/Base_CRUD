"""create org structure tables

Revision ID: 20260515_0001
Revises: 0001_create_org_tables
Create Date: 2026-05-15 00:01:00
"""

from collections.abc import Sequence

revision: str = "20260515_0001"
down_revision: str | None = "0001_create_org_tables"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
