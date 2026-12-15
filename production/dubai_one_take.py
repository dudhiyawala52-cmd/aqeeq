"""
Aqeeq: "Dubai in one take". 30 seconds, one unbroken camera move, 16:9 landscape.

A brand-red growth arrow (a chart line with a notched arrowhead) leads the camera through Dubai.
Each landmark carries one service:

  0-6 s    Sheikh Zayed Road -> Burj Khalifa   SEO / performance  (rises like a chart, wraps the tower)
  6-9 s    Dubai Frame                         Branding           (threads straight through the Frame)
  9-16 s   Beach -> Burj Al Arab               Social media       (skims the sea, loops the sail)
  16-23 s  Sky over the sea, with an air taxi   Ads / videography  (flies wingtip-to-wingtip with a new eVTOL air taxi)
  23-30 s  Ad blimp                            Aqeeq end card     (underlines the blimp's dot-matrix message)

Greybox for AI video restyling: neutral city, brand red is the only saturated colour.
Distances are compressed: the real landmarks are kilometres apart.

Run (from the repository root):
  blender -b -P production/dubai_one_take.py -- --save
  blender -b -P production/dubai_one_take.py -- --render-preview   # 960x540
  blender -b -P production/dubai_one_take.py -- --render-full      # 1920x1080
  blender -b -P production/dubai_one_take.py -- --still 60,200,400 # single frames, 960x540
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "out")
FPS, FRAMES = 24, 720          # 30 s

# ---------- Brand palette ----------
def lin(hexstr):
    h = hexstr.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)

PAL = {
    "red": "#E31E24", "ink": "#2B2A29", "paper": "#F8F7F5", "white": "#FFFFFF",
    "building": "#E6E3DD", "tower": "#D9DCDF", "frame": "#D8C9B0", "ground": "#EEEBE5",
    "road": "#4A4846", "water": "#C9D8DC", "sand": "#E9DFCF", "park": "#DDE3D6", "mute": "#7C7C7B",
}
MATS = {}
def mat(name):
    if name not in MATS:
        m = bpy.data.materials.new(name)
        m.diffuse_color = lin(PAL[name])
        MATS[name] = m
    return MATS[name]

def assign(ob, name):
    ob.data.materials.clear(); ob.data.materials.append(mat(name))
    return ob

# ---------- Reset ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, FRAMES
scene.render.fps = FPS
random.seed(26)

def coll(name):
    c = bpy.data.collections.new(name); scene.collection.children.link(c); return c
C_CITY, C_LAND, C_HERO, C_UI, C_CAM = coll("City"), coll("Landmarks"), coll("Arrow"), coll("Marketing UI"), coll("Camera")

def link(ob, c):
    for old in ob.users_collection:
        old.objects.unlink(ob)
    c.objects.link(ob)
    return ob

def mesh_ob(name, bm, loc, m, c, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc; ob.rotation_euler = rot
    link(ob, c)
    return assign(ob, m)

def box(name, loc, size, m, c=C_CITY, bevel=0.0, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel:   # round the edges through the thickness: a pill / rounded card
        edges = [e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).normalized().z) > 0.99]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=8, affect="EDGES", clamp_overlap=True)
    return mesh_ob(name, bm, loc, m, c, rot)

def cyl(name, loc, r, depth, m, c=C_CITY, verts=32, r2=None, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    return mesh_ob(name, bm, loc, m, c, rot)

def sphere(name, loc, r, m, c=C_UI):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=r)
    return mesh_ob(name, bm, loc, m, c)

def text(name, body, loc, size, m, c=C_UI, align="CENTER"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body; cu.size = size; cu.extrude = size * 0.06
    cu.align_x = align; cu.align_y = "CENTER"
    ob = bpy.data.objects.new(name, cu); ob.location = loc
    link(ob, c); cu.materials.append(mat(m))
    return ob

# ---------- Landmark positions (compressed geography, +Y = forward) ----------
BK = Vector((350, 700, 0))        # Burj Khalifa
FR = Vector((400, 2000, 0))       # Dubai Frame (opening faces along Y)
SA = Vector((600, 3600, 0))       # Burj Al Arab
COAST_Y = 2900
BL = Vector((1000, 5650, 330))   # the ad blimp (long axis along X, message faces -Y)
BL_LEN, BL_R = 170, 19

# ---------- The arrow path ----------
def catmull(pts, per=24):
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(per):
            t = k / per; t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1])
    return out

V = lambda x, y, z: Vector((x, y, z))
ctrl = [V(0, -220, 4), V(1, -130, 14), V(4, -30, 34),                     # one smooth, steady climb
        V(14, 80, 62), V(50, 210, 100), V(120, 360, 145), V(210, 500, 185)]
KEY = {}

def spiral(center, a_start, turns, za, zb, ra, rb, n):
    pts = []
    for i in range(1, n + 1):
        u = i / n
        a = a_start + u * turns * 2 * math.pi
        r = ra + (rb - ra) * u
        pts.append(V(center.x + r * math.cos(a), center.y + r * math.sin(a), za + (zb - za) * u))
    return pts, a_start + turns * 2 * math.pi

KEY["bk_in"] = len(ctrl) - 1
a0 = math.atan2(500 - BK.y, 210 - BK.x)
pts, ae = spiral(BK, a0, 0.85, 205, 560, 100, 55, 22)
ctrl += pts
# leave the tower in a wide, gentle arc (no sharp kink): keep turning while climbing, then level off
ctrl += [V(BK.x + 70 * math.cos(ae + 0.55), BK.y + 70 * math.sin(ae + 0.55), 660),
         V(BK.x + 60, BK.y + 150, 760), V(BK.x + 40, BK.y + 300, 800)]
KEY["bk_out"] = len(ctrl) - 1
ctrl += [V(380, 1250, 640), V(394, 1620, 250), V(400, 1860, 82)]
KEY["frame"] = len(ctrl)
ctrl += [V(400, 2000, 72), V(400, 2140, 74), V(410, 2380, 55), V(440, 2700, 34), V(480, 2980, 14), V(525, 3270, 10)]
KEY["sail_in"] = len(ctrl) - 1
a1 = math.atan2(3270 - SA.y, 525 - SA.x)
pts, ae2 = spiral(SA, a1, 1.0, 12, 150, 150, 120, 24)
ctrl += pts
ctrl += [V(SA.x + 175 * math.cos(ae2 + 0.5), SA.y + 175 * math.sin(ae2 + 0.5), 80)]
KEY["sail_out"] = len(ctrl) - 1
ctrl += [V(740, 4000, 170), V(790, 4380, 240)]
KEY["taxi"] = len(ctrl) - 1
ctrl += [V(830, 4800, 268), V(870, 5200, 286), V(890, 5470, 290)]
KEY["blimp"] = len(ctrl) - 1
# sweep in underneath the blimp: an underline below the hull and gondola, never across the message
ctrl += [V(BL.x - 75, BL.y - 26, 290), V(BL.x + 10, BL.y - 24, 288), V(BL.x + 80, BL.y - 22, 292)]
KEY["end"] = len(ctrl) - 1

dense = catmull(ctrl)
# resample to an even 1 m spacing, and remember where each control point landed
path, acc, ctrl_s = [dense[0]], 0.0, {}
for i in range(1, len(dense)):
    a, b = dense[i - 1], dense[i]
    seg = (b - a).length
    while seg > 0 and acc + seg >= 1.0:
        t = (1.0 - acc) / seg
        a = a + (b - a) * t; seg = (b - a).length
        path.append(a.copy()); acc = 0.0
    acc += seg
    if i % 24 == 0:
        ctrl_s[i // 24] = len(path) - 1
path.append(dense[-1])
L = len(path) - 1
ctrl_s[len(ctrl) - 1] = L

def at(s):
    s = max(0.0, min(L, s)); i = int(s); f = s - i
    return path[-1].copy() if i >= L else path[i].lerp(path[i + 1], f)

def tangent(s):
    a, b = at(s - 2), at(s + 2)
    return (b - a).normalized() if (b - a).length > 1e-6 else Vector((0, 1, 0))

# Timing: each landmark gets its share of the 30 s, whatever the distance
MILES = [(1, 0), (86, ctrl_s[KEY["bk_in"]]), (158, ctrl_s[KEY["bk_out"]]), (220, ctrl_s[KEY["frame"]]),
         (296, ctrl_s[KEY["sail_in"]]), (372, ctrl_s[KEY["sail_out"]]), (452, ctrl_s[KEY["taxi"]]),
         (560, ctrl_s[KEY["blimp"]]), (648, L)]
def raw_s(f):
    if f <= MILES[0][0]: return 0.0
    for (f0, s0), (f1, s1) in zip(MILES, MILES[1:]):
        if f <= f1:
            u = (f - f0) / (f1 - f0)
            return s0 + (s1 - s0) * u
    return float(L)
S_TABLE = {}
for f in range(1, FRAMES + 1):     # smooth out the speed changes between landmarks
    win = [raw_s(max(1, min(FRAMES, f + k))) for k in range(-14, 15)]
    S_TABLE[f] = min(float(L), sum(win) / len(win))
S_TABLE[1] = 0.0
for f in range(648, FRAMES + 1):
    S_TABLE[f] = float(L)
def head_s(f): return S_TABLE[max(1, min(FRAMES, f))]

# Arrow body: a thick line that draws itself
cu = bpy.data.curves.new("ArrowLine", "CURVE")
cu.dimensions = "3D"; cu.bevel_depth = 2.6; cu.bevel_resolution = 4; cu.use_fill_caps = True
cu.bevel_factor_mapping_end = "SPLINE"   # points are 1 m apart, so spline = length
sp = cu.splines.new("POLY"); sp.points.add(len(path) - 1)
for i, p in enumerate(path):
    sp.points[i].co = (p.x, p.y, p.z, 1)
line = link(bpy.data.objects.new("ArrowLine", cu), C_HERO)
cu.materials.append(mat("red"))
for f in range(1, FRAMES + 1):
    cu.bevel_factor_end = head_s(f) / L
    cu.keyframe_insert("bevel_factor_end", frame=f)

def arrowhead(name, size=1.0, thick=3.4):
    bm = bmesh.new()
    outline = [(0, 20), (15, -7), (0, -1), (-15, -7)]      # tip, wing, notch, wing (forward = +Y)
    vs = [bm.verts.new((x * size, y * size, -thick / 2)) for x, y in outline]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, thick), verts=[v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_ob(name, bm, (0, 0, 0), "red", C_HERO)
head = arrowhead("ArrowHead")
head.rotation_mode = "QUATERNION"

def path_clearance(x, y, hw):
    lo = None
    for p in path[::4]:
        if abs(p.x - x) < hw + 24 and abs(p.y - y) < hw + 24:
            lo = p.z if lo is None else min(lo, p.z)
    return lo

def tower(name, x, y, w, d, h, m="building"):
    lo = path_clearance(x, y, max(w, d) / 2)
    if lo is not None and h > lo - 28:
        h = max(14, lo - 28)
    box(name, (x, y, h / 2), (w, d, h), m)
    if h > 140 and random.random() < 0.5:
        box(name + "_crown", (x, y, h + 9), (w * 0.62, d * 0.62, 18), m)
    return h

# ---------- Ground, road, sea, beach, desert ----------
box("Ground", (0, 0, -0.5), (60000, 60000, 1), "ground")
box("SheikhZayedRoad", (0, 300, 0.1), (56, 2400, 0.2), "road")
for xo in (-9, 9):
    d = box(f"LaneDash_{xo}", (xo, -900, 0.25), (1.2, 10, 0.1), "white")
    a = d.modifiers.new("lanes", "ARRAY"); a.count = 100; a.relative_offset_displace = (0, 2.4, 0)
box("Zabeel_Park", (FR.x, FR.y, 0.08), (520, 420, 0.15), "park")
box("Beach", (600, COAST_Y - 40, 0.1), (9000, 140, 0.2), "sand")
box("Sea", (600, COAST_Y + 4000, 0.15), (12000, 7940, 0.2), "water")
# Dubai Marina skyline on the far left of the sea run
for i in range(26):
    x, y = random.uniform(-420, 120), random.uniform(4300, 5400)
    box(f"Marina_{i}", (x, y, 0), (30, 30, random.uniform(160, 420)), "building", C_CITY)

# ---------- City ----------
for side in (-1, 1):
    y = -380
    while y < 980:
        w, d = random.uniform(26, 40), random.uniform(26, 40)
        x = side * random.uniform(52, 70)
        if not (side == 1 and y > 120):
            tower(f"SZR_{side}_{int(y)}", x, y, w, d, random.uniform(90, 330))
        y += d + random.uniform(10, 22)
for i in range(110):
    x, y = random.uniform(-520, 820), random.uniform(-500, 2700)
    if abs(x) < 110 and y < 1000: continue
    if (Vector((x, y, 0)) - BK).length < 190: continue
    if abs(x - FR.x) < 300 and abs(y - FR.y) < 260: continue    # keep Zabeel Park open around the Frame
    tower(f"Block_{i}", x, y, random.uniform(24, 46), random.uniform(24, 46),
          random.uniform(40, 230) if y < 1300 else random.uniform(20, 110))
for i in range(140):                                              # far skyline behind the city only
    a = random.uniform(math.pi * 0.55, math.pi * 2.45); r = random.uniform(1700, 2800)
    x, y = BK.x + r * math.cos(a), BK.y + r * math.sin(a)
    if y > COAST_Y - 200: continue
    box(f"Far_{i}", (x, y, 0), (60, 60, random.uniform(60, 360)), "building")
lake = cyl("FountainLake", (BK.x - 20, BK.y - 170, 0.15), 120, 0.3, "water", verts=64); lake.scale = (1.6, 0.55, 1)
box("DubaiMall", (BK.x + 210, BK.y - 120, 14), (220, 140, 28), "building")

# ---------- Landmarks ----------
def burj_khalifa():
    tiers = 16
    for t in range(tiers):
        z0_, z1_ = t * 38, (t + 1) * 38
        wing = 46 * (1 - t / tiers) ** 0.9 + 6
        wid = 17 * (1 - t / tiers * 0.55)
        for k in range(3):
            a = math.radians(90 + k * 120)
            box(f"BK_wing_{t}_{k}", (BK.x + math.cos(a) * wing / 2, BK.y + math.sin(a) * wing / 2, (z0_ + z1_) / 2),
                (wing, wid, z1_ - z0_), "tower", C_LAND, rot=(0, 0, a))
        cyl(f"BK_core_{t}", (BK.x, BK.y, (z0_ + z1_) / 2), 13 * (1 - t / tiers * 0.6), z1_ - z0_, "tower", C_LAND, verts=24)
    top = tiers * 38
    cyl("BK_spire", (BK.x, BK.y, top + (828 - top) / 2), 4.5, 828 - top, "tower", C_LAND, verts=16, r2=0.4)
burj_khalifa()

def dubai_frame():   # 150 m tall, 93 m wide; the arrow flies through the opening along +Y
    leg_w, leg_d, H = 20, 22, 150
    for sx in (-1, 1):
        box(f"Frame_leg_{sx}", (FR.x + sx * (46 - leg_w / 2), FR.y, H / 2), (leg_w, leg_d, H), "frame", C_LAND)
    box("Frame_top", (FR.x, FR.y, H - 11), (93, leg_d, 22), "frame", C_LAND)
    box("Frame_base", (FR.x, FR.y, 2), (93, leg_d + 6, 4), "frame", C_LAND)
dubai_frame()

def burj_al_arab():  # a sail: stacked slabs whose depth follows a curve, a mast behind, a helipad
    box("BAA_island", (SA.x, SA.y + 10, 1.5), (150, 150, 3), "sand", C_LAND, bevel=70)
    H = 321
    for t in range(22):
        z0_, z1_ = t * 13, (t + 1) * 13
        u = (z0_ + z1_) / 2 / 290
        depth = 78 * math.sqrt(max(0.0, 1 - u * u)) + 6
        # the curved sail profile faces the approach (it is seen from the south-west)
        box(f"BAA_sail_{t}", (SA.x + 34 - depth / 2, SA.y, (z0_ + z1_) / 2), (depth, 40 * (1 - u * 0.5), 13), "white", C_LAND)
    cyl("BAA_mast", (SA.x + 40, SA.y, H / 2), 4, H, "tower", C_LAND, verts=12, r2=1.5)
    cyl("BAA_helipad", (SA.x + 30, SA.y - 26, 212), 14, 2, "tower", C_LAND, verts=32)
burj_al_arab()

# ---------- Aqeeq mark (from the logo SVG) ----------
def aqeeq_mark(name, height):
    svg = os.path.join(ROOT, "assets", "logo.svg")
    if not os.path.exists(svg):
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_curve.svg(filepath=svg)
    keep = []
    for o in [o for o in bpy.data.objects if o not in before]:
        m = o.active_material
        col = m.diffuse_color if m else (0, 0, 0, 1)
        if col[0] > 0.4 and col[1] < 0.2:     # the red symbol only, not the wordmark
            keep.append(o)
        else:
            bpy.data.objects.remove(o, do_unlink=True)
    if not keep:
        return None
    for o in keep:
        o.data.extrude = 0.004
        o.data.materials.clear(); o.data.materials.append(mat("red"))
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in keep for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), 0))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), 0))
    piv = link(bpy.data.objects.new(name, None), C_UI)
    for o in keep:
        link(o, C_UI); o.parent = piv; o.location -= (mn + mx) / 2
    s = height / max(1e-6, (mx.y - mn.y))
    piv.scale = (s, s, s * 400)
    piv.rotation_euler = (math.radians(90), 0, 0)   # stands up, faces -Y (towards the camera)
    return piv

crown = aqeeq_mark("AqeeqCrown", 34)
if crown:
    h = tower("AqeeqTower", -66, 60, 34, 34, 150)
    crown.location = (-66, 60, h + 22); crown.rotation_euler.z = math.radians(25)

# ---------- Marketing UI: floating cards that always face the camera ----------
cam = link(bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")), C_CAM)
pops = []

def card(name, loc, scale=1.0):
    e = link(bpy.data.objects.new(name, None), C_UI)
    e.location = loc; e.scale = (scale, scale, scale)
    con = e.constraints.new("TRACK_TO"); con.target = cam; con.track_axis = "TRACK_Z"; con.up_axis = "UP_Y"
    pops.append(e)
    return e

def child(ob, parent, local):
    ob.parent = parent; ob.location = local
    return ob

def pill(name, parent, w, h, m, local=(0, 0, 0)):
    return child(box(name, (0, 0, 0), (w, h, 1.2), m, C_UI, bevel=min(w, h) * 0.49), parent, local)

def chip(name, loc, label, m="white", tm="ink", w=48, dot=True, scale=1.0):
    c = card(name, loc, scale)
    pill(name + "_pill", c, w, 14, m)
    child(text(name + "_txt", label, (0, 0, 0), 5.2, tm), c, (3 if dot else 0, -0.2, 0.8))
    if dot:
        child(sphere(name + "_dot", (0, 0, 0), 2.6, "red" if m == "white" else "white"), c, (-w / 2 + 6, 0, 0.9))
    return c

# Sheikh Zayed Road + Burj Khalifa: SEO / performance
c = card("UI_Search", (-46, -110, 40))
pill("search_bar", c, 74, 13, "white")
child(cyl("search_icon", (0, 0, 0), 2.6, 1.0, "red", C_UI), c, (-29, 0, 0.9))
child(text("search_txt", "marketing agency dubai", (0, 0, 0), 4.2, "ink", align="LEFT"), c, (-23, -0.2, 0.8))
pill("rank_badge", c, 14, 14, "red", (44, 0, 0))
child(text("rank_txt", "#1", (0, 0, 0), 6, "white"), c, (44, -0.2, 0.9))
chip("UI_Reach", (52, 60, 84), "+248% REACH", "red", "white", w=50, dot=False)
h = tower("ChartTower", -96, 330, 40, 40, 120)
for i, bh in enumerate((14, 26, 42)):
    pops.append(box(f"chart_bar_{i}", (-108 + i * 12, 330, h + bh / 2), (8, 8, bh), "red", C_UI))
h = tower("PinTower", -30, 560, 36, 36, 110)
pin = link(bpy.data.objects.new("UI_Pin", None), C_UI); pin.location = (-30, 560, h); pops.append(pin)
child(cyl("pin_tip", (0, 0, 0), 0.0, 22, "red", C_UI, r2=7.5), pin, (0, 0, 11))
child(sphere("pin_head", (0, 0, 0), 9, "red"), pin, (0, 0, 26))
child(sphere("pin_dot", (0, 0, 0), 3.4, "white"), pin, (0, -8, 27))
chip("UI_Lead", (BK.x + 235 * math.cos(a0 + 1.6), BK.y + 235 * math.sin(a0 + 1.6), 330), "NEW LEAD", scale=1.6)
chip("UI_ROAS", (BK.x + 235 * math.cos(a0 + 4.6), BK.y + 235 * math.sin(a0 + 4.6), 560), "ROAS 6.2x", "red", "white", scale=1.6)

# Dubai Frame: branding (swatches, type, brand kit) floating in the opening
for i, m in enumerate(("red", "ink", "paper")):
    c = card(f"UI_Swatch_{m}", (FR.x - 16 + i * 16, FR.y - 6, 112))
    child(box(f"swatch_{m}", (0, 0, 0), (12, 12, 1.2), m if m != "paper" else "white", C_UI, bevel=2.5), c, (0, 0, 0))
c = card("UI_Type", (FR.x - 80, FR.y - 30, 92), 1.2)
pill("type_card", c, 30, 30, "white")
child(text("type_txt", "Aa", (0, 0, 0), 14, "ink"), c, (0, -1, 0.8))
chip("UI_BrandKit", (FR.x + 82, FR.y - 30, 96), "BRAND KIT", "red", "white", w=46, dot=False, scale=1.2)

# Burj Al Arab: social media
for i, (ang, z) in enumerate([(a1 + 0.9, 40), (a1 + 2.2, 80), (a1 + 3.6, 120), (a1 + 5.0, 160)]):
    sphere(f"UI_heart_{i}", (SA.x + 78 * math.cos(ang), SA.y + 78 * math.sin(ang), z + 30), 4.5, "red")
    pops.append(bpy.data.objects[f"UI_heart_{i}"])
chip("UI_Followers", (SA.x + 80 * math.cos(a1 + 1.6), SA.y + 80 * math.sin(a1 + 1.6), 95), "+12K FOLLOWERS", "red", "white", w=62, dot=False, scale=1.2)
chip("UI_Comment", (SA.x + 80 * math.cos(a1 + 4.3), SA.y + 80 * math.sin(a1 + 4.3), 170), "Love this!", scale=1.2)
c = card("UI_Reel", (SA.x - 170, SA.y - 160, 30), 1.4)      # a phone-shaped reel card on the water
pill("reel_phone", c, 20, 36, "ink")
child(cyl("reel_play", (0, 0, 0), 4.5, 1.0, "red", C_UI, verts=3, rot=(0, 0, math.radians(-90))), c, (0, 0, 0.9))

# Sky: ads + videography, with the new air taxi
for name, sk, side_off, z, label, m, tm, w, dot in [
    ("UI_Sponsored", "taxi", -60, 28, "SPONSORED", "white", "ink", 50, True),
    ("UI_CPC", "taxi", 70, 12, "CPC -38%", "red", "white", 44, False),
    ("UI_Rec", "blimp", -70, 20, "REC", "white", "ink", 30, True),
]:
    ss = ctrl_s[KEY[sk]] + (-140 if sk == "taxi" else -260)
    pp, tt = at(ss), tangent(ss)
    sd = tt.cross(Vector((0, 0, 1))).normalized()
    chip(name, pp + sd * side_off + Vector((0, 0, z)), label, m, tm, w=w, dot=dot, scale=1.4)

def air_taxi(name):
    """A generic eVTOL air taxi: pod, wing, V-tail, six rotors. White with a red stripe, no maker's branding."""
    root = link(bpy.data.objects.new(name, None), C_LAND)
    body = child(sphere(name + "_pod", (0, 0, 0), 1.0, "white", C_LAND), root, (0, 0, 0)); body.scale = (2.4, 6.5, 2.2)
    child(box(name + "_glass", (0, 0, 0), (3.4, 3.2, 1.6), "ink", C_LAND), root, (0, 3.6, 0.9))
    child(box(name + "_stripe", (0, 0, 0), (4.9, 7.5, 0.5), "red", C_LAND), root, (0, -0.5, -0.4))
    child(box(name + "_wing", (0, 0, 0), (20, 2.6, 0.5), "white", C_LAND), root, (0, 0.6, 1.8))
    for sx in (-1, 1):
        child(box(name + f"_tail_{sx}", (0, 0, 0), (0.4, 2.4, 4.2), "white", C_LAND, rot=(0, math.radians(35 * sx), 0)), root, (sx * 1.6, -6.4, 2.2))
        for k, (yy, xx) in enumerate(((3.2, 9.6), (-1.8, 9.6), (3.2, 4.8))):
            child(box(name + f"_boom_{sx}_{k}", (0, 0, 0), (0.6, 7, 0.6), "white", C_LAND), root, (sx * xx, yy - 1.2, 1.9))
            child(cyl(name + f"_rotor_{sx}_{k}", (0, 0, 0), 2.6, 0.25, "ink", C_LAND, verts=24), root, (sx * xx, yy + 1.6, 2.7))
    return root
