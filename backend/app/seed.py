"""Заполняет пустой каталог примерами товаров: python -m app.seed"""

import asyncio

from sqlalchemy import func, select

from .db import SessionLocal, init_db
from .models import Product

BAG = {"type": "bag", "kg": 25}

SAMPLES = [
    dict(name="Reactive Red 3BS", category="reactive", swatch="#C4142B", packages=[BAG],
         description_ru="Реактивный краситель для хлопка и вискозы. Яркий красный оттенок, устойчив к стирке.",
         description_uz="Paxta va viskoza uchun reaktiv bo‘yoq. Yorqin qizil rang, yuvishga chidamli.",
         description_tr="Pamuk ve viskon için reaktif boya. Parlak kırmızı ton, yıkamaya dayanıklı."),
    dict(name="Reactive Navy Blue", category="reactive", swatch="#1F2A6B", packages=[BAG], sale_percent=15),
    dict(name="Reactive Yellow 3RS", category="reactive", swatch="#F2A900", packages=[BAG], is_new=True),
    dict(name="Disperse Black ECO", category="disperse", swatch="#1C1C22", packages=[BAG, {"type": "box", "kg": 50}], sale_percent=20),
    dict(name="Raicon Turquoise G", category="reactive", swatch="#0E9AA7", packages=[BAG]),
    dict(name="Raicon Acid Red 52", category="acid", swatch="#B0123F", packages=[BAG], is_new=True),
    dict(name="Yildiz Soft SL", category="chem", packages=[{"type": "drum", "kg": 220}, {"type": "ibc", "kg": 1000}],
         description_ru="Катионный умягчитель для хлопка и смесовых тканей."),
    dict(name="Raicon Fix ECO", category="chem", packages=[{"type": "drum", "kg": 120}], sale_percent=10),
]


async def main() -> None:
    await init_db()
    async with SessionLocal() as session:
        if await session.scalar(select(func.count(Product.id))):
            print("Каталог не пустой, ничего не добавлено")
            return
        session.add_all(Product(**s) for s in SAMPLES)
        await session.commit()
        print(f"Добавлено товаров: {len(SAMPLES)}")


if __name__ == "__main__":
    asyncio.run(main())
