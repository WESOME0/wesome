"""Тара для химии: бочка, канистра, мешок, коробка. Запуск:
python containers.py <out_dir> <items.json> [samples]
items: [{"file", "label", "pack": "drum|can|bag|box", "kg"}]
"""
import json
import math
import sys

import os

import bpy

OUT, ITEMS = sys.argv[1], json.load(open(sys.argv[2]))
SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 48

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_adaptive_sampling = True
scene.cycles.use_denoising = True
scene.render.resolution_x = scene.render.resolution_y = 1000
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "Khronos PBR Neutral"
scene.view_settings.look = "None"
scene.view_settings.exposure = -0.45
coll = bpy.context.collection


def mat(name, color=None, rough=0.5, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    if color:
        b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    return m, m.node_tree.nodes, m.node_tree.links, b


def bump(m, n, l, b, kind="noise", scale=60, strength=0.05):
    t = n.new("ShaderNodeTexNoise" if kind == "noise" else "ShaderNodeTexWave")
    t.inputs["Scale"].default_value = scale
    bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength
    l.new(t.outputs["Fac"], bp.inputs["Height"]); l.new(bp.outputs["Normal"], b.inputs["Normal"])


# --- материалы ---
blue, n, l, b = mat("BlueHDPE", (0.005, 0.026, 0.24, 1), 0.42, 0.15)
bump(blue, n, l, b, scale=30, strength=0.02)
white, n, l, b = mat("WhiteHDPE", (0.78, 0.79, 0.78, 1), 0.38, 0.1)
b.inputs["Subsurface Weight"].default_value = 0.15
bump(white, n, l, b, scale=30, strength=0.02)
capm, *_ = mat("Cap", (0.02, 0.09, 0.4, 1), 0.4)
orange, *_ = mat("Orange", (0.85, 0.16, 0.02, 1), 0.45)
dark, *_ = mat("Dark", (0.015, 0.015, 0.017, 1), 0.75)
purple, *_ = mat("Purple", (0.18, 0.04, 0.4, 1), 0.4)
steel, *_ = mat("Steel", (0.62, 0.63, 0.65, 1), 0.3)
steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
bandm, *_ = mat("Band", (0.03, 0.32, 0.55, 1), 0.6)
strap, *_ = mat("Strap", (0.85, 0.85, 0.83, 1), 0.35)

sack, n, l, b = mat("Sack", (0.62, 0.62, 0.6, 1), 0.75)
b.inputs["Sheen Weight"].default_value = 0.3
w1 = n.new("ShaderNodeTexWave"); w1.inputs["Scale"].default_value = 90; w1.bands_direction = "X"
w2 = n.new("ShaderNodeTexWave"); w2.inputs["Scale"].default_value = 90; w2.bands_direction = "Y"
mx = n.new("ShaderNodeMath"); mx.operation = "MULTIPLY"
l.new(w1.outputs["Fac"], mx.inputs[0]); l.new(w2.outputs["Fac"], mx.inputs[1])
bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35
l.new(mx.outputs[0], bp.inputs["Height"]); l.new(bp.outputs["Normal"], b.inputs["Normal"])

card, n, l, b = mat("Card", None, 0.82)
nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9; nz.inputs["Detail"].default_value = 8
rp = n.new("ShaderNodeValToRGB")
rp.color_ramp.elements[0].color = (0.30, 0.17, 0.065, 1); rp.color_ramp.elements[1].color = (0.40, 0.25, 0.11, 1)
l.new(nz.outputs["Fac"], rp.inputs[0]); l.new(rp.outputs["Color"], b.inputs["Base Color"])
gap, *_ = mat("Gap", (0.05, 0.03, 0.01, 1), 0.9)

label, n, l, b = mat("Label", None, 0.45)
LIMG = n.new("ShaderNodeTexImage")
l.new(LIMG.outputs["Color"], b.inputs["Base Color"])
bump(label, n, l, b, scale=40, strength=0.03)


def smooth(o):
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def bevel(o, w, seg=4):
    m = o.modifiers.new("b", "BEVEL"); m.width = w; m.segments = seg
    o.modifiers.new("wn", "WEIGHTED_NORMAL")
    return o


def box(sx, sy, sz, loc, m, bw=0.0, seg=4, name="box"):
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz), (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    o = bpy.data.objects.new(name, me); o.location = loc; coll.objects.link(o)
    o.data.materials.append(m)
    if bw:
        bevel(o, bw, seg)
    return smooth(o)


def cyl(r, h, loc, m, verts=96, bw=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=verts, rotation=rot)
    o = bpy.context.object; o.data.materials.append(m)
    if bw:
        bevel(o, bw, 3)
    return smooth(o)


def torus(R, r, z, m):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=(0, 0, z), major_segments=128, minor_segments=16)
    o = bpy.context.object; o.data.materials.append(m)
    return smooth(o)