taxi = air_taxi("AirTaxi")
taxi.scale = (1.8, 1.8, 1.8)   # hero prop: a little larger than life so it reads

def dot_text(lines, origin, pitch=1.35, r=0.5):
    """Dot-matrix LED message on the blimp's side, following the hull."""
    F = {"T": ["11111","00100","00100","00100","00100","00100","00100"],
         "E": ["11111","10000","10000","11110","10000","10000","11111"],
         "N": ["10001","11001","10101","10011","10001","10001","10001"],
         "I": ["01110","00100","00100","00100","00100","00100","01110"],
         "K": ["10001","10010","10100","11000","10100","10010","10001"],
         "O": ["01110","10001","10001","10001","10001","10001","01110"],
         "G": ["01110","10001","10000","10111","10001","10001","01111"],
         "D": ["11110","10001","10001","10001","10001","10001","11110"],
         "S": ["01111","10000","10000","01110","00001","00001","11110"],
         "C": ["01110","10001","10000","10000","10000","10001","01110"],
         "R": ["11110","10001","10001","11110","10100","10010","10001"],
         "L": ["10000","10000","10000","10000","10000","10000","11111"],
         "P": ["11110","10001","10001","11110","10000","10000","10000"],
         "A": ["01110","10001","10001","11111","10001","10001","10001"],
         ".": ["00000","00000","00000","00000","00000","01100","01100"],
         " ": ["00000"] * 7}
    bm = bmesh.new()
    for li, line in enumerate(lines):
        width = len(line) * 6 * pitch
        for ci, ch in enumerate(line):
            for row, bits in enumerate(F[ch]):
                for col, bit in enumerate(bits):
                    if bit != "1":
                        continue
                    x = origin.x - width / 2 + (ci * 6 + col) * pitch
                    z = origin.z + (len(lines) * 8 * pitch) / 2 - (li * 9 + row) * pitch
                    dz = z - BL.z
                    xr = (x - BL.x) / (BL_LEN / 2)
                    rr = BL_R * math.sqrt(max(0.0, 1 - xr * xr)) ** 1.0
                    y = BL.y - math.sqrt(max(0.0, rr * rr - dz * dz)) - 0.35
                    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(90), 4, "X")
                    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=r, radius2=r, depth=0.5, matrix=m)
    return mesh_ob("Blimp_LED", bm, (0, 0, 0), "ink", C_LAND)

