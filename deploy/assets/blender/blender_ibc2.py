"""Фотореалистичная IBC (1000 л) в Blender Cycles. Запуск: python blender_ibc.py <out_dir> <view>[,<view>...] [samples]"""
import math
import sys

import bpy
from mathutils import Vector

OUT = sys.argv[1]
VIEWS = sys.argv[2].split(",")
SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 96
import os
KIND = os.environ.get("IBC_KIND", "raicon")  # perox | raicon
LABEL2 = os.environ.get("LABEL2", "")
LABEL = os.environ.get("LABEL", "/tmp/claude-0/-home-user-wesome/65b0caed-3443-5fd0-b712-11ca0beae862/scratchpad/ibc3d/label.png")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- Рендер ----------
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_adaptive_sampling = True
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8
scene.render.resolution_x = scene.render.resolution_y = 1000
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.35
except Exception:
    pass

# ---------- Материалы ----------
def principled(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def inp(bsdf, *names):
    for n in names:
        if n in bsdf.inputs:
            return bsdf.inputs[n]
    raise KeyError(names)


# Пластик HDPE: внизу жидкость (зеленоватая), сверху воздух; шум и грязь
tank, n, l, b = principled("HDPE")
geo = n.new("ShaderNodeNewGeometry")
sep = n.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["Position"], sep.inputs[0])
mr = n.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.155; mr.inputs[2].default_value = 1.135
l.new(sep.outputs["Z"], mr.inputs[0])
ramp = n.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.775; ramp.color_ramp.elements[0].color = (0.58, 0.72, 0.70, 1) if KIND == "perox" else (0.80, 0.80, 0.74, 1)
ramp.color_ramp.elements[1].position = 0.80; ramp.color_ramp.elements[1].color = (0.90, 0.905, 0.88, 1)
l.new(mr.outputs[0], ramp.inputs[0])
dirt = n.new("ShaderNodeValToRGB")
dirt.color_ramp.elements[0].position = 0.0; dirt.color_ramp.elements[0].color = (0.55, 0.52, 0.45, 1)
dirt.color_ramp.elements[1].position = 0.35; dirt.color_ramp.elements[1].color = (1, 1, 1, 1)
l.new(mr.outputs[0], dirt.inputs[0])
noise = n.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 6; noise.inputs["Detail"].default_value = 6
nramp = n.new("ShaderNodeMapRange"); nramp.inputs[3].default_value = 0.93; nramp.inputs[4].default_value = 1.0
l.new(noise.outputs["Fac"], nramp.inputs[0])
mul1 = n.new("ShaderNodeMix"); mul1.data_type = "RGBA"; mul1.blend_type = "MULTIPLY"; mul1.inputs["Factor"].default_value = 0.55
l.new(ramp.outputs["Color"], mul1.inputs["A"]); l.new(dirt.outputs["Color"], mul1.inputs["B"])
mul2 = n.new("ShaderNodeMix"); mul2.data_type = "RGBA"; mul2.blend_type = "MULTIPLY"; mul2.inputs["Factor"].default_value = 1
l.new(mul1.outputs["Result"], mul2.inputs["A"]); l.new(nramp.outputs[0], mul2.inputs["B"])
l.new(mul2.outputs["Result"], inp(b, "Base Color"))
rough = n.new("ShaderNodeMapRange"); rough.inputs[3].default_value = 0.35; rough.inputs[4].default_value = 0.55
l.new(noise.outputs["Fac"], rough.inputs[0]); l.new(rough.outputs[0], inp(b, "Roughness"))
inp(b, "Subsurface Weight").default_value = 0.35
inp(b, "Subsurface Radius").default_value = (1.0, 1.0, 0.9)
inp(b, "Subsurface Scale").default_value = 0.03
bump_n = n.new("ShaderNodeTexNoise"); bump_n.inputs["Scale"].default_value = 120
bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.04
l.new(bump_n.outputs["Fac"], bump.inputs["Height"]); l.new(bump.outputs["Normal"], inp(b, "Normal"))

# Оцинкованная сталь: «цветы» цинка через Voronoi
steel, n, l, b = principled("Galvanized")
vor = n.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 45
vr = n.new("ShaderNodeMapRange"); vr.inputs[3].default_value = 0.55; vr.inputs[4].default_value = 0.78
l.new(vor.outputs["Distance"], vr.inputs[0])
comb = n.new("ShaderNodeCombineColor")
for i in range(3):
    l.new(vr.outputs[0], comb.inputs[i])
