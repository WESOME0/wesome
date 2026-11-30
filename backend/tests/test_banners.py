from .conftest import CLIENT, OWNER


def test_banners_owner_controls_what_rotates(client):
    assert client.post("/api/admin/banners", json={"image_url": "/media/a.webp"}, headers=CLIENT).status_code == 403

    a = client.post("/api/admin/banners", json={"image_url": "/media/a.webp"}, headers=OWNER).json()
    b = client.post("/api/admin/banners", json={"image_url": "/media/b.webp"}, headers=OWNER).json()
    c = client.post("/api/admin/banners", json={"image_url": "/media/c.webp", "is_active": False}, headers=OWNER).json()

    # клиент видит только включённые, по порядку
    assert [x["id"] for x in client.get("/api/banners", headers=CLIENT).json()] == [a["id"], b["id"]]

    # поднять b выше a
    client.post(f"/api/admin/banners/{b['id']}/move", json={"direction": -1}, headers=OWNER)
    # включить c
    client.put(f"/api/admin/banners/{c['id']}", json={"image_url": "/media/c.webp", "is_active": True}, headers=OWNER)
    assert [x["id"] for x in client.get("/api/banners", headers=CLIENT).json()] == [b["id"], a["id"], c["id"]]

    # привязка к несуществующему товару — ошибка
    r = client.put(f"/api/admin/banners/{a['id']}", json={"image_url": "/media/a.webp", "product_id": 99999}, headers=OWNER)
    assert r.status_code == 422

    client.delete(f"/api/admin/banners/{a['id']}", headers=OWNER)
    assert [x["id"] for x in client.get("/api/banners", headers=CLIENT).json()] == [b["id"], c["id"]]