def blimp():
    hull = sphere("Blimp_hull", BL, 1.0, "white", C_LAND); hull.scale = (BL_LEN / 2, BL_R, BL_R)
    hull.data.polygons.foreach_set("use_smooth", [True] * len(hull.data.polygons))
    for k, rot in enumerate(((0, 0, 0), (math.radians(90), 0, 0))):
        child(box(f"Blimp_fin_{k}", (0, 0, 0), (18, 1.2, 30), "white", C_LAND, bevel=0), hull, (0, 0, 0)).parent = None
        fin = bpy.data.objects[f"Blimp_fin_{k}"]; fin.location = (BL.x - BL_LEN / 2 + 8, BL.y, BL.z); fin.rotation_euler = rot
    box("Blimp_gondola", (BL.x + 8, BL.y, BL.z - BL_R - 2.5), (22, 6, 5), "white", C_LAND, bevel=2.4)
    for i in range(4):
        box(f"Blimp_window_{i}", (BL.x + 1 + i * 4.6, BL.y - 3.1, BL.z - BL_R - 2.5), (2.8, 0.3, 1.8), "ink", C_LAND)
    dot_text(["SEEN. CLICKED.", "SOLD."], Vector((BL.x + 4, 0, BL.z + 1)), pitch=1.2)
    m = aqeeq_mark("Blimp_Mark", 13)
    if m:
        m.location = (BL.x - BL_LEN / 2 + 8, BL.y - 1.0, BL.z + 9)