def curved_label(r, z, width, ang_center=-math.pi / 2, rfun=None, aspect=1.387):
    """Этикетка, обёрнутая по цилиндру радиуса r (центр смотрит в -Y)."""
    h = width / aspect
    span = width / r
    nu, nv = 40, (12 if rfun else 2)
    verts, faces, uvs = [], [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            a = ang_center - span / 2 + span * i / nu
            zz = z - h / 2 + h * j / nv
            rr = rfun(zz) if rfun else r
            verts.append((math.cos(a) * rr, math.sin(a) * rr, zz))
    for j in range(nv):
        for i in range(nu):
            k = j * (nu + 1) + i
            faces.append((k, k + 1, k + nu + 2, k + nu + 1))
    me = bpy.data.meshes.new("lab"); me.from_pydata(verts, [], faces); me.update()
    uv = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            i, j = vi % (nu + 1), vi // (nu + 1)
            uv.data[li].uv = (1 - i / nu, j / nv) if False else (i / nu, j / nv)
    o = bpy.data.objects.new("lab", me); coll.objects.link(o); o.data.materials.append(label)
    return smooth(o)


def flat_label(width, loc, aspect=1.387):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object; o.scale = (width, width / aspect, 1); o.data.materials.append(label)
    return o


GROUPS = {}


def group(name, objs):
    GROUPS[name] = objs


# ---------- Бочка (синяя, с двумя обручами) ----------
def lathe(profile, m, segs=128):
    """Тело вращения по профилю [(r, z)]."""
    verts, faces = [], []
    n = len(profile)
    for i in range(segs):
        a = math.tau * i / segs
        for r, z in profile:
            verts.append((math.cos(a) * r, math.sin(a) * r, z))
    for i in range(segs):
        i2 = (i + 1) % segs
        for j in range(n - 1):
            faces.append((i * n + j, i2 * n + j, i2 * n + j + 1, i * n + j + 1))
    verts.append((0, 0, profile[0][1])); verts.append((0, 0, profile[-1][1]))
    b0, b1 = len(verts) - 2, len(verts) - 1
    for i in range(segs):
        i2 = (i + 1) % segs
        faces.append((i2 * n, i * n, b0))
        faces.append((i * n + n - 1, i2 * n + n - 1, b1))
    me = bpy.data.meshes.new("lathe"); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new("lathe", me); coll.objects.link(o); o.data.materials.append(m)
    return smooth(o)


DRUM_R, DRUM_H = 0.30, 0.90
DRUM_TOP, DRUM_BOT = 0.245, 0.235


def drum_r(z):
    """Пузатая бочка 120 л: узкий верх и низ, широкая середина (как на фото RAICON CRK)."""
    t = min(max(z / DRUM_H, 0), 1)
    end = DRUM_BOT + (DRUM_TOP - DRUM_BOT) * t
    return end + (DRUM_R - (DRUM_TOP + DRUM_BOT) / 2) * math.sin(math.pi * t) ** 0.75


def build_drum():
    prof = [(DRUM_BOT - 0.03, 0.0), (DRUM_BOT - 0.008, 0.006)]
    prof += [(drum_r(DRUM_H * k / 60), DRUM_H * k / 60) for k in range(1, 60)]
    prof += [(DRUM_TOP - 0.004, DRUM_H - 0.003)]
    objs = [lathe(prof, blue)]
    T = DRUM_TOP
    # широкая чёрная крышка с толстым бортом
    objs.append(cyl(T + 0.024, 0.06, (0, 0, DRUM_H + 0.028), dark, bw=0.018))
    objs.append(torus(T + 0.004, 0.012, DRUM_H + 0.058, dark))
    objs.append(cyl(T - 0.01, 0.012, (0, 0, DRUM_H + 0.053), dark, bw=0.004))
    # оцинкованный обруч под крышкой и рычаг замка
    objs.append(cyl(T + 0.03, 0.038, (0, 0, DRUM_H + 0.004), steel, bw=0.006))
    objs.append(box(0.11, 0.014, 0.032, (0.085, -(T + 0.04), DRUM_H + 0.004), steel, 0.005))
    objs.append(box(0.03, 0.022, 0.034, (0.035, -(T + 0.036), DRUM_H + 0.004), steel, 0.005))
    zc = 0.52 * DRUM_H
    lab = curved_label(drum_r(zc) + 0.003, zc, 0.36, rfun=lambda z: drum_r(z) + 0.003)
    wide = curved_label(drum_r(zc) + 0.003, zc, 0.38, rfun=lambda z: drum_r(z) + 0.003, aspect=2.333)
    DRUM_LABELS[:] = [lab, wide]
    objs += [lab, wide]
    return objs


DRUM_LABELS = []


# ---------- Канистра (белая, ручка сверху) ----------
def build_can():
    W, Dp, Hh = 0.32, 0.24, 0.42
    objs = [box(W, Dp, Hh, (0, 0, Hh / 2), blue, 0.045, 6)]
    # сверху углубление вниз, ручка лежит внутри него (как на фото)
    hx = -0.035
    body = objs[0]
    cut = box(0.20, 0.10, 0.12, (hx, 0, Hh + 0.005), blue, 0.03, 6)
    cut.hide_render = True; cut.hide_viewport = True
    bo = body.modifiers.new("cut", "BOOLEAN"); bo.object = cut; bo.operation = "DIFFERENCE"; bo.solver = "EXACT"
    body.modifiers.move(len(body.modifiers) - 1, len(body.modifiers) - 2)  # после фаски, до weighted normal
    objs.append(box(0.21, 0.042, 0.032, (hx, 0, Hh - 0.02), blue, 0.014, 6))   # ручка поперёк углубления
    # большая оранжевая крышка с юбкой и рифлением
    cx, cy = 0.118, 0.0
    zc0 = Hh - 0.002
    objs.append(cyl(0.039, 0.008, (cx, cy, zc0 + 0.004), orange, verts=64, bw=0.003))
    objs.append(cyl(0.033, 0.036, (cx, cy, zc0 + 0.026), orange, verts=64, bw=0.005))
    for k in range(24):
        a_ = math.tau * k / 24
        rib = box(0.0035, 0.005, 0.026, (cx + math.cos(a_) * 0.0335, cy + math.sin(a_) * 0.0335, zc0 + 0.024), orange, 0.0012, 2)
        rib.rotation_euler = (0, 0, a_)
        objs.append(rib)
    objs.append(flat_label(0.28, (0, -Dp / 2 - 0.0015, Hh * 0.45)))
    return objs


# ---------- Мешок 25 кг (полипропилен): «подушка», выпуклая спереди и сзади ----------
BAG_W, BAG_H, BAG_T = 0.5, 0.78, 0.085


def bulge(x, z):
    u, v = 2 * x / BAG_W, 2 * (z - BAG_H / 2) / BAG_H
    return BAG_T * max(0.0, 1 - u ** 4) ** 0.6 * max(0.0, 1 - v ** 6) ** 0.5


def build_bag():
    nu, nv = 48, 64
    verts, faces = [], []
    for side in (-1, 1):
        for j in range(nv + 1):
            for i in range(nu + 1):
                x = -BAG_W / 2 + BAG_W * i / nu
                z = BAG_H * j / nv
                verts.append((x, side * (bulge(x, z) + 0.004), z))
    off = (nu + 1) * (nv + 1)
    for side_i in range(2):
        base = side_i * off
        for j in range(nv):
            for i in range(nu):
                k = base + j * (nu + 1) + i
                f = (k, k + 1, k + nu + 2, k + nu + 1)
                faces.append(f if side_i == 1 else f[::-1])
    # шов по краю: соединяем перед и зад
    ring = [(i, 0) for i in range(nu + 1)] + [(nu, j) for j in range(1, nv + 1)] + [(i, nv) for i in range(nu - 1, -1, -1)] + [(0, j) for j in range(nv - 1, 0, -1)]
    for a, b2 in zip(ring, ring[1:] + ring[:1]):
        ka, kb = a[1] * (nu + 1) + a[0], b2[1] * (nu + 1) + b2[0]
        faces.append((ka, kb, kb + off, ka + off))
    me = bpy.data.meshes.new("bag"); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new("bag", me); coll.objects.link(o); o.data.materials.append(sack)
    tex = bpy.data.textures.new("wr", "CLOUDS"); tex.noise_scale = 0.1
    dis = o.modifiers.new("d", "DISPLACE"); dis.texture = tex; dis.strength = 0.012
    smooth(o)
    # этикетка, повторяющая выпуклость передней стороны
    lw, lh = 0.4, 0.4 / 1.4
    zc = BAG_H * 0.5
    nu2, nv2 = 30, 20
    lv, lf = [], []
    for j in range(nv2 + 1):
        for i in range(nu2 + 1):
            x = -lw / 2 + lw * i / nu2
            z = zc - lh / 2 + lh * j / nv2
            lv.append((x, -(bulge(x, z) + 0.004) - 0.004, z))
    for j in range(nv2):
        for i in range(nu2):
            k = j * (nu2 + 1) + i
            lf.append((k, k + 1, k + nu2 + 2, k + nu2 + 1))
    lme = bpy.data.meshes.new("baglab"); lme.from_pydata(lv, [], lf); lme.update()
    uv = lme.uv_layers.new()
    for poly in lme.polygons:
        for li in poly.loop_indices:
            vi = lme.loops[li].vertex_index
            uv.data[li].uv = ((vi % (nu2 + 1)) / nu2, (vi // (nu2 + 1)) / nv2)
    lab = bpy.data.objects.new("baglab", lme); coll.objects.link(lab); lab.data.materials.append(label)
    smooth(lab)
    seam1 = box(BAG_W + 0.01, 0.012, 0.022, (0, 0, BAG_H - 0.004), sack, 0.005)
    seam2 = box(BAG_W + 0.01, 0.012, 0.022, (0, 0, 0.011), sack, 0.005)
    return [o, lab, seam1, seam2]


# ---------- Коробка (картон) ----------
def build_box():
    BW, BD, BH = 0.42, 0.32, 0.38
    objs = [box(BW, BD, BH, (0, 0, BH / 2), card, 0.006)]
    objs.append(box(BW + 0.002, 0.004, 0.002, (0, 0, BH + 0.0005), gap))
    objs.append(flat_label(0.28, (0, -BD / 2 - 0.0012, 0.215), 1.4))
    return objs


def build_box_extras():
    BW, BD, BH = 0.42, 0.32, 0.38
    objs = [box(BW + 0.003, BD + 0.003, 0.045, (0, 0, 0.03), bandm, 0.004)]          # синяя полоса внизу
    for x in (-0.185, 0.185):
        objs.append(box(0.018, BD + 0.006, BH + 0.004, (x, 0, BH / 2), strap, 0.002))  # белая обвязка
    return objs


blackm, *_ = mat("BlackMetal", (0.008, 0.008, 0.01, 1), 0.22, 0.5)
blackm.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.4
lidm, *_ = mat("LidGrey", (0.22, 0.225, 0.23, 1), 0.5)
lidm.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.8


def build_pail():
    """Металлическое ведро-бочка 25 кг (DEKLORIN): низкое, чёрное, серая крышка с завальцованным краем и обручем."""
    R, H = 0.2, 0.37
    objs = [cyl(R, H, (0, 0, H / 2), blackm, verts=128, bw=0.008)]
    objs.append(torus(R + 0.002, 0.008, 0.01, blackm))                       # нижний завальцованный край
    objs.append(torus(R - 0.001, 0.004, H * 0.62, blackm))                    # рёбра жёсткости
    objs.append(torus(R - 0.001, 0.004, H * 0.66, blackm))
    objs.append(cyl(R + 0.014, 0.022, (0, 0, H + 0.006), lidm, verts=128, bw=0.008))   # крышка
    objs.append(torus(R + 0.014, 0.011, H + 0.004, lidm))                    # завальцованный край крышки
    objs.append(cyl(R - 0.06, 0.004, (0, 0, H + 0.018), lidm, verts=96, bw=0.002))     # выпуклость на крышке
    objs.append(cyl(R + 0.022, 0.026, (0, 0, H - 0.012), steel, verts=128, bw=0.004))   # обруч
    objs.append(box(0.06, 0.016, 0.03, (0.07, -(R + 0.03), H - 0.012), steel, 0.004))  # замок
    zc = H * 0.4
    objs.append(curved_label(R + 0.003, zc, 0.3))
    return objs


PD_R, PD_H, PD_TOP, PD_BOT = 0.2, 0.56, 0.162, 0.158


def pd_r(z):
    t = min(max(z / PD_H, 0), 1)
    end = PD_BOT + (PD_TOP - PD_BOT) * t
    return end + (PD_R - (PD_TOP + PD_BOT) / 2) * math.sin(math.pi * t) ** 0.7


def build_pdrum():
    """Бочка 30 кг для пигментов (фото BLACK PBT): пузатая, с литыми ручками-нишами по бокам,
    чёрная винтовая крышка с широким рифлёным кольцом."""
    prof = [(PD_BOT - 0.025, 0.0), (PD_BOT - 0.006, 0.005)]
    prof += [(pd_r(PD_H * k / 60), PD_H * k / 60) for k in range(1, 60)]
    prof += [(PD_TOP - 0.004, PD_H - 0.003)]
    body = lathe(prof, blue)
    objs = [body]
    for a in (math.radians(-150), math.radians(30)):  # ниши-ручки по бокам
        zc = PD_H * 0.74
        rr = pd_r(zc) + 0.006
        cut = box(0.05, 0.11, 0.075, (math.cos(a) * rr, math.sin(a) * rr, zc), blue, 0.018, 4)
        cut.rotation_euler = (0, 0, a)
        cut.hide_render = True; cut.hide_viewport = True
        bo = body.modifiers.new("h", "BOOLEAN"); bo.object = cut; bo.operation = "DIFFERENCE"; bo.solver = "EXACT"
    T = PD_TOP
    objs.append(cyl(T + 0.028, 0.055, (0, 0, PD_H + 0.02), dark, verts=128, bw=0.01))      # рифлёное кольцо
    for k in range(72):
        a = math.tau * k / 72
        rib = box(0.008, 0.012, 0.05, (math.cos(a) * (T + 0.03), math.sin(a) * (T + 0.03), PD_H + 0.02), dark, 0.003, 2)
        rib.rotation_euler = (0, 0, a)
        objs.append(rib)
    objs.append(cyl(T + 0.012, 0.012, (0, 0, PD_H + 0.05), dark, verts=128, bw=0.004))    # плоская крышка
    objs.append(cyl(T - 0.03, 0.006, (0, 0, PD_H + 0.055), dark, verts=96, bw=0.002))
    objs.append(box(0.016, 0.012, 0.02, (T * 0.7, -(T * 0.7 + 0.03), PD_H + 0.02), red_tab, 0.003))  # красная пломба
    zc = PD_H * 0.5
    lab = curved_label(pd_r(zc) + 0.003, zc, 0.28, rfun=lambda z: pd_r(z) + 0.003, aspect=1.75)
    wide = curved_label(pd_r(zc) + 0.003, zc, 0.30, rfun=lambda z: pd_r(z) + 0.003, aspect=2.333)
    PD_LABELS[:] = [lab, wide]
    objs += [lab, wide]
    return objs


PD_LABELS = []


skyblue, *_ = mat("SkyBlueSteel", (0.03, 0.30, 0.62, 1), 0.22, 0.6)
skyblue.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.3
decal = bpy.data.materials.new("Decal"); decal.use_nodes = True
_dn, _dl = decal.node_tree.nodes, decal.node_tree.links
_db = _dn["Principled BSDF"]; _db.inputs["Roughness"].default_value = 0.35
DIMG = _dn.new("ShaderNodeTexImage")
DIMG.image = bpy.data.images.load(HERE_LABELS + "/hydro-decal.png") if False else None
_dl.new(DIMG.outputs["Color"], _db.inputs["Base Color"]); _dl.new(DIMG.outputs["Alpha"], _db.inputs["Alpha"])
skylid, *_ = mat("SkyLid", (0.025, 0.24, 0.5, 1), 0.55)
SD_R, SD_H = 0.2, 0.44


def sd_r(z):
    """Стальная бочка гидросульфита: почти прямая, с кольцевыми рёбрами сверху и снизу."""
    t = z / SD_H
    r = SD_R * (1 - 0.03 * t)
    for z0, z1 in ((0.04, 0.30), (0.66, 0.92)):
        if z0 <= t <= z1:
            r += 0.005 * math.sin(math.pi * (t - z0) / ((z1 - z0) / 5)) ** 2
    return r


def build_sdrum():
    prof = [(SD_R - 0.02, 0.0), (SD_R - 0.004, 0.004)]
    prof += [(sd_r(SD_H * k / 160), SD_H * k / 160) for k in range(1, 160)]
    prof += [(sd_r(SD_H) - 0.003, SD_H)]
    objs = [lathe(prof, skyblue, 160)]
    T = sd_r(SD_H)
    objs.append(cyl(T + 0.006, 0.012, (0, 0, SD_H + 0.004), skylid, verts=160, bw=0.004))   # голубая крышка
    objs.append(torus(T + 0.009, 0.008, SD_H + 0.002, steel))                               # обруч
    objs.append(box(0.09, 0.016, 0.022, (0.09, -(T + 0.018), SD_H), steel, 0.004))          # рычаг
    objs.append(box(0.028, 0.012, 0.018, (0.14, -(T + 0.026), SD_H), red_tab, 0.003))       # красная пломба
    zc = SD_H * 0.48
    objs.append(curved_label(sd_r(zc) + 0.002, zc, 0.26, rfun=lambda z: sd_r(z) + 0.002, aspect=1.4))
    dec = curved_label(sd_r(zc) + 0.0015, zc, 0.18, ang_center=-math.pi / 2 - 1.15, rfun=lambda z: sd_r(z) + 0.0015, aspect=1.333)
    dec.data.materials[0] = decal
    objs.append(dec)
    return objs


red_tab, *_ = mat("RedTab", (0.6, 0.02, 0.02, 1), 0.4)
group("pdrum", build_pdrum())
group("sdrum", build_sdrum())
group("pail", build_pail())
group("drum", build_drum())
group("can", build_can())
group("bag", build_bag())
group("box", build_box())
EXTRAS = build_box_extras()

bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, 0))
bpy.context.object.is_shadow_catcher = True

target = bpy.data.objects.new("t", None); coll.objects.link(target)


def area(name, loc, size, power, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA"); ld.size = size; ld.energy = power; ld.color = color
    o = bpy.data.objects.new(name, ld); o.location = loc; coll.objects.link(o)
    c = o.constraints.new("TRACK_TO"); c.target = target; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    return o


LIGHTS = [
    area("key", (1.1, -1.4, 1.5), 1.2, 75, (1.0, 0.97, 0.93)),
    area("fill", (-1.5, -1.0, 0.8), 1.5, 28, (0.92, 0.96, 1.0)),
    area("top", (0, 0, 2.0), 1.5, 30),
    area("rim", (0.4, 1.4, 1.1), 1.0, 25),
]
world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.75, 0.77, 0.8, 1); bg.inputs[1].default_value = 0.25

cd = bpy.data.cameras.new("cam"); cd.lens = 60
cam = bpy.data.objects.new("cam", cd); coll.objects.link(cam); scene.camera = cam
ct = cam.constraints.new("TRACK_TO"); ct.target = target; ct.track_axis = "TRACK_NEGATIVE_Z"; ct.up_axis = "UP_Y"

# высота центра кадра и масштаб сцены для каждой тары
FRAME = {"sdrum": (0.22, 0.85), "pdrum": (0.3, 0.95), "pail": (0.19, 0.85), "drum": (0.45, 1.35), "can": (0.24, 0.75), "bag": (0.38, 1.05), "box": (0.18, 0.85)}
BASE = {"drum": None, "can": None, "bag": None, "box": None}


def size_for(pack, kg):
    """Масштаб тары по весу: бочки 50/120/150/250, канистры 30/60, мешки 1/25/50."""
    if pack == "drum":
        return {50: 0.72, 130: 1.02, 150: 1.05, 250: 1.25}.get(int(kg), 1.0)
    if pack == "can":
        return 1.22 if kg >= 50 else 1.0
    if pack == "bag":
        return 0.45 if kg <= 1 else (1.12 if kg >= 50 else 1.0)
    return 1.0


BB = blue.node_tree.nodes["Principled BSDF"]; DB = dark.node_tree.nodes["Principled BSDF"]
BLUE0 = tuple(BB.inputs["Base Color"].default_value); DARK0 = tuple(DB.inputs["Base Color"].default_value)
for it in ITEMS:
    black = bool(it.get("black"))  # чёрная бочка с серебристой крышкой (DEKLORIN)
    BB.inputs["Base Color"].default_value = (0.012, 0.012, 0.014, 1) if black else (tuple(it["body"]) if it.get("body") else BLUE0)
    DB.inputs["Base Color"].default_value = (0.62, 0.63, 0.65, 1) if black else DARK0
    DB.inputs["Metallic"].default_value = 1.0 if black else 0.0
    DB.inputs["Roughness"].default_value = 0.32 if black else 0.75
    LIMG.image = bpy.data.images.load(it["label"], check_existing=False)
    if it["pack"] == "sdrum":
        DIMG.image = bpy.data.images.load(os.path.join(os.path.dirname(it["label"]), "hydro-decal.png"), check_existing=True)
    for g, objs in GROUPS.items():
        for o in objs:
            o.hide_render = g != it["pack"]
    for o in EXTRAS:
        o.hide_render = not (it["pack"] == "box" and it.get("band"))
    for pk, labs in (("drum", DRUM_LABELS), ("pdrum", PD_LABELS)):
        if it["pack"] == pk:
            wide_lab = bool(it.get("wide_label"))
            labs[0].hide_render = wide_lab
            labs[1].hide_render = not wide_lab
    k = size_for(it["pack"], it["kg"])
    for o in GROUPS[it["pack"]]:
        if "base_scale" not in o:
            o["base_scale"] = list(o.scale); o["base_loc"] = list(o.location)
        o.scale = [s * k for s in o["base_scale"]]
        o.location = [c * k for c in o["base_loc"]]
    zc, dist = FRAME[it["pack"]]
    zc, dist = zc * k, dist * k
    target.location = (0.02 * k, 0, zc)
    cam.location = (-0.5 * dist, -1.35 * dist, zc + 0.55 * dist)
    for lo, base in zip(LIGHTS, [(1.1, -1.4, 1.5), (-1.5, -1.0, 0.8), (0, 0, 2.0), (0.4, 1.4, 1.1)]):
        lo.location = [c * max(k, 1) for c in base]
    scene.render.filepath = f"{OUT}/{it['file']}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", it["file"], flush=True)
