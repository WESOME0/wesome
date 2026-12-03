import asyncio

from app.catalog_import import DYES, PHOTOS, import_raizol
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
    asyncio.run(_cleanup())


async def _cleanup():
    # убираем добавленное, чтобы не мешать другим тестам с общей базой
    from sqlalchemy import delete

    from app.db import SessionLocal
    from app.models import Product

    async with SessionLocal() as s:
        await s.execute(delete(Product).where(Product.name.in_([d[0] for d in DYES])))
        await s.commit()