blimp()

# ---------- Camera: FPV chase; orbit the towers; thread the Frame; land on the end card ----------
cam.data.lens = 24; cam.data.clip_start = 0.5; cam.data.clip_end = 60000
tgt = link(bpy.data.objects.new("CamTarget", None), C_CAM)
con = cam.constraints.new("TRACK_TO"); con.target = tgt; con.track_axis = "TRACK_NEGATIVE_Z"; con.up_axis = "UP_Y"

def smooth(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)

LAG, UP, SIDE = 60, 24, 26
END_POS = BL + Vector((12, -170, -16))
END_TGT = BL + Vector((6, 0, -6))
prev = None
for f in range(1, FRAMES + 1):
    s = head_s(f)
    sl = s - LAG
    base, t = (at(0) + tangent(0) * sl, tangent(0)) if sl < 0 else (at(sl), tangent(sl))
    side = t.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
    hp = at(s)
    # through the Frame: drop in right behind the arrow
    wf = smooth((320 - (Vector((hp.x, hp.y, 0)) - FR).length) / 160) * (1 if hp.y < FR.y + 200 else 0)
    chase = base + Vector((0, 0, UP * (1 - 0.5 * wf))) + side * SIDE * (1 - wf)
    look = at(s + 45)
    # around the towers: orbit outside them and look in
    for C, reach, push, dz, gate in ((BK, 260, 150, -25, hp.z > 120), (SA, 300, 150, 10, hp.y < SA.y + 400)):
        rel = Vector((hp.x - C.x, hp.y - C.y, 0)); d = rel.length
        w = smooth((reach - d) / 110) if gate else 0.0
        if w > 0:
            ang = math.atan2(rel.y, rel.x) - 0.55
            orb = Vector((C.x + (d + push) * math.cos(ang), C.y + (d + push) * math.sin(ang), max(18, hp.z + dz)))
            orb_look = hp.lerp(Vector((C.x, C.y, hp.z + 20)), 0.45)
            chase = chase.lerp(orb, w); look = look.lerp(orb_look, w)
    chase.z = max(chase.z, 10)
    k = smooth((f - 630) / 70)
    pos, tg = chase.lerp(END_POS, k), look.lerp(END_TGT, k)
    if prev is not None:
        pos = prev.lerp(pos, 0.55)
    prev = pos
    cam.location = pos; cam.keyframe_insert("location", frame=f)
    tgt.location = tg; tgt.keyframe_insert("location", frame=f)
