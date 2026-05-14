import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db.session import SessionLocal
from app.main import app


@pytest.fixture(autouse=True)
def clean_database() -> None:
    with SessionLocal() as session:
        session.execute(text("TRUNCATE TABLE employees, departments RESTART IDENTITY CASCADE"))
        session.commit()

    yield

    with SessionLocal() as session:
        session.execute(text("TRUNCATE TABLE employees, departments RESTART IDENTITY CASCADE"))
        session.commit()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