l.new(comb.outputs[0], inp(b, "Base Color"))
inp(b, "Metallic").default_value = 1.0
rr = n.new("ShaderNodeMapRange"); rr.inputs[3].default_value = 0.22; rr.inputs[4].default_value = 0.45
l.new(vor.outputs["Color"] if "Color" in vor.outputs else vor.outputs["Distance"], rr.inputs[0])
l.new(rr.outputs[0], inp(b, "Roughness"))
sb = n.new("ShaderNodeBump"); sb.inputs["Strength"].default_value = 0.08
l.new(vor.outputs["Distance"], sb.inputs["Height"]); l.new(sb.outputs["Normal"], inp(b, "Normal"))


def simple(name, color, rough, metal=0.0, sss=0.0):
    m, n, l, b = principled(name)
    inp(b, "Base Color").default_value = (*color, 1)
    inp(b, "Roughness").default_value = rough
    inp(b, "Metallic").default_value = metal
    if sss:
        inp(b, "Subsurface Weight").default_value = sss
        inp(b, "Subsurface Scale").default_value = 0.01
    return m


white = simple("WhitePVC", (0.86, 0.86, 0.83), 0.42, sss=0.2)
blue = simple("Blue", (0.03, 0.12, 0.55), 0.35)
black = simple("BlackPE", (0.015, 0.016, 0.018), 0.45)
plate = simple("Plate", (0.72, 0.73, 0.75), 0.38, metal=1.0)
pallet = steel.copy(); pallet.name = "Pallet"
pn = pallet.node_tree.nodes
for nd in pn:
    if nd.type == "MAP_RANGE" and abs(nd.inputs[3].default_value - 0.55) < 1e-6:
        nd.inputs[3].default_value = 0.42; nd.inputs[4].default_value = 0.6
    if nd.type == "MAP_RANGE" and abs(nd.inputs[3].default_value - 0.22) < 1e-6:
        nd.inputs[3].default_value = 0.35; nd.inputs[4].default_value = 0.55

lab, n, l, b = principled("Label")
img = n.new("ShaderNodeTexImage"); img.image = bpy.data.images.load(LABEL)
l.new(img.outputs["Color"], inp(b, "Base Color"))
inp(b, "Roughness").default_value = 0.42
lb = n.new("ShaderNodeTexNoise"); lb.inputs["Scale"].default_value = 30
bb = n.new("ShaderNodeBump"); bb.inputs["Strength"].default_value = 0.03
l.new(lb.outputs["Fac"], bb.inputs["Height"]); l.new(bb.outputs["Normal"], inp(b, "Normal"))

# ---------- Геометрия ----------
coll = bpy.context.collection


def finish(obj, mat, bevel=0.0, seg=3):
    obj.data.materials.append(mat)
    if bevel:
        m = obj.modifiers.new("bevel", "BEVEL"); m.width = bevel; m.segments = seg; m.limit_method = "ANGLE"
        obj.modifiers.new("wn", "WEIGHTED_NORMAL")
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def box(sx, sy, sz, x, y, z, mat, bevel=0.0, seg=3):
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz), (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new("box"); me.from_pydata(v, [], f); me.update()
    me.uv_layers.new()
    o = bpy.data.objects.new("box", me); o.location = (x, y, z); coll.objects.link(o)
    return finish(o, mat, min(bevel, sx / 2.05, sy / 2.05, sz / 2.05) if bevel else 0, seg)


def cyl(r, depth, x, y, z, mat, rot=(0, 0, 0), verts=48, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=verts, location=(x, y, z), rotation=rot)
    return finish(bpy.context.object, mat, bevel, 2)


def sphere(r, x, y, z, mat, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x, y, z), segments=48, ring_count=24)
    o = bpy.context.object; o.scale = scale
    return finish(o, mat)


# Поддон (оцинкованный)
W, D = 1.2, 1.0
box(W, D, 0.035, 0, 0, 0.135, pallet, 0.01)
for x in (-0.52, 0, 0.52):
    for y in (-0.42, 0.42):
        box(0.17, 0.15, 0.12, x, y, 0.06, pallet, 0.025, 4)
for y in (-0.42, 0.42):
    box(W, 0.11, 0.022, 0, y, 0.011, pallet, 0.008)
box(W, 0.05, 0.032, 0, D / 2 - 0.025, 0.1, pallet, 0.012)
# передний край: по бокам прямой, в центре U-образная выемка под кран
for sx in (-1, 1):
    box(0.43, 0.05, 0.032, sx * 0.385, -D / 2 + 0.025, 0.1, pallet, 0.012)
    sl = box(0.1, 0.05, 0.026, sx * 0.13, -D / 2 + 0.025, 0.08, pallet, 0.008)
    sl.rotation_euler = (0, math.radians(-sx * 26.6), 0)
box(0.2, 0.05, 0.026, 0, -D / 2 + 0.025, 0.06, pallet, 0.01)
for x in (W / 2 - 0.025, -W / 2 + 0.025):
    box(0.05, D, 0.032, x, 0, 0.1, pallet, 0.012)