scene.camera = cam

# Arrowhead: along the line, flat face turned to the camera
cfc = cam.animation_data.action.fcurves
cam_at = lambda f: Vector([cfc[i].evaluate(f) for i in range(3)])
for f in range(1, FRAMES + 1):
    s = head_s(f); t = tangent(s); p = at(s) + t * 2
    v = cam_at(f) - p; n = v - t * v.dot(t)
    n = n.normalized() if n.length > 1e-4 else Vector((0, 0, 1))
    x = t.cross(n).normalized()
    head.location = p
    head.rotation_quaternion = Matrix((x, t, n)).transposed().to_quaternion()
    head.keyframe_insert("location", frame=f); head.keyframe_insert("rotation_quaternion", frame=f)

# Air taxi: waits over the sea, flies beside the arrow, then peels off up and ahead
taxi.rotation_mode = "QUATERNION"
TAXI_ON, TAXI_OFF = 395, 545
last = None
for f in range(1, FRAMES + 1):
    ff = min(max(f, TAXI_ON), TAXI_OFF)
    s = head_s(ff); t = tangent(s)
    sd = t.cross(Vector((0, 0, 1))).normalized()
    p = at(s) + sd * -30 + Vector((0, 0, 8 + 2.5 * math.sin(ff / 9))) + t * 26
    if f > TAXI_OFF:
        p = p + (t + Vector((0.25, 0, 0.18))).normalized() * (f - TAXI_OFF) * 16
    taxi.location = p
    taxi.rotation_quaternion = t.to_track_quat("Y", "Z")
    taxi.keyframe_insert("location", frame=f); taxi.keyframe_insert("rotation_quaternion", frame=f)

