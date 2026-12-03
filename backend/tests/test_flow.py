import asyncio
from datetime import datetime, timezone
from decimal import Decimal

from app.db import SessionLocal
from app.models import Order
from app.services import last_prices, order_text

from .conftest import CLIENT, OWNER

PRODUCT = {
    "name": "Reactive Red 3BS",
    "category": "reactive",
    "description": {"ru": "Красный", "uz": "Qizil", "tr": "Kırmızı"},
    "swatch": "#c4142b",
    "packages": [{"type": "bag", "kg": 25}, {"type": "box", "kg": 30}, {"type": "bag", "kg": 25}],
    "is_new": True,
}


def test_only_owner_can_add_products(client):
    assert client.post("/api/admin/products", json=PRODUCT, headers=CLIENT).status_code == 403
    r = client.post("/api/admin/products", json=PRODUCT, headers=OWNER)
    assert r.status_code == 200, r.text
    p = r.json()
    assert p["swatch"] == "#C4142B"
    assert p["packages"] == [{"type": "bag", "kg": 25.0}, {"type": "box", "kg": 30.0}]  # дубль убран
    assert p["description"]["tr"] == "Kırmızı"


def test_bad_package_rejected(client):
    r = client.post("/api/admin/products", json={**PRODUCT, "packages": [{"type": "barrel", "kg": 10}]}, headers=OWNER)
    assert r.status_code == 422


def test_me_shows_owner(client):
    assert client.get("/api/me", headers=OWNER).json()["is_owner"] is True
    assert client.get("/api/me", headers=CLIENT).json()["is_owner"] is False


def test_order_requires_registration(client):
    r = client.post("/api/orders", json={"items": [{"product_id": 1, "package": "bag:25", "qty": 1}], "delivery": "own"}, headers=CLIENT)
    assert r.status_code == 403


def test_full_order_flow_with_price_history(client):
    r = client.post(
        "/api/register",
        json={"company": "Tekstil Group", "contact_name": "Aziz", "phone": "+998901234567", "city": "Tashkent", "lang": "uz"},
        headers=CLIENT,
    )
    assert r.status_code == 200 and r.json()["registered"]

    product_id = client.get("/api/products", headers=CLIENT).json()[0]["id"]

    # Яндекс без адреса — ошибка
    bad = {"items": [{"product_id": product_id, "package": "bag:25", "qty": 8}], "delivery": "yandex"}
    assert client.post("/api/orders", json=bad, headers=CLIENT).status_code == 422
    # Фасовка, которой нет у товара — ошибка
    bad2 = {"items": [{"product_id": product_id, "package": "ibc:1000", "qty": 1}], "delivery": "own"}
    assert client.post("/api/orders", json=bad2, headers=CLIENT).status_code == 422

    first = client.post(
        "/api/orders",
        json={"items": [{"product_id": product_id, "package": "bag:25", "qty": 8}], "delivery": "yandex", "address": "Chilonzor 12"},
        headers=CLIENT,
    ).json()
    assert first["items"][0]["total_kg"] == 200

    async def set_price():
        async with SessionLocal() as s:
            o = await s.get(Order, first["id"])
            o.items[0].price_usd = Decimal("4.50")
            o.items[0].priced_at = datetime(2026, 11, 12, tzinfo=timezone.utc)
            await s.commit()

    asyncio.run(set_price())

    second = client.post(
        "/api/orders",
        json={"items": [{"product_id": product_id, "package": "box:30", "qty": 2}], "delivery": "own", "vehicle": "01A123BC"},
        headers=CLIENT,
    ).json()

    async def check():
        async with SessionLocal() as s:
            o = await s.get(Order, second["id"])
            history = await last_prices(s, o)
            return order_text(o, history)

    text = asyncio.run(check())
    assert "в прошлый раз: 4.50 $/кг (12.11.26)" in text
    assert "заберёт на своей машине" in text
    assert "01A123BC" in text
    assert "2 × коробка 30 кг (60 кг)" in text

    orders = client.get("/api/orders", headers=CLIENT).json()
    assert [o["id"] for o in orders] == [second["id"], first["id"]]


def test_legacy_packages_still_work():
    from app.models import normalize_packages
    assert normalize_packages(["bag25", {"type": "drum", "kg": 220}, "unknown"]) == [
        {"type": "bag", "kg": 25.0},
        {"type": "drum", "kg": 220.0},
    ]


def test_product_gallery(client):
    data = {**PRODUCT, "name": "Gallery", "photos": ["/media/a.png", "/media/b.png", "/media/a.png"]}
    p = client.post("/api/admin/products", json=data, headers=OWNER).json()
    assert p["photos"] == ["/media/a.png", "/media/b.png"]
    assert p["photo_url"] == "/media/a.png"
    # старый формат: только photo_url
    p2 = client.post("/api/admin/products", json={**PRODUCT, "name": "Old", "photo_url": "/media/c.png"}, headers=OWNER).json()
    assert p2["photos"] == ["/media/c.png"]


def test_owner_deletes_product(client):
    from .conftest import OWNER

    body = {"name": "Delete Me", "category": "chem", "description": {"uz": "", "ru": "", "tr": ""},
            "packages": [{"type": "drum", "kg": 200}], "photos": []}
    pid = client.post("/api/admin/products", json=body, headers=OWNER).json()["id"]
    assert client.delete(f"/api/admin/products/{pid}", headers=CLIENT).status_code == 403
    assert client.delete(f"/api/admin/products/{pid}", headers=OWNER).json() == {"ok": True}
    assert all(p["id"] != pid for p in client.get("/api/admin/products", headers=OWNER).json())
    assert client.delete(f"/api/admin/products/{pid}", headers=OWNER).status_code == 404
