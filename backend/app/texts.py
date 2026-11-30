"""Тексты бота. Клиентам пишем на их языке, в группе менеджеров по-русски."""

from .models import LEGACY_PACKAGES, fmt_kg

PACK_TYPE_RU = {
    "bag": "мешок",
    "can": "канистра",
    "box": "коробка",
    "drum": "бочка",
    "bigbag": "биг-бэг",
    "ibc": "IBC",
}


def pack_label_ru(package: str, kg: float) -> str:
    type_ = LEGACY_PACKAGES[package][0] if package in LEGACY_PACKAGES else package
    return f"{PACK_TYPE_RU.get(type_, type_)} {fmt_kg(kg)} кг"


STATUS_RU = {
    "new": "🆕 Новая",
    "in_work": "👤 В работе",
    "contacted": "📞 Менеджер связался",
    "priced": "💵 Цены внесены",
    "shipped": "🚚 Отгружено",
    "cancelled": "❌ Отменена",
}

CLIENT = {
    "start": {
        "uz": "Assalomu alaykum! <b>Yildiz Chemicals</b> botiga xush kelibsiz.\n\nKatalogni oching, mahsulotlarni tanlang va buyurtma yuboring — menejer siz bilan bog‘lanadi.",
        "ru": "Здравствуйте! Добро пожаловать в бот <b>Yildiz Chemicals</b>.\n\nОткройте каталог, выберите товары и отправьте заявку — менеджер свяжется с вами.",
        "tr": "Merhaba! <b>Yildiz Chemicals</b> botuna hoş geldiniz.\n\nKataloğu açın, ürünleri seçin ve sipariş gönderin — temsilcimiz sizinle iletişime geçecek.",
    },
    "open": {"uz": "📦 Katalogni ochish", "ru": "📦 Открыть каталог", "tr": "📦 Kataloğu aç"},
    "contacts": {"uz": "📞 Biz bilan bog‘lanish", "ru": "📞 Наши контакты", "tr": "📞 Bize ulaşın"},
    "no_contacts": {
        "uz": "Kontaktlar hali qo‘shilmagan.",
        "ru": "Контакты пока не добавлены.",
        "tr": "İletişim bilgileri henüz eklenmedi.",
    },
    "menu": {"uz": "Katalog", "ru": "Каталог", "tr": "Katalog"},
    "received": {
        "uz": "✅ Buyurtma №{id} qabul qilindi.\nMenejer ish vaqtida siz bilan bog‘lanadi va narx, mavjudlik hamda jo‘natish muddatini aniqlaydi.",
        "ru": "✅ Заявка №{id} принята.\nМенеджер свяжется с вами в рабочее время и уточнит цены, наличие и сроки отгрузки.",
        "tr": "✅ {id} numaralı sipariş alındı.\nTemsilcimiz mesai saatlerinde sizinle iletişime geçip fiyat, stok ve sevkiyat süresini bildirecek.",
    },
    "in_work": {
        "uz": "👤 Menejer {manager} buyurtma №{id} bilan shug‘ullanmoqda va tez orada bog‘lanadi.",
        "ru": "👤 Менеджер {manager} взял вашу заявку №{id} и скоро свяжется с вами.",
        "tr": "👤 Temsilcimiz {manager}, {id} numaralı siparişinizle ilgileniyor ve yakında sizinle iletişime geçecek.",
    },
    "shipped": {
        "uz": "🚚 Buyurtma №{id} jo‘natildi.",
        "ru": "🚚 Заявка №{id} отгружена.",
        "tr": "🚚 {id} numaralı sipariş sevk edildi.",
    },
    "cancelled": {
        "uz": "❌ Buyurtma №{id} bekor qilindi. Agar bu xato bo‘lsa, menejer bilan bog‘laning.",
        "ru": "❌ Заявка №{id} отменена. Если это ошибка, свяжитесь с менеджером.",
        "tr": "❌ {id} numaralı sipariş iptal edildi. Bir hata olduğunu düşünüyorsanız temsilcimizle iletişime geçin.",
    },
}


def client_text(key: str, lang: str, **kw) -> str:
    variants = CLIENT[key]
    return variants.get(lang, variants["ru"]).format(**kw)