# Ёмкость
TH = 0.98
tank_obj = box(1.12, 0.94, TH, 0, 0, 0.155 + TH / 2, tank, 0.1, 8)
# ниша внизу спереди, в ней стоит кран (как на настоящей ёмкости)
cutter = box(0.3, 0.17, 0.23, 0, -0.47, 0.25, tank, 0.05, 6)
cutter.hide_render = True; cutter.hide_viewport = True
bm = tank_obj.modifiers.new("niche", "BOOLEAN"); bm.operation = "DIFFERENCE"; bm.object = cutter; bm.solver = "EXACT"
for z in (0.40, 0.66):
    box(1.128, 0.948, 0.045, 0, 0, z, tank, 0.02, 4)
top = 0.155 + TH
cyl(0.125, 0.02, 0, 0, top + 0.005, tank, bevel=0.005)
CAPM = black if KIND == "perox" else simple("RedCap", (0.62, 0.03, 0.02), 0.4)
cyl(0.085, 0.05, 0, 0, top + 0.035, CAPM, bevel=0.006)
for i in range(36):
    a = i / 36 * math.tau
    o = box(0.008, 0.012, 0.046, math.cos(a) * 0.087, math.sin(a) * 0.087, top + 0.035, CAPM, 0.002, 2)
    o.rotation_euler = (0, 0, a)

# Шаровой кран в нише: выход вперёд (-Y), белая крышка к зрителю, синий рычаг вправо
VZ = 0.245
RY = (math.pi / 2, 0, 0)  # ось цилиндра вдоль Y
cyl(0.062, 0.025, 0, -0.395, VZ, white, rot=RY, bevel=0.005)          # фланец на стенке ниши
cyl(0.036, 0.05, 0, -0.43, VZ, white, rot=RY, bevel=0.004)            # патрубок
box(0.11, 0.075, 0.1, 0, -0.475, VZ, white, 0.022, 4)                 # корпус крана
cyl(0.02, 0.035, 0, -0.475, VZ + 0.065, white, bevel=0.003)           # шток
lev = box(0.17, 0.032, 0.022, 0.085, -0.48, VZ + 0.085, blue, 0.009, 3)  # рычаг
lev.rotation_euler = (0, 0, math.radians(-12))
cyl(0.045, 0.05, 0, -0.535, VZ, white, rot=RY, bevel=0.004)           # выход
cyl(0.056, 0.04, 0, -0.578, VZ, white, rot=RY, bevel=0.006)           # крышка
cyl(0.04, 0.004, 0, -0.599, VZ, simple("CapFace", (0.8, 0.8, 0.78), 0.5), rot=RY)
for i_ in range(20):
    a = i_ / 20 * math.tau
    box(0.008, 0.038, 0.008, math.cos(a) * 0.057, -0.578, VZ + math.sin(a) * 0.057, white, 0.002, 2)

# Обрешётка: круглые трубы, кольца со скруглёнными углами (как на фото владельца)
X, Y, Z0, Z1 = 0.585, 0.497, 0.15, 1.17
TR = 0.0115  # радиус трубы


def tube(points, cyclic=False, r=TR):
    cd_ = bpy.data.curves.new("tube", "CURVE"); cd_.dimensions = "3D"
    cd_.bevel_depth = r; cd_.bevel_resolution = 4; cd_.use_fill_caps = True
    sp = cd_.splines.new("POLY"); sp.points.add(len(points) - 1)
    for p_, (x_, y_, z_) in zip(sp.points, points):
        p_.co = (x_, y_, z_, 1)
    sp.use_cyclic_u = cyclic
    o = bpy.data.objects.new("tube", cd_); coll.objects.link(o); o.data.materials.append(steel)
    return o


def ring(z, rc=0.07, n=8):
    pts = []
    for cx, cy, a0 in ((X - rc, Y - rc, 0), (-X + rc, Y - rc, 90), (-X + rc, -Y + rc, 180), (X - rc, -Y + rc, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + rc * math.cos(a), cy + rc * math.sin(a), z))
    return tube(pts, cyclic=True)


for z in (0.17, 0.32, 0.50, 0.70, 0.93):
    ring(z)
ring(Z1, rc=0.08)
H = Z1 - Z0
# вертикали: на углах (по скруглению) и по две-три на каждой грани
k = 0.07 * (1 - math.cos(math.radians(45)))
for sx in (-1, 1):
    for sy in (-1, 1):
        tube([(sx * (X - k), sy * (Y - k), Z0), (sx * (X - k), sy * (Y - k), Z1)])
for x in (-0.36, -0.12, 0.12, 0.36):
    for y in (-Y, Y):
        tube([(x, y, Z0), (x, y, Z1)])
for y in (-0.17, 0.17):
    for x in (-X, X):
        tube([(x, y, Z0), (x, y, Z1)])
