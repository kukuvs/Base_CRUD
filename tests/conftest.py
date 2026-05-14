from collections.abc import Generator
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db.config import get_database_settings
from app.db.session import SessionLocal
from app.main import app

_DOCKER_PYTEST_ENV = "BASE_CRUD_PYTEST_IN_DOCKER"
_PROJECT_ROOT = Path(__file__).resolve().parents[1]


def pytest_cmdline_main() -> int | None:
    if os.getenv(_DOCKER_PYTEST_ENV) == "1" or Path("/.dockerenv").exists():
        return None

    database_settings = get_database_settings()
    if database_settings.db_host != "db" or shutil.which("docker") is None:
        return None

    result = subprocess.run(
        [
            "docker",
            "compose",
            "run",
            "--rm",
            "-e",
            f"{_DOCKER_PYTEST_ENV}=1",
            "app",
            "pytest",
            *sys.argv[1:],
        ],
        cwd=_PROJECT_ROOT,
        check=False,
    )
    return result.returncode


@pytest.fixture(autouse=True)
def clean_database() -> Generator[None, None, None]:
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
