from fastapi.testclient import TestClient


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


def test_reassign_delete_rejects_non_leaf_department(client: TestClient) -> None:
    target_response = client.post("/departments/", json={"name": "Support"})
    assert target_response.status_code == 201
    target_department = target_response.json()

    root_response = client.post("/departments/", json={"name": "Operations"})
    assert root_response.status_code == 201
    root_department = root_response.json()

    child_response = client.post(
        "/departments/",
        json={"name": "Field", "parent_id": root_department["id"]},
    )
    assert child_response.status_code == 201
    child_department = child_response.json()

    delete_response = client.delete(
        f"/departments/{root_department['id']}?mode=reassign&reassign_to_department_id={target_department['id']}"
    )
    assert delete_response.status_code == 409

    tree_response = client.get(f"/departments/{root_department['id']}?depth=1")
    assert tree_response.status_code == 200
    assert tree_response.json()["children"][0]["department"]["id"] == child_department["id"]
