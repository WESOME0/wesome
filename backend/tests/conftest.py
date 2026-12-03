import os
import sys
import tempfile
from pathlib import Path

_tmp = tempfile.mkdtemp()
os.environ.update(
    DATABASE_URL=f"sqlite+aiosqlite:///{_tmp}/test.db",
    MEDIA_DIR=f"{_tmp}/media",
    STATIC_DIR=f"{_tmp}/no-static",
    DEV_MODE="true",
    DISABLE_BOT="true",
    IMPORT_CATALOG="false",
    OWNER_ID="1000",
    BOT_TOKEN="123456:TEST",
)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

OWNER = {"Authorization": "tma dev:1000"}
CLIENT = {"Authorization": "tma dev:2000"}


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c
