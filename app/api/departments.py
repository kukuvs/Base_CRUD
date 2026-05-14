from typing import Annotated

from fastapi import APIRouter
from fastapi import Depends
from fastapi import Response
from fastapi import status
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.schemas.department import DepartmentCreateRequest
from app.schemas.department import DepartmentDeleteQuery
from app.schemas.department import DepartmentResponse
from app.schemas.department import DepartmentTreeNode
from app.schemas.department import DepartmentTreeQuery
from app.schemas.department import DepartmentUpdateRequest
from app.schemas.employee import EmployeeCreateRequest
from app.schemas.employee import EmployeeResponse
from app.services.department_service import DepartmentService
from app.services.employee_service import EmployeeService

router = APIRouter(prefix="/departments", tags=["departments"])

department_service = DepartmentService()
employee_service = EmployeeService()


@router.post("/", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreateRequest,
    session: Annotated[Session, Depends(get_db_session)],
) -> DepartmentResponse:
    """Create one department.

    Args:
        payload: New department data from the request body.
        session: Open database session.

    Returns:
        Saved department data.
    """
    department = department_service.create_department(session, payload)
    return DepartmentResponse.model_validate(department)


@router.post(
    "/{department_id}/employees/",
    response_model=EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_employee(
    department_id: int,
    payload: EmployeeCreateRequest,
    session: Annotated[Session, Depends(get_db_session)],
) -> EmployeeResponse:
    """Create one employee in a department.

    Args:
        department_id: Target department id from the path.
        payload: New employee data from the request body.
        session: Open database session.

    Returns:
        Saved employee data.
    """
    employee = employee_service.create_employee(session, department_id, payload)
    return EmployeeResponse.model_validate(employee)


@router.get("/{department_id}", response_model=DepartmentTreeNode)
def get_department(
    department_id: int,
    query: Annotated[DepartmentTreeQuery, Depends()],
    session: Annotated[Session, Depends(get_db_session)],
) -> DepartmentTreeNode:
    """Get one department tree.

    Args:
        department_id: Root department id from the path.
        query: Tree depth and employee flag from query params.
        session: Open database session.

    Returns:
        Department details, employees, and child tree.
    """
    return department_service.get_department_tree(
        session=session,
        department_id=department_id,
        depth=query.depth,
        include_employees=query.include_employees,
    )


@router.patch("/{department_id}", response_model=DepartmentResponse)
def update_department(
    department_id: int,
    payload: DepartmentUpdateRequest,
    session: Annotated[Session, Depends(get_db_session)],
) -> DepartmentResponse:
    """Update department fields.

    Args:
        department_id: Department id from the path.
        payload: New name or new parent id.
        session: Open database session.

    Returns:
        Updated department data.
    """
    department = department_service.update_department(session, department_id, payload)
    return DepartmentResponse.model_validate(department)


@router.delete("/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_department(
    department_id: int,
    query: Annotated[DepartmentDeleteQuery, Depends()],
    session: Annotated[Session, Depends(get_db_session)],
) -> Response:
    """Delete one department.

    Args:
        department_id: Department id from the path.
        query: Delete mode and optional reassign target.
        session: Open database session.

    Returns:
        Empty 204 response.
    """
    department_service.delete_department(
        session=session,
        department_id=department_id,
        mode=query.mode,
        reassign_to_department_id=query.reassign_to_department_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
