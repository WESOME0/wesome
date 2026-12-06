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


def test_package_variants(client):
    """Одна фасовка из разных стран: мешок 25 кг Корея / Китай — отдельные позиции в заявке."""
    OTHER = {"Authorization": "tma dev:3000"}  # отдельный клиент: общая БД с другими тестами
    body = {
        "name": "Variant test",
        "category": "auxiliary",
        "description": {"uz": "", "ru": "", "tr": ""},
        "packages": [
            {"type": "bag", "kg": 25, "variant": "korea", "photo": "/media/k.webp"},
            {"type": "bag", "kg": 25, "variant": "china"},
            {"type": "bag", "kg": 25, "variant": "korea"},  # дубль — убирается
        ],
    }
    p = client.post("/api/admin/products", headers=OWNER, json=body).json()
    assert p["packages"] == [
        {"type": "bag", "kg": 25.0, "variant": "korea", "photo": "/media/k.webp"},
        {"type": "bag", "kg": 25.0, "variant": "china"},
    ]
    client.post(
        "/api/register",
        json={"company": "V", "contact_name": "V", "phone": "+998900000001", "city": "T", "lang": "ru"},
        headers=OTHER,
    )
    bad = {"items": [{"product_id": p["id"], "package": "bag:25", "qty": 1}], "delivery": "own"}
    assert client.post("/api/orders", json=bad, headers=OTHER).status_code == 422
    ok = {"items": [{"product_id": p["id"], "package": "bag:25:korea", "qty": 2},
                    {"product_id": p["id"], "package": "bag:25:china", "qty": 1}], "delivery": "own"}
    o = client.post("/api/orders", json=ok, headers=OTHER).json()
    assert [i["product_name"] for i in o["items"]] == ["Variant test (Корея)", "Variant test (Китай)"]
    client.delete(f"/api/admin/products/{p['id']}", headers=OWNER)
