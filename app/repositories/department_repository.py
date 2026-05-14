from sqlalchemy import Select
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models.department import Department


class DepartmentRepository:
    def get_by_id(self, session: Session, department_id: int) -> Department | None:
        return session.get(Department, department_id)

    def find_by_parent_and_name(
        self,
        session: Session,
        parent_id: int | None,
        name: str,
        exclude_department_id: int | None = None,
    ) -> Department | None:
        query: Select[tuple[Department]] = select(Department).where(func.lower(Department.name) == name.lower())
        if parent_id is None:
            query = query.where(Department.parent_id.is_(None))
        else:
            query = query.where(Department.parent_id == parent_id)
        if exclude_department_id is not None:
            query = query.where(Department.id != exclude_department_id)
        return session.execute(query).scalar_one_or_none()

    def get_children(self, session: Session, parent_id: int) -> list[Department]:
        query = (
            select(Department)
            .where(Department.parent_id == parent_id)
            .order_by(Department.created_at.asc(), Department.id.asc())
        )
        return list(session.execute(query).scalars())

    def has_children(self, session: Session, department_id: int) -> bool:
        query = select(Department.id).where(Department.parent_id == department_id).limit(1)
        return session.execute(query).scalar_one_or_none() is not None

    def reparent_children(
        self,
        session: Session,
        current_parent_id: int,
        new_parent_id: int | None,
    ) -> None:
        session.execute(
            update(Department)
            .where(Department.parent_id == current_parent_id)
            .values(parent_id=new_parent_id)
        )

    def create(self, session: Session, name: str, parent_id: int | None) -> Department:
        department = Department(name=name, parent_id=parent_id)
        session.add(department)
        return department

    def delete(self, session: Session, department: Department) -> None:
        session.delete(department)
