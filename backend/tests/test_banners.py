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


def test_banner_language_versions(client):
    """Баннер на языке клиента: images[lang], иначе image_url."""
    b = client.post(
        "/api/admin/banners",
        json={"image_url": "/media/x.webp", "images": {"uz": "/media/x-uz.webp", "ru": "/media/x-ru.webp", "de": "/media/no.webp"}},
        headers=OWNER,
    ).json()
    assert b["images"] == {"uz": "/media/x-uz.webp", "ru": "/media/x-ru.webp"}
    b = client.put(f"/api/admin/banners/{b['id']}", json={"image_url": "/media/x.webp", "images": {"tr": "/media/x-tr.webp"}}, headers=OWNER).json()
    assert b["images"] == {"tr": "/media/x-tr.webp"}
    client.delete(f"/api/admin/banners/{b['id']}", headers=OWNER)


def test_replace_banners_set(client):
    import asyncio

    from app import catalog_import

    client.post("/api/admin/banners", json={"image_url": "/media/old.webp"}, headers=OWNER)
    assert asyncio.run(catalog_import.replace_banners()) == 3
    rows = client.get("/api/banners", headers=CLIENT).json()
    assert [r["images"]["uz"] for r in rows] == [
        "/media/banner-03-ottenki-uz.webp", "/media/banner-06-krashenie-uz.webp", "/media/banner-10-menedzher-uz.webp"]
    assert all(r["image_url"] == r["images"]["ru"] for r in rows)
    assert asyncio.run(catalog_import.replace_banners()) == 0  # разово, по метке
    assert len(client.get("/api/banners", headers=CLIENT).json()) == 3
