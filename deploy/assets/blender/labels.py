"""Этикетки для химии: Yildiz Chemicals или Raicon. python labels.py -> labels/<slug>.png (1400x1000)."""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "dyes"))
import make_labels as raicon_label  # noqa: E402
import spec  # noqa: E402

F = os.path.join(HERE, "..", "dyes", "fonts")
OUT = os.path.join(HERE, "labels")
YILDIZ = "/home/user/wesome/webapp/public/yildiz-logo.webp"
W, H = 1400, 1000
INK = (24, 28, 48)
GRAD = [(0.0, (40, 52, 170)), (0.5, (92, 70, 210)), (1.0, (40, 170, 220))]


def font(n, s):
    return ImageFont.truetype(f"{F}/{n}.ttf", s)


def grad_bar(w, h):
    im = Image.new("RGB", (w, h))
    px = im.load()
    for x in range(w):
        c = raicon_label.lerp_stops(x / max(1, w - 1), GRAD)
        for y in range(h):
            px[x, y] = c
    return im


def fit(d, text, name, size, maxw, minsize=26):
    while size > minsize and d.textlength(text, font=font(name, size)) > maxw:
        size -= 1
    return font(name, size)


def fmt_kg(kg):
    return f"{kg:g}".replace(".", ",") if kg != int(kg) else f"{int(kg)}"


def yildiz(name, purpose_tr, purpose_en, kg):
    im = Image.new("RGB", (W, H), (250, 250, 248))
    d = ImageDraw.Draw(im)
    logo = Image.open(YILDIZ).convert("RGBA")
    lw = 470
    logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
    im.paste(logo, (70, 30), logo)
    d.text((1330, 120), "TEXTILE", font=font("mont800", 46), fill=(40, 52, 170), anchor="ra")
    d.text((1330, 172), "CHEMICALS", font=font("mont600", 34), fill=(90, 100, 150), anchor="ra")
    im.paste(grad_bar(W - 140, 10), (70, 345))
    f = fit(d, name, "mont800", 92, W - 140)
    d.text((70, 395), name, font=f, fill=INK)
    d.text((72, 520), purpose_tr, font=fit(d, purpose_tr, "mont600", 40, W - 140), fill=(60, 66, 100))
    d.text((72, 572), purpose_en, font=fit(d, purpose_en, "mont400", 30, W - 140), fill=(120, 126, 150))

    def field(x, y, tr, en, value="", colon=True):
        d.text((x, y), tr, font=font("mont600", 30), fill=INK)
        d.text((x + 2, y + 40), en, font=font("mont400", 19), fill=(110, 110, 125))
        if colon:
            d.text((x + 270, y - 4), ":" + (" " + value if value else ""), font=font("mont800", 42), fill=INK)

    field(70, 680, "Net (kg)", "Net weight", fmt_kg(kg))
    field(70, 780, "Üretim Lotu", "Production Lot")
    field(70, 880, "Tarih", "Date")
    field(760, 680, "Uyarı", "Warning", colon=False)
    d.text((760, 790), "Endüstriyel kullanım içindir.", font=font("mont600", 28), fill=(60, 66, 100))
    d.text((760, 830), "For industrial use only.", font=font("mont400", 24), fill=(120, 126, 150))
    d.text((760, 880), "Çocuklardan uzak tutunuz.", font=font("mont600", 28), fill=(60, 66, 100))
    d.text((760, 920), "Keep out of reach of children.", font=font("mont400", 24), fill=(120, 126, 150))
    im.paste(grad_bar(W, 14), (0, H - 14))
    d.rectangle((0, 0, W - 1, H - 1), outline=(225, 225, 222), width=3)
    return im


def raicon(name, kg):
    """Этикетка Raicon (как на красителях), только с нужным весом нетто."""
    path = raicon_label.make("_tmp", name)
    im = Image.open(path).convert("RGB")
    d = ImageDraw.Draw(im)
    # перебиваем вес нетто и брутто
    d.rectangle((355, 862, 990, 930), fill=(250, 250, 248))
    d.text((360, 868), f": {kg:.2f}", font=font("mont700", 36), fill=(20, 20, 30))
    d.rectangle((1170, 598, 1390, 660), fill=(250, 250, 248))
    os.remove(path)
    return im


