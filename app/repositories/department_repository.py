from sqlalchemy import Select
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models.department import Department


class DepartmentRepository:
    """Small data access layer for departments."""

    def get_by_id(self, session: Session, department_id: int) -> Department | None:
        """Load one department by id."""
        return session.get(Department, department_id)

    def find_by_parent_and_name(
        self,
        session: Session,
        parent_id: int | None,
        name: str,
        exclude_department_id: int | None = None,
    ) -> Department | None:
        """Find a department with the same name under one parent."""
        query: Select[tuple[Department]] = select(Department).where(func.lower(Department.name) == name.lower())
        if parent_id is None:
            query = query.where(Department.parent_id.is_(None))
        else:
            query = query.where(Department.parent_id == parent_id)
        if exclude_department_id is not None:
            query = query.where(Department.id != exclude_department_id)
        return session.execute(query).scalar_one_or_none()

    def get_children(self, session: Session, parent_id: int) -> list[Department]:
        """Load direct children in stable order."""
        query = (
            select(Department)
            .where(Department.parent_id == parent_id)
            .order_by(Department.created_at.asc(), Department.id.asc())
        )
        return list(session.execute(query).scalars())

    def has_children(self, session: Session, department_id: int) -> bool:
        """Check if a department has child departments."""
        query = select(Department.id).where(Department.parent_id == department_id).limit(1)
        return session.execute(query).scalar_one_or_none() is not None

    def reparent_children(
        self,
        session: Session,
        current_parent_id: int,
        new_parent_id: int | None,
    ) -> None:
        """Move direct children to a new parent."""
        session.execute(
            update(Department)
            .where(Department.parent_id == current_parent_id)
            .values(parent_id=new_parent_id)
        )

    def create(self, session: Session, name: str, parent_id: int | None) -> Department:
        """Create a new department row in the session."""
        department = Department(name=name, parent_id=parent_id)
        session.add(department)
        return department

    def delete(self, session: Session, department: Department) -> None:
        """Mark one department row for delete."""
        session.delete(department)
