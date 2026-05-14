import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func
from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.department import Department
from app.models.employee import Employee


# Duplicate sibling names fail.
def test_create_department_rejects_duplicate_name_within_same_parent(client: TestClient) -> None:
    root_response = client.post("/departments/", json={"name": "Engineering"})
    assert root_response.status_code == 201
    root_department = root_response.json()

    duplicate_response = client.post(
        "/departments/",
        json={"name": "engineering", "parent_id": root_department["id"]},
    )
    assert duplicate_response.status_code == 201

    second_duplicate_response = client.post(
        "/departments/",
        json={"name": "Engineering", "parent_id": root_department["id"]},
    )
    assert second_duplicate_response.status_code == 409


# Same name can repeat.
def test_create_department_allows_same_name_under_different_parents(client: TestClient) -> None:
    first_root_response = client.post("/departments/", json={"name": "Root A"})
    assert first_root_response.status_code == 201
    first_root = first_root_response.json()

    second_root_response = client.post("/departments/", json={"name": "Root B"})
    assert second_root_response.status_code == 201
    second_root = second_root_response.json()

    first_child_response = client.post(
        "/departments/",
        json={"name": "Backend", "parent_id": first_root["id"]},
    )
    assert first_child_response.status_code == 201

    second_child_response = client.post(
        "/departments/",
        json={"name": "Backend", "parent_id": second_root["id"]},
    )
    assert second_child_response.status_code == 201


# Missing department returns 404.
def test_create_employee_in_missing_department_returns_404(client: TestClient) -> None:
    response = client.post(
        "/departments/9999/employees/",
        json={"full_name": "Jane Doe", "position": "Engineer"},
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Department not found."}


# Self parent is blocked.
def test_update_department_rejects_self_parenting(client: TestClient) -> None:
    department_response = client.post("/departments/", json={"name": "Operations"})
    assert department_response.status_code == 201
    department = department_response.json()

    response = client.patch(
        f"/departments/{department['id']}",
        json={"parent_id": department["id"]},
    )
    assert response.status_code == 409
    assert response.json() == {"detail": "Department cannot be its own parent."}


# Cycles are not allowed.
def test_update_department_rejects_cycle_creation(client: TestClient) -> None:
    root_response = client.post("/departments/", json={"name": "Company"})
    assert root_response.status_code == 201
    root_department = root_response.json()

    child_response = client.post(
        "/departments/",
        json={"name": "Platform", "parent_id": root_department["id"]},
    )
    assert child_response.status_code == 201
    child_department = child_response.json()

    grandchild_response = client.post(
        "/departments/",
        json={"name": "Data", "parent_id": child_department["id"]},
    )
    assert grandchild_response.status_code == 201
    grandchild_department = grandchild_response.json()

    response = client.patch(
        f"/departments/{root_department['id']}",
        json={"parent_id": grandchild_department["id"]},
    )
    assert response.status_code == 409
    assert response.json() == {"detail": "Department move would create a cycle."}


# Cascade removes full subtree.
def test_delete_department_cascade_removes_subtree_and_employees(client: TestClient) -> None:
    root_response = client.post("/departments/", json={"name": "Company"})
    assert root_response.status_code == 201
    root_department = root_response.json()

    child_response = client.post(
        "/departments/",
        json={"name": "Platform", "parent_id": root_department["id"]},
    )
    assert child_response.status_code == 201
    child_department = child_response.json()

    grandchild_response = client.post(
        "/departments/",
        json={"name": "Data", "parent_id": child_department["id"]},
    )
    assert grandchild_response.status_code == 201
    grandchild_department = grandchild_response.json()

    first_employee_response = client.post(
        f"/departments/{root_department['id']}/employees/",
        json={"full_name": "Alice Smith", "position": "Director"},
    )
    assert first_employee_response.status_code == 201

    second_employee_response = client.post(
        f"/departments/{child_department['id']}/employees/",
        json={"full_name": "Bob Jones", "position": "Engineer"},
    )
    assert second_employee_response.status_code == 201

    delete_response = client.delete(f"/departments/{root_department['id']}?mode=cascade")
    assert delete_response.status_code == 204

    for department_id in (
        root_department["id"],
        child_department["id"],
        grandchild_department["id"],
    ):
        response = client.get(f"/departments/{department_id}?depth=1")
        assert response.status_code == 404

    with SessionLocal() as session:
        department_count = session.execute(select(func.count()).select_from(Department)).scalar_one()
        employee_count = session.execute(select(func.count()).select_from(Employee)).scalar_one()

    assert department_count == 0
    assert employee_count == 0


# Hidden employees stay out.
def test_get_department_hides_employees_when_include_employees_is_false(client: TestClient) -> None:
    department_response = client.post("/departments/", json={"name": "Backend"})
    assert department_response.status_code == 201
    department = department_response.json()

    employee_response = client.post(
        f"/departments/{department['id']}/employees/",
        json={"full_name": "Jane Doe", "position": "Engineer"},
    )
    assert employee_response.status_code == 201

    response = client.get(f"/departments/{department['id']}?depth=1&include_employees=false")
    assert response.status_code == 200
    assert response.json()["employees"] == []


@pytest.mark.parametrize(
    ("url", "expected_status"),
    [
        ("/departments/9999?depth=1", 404),
        ("/departments/1?depth=0", 422),
        ("/departments/1?depth=6", 422),
    ],
)
def test_get_department_validates_depth_and_presence(
    client: TestClient,
    url: str,
    expected_status: int,
) -> None:
    # Depth and 404 checks.
    if url.startswith("/departments/1?"):
        department_response = client.post("/departments/", json={"name": "Engineering"})
        assert department_response.status_code == 201

    response = client.get(url)
    assert response.status_code == expected_status


@pytest.mark.parametrize(
    ("method", "url", "payload"),
    [
        ("post", "/departments/", {"name": "   "}),
        ("post", "/departments/", {"name": "x" * 201}),
        (
            "post",
            "/departments/1/employees/",
            {"full_name": "   ", "position": "Engineer"},
        ),
        (
            "post",
            "/departments/1/employees/",
            {"full_name": "Jane Doe", "position": "   "},
        ),
        (
            "post",
            "/departments/1/employees/",
            {"full_name": "x" * 201, "position": "Engineer"},
        ),
        (
            "post",
            "/departments/1/employees/",
            {"full_name": "Jane Doe", "position": "x" * 201},
        ),
    ],
)
def test_api_rejects_blank_and_too_long_trimmed_strings(
    client: TestClient,
    method: str,
    url: str,
    payload: dict[str, object],
) -> None:
    # Blank and long fail.
    department_response = client.post("/departments/", json={"name": "Engineering"})
    assert department_response.status_code == 201

    response = getattr(client, method)(url, json=payload)
    assert response.status_code == 422
