"""Разовая загрузка красителей в каталог: активные RAIZOL и полиэфирные (дисперсные) RAIPERS.

Запускается сама при старте сервера, один раз: после загрузки в папке data появляется
метка, и повторно товары не добавляются. Дальше владелец меняет или удаляет их в админке бота,
как любые другие товары. Вручную: python -m app.catalog_import
"""

import asyncio
import json
import logging
import shutil
from pathlib import Path

from sqlalchemy import delete, select

from .config import settings
from .db import SessionLocal, init_db
from .models import Banner, Product

log = logging.getLogger(__name__)

CATALOG = Path(__file__).parent / "catalog"
PHOTOS = CATALOG / "raizol"
MARKER = "raizol_reactive_v1.imported"
MARKER_RAIPERS = "raipers_disperse_v1.imported"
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
    "yellow_brown": ("жёлто-коричневый, оранжевый", "sariq-jigarrang, to‘q sariq", "sarı-kahve, turuncu"),
    "bright_yellow": ("ярко-жёлтый", "yorqin sariq", "parlak sarı"),
    "red": ("красный", "qizil", "kırmızı"),
    "pink_red": ("ярко-розовый красный", "yorqin pushti-qizil", "parlak pembe-kırmızı"),
    "bright_turq": ("ярко-голубой (бирюзовый)", "yorqin havorang (feruza)", "parlak açık mavi (turkuaz)"),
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


# Полиэфирные (дисперсные) красители RAIPERS
RAIPERS = [
    ("RAIPERS YELLOW C-5G", "raipers-yellow-c-5g", "#FFF800", "bright_yellow"),
    ("RAIPERS YELLOW BROWN 2RFS", "raipers-yellow-brown-2rfs", "#E3710B", "yellow_brown"),
    ("RAIPERS RED P-2G", "raipers-red-p-2g", "#AD0B3C", "red"),
    ("RAIPERS RED FB", "raipers-red-fb", "#E40F67", "pink_red"),
    ("RAIPERS RED 3BS", "raipers-red-3bs", "#B1073D", "red"),
    ("RAIPERS BRILL BLUE BG", "raipers-brill-blue-bg", "#1181D9", "bright_turq"),
    ("RAIPERS BLUE RSE", "raipers-blue-rse", "#07208D", "bright_blue"),
    ("RAIPERS NAVY BLUE CERN", "raipers-navy-blue-cern", "#1E2551", "navy"),
    ("RAIPERS BLACK CERN", "raipers-black-cern", "#16171B", "black"),
]


def descriptions_disperse(shade: str) -> dict[str, str]:
    ru, uz, tr = SHADES[shade]
    return dict(
        description_ru=f"Дисперсный краситель для полиэфира и его смесей.\nОттенок: {ru}.\nУпаковка: коробка 25 кг.",
        description_uz=f"Poliester va uning aralashmalari uchun dispers bo‘yoq.\nRangi: {uz}.\nQadoq: 25 kg quti.",
        description_tr=f"Polyester ve karışımları için dispers boya.\nRenk: {tr}.\nAmbalaj: 25 kg koli.",
    )


def descriptions(shade: str) -> dict[str, str]:
    ru, uz, tr = SHADES[shade]
    return dict(
        description_ru=f"Активный (реактивный) краситель для хлопка, вискозы и льна.\nОттенок: {ru}.\nУпаковка: коробка 25 кг.",
        description_uz=f"Paxta, viskoza va zig‘ir uchun aktiv (reaktiv) bo‘yoq.\nRangi: {uz}.\nQadoq: 25 kg quti.",
        description_tr=f"Pamuk, viskon ve keten için reaktif boya.\nRenk: {tr}.\nAmbalaj: 25 kg koli.",
    )


async def import_raizol(force: bool = False) -> int:
    return await _import(DYES, PHOTOS, MARKER, "reactive", descriptions, force)


