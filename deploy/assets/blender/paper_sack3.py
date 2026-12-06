"""P CONZ 25 kg multiwall paper sacks, v2: boxy filled sack with real paper creases.
python paper_sack2.py <out_dir> <samples> [p-conz] [p-conz-korea]

Geometry is built in numpy: each horizontal row is a rounded-rectangle (superellipse)
cross-section resampled by arclength, so (s, z) are true paper coordinates. On top of the
base shape: settled powder (fuller bottom), sewn/pasted flat top end with corner ears and a
tucked gusset, bottom block with rounded heavy edge, then a crease field in paper space
(sharp V-profile crease lines, stress wrinkles radiating from the corners, gathered folds at
the ends, ridged crumple noise, soft dents). Fine crinkle, fibre, grime and ink wear are
done in the shader."""
import sys, os, math
import numpy as np

OUT = sys.argv[1]; SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 64
D = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(D, "..", "orig", "_common.py")).read())

W = 0.5          # paper width of the printed front panel (print is 0.5 m wide)
H = 0.6          # total sack height
T = 0.135        # filled thickness
STRIP = 0.028    # flat sewn/pasted strip at the top end
ZR = 0.045       # bottom edge rounding height
NS, NZ = 720, 460


def srgb(r, g, b):
    f = lambda c: (c / 255) ** 2.2
    return (f(r), f(g), f(b), 1)


VARIANTS = {
    "p-conz": dict(print="pconz-china-print.png", base=srgb(226, 198, 118), base2=srgb(212, 182, 100),
                   grime=srgb(120, 98, 55), seam=True, seed=7, label=True, crease=0.65),
    "p-conz-korea": dict(print="pconz-korea-print.png", base=srgb(196, 168, 128), base2=srgb(178, 150, 110),
                         grime=srgb(105, 88, 66), seam=False, seed=21, label=False, crease=1.0),
}
SEAM_S = -W / 2 + W * 0.19       # China: glued vertical overlap seam, arclength from front centre


# ---------------------------------------------------------------- noise (numpy)
class Perlin:
    def __init__(self, seed):
        r = np.random.RandomState(seed)
        self.p = np.concatenate([r.permutation(256)] * 2)
        a = r.rand(256) * 2 * np.pi
        self.g = np.stack([np.cos(a), np.sin(a)], 1)

    def __call__(self, x, y):
        xi = np.floor(x).astype(np.int64); yi = np.floor(y).astype(np.int64)
        xf = x - xi; yf = y - yi; xi &= 255; yi &= 255
        p, g = self.p, self.g

        def grad(ix, iy, dx, dy):
            h = p[p[ix] + iy] & 255
            return g[h, 0] * dx + g[h, 1] * dy
        f = lambda t: t * t * t * (t * (t * 6 - 15) + 10)
        u, v = f(xf), f(yf)
        n00 = grad(xi, yi, xf, yf); n10 = grad(xi + 1, yi, xf - 1, yf)
        n01 = grad(xi, yi + 1, xf, yf - 1); n11 = grad(xi + 1, yi + 1, xf - 1, yf - 1)
        return (n00 * (1 - u) + n10 * u) * (1 - v) + (n01 * (1 - u) + n11 * u) * v


