from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from pydantic import StringConstraints
from pydantic import field_validator
from pydantic import model_validator

from app.schemas.employee import EmployeeResponse
from app.schemas.validators import trim_text

TrimmedString = Annotated[str, StringConstraints(min_length=1, max_length=200)]


class DepartmentDeleteMode(str, Enum):
    CASCADE = "cascade"
    REASSIGN = "reassign"


class DepartmentCreateRequest(BaseModel):
    name: TrimmedString
    parent_id: int | None = None

    @field_validator("name", mode="before")
    @classmethod
    def trim_name(cls, value: str) -> str:
        return trim_text(value)


class DepartmentUpdateRequest(BaseModel):
    name: TrimmedString | None = None
    parent_id: int | None = None

    @field_validator("name", mode="before")
    @classmethod
    def trim_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return trim_text(value)


class DepartmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    parent_id: int | None
    created_at: datetime


class DepartmentTreeQuery(BaseModel):
    depth: int = Field(default=1, ge=1, le=5)
    include_employees: bool = True


class DepartmentDeleteQuery(BaseModel):
    mode: DepartmentDeleteMode
    reassign_to_department_id: int | None = None

    @model_validator(mode="after")
    def validate_reassign_target(self) -> "DepartmentDeleteQuery":
        if self.mode == DepartmentDeleteMode.REASSIGN and self.reassign_to_department_id is None:
            raise ValueError("reassign_to_department_id is required when mode=reassign")
        return self


class DepartmentTreeNode(BaseModel):
    department: DepartmentResponse
    employees: list[EmployeeResponse] = Field(default_factory=list)
    children: list["DepartmentTreeNode"] = Field(default_factory=list)


DepartmentTreeNode.model_rebuild()