async def import_raipers(force: bool = False) -> int:
    return await _import(RAIPERS, CATALOG / "raipers", MARKER_RAIPERS, "disperse", descriptions_disperse, force)


async def import_chem(force: bool = False) -> int:
    """Химия из catalog/chem/items.json, партиями: у каждой партии своя метка."""
    src_json = CATALOG / "chem" / "items.json"
    if not src_json.exists():
        return 0
    data = json.loads(src_json.read_text(encoding="utf-8"))
    added = 0
    for batch in dict.fromkeys(i["batch"] for i in data):
        marker = settings.media_dir.parent / f"chem_{batch}.imported"
        if marker.exists() and not force:
            continue
        settings.media_dir.mkdir(parents=True, exist_ok=True)
        n = 0
        async with SessionLocal() as session:
            existing = set(await session.scalars(select(Product.name)))
            for it in (i for i in data if i["batch"] == batch):
                if it["name"] in existing:
                    continue
                urls = []
                for fn in [it["photo"], *it.get("extra", [])]:  # главное фото + доп. ракурсы
                    src = CATALOG / "chem" / f"{fn}.webp"
                    if src.exists():
                        shutil.copyfile(src, settings.media_dir / src.name)
                        urls.append(f"/media/{src.name}")
                url = urls[0] if urls else None
                session.add(Product(
                    name=it["name"], category=it["category"], swatch=it.get("swatch"), packages=it["packages"],
                    photo_url=url, photos=urls,
                    description_ru=it["description_ru"], description_uz=it["description_uz"], description_tr=it["description_tr"],
                ))
                n += 1
            await session.commit()
        marker.write_text(f"added {n}\n")
        log.info("Химия, партия %s: добавлено %s", batch, n)
        added += n
    return added


# Товары, у которых после первой загрузки поменялись фасовки: обновляем разово по метке.
PACKAGE_SYNC = {
    "pk_v1": ("SPANDEX D20 CREORA", "SPANDEX D30 CREORA", "SPANDEX D40 CREORA"),
    # + бочка 120 кг и её фото для всех товаров, которые были только в кубе 1000 кг
    # (v3: метка pk_v2 уже записана на сервере прошлой версией, где был только HS-912)
    "pk_v3": ("HS-912", "RAISTAB PS 40", "COTTON EGZ", "RAIWASH SG CONZ", "RAICON GRA", "HS-812",
              "RAISIL WSN 3000", "SILICONE RS-MIX", "RAISIL MIC 60", "RAICON BINDER"),
}


async def sync_packages(force: bool = False) -> int:
    """Разово переносит фасовки и описание из catalog/chem/items.json в уже загруженные товары."""
    src_json = CATALOG / "chem" / "items.json"
    if not src_json.exists():
        return 0
    data = {i["name"]: i for i in json.loads(src_json.read_text(encoding="utf-8"))}
    n = 0
    for tag, names in PACKAGE_SYNC.items():
        marker = settings.media_dir.parent / f"chem_{tag}.synced"
        if marker.exists() and not force:
            continue
        async with SessionLocal() as session:
            for p in await session.scalars(select(Product).where(Product.name.in_(names))):
                it = data.get(p.name)
                if not it:
                    continue
                changed = False
                if p.packages != it["packages"]:
                    p.packages = it["packages"]
                    for lang in ("ru", "uz", "tr"):
                        setattr(p, f"description_{lang}", it[f"description_{lang}"])
                    changed = True
                # новые доп. фото (например, бочка) добавляем в конец галереи
                photos = list(p.photos or ([p.photo_url] if p.photo_url else []))
                for fn in it.get("extra", []):
                    src = CATALOG / "chem" / f"{fn}.webp"
                    url = f"/media/{src.name}"
                    if src.exists() and url not in photos:
                        settings.media_dir.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(src, settings.media_dir / src.name)
                        photos.append(url)
                if photos != list(p.photos or []):
                    p.photos = photos
                    p.photo_url = p.photo_url or photos[0]
                    changed = True
                n += changed
            await session.commit()
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(f"synced {n}\n")
        log.info("Фасовки %s: обновлено товаров %s", tag, n)
    return n


