from __future__ import annotations

from datetime import date
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import StringConstraints
from pydantic import field_validator

from app.schemas.validators import trim_text

TrimmedString = Annotated[str, StringConstraints(min_length=1, max_length=200)]


class EmployeeCreateRequest(BaseModel):
    """Body for employee create."""

    full_name: TrimmedString
    position: TrimmedString
    hired_at: date | None = None

    @field_validator("full_name", "position", mode="before")
    @classmethod
    def trim_fields(cls, value: str) -> str:
        """Trim text fields before validation."""
        return trim_text(value)


class EmployeeResponse(BaseModel):
    """Employee data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    department_id: int
    full_name: str
    position: str
    hired_at: date | None
    created_at: datetime
