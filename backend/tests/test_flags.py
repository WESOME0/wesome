from .conftest import CLIENT, OWNER


def test_quick_flags(client):
    p = client.post(
        "/api/admin/products",
        headers=OWNER,
        json={"name": "Flag test", "category": "chem", "description": {"uz": "", "ru": "", "tr": ""}, "packages": [{"type": "drum", "kg": 120}]},
    ).json()
    assert not p["is_new"] and p["sale_percent"] is None
    # клиент не может менять
    assert client.patch(f"/api/admin/products/{p['id']}", headers=CLIENT, json={"is_new": True}).status_code == 403
    r = client.patch(f"/api/admin/products/{p['id']}", headers=OWNER, json={"is_new": True}).json()
    assert r["is_new"] and r["sale_percent"] is None
    r = client.patch(f"/api/admin/products/{p['id']}", headers=OWNER, json={"sale_percent": 15}).json()
    assert r["is_new"] and r["sale_percent"] == 15
    r = client.patch(f"/api/admin/products/{p['id']}", headers=OWNER, json={"sale_percent": 0, "is_new": False}).json()
    assert not r["is_new"] and r["sale_percent"] is None
    assert client.patch("/api/admin/products/999999", headers=OWNER, json={"is_new": True}).status_code == 404
    client.delete(f"/api/admin/products/{p['id']}", headers=OWNER)  # общая БД: не мешаем другим тестам
