"""Разовая загрузка активных красителей RAIZOL в каталог.

Запускается сама при старте сервера, один раз: после загрузки в папке data появляется
метка, и повторно товары не добавляются. Дальше владелец меняет или удаляет их в админке бота,
как любые другие товары. Вручную: python -m app.catalog_import
"""

import asyncio
import logging
import shutil
from pathlib import Path

from sqlalchemy import select

from .config import settings
from .db import SessionLocal, init_db
from .models import Product

log = logging.getLogger(__name__)

PHOTOS = Path(__file__).parent / "catalog" / "raizol"
MARKER = "raizol_reactive_v1.imported"
BOX25 = {"type": "box", "kg": 25}

# оттенок: (ru, uz, tr)
SHADES = {
    "turq": ("бирюзовый", "feruza", "turkuaz"),
    "blue": ("синий", "ko‘k", "mavi"),
    "bright_blue": ("яркий насыщенный синий", "yorqin to‘q ko‘k", "parlak koyu mavi"),
    "navy": ("тёмно-синий", "to‘q ko‘k", "lacivert"),
    "deep_navy": ("очень тёмный синий", "juda to‘q ko‘k", "çok koyu lacivert"),
    "black": ("чёрный", "qora", "siyah"),
    "bright_red": ("яркий малиново-красный", "yorqin malina-qizil", "parlak ahududu kırmızısı"),
    "blue_red": ("красный с синим подтоном", "ko‘kish qizil", "mavimsi kırmızı"),
    "crimson": ("тёмно-красный, малиновый", "to‘q qizil, malina", "koyu kırmızı, ahududu"),
    "rubine": ("рубиновый, бордо", "yoqut, bordo", "yakut, bordo"),
    "lemon": ("лимонно-жёлтый", "limon sariq", "limon sarısı"),
    "golden": ("золотисто-жёлтый", "tilla sariq", "altın sarısı"),
    "orange": ("оранжевый", "to‘q sariq", "turuncu"),
    "brick": ("тёмно-оранжевый, кирпичный", "to‘q zarg‘aldoq, g‘isht", "koyu turuncu, kiremit"),
}

# название, файл фото, цвет образца, оттенок
DYES = [
    ("RAIZOL TURQ BLUE G %266", "raizol-turq-blue-g-266", "#066DAD", "turq"),
    ("RAIZOL OCEAN BLUE SR", "raizol-ocean-blue-sr", "#0D319D", "bright_blue"),
    ("RAIZOL BLUE BRF ORIGINAL", "raizol-blue-brf-original", "#1D3979", "blue"),
    ("RAIZOL NAVY BLUE BF", "raizol-navy-blue-bf", "#213B5D", "navy"),
    ("RAIZOL NAVY ED", "raizol-navy-ed", "#172335", "deep_navy"),
    ("RAIZOL BLACK B H/C", "raizol-black-b-h-c", "#151D2E", "black"),
    ("RAIZOL BLACK DN CONZ", "raizol-black-dn-conz", "#131C27", "black"),
    ("RAIZOL BRILLIANT RED EX", "raizol-brilliant-red-ex", "#CD2A52", "bright_red"),
    ("RAIZOL RED 3BF CONZ", "raizol-red-3bf-conz", "#A7104A", "blue_red"),
    ("RAIZOL RED SS", "raizol-red-ss", "#A40E4B", "blue_red"),
    ("RAIZOL RED GF 2BD", "raizol-red-gf-2bd", "#8F0B34", "crimson"),
    ("RAIZOL RUBINE SS", "raizol-rubine-ss", "#670E27", "rubine"),
    ("RAIZOL LEMON YELLOW EX", "raizol-lemon-yellow-ex", "#FFF006", "lemon"),
    ("RAIZOL YELLOW EX-D", "raizol-yellow-ex-d", "#F28E06", "golden"),
    ("RAIZOL YELLOW ED", "raizol-yellow-ed", "#E57709", "golden"),
    ("RAIZOL YELLOW SBG", "raizol-yellow-sbg", "#DC6F09", "golden"),
    ("RAIZOL YELLOW SS", "raizol-yellow-ss", "#E2700A", "golden"),
    ("RAIZOL ORANGE ME2RL H/C", "raizol-orange-me2rl-h-c", "#DB430A", "orange"),
    ("RAIZOL ORANGE SS", "raizol-orange-ss", "#9C320A", "brick"),
]


def descriptions(shade: str) -> dict[str, str]:
    ru, uz, tr = SHADES[shade]
    return dict(
        description_ru=f"Активный (реактивный) краситель для хлопка, вискозы и льна.\nОттенок: {ru}.\nУпаковка: коробка 25 кг.",
        description_uz=f"Paxta, viskoza va zig‘ir uchun aktiv (reaktiv) bo‘yoq.\nRangi: {uz}.\nQadoq: 25 kg quti.",
        description_tr=f"Pamuk, viskon ve keten için reaktif boya.\nRenk: {tr}.\nAmbalaj: 25 kg koli.",
    )


async def import_raizol(force: bool = False) -> int:
    marker = settings.media_dir.parent / MARKER
    if marker.exists() and not force:
        return 0
    settings.media_dir.mkdir(parents=True, exist_ok=True)
    added = 0
    async with SessionLocal() as session:
        existing = set(await session.scalars(select(Product.name)))
        for name, photo, swatch, shade in DYES:
            if name in existing:
                continue
            src = PHOTOS / f"{photo}.webp"
            url = None
            if src.exists():
                shutil.copyfile(src, settings.media_dir / src.name)
                url = f"/media/{src.name}"
            session.add(Product(
                name=name, category="reactive", swatch=swatch, packages=[BOX25],
                photo_url=url, photos=[url] if url else [], **descriptions(shade),
            ))
            added += 1
        await session.commit()
    marker.write_text(f"added {added}\n")
    log.info("Красители RAIZOL: добавлено %s", added)
    return added


async def main() -> None:
    await init_db()
    print(f"Добавлено товаров: {await import_raizol(force=True)}")


if __name__ == "__main__":
    asyncio.run(main())