# две трубы поверх крышки
for x in (-0.22, 0.22):
    tube([(x, -Y, Z1), (x, -Y + 0.03, Z1 + 0.035), (x, Y - 0.03, Z1 + 0.035), (x, Y, Z1)])

# чёрные пластиковые уголки основания ёмкости
blk = simple("BlackBase", (0.02, 0.02, 0.022), 0.55)
for sx in (-1, 1):
    for sy in (-1, 1):
        box(0.26, 0.2, 0.11, sx * 0.44, sy * 0.38, 0.205, blk, 0.03, 4)

# Оцинкованный щиток на передней стенке
PW, PH, PZ = (0.62, 0.36, 0.66) if KIND == "perox" else (0.5, 0.34, 0.62)
box(PW, 0.006, PH, 0, -Y - 0.016, PZ, plate, 0.004)


def sticker(path, w, h, x, z):
    m, n_, l_, b_ = principled("St")
    t_ = n_.new("ShaderNodeTexImage"); t_.image = bpy.data.images.load(path)
    l_.new(t_.outputs["Color"], inp(b_, "Base Color")); inp(b_, "Roughness").default_value = 0.4
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x, -Y - 0.0195, z), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object; o.scale = (w, h, 1); o.data.materials.append(m)
    return o


if KIND == "perox":
    sh = 0.3; sticker(LABEL2, sh * 0.7, sh, -0.17, PZ)            # белая наклейка UN2014 со знаками
    lw = 0.32; sticker(LABEL, lw, lw * 850 / 1195, 0.12, PZ - 0.02)  # PASHA 60 / 50
else:
    lw = 0.34; sticker(LABEL, lw, lw * 905 / 1255, -0.03, PZ)      # этикетка Raicon
    # чёрная пластиковая защита крана с V-вырезом
    outline = [(-0.17, 0.335), (0.17, 0.335), (0.17, 0.215), (0.06, 0.215), (0.0, 0.15), (-0.06, 0.215), (-0.17, 0.215)]
    yv = -0.62
    verts = [(x_, yv, z_) for x_, z_ in outline] + [(x_, yv + 0.014, z_) for x_, z_ in outline]
    nn = len(outline)
    faces = [tuple(range(nn))[::-1], tuple(range(nn, 2 * nn))] + [(i, (i + 1) % nn, nn + (i + 1) % nn, nn + i) for i in range(nn)]
    me = bpy.data.meshes.new("guard"); me.from_pydata(verts, [], faces); me.update()
    g = bpy.data.objects.new("guard", me); coll.objects.link(g); finish(g, blk, 0.004, 2)
    box(0.24, 0.01, 0.06, 0, yv + 0.006, 0.26, blk, 0.006)       # выпуклая середина
    for x_ in (-0.12, 0.12):
        box(0.03, 0.05, 0.05, x_, yv + 0.03, 0.335, blk, 0.006)  # защёлки на кольце

# Пол — ловец теней (на прозрачном фоне остаётся только тень)
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
bpy.context.object.is_shadow_catcher = True

# ---------- Свет: студийные софтбоксы ----------
target = bpy.data.objects.new("target", None); target.location = (0, 0, 0.6); coll.objects.link(target)


def area(name, loc, size, power, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA"); ld.size = size; ld.energy = power; ld.color = color
    o = bpy.data.objects.new(name, ld); o.location = loc; coll.objects.link(o)
    c = o.constraints.new("TRACK_TO"); c.target = target; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"


area("key", (2.6, -3.0, 3.6), 2.5, 320, (1.0, 0.97, 0.93))
area("fill", (-3.2, -2.2, 2.0), 3.0, 110, (0.92, 0.96, 1.0))
area("top", (0, 0, 4.5), 3.0, 140)
area("rim", (0.8, 3.2, 2.6), 2.0, 130)

world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.75, 0.77, 0.8, 1); bg.inputs[1].default_value = 0.25

# ---------- Камеры ----------
cam_data = bpy.data.cameras.new("cam"); cam_data.lens = 85
cam = bpy.data.objects.new("cam", cam_data); coll.objects.link(cam); scene.camera = cam
ct = cam.constraints.new("TRACK_TO"); ct.target = target; ct.track_axis = "TRACK_NEGATIVE_Z"; ct.up_axis = "UP_Y"
VIEWS_POS = {
    "1-front": ((0, -4.6, 0.78), 0.6),
    "2-angle-right": ((3.2, -3.3, 1.55), 0.56),
    "3-angle-left": ((-3.2, -3.3, 1.55), 0.56),
    "4-side": ((4.6, -0.2, 0.85), 0.6),
    "5-top": ((2.2, -2.8, 3.3), 0.48),
}
for v in VIEWS:
    pos, tz = VIEWS_POS[v]
    cam.location = pos; target.location = (0, 0, tz)
    scene.render.filepath = f"{OUT}/{v}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", v, flush=True)