def fbm(N, x, y, oct=4):
    s, a, f = 0.0, 1.0, 1.0
    for _ in range(oct):
        s = s + a * N(x * f, y * f); a *= 0.5; f *= 2.03
    return s


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- base shape
def row_params(z, rnd_n):
    """half-width a, half-thickness b, superellipse exponent, scale k, lean y for height z"""
    k = np.where(z < ZR, (1 - np.clip(1 - z / ZR, 0, 1) ** 2.4) ** (1 / 2.4), 1.0)
    k = np.maximum(k, 0.015)
    zt0, zt1 = H - STRIP - 0.15, H - STRIP          # top taper zone
    t = np.clip((z - zt0) / (zt1 - zt0), 0, 1)
    taper = (1 - t ** 2.2) ** 0.75                  # rounded shoulder into the flat end
    fill = 1.06 - 0.14 * z / H                      # powder settles: fuller at the bottom
    b = T / 2 * fill * np.maximum(taper, 0.0) + 0.0028
    a = W / 2 - 0.012 + 0.006 * (1 - z / H)         # slight belly at the bottom
    a = a + 0.024 * smoothstep(zt0 + 0.07, zt1, z)  # ears: flat end is wider than the body
    a = a + 0.0035 * np.sin(z * 23 + 1.3) * np.sin(z * 7.1)     # edges not ruler-straight
    b = b * (1 + 0.04 * np.sin(z * 17 + 0.4))
    p = 2.9 + 1.6 * smoothstep(zt0, zt1, z)
    lean = 0.012 * smoothstep(zt1 - 0.02, H, z) + 0.004 * smoothstep(zt0, zt1, z)
    return a * k, b * k, p, lean


def section(a, b, p, n):
    """closed superellipse resampled by arclength; returns xy (n,2) and signed arclength from front centre"""
    phi = np.linspace(0, 2 * np.pi, 2001)
    sp = lambda c: np.sign(c) * np.abs(c) ** (2 / p)
    x = a * sp(np.sin(phi)); y = -b * sp(np.cos(phi))
    seg = np.hypot(np.diff(x), np.diff(y)); s = np.concatenate([[0], np.cumsum(seg)]); L = s[-1]
    sk = (L / 2 + L * np.arange(n) / n) % L                  # start at the back centre
    xs = np.interp(sk, s, x); ys = np.interp(sk, s, y)
    ss = np.where(sk <= L / 2, sk, sk - L)
    return np.stack([xs, ys], 1), ss


def build_base():
    zz = H * (np.linspace(0, 1, NZ) ** 1.0)
    P = np.zeros((NZ, NS, 3)); S = np.zeros((NZ, NS))
    for j, z in enumerate(zz):
        a, b, p, lean = row_params(np.array(z), None)
        xy, ss = section(float(a), float(b), float(p), NS)
        # gusset tucked in where the sack closes: the side midline pinches inwards, corners become ears
        zt0, zt1 = H - STRIP - 0.15, H - STRIP
        g = 0.09 * smoothstep(zt0 + 0.02, zt1 - 0.03, z) * (1 - smoothstep(zt1 - 0.01, zt1 + 0.01, z))
        if g > 0:
            yy = xy[:, 1] / max(float(b), 1e-4)
            xy[:, 0] *= 1 - g * np.exp(-yy ** 2 / 0.25) * (np.abs(xy[:, 0]) / float(a)) ** 6
        P[j, :, 0] = xy[:, 0]; P[j, :, 1] = xy[:, 1] + lean; P[j, :, 2] = z; S[j] = ss
    return P, S, zz