async def attach_docs(force: bool = False) -> int:
    """Разово прикрепляет TDS/MSDS из catalog/docs к товарам по названию (только если поле пустое)."""
    src = CATALOG / "docs" / "docs.json"
    marker = settings.media_dir.parent / "docs_v2.attached"  # v2: документы для кубов IBC
    if not src.exists() or (marker.exists() and not force):
        return 0
    docs = json.loads(src.read_text(encoding="utf-8"))
    settings.media_dir.mkdir(parents=True, exist_ok=True)
    n = 0
    async with SessionLocal() as session:
        for p in await session.scalars(select(Product).where(Product.name.in_(list(docs)))):
            for kind in ("tds", "msds"):
                fn = docs[p.name].get(kind)
                field = f"{kind}_url"
                if fn and not getattr(p, field):
                    shutil.copyfile(CATALOG / "docs" / fn, settings.media_dir / fn)
                    setattr(p, field, f"/media/{fn}")
                    n += 1
        await session.commit()
    marker.write_text(f"attached {n}\n")
    log.info("TDS/MSDS: прикреплено файлов %s", n)
    return n


# Набор баннеров, одобренный владельцем: старые баннеры убираются, эти ставятся по порядку.
# Каждый баннер — на трёх языках клиента. Новая версия набора = новая метка.
BANNER_SET = ("banners_v1", ("03-ottenki", "06-krashenie", "10-menedzher"))


async def replace_banners(force: bool = False) -> int:
    tag, names = BANNER_SET
    marker = settings.media_dir.parent / f"{tag}.replaced"
    src_dir = CATALOG / "banners"
    if not src_dir.exists() or (marker.exists() and not force):
        return 0
    settings.media_dir.mkdir(parents=True, exist_ok=True)
    async with SessionLocal() as session:
        await session.execute(delete(Banner))
        for sort, name in enumerate(names):
            images = {}
            for lang in ("uz", "ru", "tr"):
                src = src_dir / f"banner-{name}-{lang}.webp"
                shutil.copyfile(src, settings.media_dir / src.name)
                images[lang] = f"/media/{src.name}"
            session.add(Banner(image_url=images["ru"], images=images, sort=sort, is_active=True))
        await session.commit()
    marker.write_text(f"banners {len(names)}\n")
    log.info("Баннеры %s: поставлено %s", tag, len(names))
    return len(names)


async def import_all() -> None:
    await import_raizol()
    await import_raipers()
    await import_chem()
    await sync_packages()
    await attach_docs()
    await replace_banners()


async def _import(dyes, photos_dir: Path, marker_name: str, category: str, describe, force: bool) -> int:
    marker = settings.media_dir.parent / marker_name
    if marker.exists() and not force:
        return 0
    settings.media_dir.mkdir(parents=True, exist_ok=True)
    added = 0
    async with SessionLocal() as session:
        existing = set(await session.scalars(select(Product.name)))
        for name, photo, swatch, shade in dyes:
            if name in existing:
                continue
            src = photos_dir / f"{photo}.webp"
            url = None
            if src.exists():
                shutil.copyfile(src, settings.media_dir / src.name)
                url = f"/media/{src.name}"
            session.add(Product(
                name=name, category=category, swatch=swatch, packages=[BOX25],
                photo_url=url, photos=[url] if url else [], **describe(shade),
            ))
            added += 1
        await session.commit()
    marker.write_text(f"added {added}\n")
    log.info("Красители %s: добавлено %s", marker_name.split("_")[0].upper(), added)
    return added


async def main() -> None:
    await init_db()
    print(f"Добавлено товаров: {await import_raizol(force=True) + await import_raipers(force=True) + await import_chem(force=True)}")


if __name__ == "__main__":
    asyncio.run(main())
