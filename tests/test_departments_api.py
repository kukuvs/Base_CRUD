import pytest
from fastapi.testclient import TestClient


# Create tree and employee.
def test_create_department_and_fetch_recursive_tree(client: TestClient) -> None:
    root_response = client.post("/departments/", json={"name": "  Backend  "})
    assert root_response.status_code == 201
    root_department = root_response.json()
    assert root_department["name"] == "Backend"
    assert root_department["parent_id"] is None

    child_response = client.post(
        "/departments/",
        json={"name": "Platform", "parent_id": root_department["id"]},
    )
    assert child_response.status_code == 201
    child_department = child_response.json()

    employee_response = client.post(
        f"/departments/{root_department['id']}/employees/",
        json={"full_name": "  Jane Doe  ", "position": "  Engineer  ", "hired_at": "2024-01-10"},
    )
    assert employee_response.status_code == 201
    employee = employee_response.json()
    assert employee["full_name"] == "Jane Doe"
    assert employee["position"] == "Engineer"

    tree_response = client.get(f"/departments/{root_department['id']}?depth=1")
    assert tree_response.status_code == 200
    tree = tree_response.json()

    assert tree["department"]["id"] == root_department["id"]
    assert len(tree["employees"]) == 1
    assert tree["employees"][0]["id"] == employee["id"]
    assert len(tree["children"]) == 1
    assert tree["children"][0]["department"]["id"] == child_department["id"]
    assert tree["children"][0]["children"] == []


# Reassign keeps subtree alive.
def test_reassign_delete_preserves_subtree_and_moves_employees(client: TestClient) -> None:
    target_response = client.post("/departments/", json={"name": "Support"})
    assert target_response.status_code == 201
    target_department = target_response.json()

    company_response = client.post("/departments/", json={"name": "Company"})
    assert company_response.status_code == 201
    company_department = company_response.json()

    root_response = client.post(
        "/departments/",
        json={"name": "Operations", "parent_id": company_department["id"]},
    )
    assert root_response.status_code == 201
    root_department = root_response.json()

    child_response = client.post(
        "/departments/",
        json={"name": "Field", "parent_id": root_department["id"]},
    )
    assert child_response.status_code == 201
    child_department = child_response.json()

    grandchild_response = client.post(
        "/departments/",
        json={"name": "Regional", "parent_id": child_department["id"]},
    )
    assert grandchild_response.status_code == 201
    grandchild_department = grandchild_response.json()

    employee_response = client.post(
        f"/departments/{root_department['id']}/employees/",
        json={"full_name": "Alex Smith", "position": "Manager"},
    )
    assert employee_response.status_code == 201
    employee = employee_response.json()

    delete_response = client.delete(
        f"/departments/{root_department['id']}?mode=reassign&reassign_to_department_id={target_department['id']}"
    )
    assert delete_response.status_code == 204

    tree_response = client.get(f"/departments/{root_department['id']}?depth=1")
    assert tree_response.status_code == 404

    target_tree_response = client.get(f"/departments/{target_department['id']}?depth=1")
    assert target_tree_response.status_code == 200
    target_tree = target_tree_response.json()
    assert target_tree["employees"][0]["id"] == employee["id"]

    company_tree_response = client.get(f"/departments/{company_department['id']}?depth=3")
    assert company_tree_response.status_code == 200
    company_tree = company_tree_response.json()

    moved_child = company_tree["children"][0]
    assert moved_child["department"]["id"] == child_department["id"]
    assert moved_child["department"]["parent_id"] == company_department["id"]
    assert moved_child["children"][0]["department"]["id"] == grandchild_department["id"]


@pytest.mark.parametrize(
    ("method", "url", "payload"),
    [
        ("post", "/departments/", {"name": 123}),
        ("patch", "/departments/1", {"name": 123}),
        (
            "post",
            "/departments/1/employees/",
            {"full_name": 123, "position": "Engineer"},
        ),
        (
            "post",
            "/departments/1/employees/",
            {"full_name": "Jane Doe", "position": False},
        ),
    ],
)
def test_invalid_trimmed_string_types_return_422(
    client: TestClient,
    method: str,
    url: str,
    payload: dict[str, object],
) -> None:
    # Bad types return 422.
    department_response = client.post("/departments/", json={"name": "Engineering"})
    assert department_response.status_code == 201

    response = getattr(client, method)(url, json=payload)
    assert response.status_code == 422