def normals(P):
    ds = np.roll(P, -1, 1) - np.roll(P, 1, 1)
    dz = np.gradient(P, axis=0)
    n = np.cross(ds, dz)
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-12
    c = P.copy(); c[..., 2] = P[..., 2]
    out = np.sign(np.mean(np.sum(n[NZ // 2] * (P[NZ // 2] * [1, 1, 0]), 1)))
    return n * out


# ---------------------------------------------------------------- crease field in paper space
def crease_field(S, Z, seed, seam, dens=1.0):
    rnd = np.random.RandomState(seed)
    N1, N2, N3, N4 = Perlin(seed), Perlin(seed + 1), Perlin(seed + 2), Perlin(seed + 3)
    h = np.zeros_like(S)
    side = W / 2 + T / 2                      # arclength of the side (gusset) centre line
    absS = np.abs(S)
    # where on the paper we are: 0 = middle of the front, 1 = near edges / ends
    edge = np.maximum(smoothstep(W / 2 - 0.10, W / 2 + 0.01, absS),
                      np.maximum(smoothstep(H - 0.20, H - 0.05, Z), smoothstep(0.10, 0.0, Z)))

    # soft dents / uneven fill
    h += 0.0050 * fbm(N1, S * 4, Z * 4, 3)
    # ridged crumple: sharp valleys at noise zero crossings (crumpled paper)
    wx = S + 0.02 * N2(S * 9, Z * 9); wz = Z + 0.02 * N2(S * 9 + 5, Z * 9 + 5)
    r1 = np.abs(N3(wx * 14, wz * 11)); r2 = np.abs(N4(wx * 31, wz * 27))
    h += -(0.0011 * r1 + 0.0004 * r2) * (0.35 + 0.65 * edge) + 0.0006

    def crease(cs, cz, ang, L, w, A, curv=0.0):
        nonlocal h
        dx, dz = math.cos(ang), math.sin(ang)
        ps, pz = S - cs, Z - cz
        t = ps * dx + pz * dz; n = -ps * dz + pz * dx - curv * t * t
        m = (np.abs(t) < L) & (np.abs(n) < w)
        if not m.any():
            return
        tt, nn = t[m], n[m]
        along = np.clip(1 - (tt / L) ** 2, 0, 1) ** 1.2
        cross = (1 - np.abs(nn) / w) ** 2.2           # cusp: sharp crease line
        h[m] += A * along * cross

    # stress wrinkles radiating from the top corners / ears into the face
    for sgn in (-1, 1):
        for _ in range(9):
            cs0 = sgn * rnd.uniform(W / 2 - 0.06, W / 2 + 0.02); cz0 = rnd.uniform(H - 0.17, H - 0.05)
            ang = math.atan2(-rnd.uniform(0.2, 1.0), -sgn * 1.0) + rnd.uniform(-0.3, 0.3)
            L = rnd.uniform(0.06, 0.20)
            cs = cs0 + math.cos(ang) * L * 0.8; cz = cz0 + math.sin(ang) * L * 0.8
            crease(cs, cz, ang, L, rnd.uniform(0.007, 0.016), rnd.choice((-1, 1)) * rnd.uniform(0.0018, 0.0038), rnd.uniform(-2, 2))
        for _ in range(6):   # bottom corners
            cs0 = sgn * rnd.uniform(W / 2 - 0.05, W / 2 + 0.03); cz0 = rnd.uniform(0.03, 0.10)
            ang = math.atan2(rnd.uniform(0.1, 0.8), -sgn * 1.0) + rnd.uniform(-0.3, 0.3)
            L = rnd.uniform(0.04, 0.12)
            crease(cs0 + math.cos(ang) * L * 0.7, cz0 + math.sin(ang) * L * 0.7, ang, L,
                   rnd.uniform(0.005, 0.012), rnd.choice((-1, 1)) * rnd.uniform(0.001, 0.0022), rnd.uniform(-2, 2))
    # random crease lines over the whole visible paper (front + sides)
    for _ in range(int(160 * dens)):
        if rnd.rand() < 0.45:
            cs = rnd.choice((-1, 1)) * rnd.uniform(W / 2 - 0.12, side + 0.05)
        else:
            cs = rnd.uniform(-W / 2, W / 2)
        cz = rnd.uniform(0.03, H - 0.04)
        ang = rnd.uniform(0, np.pi)
        crease(cs, cz, ang, rnd.uniform(0.02, 0.11), rnd.uniform(0.003, 0.009),
               rnd.choice((-1, 1)) * rnd.uniform(0.0004, 0.0014) * dens, rnd.uniform(-4, 4))
    # gusset centre fold on the sides (vertical inward crease)
    for sgn in (-1, 1):
        sc = sgn * side + 0.004 * N1(Z * 8, sgn * 3.0)
        d = np.abs(S - sc)
        h += -0.0035 * np.clip(1 - d / 0.022, 0, 1) ** 2 * smoothstep(0.02, 0.12, Z)
    # gathered folds where the paper is pulled into the top end and the bottom block
    ph = 6 * N2(S * 4, 3.3)
    top = smoothstep(H - 0.14, H - STRIP + 0.005, Z) * (1 - smoothstep(H - 0.004, H, Z) * 0.5)
    # irregular pleats: warped phase, varying spacing and strength, slanted a little
    phase = S * 52 + ph + 9 * N1(S * 3.5, 1.3) + 2.5 * N1(S * 13, Z * 6) + (Z - H) * 9 * N2(S * 2, 4.4)
    fold = (np.abs(np.sin(phase)) ** 0.6 - 0.62)
    h += 0.0040 * top * fold * np.clip(0.25 + 1.2 * np.abs(N3(S * 7, 9.1)) + 0.4 * N4(S * 15, 2.2), 0, 1.3)
    bot = smoothstep(0.075, 0.0, Z)
    fold2 = (np.abs(np.sin(S * 55 + 1.7 * ph)) ** 0.6 - 0.62)
    h += 0.0030 * bot * fold2
    # crumpled seam strip (flat sewn top)
    strip = smoothstep(H - STRIP - 0.01, H - STRIP + 0.006, Z)
    h += strip * (0.0035 * N4(S * 22, Z * 30) + 0.002 * np.abs(N1(S * 60, Z * 50)))
    # China: glued overlap seam - a ~1 mm step with a ridge on the overlapping edge
    if seam:
        sc = SEAM_S + 0.0004 * N2(Z * 15, 7.7)
        d = S - sc
        h += 0.0016 * (0.5 + 0.5 * np.tanh(d / 0.0010)) * np.clip(1 - np.abs(d) / 0.05, 0, 1) ** 0.5
        h += 0.0016 * np.exp(-((d - 0.0012) / 0.0020) ** 2)
        # small puckers along the glue line
        h += 0.0012 * np.exp(-(d / 0.012) ** 2) * np.abs(N3(Z * 40, sc * 0 + 2.2))
    return h


# ---------------------------------------------------------------- mesh
def build_sack(cfg, m):
    P, S, zz = build_base()
    Z = np.repeat(zz[:, None], NS, 1)
    n = normals(P)
    h = crease_field(S, Z, cfg["seed"], cfg["seam"], cfg["crease"])
    h = h * 0.12  # владелец: «уберите мятые» — гладкий мешок, остаётся лишь лёгкая неровность
    P = P + n * h[..., None]
    # paper UV: arclength across (s) and along each column (v), true scale 0.5 x 0.6
    seg = np.linalg.norm(np.diff(P, axis=0), axis=2)
    arc = np.concatenate([np.zeros((1, NS)), np.cumsum(seg, 0)], 0)
    jm = np.searchsorted(zz, 0.50 * H)
    U = 0.5 + S / W
    V = 0.5 + (arc - arc[jm][None, :]) / 0.6 + 0.03
    verts = P.reshape(-1, 3).tolist()
    faces = []
    for j in range(NZ - 1):
        for i in range(NS):
            i2 = (i + 1) % NS
            faces.append((j * NS + i, j * NS + i2, (j + 1) * NS + i2, (j + 1) * NS + i))
    cb = len(verts); verts.append((0.0, 0.0, 0.0))
    ct = len(verts); verts.append((float(P[-1, :, 0].mean()), float(P[-1, :, 1].mean()), H))
    for i in range(NS):
        i2 = (i + 1) % NS
        faces.append((i2, i, cb))
        faces.append(((NZ - 1) * NS + i, (NZ - 1) * NS + i2, ct))
    me = bpy.data.meshes.new("sack"); me.from_pydata(verts, [], faces); me.update()
    # orientation check: first face normal at mid height must point outwards
    me.validate()
    mid = me.polygons[(NZ // 2) * NS]
    c = mid.center
    if mid.normal.x * c.x + mid.normal.y * c.y < 0:
        me.flip_normals()
    uvl = me.uv_layers.new()
    Uf, Vf = U.ravel(), V.ravel()
    loops_v = np.zeros(len(me.loops), dtype=np.int64); me.loops.foreach_get("vertex_index", loops_v)
    uvs = np.zeros((len(me.loops), 2))
    ok = loops_v < NZ * NS
    uvs[ok, 0] = Uf[loops_v[ok]]; uvs[ok, 1] = Vf[loops_v[ok]]
    uvs[~ok] = (-1, -1)
    uvl.data.foreach_set("uv", uvs.ravel())
    o = bpy.data.objects.new("sack", me); coll.objects.link(o); o.data.materials.append(m)
    smooth(o)
    return [o]


# ---------------------------------------------------------------- material
def paper_mat(name, cfg):
    m, n, l, b = mat(name, None, 0.8)
    b.inputs["Specular IOR Level"].default_value = 0.3
    b.inputs["Sheen Weight"].default_value = 0.25; b.inputs["Sheen Roughness"].default_value = 0.6
    b.inputs["Subsurface Weight"].default_value = 0.06
    b.inputs["Subsurface Radius"].default_value = (0.4, 0.3, 0.15)
    b.inputs["Subsurface Scale"].default_value = 0.002
    tc = n.new("ShaderNodeTexCoord"); uvn = n.new("ShaderNodeUVMap")
    obj = tc.outputs["Object"]

    def noise(scale, detail=4, rough=0.55, ntype=None, vec=obj, dim="3D"):
        t = n.new("ShaderNodeTexNoise"); t.noise_dimensions = dim
        if ntype:
            t.noise_type = ntype
        t.inputs["Scale"].default_value = scale; t.inputs["Detail"].default_value = detail
        t.inputs["Roughness"].default_value = rough
        l.new(vec, t.inputs["Vector"]); return t

    def math_(op, a, bb=None, v1=None):
        mm = n.new("ShaderNodeMath"); mm.operation = op
        if isinstance(a, float): mm.inputs[0].default_value = a
        else: l.new(a, mm.inputs[0])
        if bb is not None:
            if isinstance(bb, float): mm.inputs[1].default_value = bb
            else: l.new(bb, mm.inputs[1])
        return mm.outputs[0]

    def mixc(fac, c1, c2, blend="MIX"):
        mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = blend
        if isinstance(fac, float): mx.inputs[0].default_value = fac
        else: l.new(fac, mx.inputs[0])
        for idx, c in ((6, c1), (7, c2)):
            if isinstance(c, tuple): mx.inputs[idx].default_value = c
            else: l.new(c, mx.inputs[idx])
        return mx.outputs[2]

    def ramp(fac, p0, c0, p1, c1):
        r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
        e[0].position, e[0].color, e[1].position, e[1].color = p0, c0, p1, c1
        l.new(fac, r.inputs[0]); return r.outputs[0]

    # paper colour: blotchy two-tone + fibre speckle
    blot = noise(7, 6, 0.6)
    paper = ramp(blot.outputs["Fac"], 0.32, cfg["base2"], 0.68, cfg["base"])
    fib = noise(420, 3, 0.5)
    fibr = ramp(fib.outputs["Fac"], 0.3, (0.9, 0.9, 0.9, 1), 0.7, (1.06, 1.06, 1.06, 1))
    paper = mixc(1.0, paper, fibr, "MULTIPLY")
    # streaky fibres (paper machine direction = vertical)
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 0.08)
    l.new(obj, mp.inputs["Vector"])
    st = noise(140, 2, 0.5, vec=mp.outputs[0])
    str_ = ramp(st.outputs["Fac"], 0.35, (0.95, 0.95, 0.95, 1), 0.65, (1.03, 1.03, 1.03, 1))
    paper = mixc(1.0, paper, str_, "MULTIPLY")

    if cfg["seam"]:
        # glue overlap: darker glue-soaked band + thin shadowy edge line
        sep = n.new("ShaderNodeSeparateXYZ"); l.new(uvn.outputs["UV"], sep.inputs[0])
        du = math_("SUBTRACT", sep.outputs[0], 0.19 + 0.0)
        band = n.new("ShaderNodeMapRange"); l.new(du, band.inputs["Value"])
        band.inputs["From Min"].default_value = -0.004; band.inputs["From Max"].default_value = 0.026
        band.interpolation_type = "SMOOTHERSTEP"
        b1 = math_("PINGPONG", band.outputs[0], 0.5)          # 0..0.5..0 bump across the band
        gl = math_("MULTIPLY", b1, 0.9)
        paper = mixc(gl, paper, (0.62, 0.48, 0.2, 1), "MULTIPLY")
        line = n.new("ShaderNodeMapRange"); ad = math_("ABSOLUTE", math_("SUBTRACT", du, 0.0026))
        l.new(ad, line.inputs["Value"]); line.inputs["From Min"].default_value = 0.0004
        line.inputs["From Max"].default_value = 0.003
        line.inputs["To Min"].default_value = 0.95; line.inputs["To Max"].default_value = 0.0
        paper = mixc(line.outputs[0], paper, (0.45, 0.33, 0.12, 1), "MULTIPLY")

    # print / sticker
    pt = n.new("ShaderNodeTexImage"); pt.image = bpy.data.images.load(os.path.join(D, cfg["print"]), check_existing=False)
    pt.interpolation = "Cubic"; pt.extension = "CLIP"
    l.new(uvn.outputs["UV"], pt.inputs["Vector"])
    a = pt.outputs["Alpha"]
    if not cfg["label"]:
        # flexo ink soaked into kraft: uneven density, worn on high spots, multiplies paper
        inz = noise(90, 5, 0.65)
        imr = n.new("ShaderNodeMapRange"); imr.inputs["From Min"].default_value = 0.3; imr.inputs["From Max"].default_value = 0.7
        imr.inputs["To Min"].default_value = 0.78; imr.inputs["To Max"].default_value = 1.0
        l.new(inz.outputs["Fac"], imr.inputs["Value"])
        a = math_("MULTIPLY", a, imr.outputs[0])
        ink = mixc(1.0, pt.outputs["Color"], paper, "MULTIPLY")
        ink = mixc(0.92, ink, pt.outputs["Color"])
        col = mixc(a, paper, ink)
    else:
        lab = mixc(1.0, pt.outputs["Color"], ramp(blot.outputs["Fac"], 0.3, (0.96, 0.96, 0.95, 1), 0.7, (1.0, 1.0, 1.0, 1)), "MULTIPLY")
        col = mixc(a, paper, lab)

    # grime: dusty bottom, dirty edges, scuff streaks, a few stains
    gpos = n.new("ShaderNodeSeparateXYZ"); l.new(obj, gpos.inputs[0])
    lowz = n.new("ShaderNodeMapRange"); l.new(gpos.outputs[2], lowz.inputs["Value"])
    lowz.inputs["From Min"].default_value = 0.0; lowz.inputs["From Max"].default_value = 0.12
    lowz.inputs["To Min"].default_value = 0.55; lowz.inputs["To Max"].default_value = 0.0
    gn = noise(11, 8, 0.7)
    gmask = n.new("ShaderNodeMapRange"); l.new(gn.outputs["Fac"], gmask.inputs["Value"])
    gmask.inputs["From Min"].default_value = 0.45; gmask.inputs["From Max"].default_value = 0.75
    gmask.inputs["To Max"].default_value = 0.35
    ao = n.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.025; ao.samples = 8
    aom = math_("MULTIPLY", math_("SUBTRACT", 1.0, ao.outputs["AO"]), 0.8)
    g = math_("MAXIMUM", math_("MULTIPLY", lowz.outputs[0], gn.outputs["Fac"]), gmask.outputs[0])
    g = math_("MAXIMUM", g, aom)
    sm = n.new("ShaderNodeMapping"); sm.inputs["Scale"].default_value = (6, 6, 0.35)
    sm.inputs["Rotation"].default_value = (0, 0.5, 0)
    l.new(obj, sm.inputs["Vector"])
    sc = noise(9, 3, 0.5, vec=sm.outputs[0])
    scm = n.new("ShaderNodeMapRange"); l.new(sc.outputs["Fac"], scm.inputs["Value"])
    scm.inputs["From Min"].default_value = 0.66; scm.inputs["From Max"].default_value = 0.74
    scm.inputs["To Max"].default_value = 0.22
    g = math_("MAXIMUM", g, scm.outputs[0])
    col = mixc(g, col, cfg["grime"])
    l.new(col, b.inputs["Base Color"])

    rough = 0.82
    if cfg["label"]:
        rr = n.new("ShaderNodeMapRange"); l.new(pt.outputs["Alpha"], rr.inputs["Value"])
        rr.inputs["To Min"].default_value = 0.84; rr.inputs["To Max"].default_value = 0.6
        l.new(rr.outputs[0], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = rough

    # fine crinkle (ridged multifractal = sharp crease network) + fibre tooth
    cr = noise(22, 4, 0.55, "RIDGED_MULTIFRACTAL")
    cr.inputs["Lacunarity"].default_value = 2.3
    fine = noise(380, 4, 0.6)
    bp1 = n.new("ShaderNodeBump"); bp1.inputs["Strength"].default_value = 0.02
    bp1.inputs["Distance"].default_value = 0.0015
    l.new(cr.outputs["Fac"], bp1.inputs["Height"])
    bp2 = n.new("ShaderNodeBump"); bp2.inputs["Strength"].default_value = 0.08; bp2.inputs["Distance"].default_value = 0.0004
    l.new(fine.outputs["Fac"], bp2.inputs["Height"]); l.new(bp1.outputs["Normal"], bp2.inputs["Normal"])
    l.new(bp2.outputs["Normal"], b.inputs["Normal"])
    return m


# ---------------------------------------------------------------- scene
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, 0)); bpy.context.object.is_shadow_catcher = True
target = bpy.data.objects.new("t", None); coll.objects.link(target)


def area(name, loc, size, power, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA"); ld.size = size; ld.energy = power; ld.color = color
    o = bpy.data.objects.new(name, ld); o.location = loc; coll.objects.link(o)
    c = o.constraints.new("TRACK_TO"); c.target = target; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    return o


area("key", (1.0, -1.3, 1.6), 0.7, 80, (1.0, 0.96, 0.9))
area("fill", (-1.6, -0.9, 0.7), 1.6, 10, (0.9, 0.95, 1.0))
area("top", (-0.2, 0.2, 2.0), 1.2, 22)
area("rim", (0.5, 1.4, 1.1), 1.0, 25)
world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
wn = world.node_tree.nodes; bg = wn["Background"]
env = wn.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(os.path.join(bpy.utils.system_resource("DATAFILES"), "studiolights", "world", "interior.exr"))
world.node_tree.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.25
cd = bpy.data.cameras.new("cam"); cd.lens = 60
cam = bpy.data.objects.new("cam", cd); coll.objects.link(cam); scene.camera = cam
ct = cam.constraints.new("TRACK_TO"); ct.target = target; ct.track_axis = "TRACK_NEGATIVE_Z"; ct.up_axis = "UP_Y"
zc, dd = 0.29, 1.0
target.location = (0.0, 0, zc); cam.location = (-0.72 * dd, -1.28 * dd, zc + 0.42 * dd)

scene.render.resolution_percentage = int(os.environ.get("RES_PCT", "100"))
only = set(sys.argv[3:])
for name, cfg in VARIANTS.items():
    if only and name not in only:
        continue
    m = paper_mat("Paper_" + name, cfg)
    objs = build_sack(cfg, m)
    scene.render.filepath = f"{OUT}/{name}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", name, flush=True)
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
