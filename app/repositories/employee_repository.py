from datetime import date

from sqlalchemy import select
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models.employee import Employee


class EmployeeRepository:
    def create(
        self,
        session: Session,
        department_id: int,
        full_name: str,
        position: str,
        hired_at: date | None,
    ) -> Employee:
        employee = Employee(
            department_id=department_id,
            full_name=full_name,
            position=position,
            hired_at=hired_at,
        )
        session.add(employee)
        return employee

    def list_by_department_id(self, session: Session, department_id: int) -> list[Employee]:
        query = (
            select(Employee)
            .where(Employee.department_id == department_id)
            .order_by(Employee.created_at.asc(), Employee.id.asc())
        )
        return list(session.execute(query).scalars())

    def reassign_department(
        self,
        session: Session,
        from_department_id: int,
        to_department_id: int,
    ) -> None:
        session.execute(
            update(Employee)
            .where(Employee.department_id == from_department_id)
            .values(department_id=to_department_id)
        )
