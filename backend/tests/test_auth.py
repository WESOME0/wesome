import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

import pytest

from app.auth import InitDataError, validate_init_data

TOKEN = "123456:TEST"


def make_init_data(user: dict, token: str = TOKEN, auth_date: int | None = None) -> str:
    fields = {"auth_date": str(auth_date or int(time.time())), "query_id": "AAA", "user": json.dumps(user)}
    check = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


def test_valid_init_data():
    user = validate_init_data(make_init_data({"id": 42, "first_name": "Aziz"}), TOKEN)
    assert user["id"] == 42


def test_wrong_token_rejected():
    with pytest.raises(InitDataError):
        validate_init_data(make_init_data({"id": 42}, token="999:OTHER"), TOKEN)


def test_tampered_user_rejected():
    data = make_init_data({"id": 42}).replace("42", "43")
    with pytest.raises(InitDataError):
        validate_init_data(data, TOKEN)


def test_expired_rejected():
    with pytest.raises(InitDataError):
        validate_init_data(make_init_data({"id": 42}, auth_date=int(time.time()) - 3 * 86400), TOKEN)


def test_real_init_data_via_api(client):
    headers = {"Authorization": "tma " + make_init_data({"id": 3000, "first_name": "Real"})}
    r = client.get("/api/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["registered"] is False


def test_no_auth_rejected(client):
    assert client.get("/api/me").status_code == 401
