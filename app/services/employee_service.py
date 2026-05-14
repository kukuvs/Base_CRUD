from sqlalchemy.orm import Session

from app.repositories.department_repository import DepartmentRepository
from app.repositories.employee_repository import EmployeeRepository
from app.schemas.employee import EmployeeCreateRequest
from app.services.exceptions import NotFoundError


class EmployeeService:
    """Handle employee create rules."""

    def __init__(self) -> None:
        self.department_repository = DepartmentRepository()
        self.employee_repository = EmployeeRepository()

    def create_employee(
        self,
        session: Session,
        department_id: int,
        payload: EmployeeCreateRequest,
    ):
        """Create one employee.

        Args:
            session: Open database session.
            department_id: Department where the employee will be saved.
            payload: New employee data from the API.

        Returns:
            Saved employee row.
        """
        department = self.department_repository.get_by_id(session, department_id)
        if department is None:
            raise NotFoundError("Department not found.")

        employee = self.employee_repository.create(
            session=session,
            department_id=department_id,
            full_name=payload.full_name,
            position=payload.position,
            hired_at=payload.hired_at,
        )
        session.commit()
        session.refresh(employee)
        return employee
