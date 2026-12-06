"""Печать для мешков P CONZ (плоские текстуры 1000x1200 = 0.5 x 0.6 м, прозрачный фон).

Китай: жёлтый бумажный мешок + белая наклейка (фото 121), текст повернут на 90° (читается снизу вверх).
Корея: крафт-мешок, синяя печать KG Chemical / POWERCON 100 (фото 122, 123).
Номер партии и даты — пустые (только подписи полей).
Все размеры ниже — в пикселях холста 1000x1200; рисуем с суперсэмплингом SS и уменьшаем в конце.
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = "/usr/share/fonts/truetype/liberation/"
CRX = "/usr/share/fonts/truetype/crosextra/"
INTER = "/usr/share/fonts/opentype/inter/"
KO = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
MANROPE = os.path.join(HERE, "fonts", "manrope-latin.woff2")  # геометрический гротеск ~ Avant Garde
W, H = 1000, 1200
SS = 3  # суперсэмплинг


def font(path, size, var=None):
    f = ImageFont.truetype(path, max(1, int(round(size))))
    if var:
        f.set_variation_by_name(var)
    return f


def render(segs, size):
    """segs: [(text, path, kw)] -> (L-маска, cap_top, baseline, ink_x0, ink_x1).
    kw: var, stroke, track (доп. межбуквенный интервал в em), italic (наклон), weight-полужирность через stroke."""
    parts = []
    for text, path, kw in segs:
        f = font(path, size, kw.get("var"))
        asc, desc = f.getmetrics()
        st = int(round(kw.get("stroke", 0) * size))
        tr = kw.get("track", 0) * size
        wid = int(sum(f.getlength(c) + tr for c in text) + 2 * st + size)
        m = Image.new("L", (wid, asc + desc + 2 * st + 4), 0)
        d = ImageDraw.Draw(m)
        x = st
        for c in text:
            d.text((x, asc + st + 2), c, font=f, fill=255, anchor="ls", stroke_width=st, stroke_fill=255)
            x += f.getlength(c) + tr
        it = kw.get("italic", 0)
        if it:  # наклон: верх вправо
            base = asc + st + 2
            m = m.transform((m.width + int(it * m.height), m.height), Image.AFFINE,
                            (1, it, -it * base, 0, 1, 0), Image.BICUBIC)
        cap = f.getbbox("H", anchor="ls")[1]
        parts.append((m, asc + st + 2, cap, x - tr + st))
    base = max(p[1] for p in parts)
    hgt = max(p[0].height - p[1] for p in parts) + base
    tot = int(sum(p[3] for p in parts)) + parts[-1][0].width
    out = Image.new("L", (tot, hgt), 0)
    x = 0
    for m, b, cap, adv in parts:
        out.paste(ImageChops.lighter(out.crop((int(x), base - b, int(x) + m.width, base - b + m.height)), m),
                  (int(x), base - b))
        x += adv
    bb = out.getbbox()
    cap_top = base + min(p[2] for p in parts)
    return out, cap_top, base, bb


def place(im, segs, x, top, cap, width=None, cond=1.0, align="l", ref="cap", fill=(0, 0, 0, 255), size=200, kx=None):
    """Рисует текст так, чтобы высота прописных (ref='cap') или всего чернильного блока (ref='ink')
    была равна cap, ширина — width (иначе пропорционально * cond). x/top — в пикселях холста."""
    m, cap_top, base, bb = render(segs, size)
    x0, y0, x1, y1 = bb
    if ref == "ink":
        cap_top, base = y0, y1
    sy = cap * SS / (base - cap_top)
    sx = (width * SS / (x1 - x0)) if width else (kx * SS if kx else sy * cond)
    m = m.crop((x0, y0, x1, y1))
    m = m.resize((max(1, round(m.width * sx)), max(1, round(m.height * sy))), Image.LANCZOS)
    px = x * SS - (m.width if align == "r" else m.width / 2 if align == "c" else 0)
    py = top * SS - (cap_top - y0) * sy
    px, py = int(round(px)), int(round(py))
    assert px >= 0 and py >= 0 and px + m.width <= im.width and py + m.height <= im.height, ("overflow", segs[0][0])
    layer = Image.new("RGBA", m.size, fill[:3] + (0,))
    layer.putalpha(m.point(lambda v: v * fill[3] // 255))
    im.alpha_composite(layer, (px, py))
    return px / SS, (px + m.width) / SS, sx / SS  # левый/правый край на холсте, масштаб


def S(t, path, **kw):
    return (t, path, kw)


def finish(im, name):
    im = im.resize((im.width // SS, im.height // SS), Image.LANCZOS)
    assert im.getbbox() and im.getbbox()[2] <= W and im.getbbox()[3] <= H
    im.save(os.path.join(HERE, name))
    return im


# ======================= Китай: белая наклейка =======================
# Кадр наклейки до поворота (строки идут вдоль длинной стороны): LW x LH.
LW, LH = 545, 330
lab = Image.new("RGBA", (LW * SS, LH * SS), (250, 250, 247, 255))
ink = (32, 34, 40, 255)
CB, CR = CRX + "Carlito-Bold.ttf", CRX + "Carlito-Regular.ttf"  # метрический аналог Calibri
L = 71  # левое поле (0.13 LW)
# высоты прописных: крупные 0.05 LH, мелкие 0.029 LH; базовые линии по фото 121
place(lab, [S("P CONZ", CB)], L, 49 - 18, 18, fill=ink)
place(lab, [S("45191", CB)], L, 78 - 18, 18, fill=ink)
yb = [117, 143, 169, 194, 218]
for s, y in zip(["Batch No.:", "Net Weight: 25 kgs", "Manufacture date:", "Expiration date:", "Made in China"], yb):
    place(lab, [S(s, CR)], L + 1, y - 9.3, 9.3, fill=ink)
place(lab, [S("LLC  RAICON  DYES  AND  CHEMICALS", CR)], 504, 288 - 9.5, 9.5, align="r", fill=ink)
lab = lab.rotate(90, expand=True)  # на мешке текст идёт снизу вверх
im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
cx, cy = 610, 532  # центр наклейки (правее середины, чуть выше центра)
im.alpha_composite(lab, (int((cx - LH / 2) * SS), int((cy - LW / 2) * SS)))
china = finish(im, "pconz-china-print.png")

# ======================= Корея: POWERCON 100 =======================
im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
b = (36, 126, 199, 240)  # синяя флексо-краска
LB, LR = LIB + "LiberationSans-Bold.ttf", LIB + "LiberationSans-Regular.ttf"
SER = LIB + "LiberationSerif-Regular.ttf"
IBKI, IXB = INTER + "Inter-BlackItalic.otf", INTER + "Inter-ExtraBold.otf"
FX0, FX1, T, B = 150, 850, 272, 601  # внешняя рамка
FW = FX1 - FX0


def fx(f):
    return FX0 + FW * f


def rect(x0, y0, x1, y1, w):
    d.rectangle((x0 * SS, y0 * SS, x1 * SS, y1 * SS), outline=b, width=int(w * SS))


def hline(x0, x1, y, w):
    d.rectangle((x0 * SS, (y - w / 2) * SS, x1 * SS, (y + w / 2) * SS), fill=b)


# --- шапка: логотип + KG Chemical Corp. + 케이지케미칼주식회사
kx0, kx1, ksc = place(im, [S("KG Chemical Corp.", MANROPE, var="SemiBold", track=0.03)],
                      fx(0.16), T - 105, 41, width=FW * 0.84, fill=b)
# логотип KG: залитая «стрелка-<» над буквой G
fK = font(MANROPE, 200, "SemiBold")
gx = kx0 + (fK.getlength("K") + 0.03 * 200) * ksc
gw = fK.getlength("G") * ksc
lw_, lh_ = 41, 62
lx, ly = gx + gw * 0.1, T - 105 - 5 - lh_
pts = [(0.94, 0), (0.94, 0.30), (0.47, 0.50), (1.0, 0.71), (1.0, 1.0), (0.05, 0.61), (0.0, 0.30)]
d.polygon([((lx + px * lw_) * SS, (ly + py * lh_) * SS) for px, py in pts], fill=b)
place(im, [S("케이지케미칼주식회사", KO, stroke=0.03, track=0.03)], fx(0.14), T - 53, 42, width=FW * 0.86,
      ref="ink", fill=b)

# --- двойная рамка
rect(FX0, T, FX1, B, 7)
rect(FX0 + 16, T + 16, FX1 - 16, B - 16, 3.5)
place(im, [S("SUPERPLASTICIZER", SER, stroke=0.012)], fx(0.155), T + 36, 36, width=FW * 0.71, fill=b)
hline(fx(0.135), fx(0.925), T + 86, 4.5)
place(im, [S("POWERCON 100", LB)], fx(0.505), T + 108, 62, width=FW * 0.82, align="c", fill=b)
hline(fx(0.11), fx(0.915), T + 224, 4.5)
place(im, [S("고성능 감수제", KO, stroke=0.028, track=0.06)], fx(0.22), T + 240, 42, width=FW * 0.46,
      ref="ink", fill=b)

# --- NET 25KG
place(im, [S("NET 25KG", LB)], fx(0.2), B + 31, 40, fill=b)

# --- блок компании и адресов (узкий жирный гротеск, подписи — чёрный курсив)
place(im, [S("KG CHEMICAL CORPORATION", IBKI)], fx(-0.03), B + 119, 25, width=FW * 0.48, fill=b)
place(im, [S("KG케미칼주식회사", KO, stroke=0.02, track=0.04)], fx(0.99), B + 117, 27, width=FW * 0.42,
      align="r", ref="ink", fill=b)
rows = [
    ("en", [S("HEAD OFFICE", IBKI), S(" : 322, Dangwol-ro, Onsan-eup, Ulju-gun, Ulsan Metropolitan City, Korea", IXB)]),
    ("ko", [S("본   사", KO, stroke=0.06), S(" : 울산광역시 울주군 온산읍 당월로 322", KO, stroke=0.03)]),
    ("en", [S("TEL", IBKI), S(" : 82-52-231-1805,   FAX : 82-52-231-1809", IXB)]),
    ("en", [S("SALES DEPARTMENT", IBKI), S(" : 322, Dangwol-ro, Onsan-eup, Ulju-gun, Ulsan Metropolitan City, Korea", IXB)]),
    ("ko", [S("영업부", KO, stroke=0.06), S(" : 울산광역시 울주군 온산읍 당월로 322", KO, stroke=0.03)]),
    ("en", [S("TEL", IBKI), S(" : 82-52-231-1791", IXB)]),
]
x0 = fx(-0.03)
full = FW * 1.03  # длинные строки адреса — на всю ширину рамки
# общий коэффициент сжатия латинских строк берём по строке HEAD OFFICE
_, _, sc_en = place(Image.new("RGBA", (W * SS * 2, 200 * SS)), rows[0][1], 0, 30, 21, width=full)
y = B + 160
for kind, segs in rows:
    if kind == "en":
        long_ = "Korea" in segs[-1][0]
        place(im, segs, x0, y, 21, width=full if long_ else None, kx=None if long_ else sc_en, fill=b)
    else:
        place(im, segs, x0 + 2, y - 2, 25, width=FW * 0.54, ref="ink", fill=b)
    y += 39

# --- MADE IN KOREA (разрядка)
place(im, [S("MADE IN KOREA", LR, stroke=0.018, track=0.08)], fx(0.09), B + 436, 38, width=FW * 0.6, fill=b)
korea = finish(im, "pconz-korea-print.png")

# ---------- превью на цветах мешков ----------
prev = Image.new("RGB", (W * 2 + 20, H), (255, 255, 255))
for i, (pr, col) in enumerate([(china, (222, 194, 112)), (korea, (196, 160, 112))]):
    bg = Image.new("RGBA", (W, H), col + (255,))
    bg.alpha_composite(pr)
    prev.paste(bg.convert("RGB"), (i * (W + 20), 0))
prev.save(os.path.join(HERE, "_prev.jpg"), quality=90)
print("ok")
