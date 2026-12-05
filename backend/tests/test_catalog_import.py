import asyncio

from app.catalog_import import CATALOG, DYES, PHOTOS, RAIPERS, import_raipers, import_raizol
from app.config import settings

from .conftest import CLIENT


def test_raizol_import_once(client):
    for _, photo, _, _ in DYES:
        assert (PHOTOS / f"{photo}.webp").exists(), photo
    assert all("SHLOKKAZOL" not in d[0] for d in DYES)

    added = asyncio.run(import_raizol())
    assert added == len(DYES) == 19
    assert asyncio.run(import_raizol()) == 0  # повторно не добавляет

    items = client.get("/api/products", headers=CLIENT).json()
    turq = next(p for p in items if p["name"] == "RAIZOL TURQ BLUE G %266")
    assert turq["category"] == "reactive"
    assert turq["packages"] == [{"type": "box", "kg": 25.0}]
    assert turq["photos"] == ["/media/raizol-turq-blue-g-266.webp"]
    assert (settings.media_dir / "raizol-turq-blue-g-266.webp").exists()
    assert "25 kg" in turq["description"]["uz"]

    for _, photo, _, _ in RAIPERS:
        assert (CATALOG / "raipers" / f"{photo}.webp").exists(), photo
    assert asyncio.run(import_raipers()) == len(RAIPERS) == 9
    items = client.get("/api/products", headers=CLIENT).json()
    rse = next(p for p in items if p["name"] == "RAIPERS BLUE RSE")
    assert rse["category"] == "disperse" and "полиэфир" in rse["description"]["ru"]
    asyncio.run(_cleanup())


async def _cleanup():
    # убираем добавленное, чтобы не мешать другим тестам с общей базой
    from sqlalchemy import delete

    from app.db import SessionLocal
    from app.models import Product

    async with SessionLocal() as s:
        await s.execute(delete(Product).where(Product.name.in_([d[0] for d in DYES + RAIPERS])))
        await s.commit()


def test_chem_import_once(client):
    import json

    from app.catalog_import import import_chem

    data = json.loads((CATALOG / "chem" / "items.json").read_text(encoding="utf-8"))
    assert data and all((CATALOG / "chem" / f"{i['photo']}.webp").exists() for i in data)
    assert asyncio.run(import_chem()) == len(data)
    assert asyncio.run(import_chem()) == 0
    items = {p["name"]: p for p in client.get("/api/products", headers=CLIENT).json()}
    af = items["RAICON ANTIFOAM"]
    assert af["category"] == "printing" and af["packages"] == [{"type": "drum", "kg": 120.0}]
    assert "Пеногаситель" in af["description"]["ru"]

    d30 = items["SPANDEX D30 CREORA"]
    assert d30["category"] == "lycra" and [k["kg"] for k in d30["packages"]] == [41.04, 43.2]

    # уже загруженный товар со старой фасовкой получает новую при разовом обновлении
    from app.catalog_import import sync_packages

    async def set_old():
        from app.db import SessionLocal
        from app.models import Product

        async with SessionLocal() as s:
            p = await s.scalar(select(Product).where(Product.name == "SPANDEX D20 CREORA"))
            p.packages = [{"type": "box", "kg": 41.04}]
            await s.commit()

    from sqlalchemy import select

    asyncio.run(set_old())
    assert asyncio.run(sync_packages()) == 1
    assert asyncio.run(sync_packages()) == 0
    items = {p["name"]: p for p in client.get("/api/products", headers=CLIENT).json()}
    assert [k["kg"] for k in items["SPANDEX D20 CREORA"]["packages"]] == [41.04, 43.2]

    from app.catalog_import import attach_docs

    assert asyncio.run(attach_docs()) > 0
    items = {p["name"]: p for p in client.get("/api/products", headers=CLIENT).json()}
    assert items["RAICON ANTIFOAM"]["tds_url"] == "/media/raicon-antifoam-tds.pdf"
    assert items["OYK CONZ"]["msds_url"] == "/media/oyk-conz-msds.pdf"
    assert (settings.media_dir / "oyk-conz-msds.pdf").exists()
    async def set_old_hs():
        from app.db import SessionLocal
        from app.models import Product

        async with SessionLocal() as s:
            p = await s.scalar(select(Product).where(Product.name == "HS-912"))
            p.packages = [{"type": "ibc", "kg": 1000}]
            p.photos = p.photos[:2]
            await s.commit()

    asyncio.run(set_old_hs())
    assert asyncio.run(sync_packages(force=True)) == 1
    items = {p["name"]: p for p in client.get("/api/products", headers=CLIENT).json()}
    hs = items["HS-912"]
    assert [k["kg"] for k in hs["packages"]] == [120, 1000]
    assert hs["photos"][-1] == "/media/hs-912-drum120.webp"
    pasha = items["PASHA 60% EURO ORIGINAL"]
    assert pasha["photos"] == ["/media/pasha-60-euro-original.webp", "/media/pasha-60-euro-original-front.webp"]
    assert pasha["tds_url"] == "/media/pasha-60-euro-original-tds.pdf" and pasha["msds_url"] == "/media/pasha-60-euro-original-msds.pdf"

    async def cleanup():
        from sqlalchemy import delete

        from app.db import SessionLocal
        from app.models import Product

        async with SessionLocal() as s:
            await s.execute(delete(Product).where(Product.name.in_([i["name"] for i in data])))
            await s.commit()

    asyncio.run(cleanup())
