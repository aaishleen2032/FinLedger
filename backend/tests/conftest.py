import os

import pytest
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

load_dotenv()
url = os.environ["TEST_DATABASE_URL"]
if not make_url(url).database.endswith("_test") or url == os.environ.get(
    "DATABASE_URL"
):
    raise RuntimeError("Use a separate PostgreSQL database ending in _test")
os.environ.update(
    DATABASE_URL=url,
    COOKIE_SECURE="false",
    ENABLE_DEMO="true",
    ALLOWED_ORIGINS="http://testserver",
)


@pytest.fixture(scope="session", autouse=True)
def migrations():
    from alembic import command
    from alembic.config import Config

    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from main import app

    with TestClient(
        app, headers={"Origin": "http://testserver", "X-FinLedger": "1"}
    ) as c:
        yield c
