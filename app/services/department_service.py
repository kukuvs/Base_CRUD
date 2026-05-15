from typing import cast

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.department import Department
from app.repositories.department_repository import DepartmentRepository
from app.repositories.employee_repository import EmployeeRepository
from app.schemas.department import DepartmentCreateRequest
from app.schemas.department import DepartmentDeleteMode
from app.schemas.department import DepartmentResponse
from app.schemas.department import DepartmentTreeNode
from app.schemas.department import DepartmentUpdateRequest
from app.schemas.employee import EmployeeResponse
from app.services.exceptions import ConflictError
from app.services.exceptions import NotFoundError


class DepartmentService:
    def __init__(self) -> None:
        self.department_repository = DepartmentRepository()
        self.employee_repository = EmployeeRepository()

    def create_department(
        self,
        session: Session,
        payload: DepartmentCreateRequest,
    ) -> Department:
        if payload.parent_id is not None:
            self.get_department_or_404(session, payload.parent_id)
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
        department = self.get_department_or_404(session, department_id)
        return self._build_tree(session, department, depth, include_employees)

    def update_department(
        self,
        session: Session,
        department_id: int,
        payload: DepartmentUpdateRequest,
    ) -> Department:
        department = self.get_department_or_404(session, department_id)

        target_name = cast(str, payload.name) if "name" in payload.model_fields_set else department.name
        target_parent_id = (
            payload.parent_id if "parent_id" in payload.model_fields_set else department.parent_id
        )

        if "parent_id" in payload.model_fields_set:
            if target_parent_id == department.id:
                raise ConflictError("Department cannot be its own parent.")
            if target_parent_id is not None:
                self.get_department_or_404(session, target_parent_id)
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
        department = self.get_department_or_404(session, department_id)

        if mode == DepartmentDeleteMode.REASSIGN:
            if reassign_to_department_id == department_id:
                raise ConflictError("Department cannot reassign employees to itself.")
            if reassign_to_department_id is None:
                raise ConflictError("reassign_to_department_id is required when mode=reassign")

            self.get_department_or_404(session, reassign_to_department_id)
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

    def get_department_or_404(self, session: Session, department_id: int) -> Department:
        department = self.department_repository.get_by_id(session, department_id)
        if department is None:
            raise NotFoundError("Department not found.")
        return department

    def _build_tree(
        self,
        session: Session,
        department: Department,
        remaining_depth: int,
        include_employees: bool,
    ) -> DepartmentTreeNode:
        employees: list[EmployeeResponse] = []
        if include_employees:
            employees = [
                EmployeeResponse.model_validate(employee)
                for employee in self.employee_repository.list_by_department_id(session, department.id)
            ]

        children: list[DepartmentTreeNode] = []
        if remaining_depth > 0:
            child_departments = self.department_repository.get_children(session, department.id)
            children = [
                self._build_tree(session, child_department, remaining_depth - 1, include_employees)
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
        current_department_id: int | None = target_parent_id
        while current_department_id is not None:
            if current_department_id == department_id:
                raise ConflictError("Department move would create a cycle.")
            current_department = self.get_department_or_404(session, current_department_id)
            current_department_id = current_department.parent_id

    def _commit(self, session: Session) -> None:
        try:
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            if "uq_departments_parent_name_ci" in str(exc.orig):
                raise ConflictError("Department name must be unique within the same parent.") from exc
            raise

    def _commit_and_refresh_department(
        self,
        session: Session,
        department: Department,
    ) -> Department:
        self._commit(session)
        session.refresh(department)
        return department