# Cards and props pop in as the camera approaches; the end mark pops when the arrow arrives
for e in pops:
    wpos = e.matrix_world.translation.copy() if e.parent is None else e.location.copy()
    first = next((f for f in range(1, FRAMES + 1) if (cam_at(f) - wpos).length < 330), None)
    if first is None or first < 3:
        continue
    sc = e.scale.copy()
    e.scale = sc * 0.001; e.keyframe_insert("scale", frame=first - 1)
    e.scale = sc * 1.12; e.keyframe_insert("scale", frame=first + 5)
    e.scale = sc; e.keyframe_insert("scale", frame=first + 9)

for ob in (cam, tgt, head):
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
for fc in cu.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"

# ---------- Look: clean greybox, brand red pops ----------
world = bpy.data.worlds.new("Paper"); world.color = lin(PAL["paper"])[:3]; scene.world = world
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light = "FLAT"; sh.color_type = "MATERIAL"
sh.show_shadows = False; sh.show_cavity = True; sh.cavity_type = "BOTH"
sh.show_object_outline = True; sh.object_outline_color = lin(PAL["mute"])[:3]
scene.display.render_aa = "8"
scene.view_settings.view_transform = "Standard"

def render(w, h, tag):
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
    os.makedirs(os.path.join(OUT, tag), exist_ok=True)
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(OUT, tag, "f_")
    bpy.ops.render.render(animation=True)

os.makedirs(OUT, exist_ok=True)
if any(a in ARGS for a in ("--save", "--render-preview", "--render-full")):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "dubai_one_take.blend"))
if "--render-preview" in ARGS:
    render(960, 540, "preview")
if "--render-full" in ARGS:
    render(1920, 1080, "full")
if "--still" in ARGS:
    for f in map(int, ARGS[ARGS.index("--still") + 1].split(",")):
        scene.frame_set(f)
        scene.render.resolution_x, scene.render.resolution_y = 960, 540
        scene.render.filepath = os.path.join(OUT, f"still_{f:03d}.png")
        bpy.ops.render.render(write_still=True)
