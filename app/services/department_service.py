from typing import cast

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.repositories.department_repository import DepartmentRepository
from app.repositories.employee_repository import EmployeeRepository
from app.schemas.department import DepartmentCreateRequest
from app.schemas.department import DepartmentDeleteMode
from app.schemas.department import DepartmentTreeNode
from app.schemas.department import DepartmentResponse
from app.schemas.department import DepartmentUpdateRequest
from app.schemas.employee import EmployeeResponse
from app.services.exceptions import ConflictError
from app.services.exceptions import NotFoundError


class DepartmentService:
    """Handle department rules and tree logic."""

    def __init__(self) -> None:
        self.department_repository = DepartmentRepository()
        self.employee_repository = EmployeeRepository()

    def create_department(
        self,
        session: Session,
        payload: DepartmentCreateRequest,
    ):
        """Create one department.

        Args:
            session: Open database session.
            payload: New department data from the API.

        Returns:
            Saved department row.
        """
        if payload.parent_id is not None:
            self._require_department(session, payload.parent_id)
        self._ensure_unique_name(session, payload.name, payload.parent_id)

        department = self.department_repository.create(session, payload.name, payload.parent_id)
        return self._commit_and_refresh_department(session, department)

    def get_department_tree(
        self,
        session: Session,
        department_id: int,
        depth: int,
        include_employees: bool,
    ) -> DepartmentTreeNode:
        """Build a department tree for the API.

        Args:
            session: Open database session.
            department_id: Root department id.
            depth: Child depth to load.
            include_employees: Include employee lists or not.

        Returns:
            Tree node with department, employees, and children.
        """
        department = self._require_department(session, department_id)
        return self._build_tree(session, department.id, depth, include_employees)

    def update_department(
        self,
        session: Session,
        department_id: int,
        payload: DepartmentUpdateRequest,
    ):
        """Update a department name or parent.

        Args:
            session: Open database session.
            department_id: Department to change.
            payload: New fields from the API.

        Returns:
            Updated department row.
        """
        department = self._require_department(session, department_id)

        target_name = (
            cast(str, payload.name) if "name" in payload.model_fields_set else department.name
        )
        target_parent_id = (
            payload.parent_id if "parent_id" in payload.model_fields_set else department.parent_id
        )

        if "parent_id" in payload.model_fields_set:
            if target_parent_id == department.id:
                raise ConflictError("Department cannot be its own parent.")
            if target_parent_id is not None:
                self._require_department(session, target_parent_id)
                self._ensure_no_cycle(session, department_id, target_parent_id)

        self._ensure_unique_name(
            session=session,
            name=target_name,
            parent_id=target_parent_id,
            exclude_department_id=department.id,
        )

        department.name = target_name
        department.parent_id = target_parent_id
        return self._commit_and_refresh_department(session, department)

    def delete_department(
        self,
        session: Session,
        department_id: int,
        mode: DepartmentDeleteMode,
        reassign_to_department_id: int | None,
    ) -> None:
        """Delete one department.

        Args:
            session: Open database session.
            department_id: Department to remove.
            mode: Delete mode from the API.
            reassign_to_department_id: New department for moved employees.

        In reassign mode this service also moves child departments
        to the deleted department parent.
        """
        department = self._require_department(session, department_id)

        if mode == DepartmentDeleteMode.REASSIGN:
            if reassign_to_department_id == department_id:
                raise ConflictError("Department cannot reassign employees to itself.")
            if reassign_to_department_id is None:
                raise ValueError("reassign_to_department_id is required when mode=reassign")
            self._require_department(session, reassign_to_department_id)
            self.employee_repository.reassign_department(
                session=session,
                from_department_id=department_id,
                to_department_id=reassign_to_department_id,
            )
            self.department_repository.reparent_children(
                session=session,
                current_parent_id=department_id,
                new_parent_id=department.parent_id,
            )

        self.department_repository.delete(session, department)
        self._commit(session)

    def _build_tree(
        self,
        session: Session,
        department_id: int,
        remaining_depth: int,
        include_employees: bool,
    ) -> DepartmentTreeNode:
        """Build one tree node and its children."""
        department = self._require_department(session, department_id)

        employees = []
        if include_employees:
            employees = [
                EmployeeResponse.model_validate(employee)
                for employee in self.employee_repository.list_by_department_id(session, department_id)
            ]

        children = []
        if remaining_depth > 0:
            child_departments = self.department_repository.get_children(session, department_id)
            children = [
                self._build_tree(session, child_department.id, remaining_depth - 1, include_employees)
                for child_department in child_departments
            ]

        return DepartmentTreeNode(
            department=DepartmentResponse.model_validate(department),
            employees=employees,
            children=children,
        )

    def _ensure_unique_name(
        self,
        session: Session,
        name: str,
        parent_id: int | None,
        exclude_department_id: int | None = None,
    ) -> None:
        """Block duplicate names under the same parent."""
        duplicate_department = self.department_repository.find_by_parent_and_name(
            session=session,
            parent_id=parent_id,
            name=name,
            exclude_department_id=exclude_department_id,
        )
        if duplicate_department is not None:
            raise ConflictError("Department name must be unique within the same parent.")

    def _ensure_no_cycle(
        self,
        session: Session,
        department_id: int,
        target_parent_id: int,
    ) -> None:
        """Block moves that create a parent loop."""
        current_department_id: int | None = target_parent_id
        while current_department_id is not None:
            if current_department_id == department_id:
                raise ConflictError("Department move would create a cycle.")
            current_department = self._require_department(session, current_department_id)
            current_department_id = current_department.parent_id

    def _require_department(self, session: Session, department_id: int):
        """Load a department or raise 404."""
        department = self.department_repository.get_by_id(session, department_id)
        if department is None:
            raise NotFoundError("Department not found.")
        return department

    def _commit(self, session: Session) -> None:
        """Commit changes and map DB conflicts to app errors."""
        try:
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            if "uq_departments_parent_name_ci" in str(exc.orig):
                raise ConflictError("Department name must be unique within the same parent.") from exc
            raise

    def _commit_and_refresh_department(self, session: Session, department):
        """Commit changes and refresh one department row."""
        self._commit(session)
        session.refresh(department)
        return department