RED = [(0.0, (226, 40, 52)), (0.6, (234, 62, 66)), (1.0, (240, 96, 88))]


def red_arc():
    import numpy as np

    cx, cy, r_out, r_in = 430, 60, 420, 300
    yy, xx = np.mgrid[0:H, 0:W]
    dx, dy = xx - cx, yy - cy
    r = np.hypot(dx, dy)
    ang = np.degrees(np.arctan2(dy, dx))
    a0, a1 = 175, -20
    t = (a0 - ang) / (a0 - a1)
    mask = (r >= r_in) & (r <= r_out) & (t >= 0) & (t <= 1)
    edge = np.clip(np.minimum(r - r_in, r_out - r) / 2.0, 0, 1)
    img = np.zeros((H, W, 4), np.uint8)
    lut = np.array([raicon_label.lerp_stops(i / 255, raicon_label.GRAD) for i in range(256)], np.uint8)
    img[..., :3] = lut[np.clip(t * 255, 0, 255).astype(int)]
    img[..., 3] = (mask * edge * 255).astype(np.uint8)
    return Image.fromarray(img, "RGBA")


ARC = None


def raicon_chem(name, purpose_tr, kg):
    """Этикетка как на фото канистры OX 100 и бочек: красная дуга, Raicon, Exploring Colour, синее название."""
    global ARC
    if ARC is None:
        ARC = red_arc()
    im = Image.new("RGBA", (W, H), (252, 252, 250, 255))
    im.alpha_composite(ARC)
    logo = Image.open(raicon_label.RAICON).convert("RGBA")
    lw = 360
    logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
    im.alpha_composite(logo, (165, 70))
    d = ImageDraw.Draw(im)
    d.text((1060, 70), "Exploring", font=font("dancing", 58), fill=(70, 44, 110))
    col = Image.new("RGBA", (360, 100), (0, 0, 0, 0))
    ImageDraw.Draw(col).text((0, 0), "Colour", font=font("mont700", 84), fill=(255, 255, 255, 255))
    gr = Image.new("RGBA", col.size)
    gp = gr.load()
    for x in range(col.width):
        c = raicon_label.lerp_stops(x / col.width, [(0, (70, 44, 110)), (0.55, (226, 60, 60)), (1, (242, 160, 40))])
        for y in range(col.height):
            gp[x, y] = (*c, 255)
    gr.putalpha(col.getchannel("A"))
    im.alpha_composite(gr, (1030, 130))
    blue_ink = (28, 60, 160)
    f = fit(d, name, "mont800", 96, W - 200)
    d.text((W / 2, 545), name, font=f, fill=blue_ink, anchor="mm")
    d.text((W / 2, 625), purpose_tr, font=fit(d, purpose_tr, "mont600", 34, W - 260), fill=(90, 96, 130), anchor="mm")
    ink = (30, 30, 40)

    def field(x, y, tr, en, value=None, size=34):
        d.text((x, y), tr, font=font("mont600", 25), fill=ink)
        d.text((x + 2, y + 32), en, font=font("mont400", 16), fill=(110, 110, 120))
        if value is not None:
            d.text((x + 250, y + (34 - size) // 2 - 4), ": " + value, font=font("mont800", size), fill=ink)

    nf = 26
    while nf > 16 and d.textlength(": " + name, font=font("mont800", nf)) > 420:
        nf -= 1
    field(100, 700, "Ürün Adı", "Product Name", name, nf)
    field(100, 775, "Üretim Tarihi", "Manufacturing Date", "")
    field(100, 850, "Net (kg)", "Net weight", fmt_kg(kg))
    field(100, 925, "Ürün Üreticisi", "Product Manufacturer", "")
    field(800, 700, "BR (KG)", "Gross weight")
    field(800, 775, "Uyarı Kelimesi (SEA)", "Signal Word")
    field(800, 850, "Tehlikeli Bileşenler", "Ingredient")
    gf = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    for i, g in enumerate(["⚠", "☣", "♻", "✖", "✔", "!"]):
        x, y = 800 + i * 58, 925
        d.ellipse((x, y, x + 44, y + 44), outline=(200, 40, 40), width=3, fill=(255, 255, 255))
        d.text((x + 22, y + 22), g, font=gf, fill=(200, 40, 40), anchor="mm")
    d.rectangle((0, 0, W - 1, H - 1), outline=(225, 225, 222), width=3)
    return im.convert("RGB")


DW, DH = 1800, 1000
DARC = None


def drum_arc():
    """Дуга как на этикетке бочки: от левого края вниз под логотипом и вверх, обрезана верхним краем."""
    import numpy as np

    cx, cy = 560, -10
    yy, xx = np.mgrid[0:DH, 0:DW]
    dx, dy = (xx - cx) / 1.0, (yy - cy)
    ro = np.hypot(dx / 560, dy / 545)
    ri = np.hypot(dx / 420, dy / 395)
    ang = np.degrees(np.arctan2(dy / 545, dx / 560))
    a0, a1 = 172, -2
    t = np.clip((a0 - ang) / (a0 - a1), 0, 1)
    mask = (ro <= 1) & (ri >= 1) & (ang <= a0) & (ang >= a1) & (xx > 30)
    img = np.zeros((DH, DW, 4), np.uint8)
    lut = np.array([raicon_label.lerp_stops(i / 255, raicon_label.GRAD) for i in range(256)], np.uint8)
    img[..., :3] = lut[(t * 255).astype(int)]
    img[..., 3] = mask * 255
    return Image.fromarray(img, "RGBA").filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(0.8))


def raicon_drum(name, kg):
    """Этикетка 1:1 как на бочке RAICON CRK (фото со склада)."""
    global DARC
    if DARC is None:
        DARC = drum_arc()
    im = Image.new("RGBA", (DW, DH), (252, 252, 250, 255))
    im.alpha_composite(DARC)
    logo = Image.open(raicon_label.RAICON).convert("RGBA")
    lw = 500
    logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
    im.alpha_composite(logo, (250, 150))
    d = ImageDraw.Draw(im)
    d.text((1185, 55), "Exploring", font=font("dancing", 58), fill=(70, 44, 110))
    col = Image.new("RGBA", (300, 100), (0, 0, 0, 0))
    ImageDraw.Draw(col).text((0, 0), "Colour", font=font("mont700", 76), fill=(255, 255, 255, 255))
    gr = Image.new("RGBA", col.size)
    gp = gr.load()
    for x in range(col.width):
        c = raicon_label.lerp_stops(x / 270, [(0, (70, 44, 110)), (0.55, (226, 60, 60)), (1, (242, 160, 40))])
        for y in range(col.height):
            gp[x, y] = (*c, 255)
    gr.putalpha(col.getchannel("A"))
    im.alpha_composite(gr, (1150, 120))
    ink, sub = (40, 40, 48), (120, 120, 128)

    def cap(x, y, tr, en):
        d.text((x, y), tr, font=font("mont600", 22), fill=ink)
        d.line((x, y + 30, x + 150, y + 30), fill=(200, 200, 200), width=1)
        d.text((x, y + 34), en, font=font("mont400", 14), fill=sub)

    L, LV, R, RV = 210, 440, 1030, 1220
    rows = [600, 690, 770, 850, 930]
    cap(L, rows[0], "Ürün Adı", "Product Name")
    cap(L, rows[1], "Üretim Lotu", "Production Lot")
    cap(L, rows[2], "Tarih", "Date")
    cap(L, rows[3], "Net (kg)", "Net weight")
    cap(L, rows[4], "Ürün Üreticisi", "Manufacturer")
    nf = 52
    while nf > 30 and d.textlength(name, font=font("mont700", nf)) > R - LV - 40:
        nf -= 1
    d.text((LV, rows[0] + 22), name, font=font("mont700", nf), fill=(46, 96, 172), anchor="lm")
    d.text((LV, rows[3] + 18), f"{fmt_kg(kg)}kg", font=font("mont600", 30), fill=ink, anchor="lm")
    d.text((LV, rows[4] + 18), "TEL: +99899 780-56-78", font=font("mont600", 28), fill=ink, anchor="lm")
    br = kg + max(1, round(kg * 0.04))
    cap(R, rows[0], "BR (KG)", "Gross weight")
    d.text((RV, rows[0] + 22), f"{fmt_kg(br)} kg", font=font("mont600", 30), fill=ink, anchor="lm")
    cap(R, rows[1], "Uyarı Kelimesi (SEA)", "Signal Word")
    cap(R, rows[2], "Tehlikeli Bileşenler", "Hazardous Components")
    cap(R, rows[3], "Zararlılık İfadeleri", "Hazard Statements")
    gf = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
    for i, g in enumerate(["✔", "⚠", "♻", "☣", "✖", "!"]):
        x, y = 1210 + i * 78, 912
        d.ellipse((x, y, x + 54, y + 54), outline=(150, 40, 40), width=4, fill=(255, 255, 255))
        d.text((x + 27, y + 27), g, font=gf, fill=(150, 40, 40), anchor="mm")
    d.rectangle((0, 0, DW - 1, DH - 1), outline=(225, 225, 222), width=3)
    return im.convert("RGB")


TEMPLATE = os.path.join(HERE, "label_template.png")  # настоящая этикетка Raicon от владельца
BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
TPL = None


def template_label(name, kg):
    """Этикетка строго по шаблону владельца: меняем только название, вес нетто и брутто."""
    global TPL
    if TPL is None:
        import numpy as np

        a = np.array(Image.open(TEMPLATE).convert("RGB")).astype(int)
        beige = (abs(a - np.array([248, 244, 241])).max(axis=2) <= 6)
        a[beige] = 255  # фон вокруг этикетки -> белая бумага
        TPL = Image.fromarray(a.astype(np.uint8)).crop((0, 0, 1255, 905))
    im = TPL.copy()
    d = ImageDraw.Draw(im)
    for box in [(228, 498, 648, 550), (758, 498, 900, 550), (228, 582, 600, 628), (228, 658, 600, 706), (236, 736, 600, 782)]:
        d.rectangle(box, fill=(255, 255, 255))
    size = 31
    while size > 16 and d.textlength(name, font=ImageFont.truetype(BOLD, size)) > 405:
        size -= 1
    d.text((235, 523), name, font=ImageFont.truetype(BOLD, size), fill=(0, 0, 0), anchor="lm")
    br = kg + max(1, round(kg * 0.04))
    d.text((768, 523), f"{br:.2f}", font=ImageFont.truetype(BOLD, 31), fill=(0, 0, 0), anchor="lm")
    d.text((248, 758), f"{kg:.2f}", font=ImageFont.truetype(BOLD, 31), fill=(0, 0, 0), anchor="lm")
    return im


def pigment_label(name, kg):
    """Пигменты: простая белая наклейка без бренда, как на фото со склада: название, вес, лот."""
    W2, H2 = 1400, 800
    im = Image.new("RGB", (W2, H2), (250, 250, 248))
    d = ImageDraw.Draw(im)
    short = name.replace("PIGMENT ", "")
    size = 130
    while size > 60 and d.textlength(short, font=ImageFont.truetype(BOLD, size)) > W2 - 160:
        size -= 2
    d.text((W2 / 2, 190), short, font=ImageFont.truetype(BOLD, size), fill=(10, 10, 10), anchor="mm")
    f = ImageFont.truetype(BOLD, 52)
    gross = f"{kg * 1.0567:.1f}".replace(".", ",")
    d.text((140, 420), "NET / GROSS WEIGHT :", font=f, fill=(10, 10, 10), anchor="lm")
    d.text((800, 420), f"{fmt_kg(kg)} / {gross} KG", font=f, fill=(10, 10, 10), anchor="lm")
    d.text((140, 540), "LOT NO :", font=f, fill=(10, 10, 10), anchor="lm")
    d.text((140, 660), "PROD. / EXP. DATE :", font=f, fill=(10, 10, 10), anchor="lm")
    return im


def ghs(d, cx, cy, size, kind):
    """Знак GHS: красный ромб, внутри символ."""
    h = size / 2
    d.polygon([(cx, cy - h), (cx + h, cy), (cx, cy + h), (cx - h, cy)], fill=(255, 255, 255), outline=(220, 20, 20), width=max(3, size // 14))
    k = size / 100
    if kind == "flame":
        d.polygon([(cx - 14 * k, cy + 18 * k), (cx - 18 * k, cy - 2 * k), (cx - 6 * k, cy - 22 * k), (cx - 2 * k, cy - 8 * k),
                   (cx + 6 * k, cy - 28 * k), (cx + 16 * k, cy - 4 * k), (cx + 14 * k, cy + 18 * k)], fill=(0, 0, 0))
        d.rectangle((cx - 22 * k, cy + 20 * k, cx + 22 * k, cy + 26 * k), fill=(0, 0, 0))
    elif kind == "excl":
        d.rectangle((cx - 5 * k, cy - 26 * k, cx + 5 * k, cy + 8 * k), fill=(0, 0, 0))
        d.ellipse((cx - 6 * k, cy + 13 * k, cx + 6 * k, cy + 25 * k), fill=(0, 0, 0))
    elif kind == "corr":
        d.rectangle((cx - 22 * k, cy + 10 * k, cx + 22 * k, cy + 22 * k), fill=(0, 0, 0))
        d.polygon([(cx - 18 * k, cy - 24 * k), (cx - 8 * k, cy - 24 * k), (cx - 12 * k, cy + 4 * k)], fill=(0, 0, 0))
        d.polygon([(cx + 6 * k, cy - 24 * k), (cx + 16 * k, cy - 24 * k), (cx + 12 * k, cy + 4 * k)], fill=(0, 0, 0))


def hydro_label(name, kg):
    """Гидросульфит: заводская белая этикетка с маркировкой опасности, как на фото бочки."""
    W2, H2 = 1400, 1000
    im = Image.new("RGB", (W2, H2), (250, 250, 247))
    d = ImageDraw.Draw(im)
    reg = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
    bold = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
    sans = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
    d.rectangle((50, 40, W2 - 50, H2 - 40), outline=(40, 40, 40), width=3)
    d.text((110, 110), "Sodium Hydrosulphite", font=ImageFont.truetype(bold, 64), fill=(20, 20, 20), anchor="lm")
    d.text((820, 95), "Component(s):", font=ImageFont.truetype(bold, 30), fill=(20, 20, 20), anchor="lm")
    d.text((820, 135), "Sodium hydrosulphite 88% min", font=ImageFont.truetype(reg, 28), fill=(20, 20, 20), anchor="lm")
    d.rectangle((110, 175, 290, 245), fill=(20, 20, 20))
    d.text((200, 210), "Danger", font=ImageFont.truetype(bold, 44), fill=(255, 255, 255), anchor="mm")
    for i, k in enumerate(["flame", "corr", "excl"]):
        ghs(d, 380 + i * 150, 215, 130, k)
    d.text((820, 190), "UN No.: 1384", font=ImageFont.truetype(bold, 30), fill=(20, 20, 20), anchor="lm")
    d.text((820, 230), "UN Shipping Name:", font=ImageFont.truetype(bold, 30), fill=(20, 20, 20), anchor="lm")
    d.text((820, 268), "SODIUM HYDROSULPHITE", font=ImageFont.truetype(reg, 28), fill=(20, 20, 20), anchor="lm")
    d.line((50, 300, W2 - 50, 300), fill=(40, 40, 40), width=2)
    d.text((110, 335), "Self-heating; may catch fire. Harmful if swallowed. Causes serious eye damage.",
           font=ImageFont.truetype(bold, 30), fill=(20, 20, 20), anchor="lm")
    small = ImageFont.truetype(sans, 21)
    lines = [
        ("[Prevention]", True), ("Keep cool. Protect from sunlight. Keep container tightly closed and dry.", False),
        ("Do not eat, drink or smoke when using this product. Wear protective gloves and eye protection.", False),
        ("[Response]", True), ("IF SWALLOWED: rinse mouth. Get medical help.", False),
        ("IF IN EYES: rinse cautiously with water for several minutes. Remove contact lenses, if present.", False),
        ("IF ON SKIN: wash with plenty of water. Take off contaminated clothing and wash it before reuse.", False),
        ("[Storage]", True), ("Store in a dry, cool, well-ventilated place. Keep away from water and acids.", False),
        ("Maintain air gap between stacks or pallets.", False),
        ("[Disposal]", True), ("Dispose of contents/container in accordance with local regulations.", False),
    ]
    y = 385
    for t, b in lines:
        d.text((110, y), t, font=ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 22) if b else small, fill=(30, 30, 30))
        y += 34
    d.line((50, 810, W2 - 50, 810), fill=(40, 40, 40), width=2)
    d.text((W2 / 2, 850), "Please refer to Safety Data Sheet (SDS)", font=ImageFont.truetype(bold, 32), fill=(20, 20, 20), anchor="mm")
    d.text((110, 905), f"Net weight: {fmt_kg(kg)} kg", font=ImageFont.truetype(bold, 30), fill=(20, 20, 20), anchor="lm")
    d.text((W2 - 110, 905), "Made in China", font=ImageFont.truetype(bold, 30), fill=(20, 20, 20), anchor="rm")
    return im


def hydro_decal():
    """Наклейка на боку: синяя надпись, знак класса 4.2 и «KEEP DRY» (прозрачный фон)."""
    W2, H2 = 1200, 900
    im = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = (12, 50, 120, 255)
    f = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf", 58)
    for i, t in enumerate(["SODIUM HYDROSULPHITE 88%MIN", "N.W.: 50KG", "UN NO.: 1384", "MADE IN CHINA", "FOR INDUSTRIAL USE ONLY"]):
        d.text((40, 40 + i * 72), t, font=f, fill=ink)
    cx, cy, h = 860, 650, 210
    d.polygon([(cx, cy - h), (cx + h, cy), (cx, cy + h), (cx - h, cy)], fill=(255, 255, 255, 255))
    d.polygon([(cx - h, cy), (cx + h, cy), (cx, cy + h)], fill=(220, 40, 40, 255))
    d.polygon([(cx, cy - h + 12), (cx + h - 12, cy), (cx, cy + h - 12), (cx - h + 12, cy)], outline=(0, 0, 0, 255), width=5)
    k = 2.2
    d.polygon([(cx - 14 * k, cy - 20 * k), (cx - 18 * k, cy - 40 * k), (cx - 6 * k, cy - 60 * k), (cx - 2 * k, cy - 46 * k),
               (cx + 6 * k, cy - 66 * k), (cx + 16 * k, cy - 42 * k), (cx + 14 * k, cy - 20 * k)], fill=(0, 0, 0, 255))
    d.rectangle((250, 470, 470, 690), outline=ink, width=8)
    d.arc((285, 500, 435, 620), 180, 360, fill=ink, width=10)
    d.line((360, 560, 360, 640), fill=ink, width=8)
    d.text((360, 760), "KEEP DRY", font=ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 54), fill=ink, anchor="mm")
    return im


FT = "/usr/share/fonts/truetype"
YILDIZ_PLAIN = {"WHITE TBM", "PIGMENT BLACK PBT"}


def condensed_text(text, font, fill, sx=0.78):
    """Текст, сжатый по ширине (как узкий жирный шрифт на этикетке)."""
    w = int(font.getlength(text)) + 10
    a, b = font.getmetrics()
    t = Image.new("RGBA", (w, a + b + 6), (0, 0, 0, 0))
    ImageDraw.Draw(t).text((0, 0), text, font=font, fill=fill)
    return t.resize((int(w * sx), t.height), Image.LANCZOS)


def yildiz_plain(name, kg):
    """Простая чёрно-белая наклейка Yildiz Chemicals, как на бочке WHITE TBM."""
    W2, H2 = 1400, 600
    im = Image.new("RGBA", (W2, H2), (250, 250, 248, 255))
    d = ImageDraw.Draw(im)
    t = condensed_text("YILDIZ CHEMICALS", ImageFont.truetype(f"{FT}/crosextra/Carlito-Bold.ttf", 150), (15, 15, 15, 255), 0.82)
    if t.width > W2 - 80:
        t = t.resize((W2 - 80, t.height), Image.LANCZOS)
    im.alpha_composite(t, ((W2 - t.width) // 2, 20))
    nf = 120
    fo = lambda n: ImageFont.truetype(f"{FT}/freefont/FreeSansBoldOblique.ttf", n)
    while nf > 50 and d.textlength(name, font=fo(nf)) > W2 - 200:
        nf -= 2
    d.text((W2 / 2, 260), name, font=fo(nf), fill=(15, 15, 15), anchor="mm")
    # перчатки
    d.rectangle((70, 380, 200, 510), outline=(20, 20, 20), width=4)
    for i in range(4):
        d.rounded_rectangle((95 + i * 22, 398, 111 + i * 22, 460), 7, outline=(20, 20, 20), width=3)
    d.rounded_rectangle((92, 440, 180, 495), 14, outline=(20, 20, 20), width=3)
    d.text((135, 530), "Koruyucu eldiven", font=ImageFont.truetype(f"{FT}/freefont/FreeSans.ttf", 15), fill=(60, 60, 60), anchor="mm")
    # беречь от солнца
    cx, cy = 300, 445
    for a in range(0, 180, 30):
        import math as _m
        d.line((cx + 30 * _m.cos(_m.radians(180 + a)), cy - 10 + 30 * _m.sin(_m.radians(180 + a)),
                cx + 60 * _m.cos(_m.radians(180 + a)), cy - 10 + 60 * _m.sin(_m.radians(180 + a))), fill=(20, 20, 20), width=4)
    d.line((cx - 30, cy + 10, cx + 30, cy + 10), fill=(20, 20, 20), width=6)
    d.rectangle((cx - 18, cy + 40, cx + 18, cy + 60), fill=(20, 20, 20))
    d.text((cx, 530), "Güneşten koruyun", font=ImageFont.truetype(f"{FT}/freefont/FreeSans.ttf", 15), fill=(60, 60, 60), anchor="mm")
    # логотип и телефоны
    logo = Image.open(YILDIZ).convert("LA").convert("RGBA")
    lw = 170
    logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
    im.alpha_composite(logo, (500, 345))
    ff = ImageFont.truetype(f"{FT}/freefont/FreeSans.ttf", 34)
    d.text((470, 470), "TEL: +99899 780-56-78", font=ff, fill=(15, 15, 15), anchor="lm")
    d.text((540, 525), "+99895 833-55-77", font=ff, fill=(15, 15, 15), anchor="lm")
    fi = ImageFont.truetype(f"{FT}/freefont/FreeSansOblique.ttf", 32)
    for i, tline in enumerate(["PROD DATE:", "EXP DATE:", f"NETTO kg: {fmt_kg(kg)}", "Made in Turkey"]):
        d.text((960 + (10 if i > 1 else 0), 385 + i * 48), tline, font=fi, fill=(15, 15, 15), anchor="lm")
    d.rectangle((0, 0, W2 - 1, H2 - 1), outline=(200, 200, 200), width=3)
    return im.convert("RGB")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    only = set(sys.argv[1:])
    for name, cat, purp, packs, codes, color, shade in spec.ITEMS:
        if only and name not in only:
            continue
        kg = packs[0][1]
        ru, uz, tr = spec.PURPOSE[purp]
        if name in YILDIZ_PLAIN:
            im = yildiz_plain(name.replace("PIGMENT ", ""), kg)
        elif purp == "hydro":
            im = hydro_label(name, kg)
            hydro_decal().save(f"{OUT}/hydro-decal.png")
        elif purp == "pigment":
            im = pigment_label(name, kg)
        elif packs[0][0] in ("drum", "can"):
            im = template_label(name, kg)
        elif packs[0][0] == "box" and cat != "lycra":
            im = raicon(name, kg)  # красители в коробках: как у RAIZOL
        else:
            im = raicon_chem(name, tr, kg)
        im.save(f"{OUT}/{spec.slug(name)}.png")
    print("ok")
