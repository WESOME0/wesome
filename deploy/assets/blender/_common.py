import json
import math
import sys

import os

import bpy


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

