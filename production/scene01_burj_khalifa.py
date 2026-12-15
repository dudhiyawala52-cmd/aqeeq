"""
Aqeeq: "Dubai in one take". Scene 1, Burj Khalifa.

A greybox (blockout) scene for AI video restyling. The camera chases a brand-red growth
arrow, drawn like a rising chart line. It runs up Sheikh Zayed Road past floating marketing UI,
spirals up Burj Khalifa and shoots out over the spire, heading for the Dubai Frame (scene 2).

Run (from the repository root):
  blender -b -P production/scene01_burj_khalifa.py -- --save           # build + save .blend
  blender -b -P production/scene01_burj_khalifa.py -- --render-preview # build + render a small preview
  blender -b -P production/scene01_burj_khalifa.py -- --render-full    # build + render 1920x1080 (landscape)

Units are metres. +Y is "north" (towards the Dubai Frame).
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "out")

FPS = 24
FRAMES = 288           # 12 s
ARROW_END = 236        # arrow finishes drawing
REVEAL_START = 226     # camera starts pulling back to the wide reveal

# ---------- Brand palette ----------
def lin(hexstr):
    h = hexstr.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)

PAL = {
    "red":      "#E31E24",  # logo red, the hero colour
    "ink":      "#2B2A29",  # logo wordmark
    "paper":    "#F8F7F5",
    "white":    "#FFFFFF",
    "building": "#E6E3DD",
    "tower":    "#D9DCDF",
    "ground":   "#EEEBE5",
    "road":     "#4A4846",
    "water":    "#CED9D8",
    "mute":     "#7C7C7B",
}
MATS = {}
def mat(name):
    if name not in MATS:
        m = bpy.data.materials.new(name)
        m.diffuse_color = lin(PAL[name])
        m.roughness = 0.6
        MATS[name] = m
    return MATS[name]

def assign(ob, name):
    ob.data.materials.clear()
    ob.data.materials.append(mat(name))
    return ob

# ---------- Reset ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, FRAMES
scene.render.fps = FPS
random.seed(26)

def coll(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c
C_CITY, C_HERO, C_UI, C_CAM = coll("City"), coll("Arrow"), coll("Marketing UI"), coll("Camera")

def link(ob, c):
    for old in ob.users_collection:
        old.objects.unlink(ob)
    c.objects.link(ob)
    return ob

def box(name, loc, size, m, c=C_CITY, bevel=0.0):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel:   # round only the edges that run through the thickness: a pill / rounded card
        edges = [e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).normalized().z) > 0.99]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=8, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    link(ob, c)
    return assign(ob, m)

def cyl(name, loc, r, depth, m, c=C_CITY, verts=32, r2=None, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r,
                          radius2=r if r2 is None else r2, depth=depth)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc; ob.rotation_euler = rot
    link(ob, c)
    return assign(ob, m)

def sphere(name, loc, r, m, c=C_UI):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=r)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    link(ob, c)
    return assign(ob, m)

def text(name, body, loc, size, m, c=C_UI, align="CENTER"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = size * 0.06
    cu.align_x = align
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new(name, cu)
    ob.location = loc
    link(ob, c)
    cu.materials.append(mat(m))
    return ob

# ---------- The arrow path (a rising chart line that wraps Burj Khalifa) ----------
BK = Vector((350, 700, 0))

def catmull(pts, per=24):
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(per):
            t = k / per
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1])
    return out

ctrl = [Vector(v) for v in [
    (0, -520, 3), (0, -420, 10), (2, -300, 34), (6, -230, 26),   # rise, small dip
    (10, -110, 66), (16, -10, 58),                              # rise, dip: a chart line
    (40, 130, 112), (110, 300, 150), (200, 470, 185),           # peel off towards Burj Khalifa
]]
a0 = math.atan2(470 - BK.y, 200 - BK.x)
turns, z0, z1, r0, r1 = 1.75, 205, 690, 100, 46
N = 42
for i in range(1, N + 1):
    u = i / N
    a = a0 + u * turns * 2 * math.pi
    r = r0 + (r1 - r0) * u
    ctrl.append(Vector((BK.x + r * math.cos(a), BK.y + r * math.sin(a), z0 + (z1 - z0) * u)))
ae = a0 + turns * 2 * math.pi
ctrl += [Vector((BK.x + 22 * math.cos(ae + 0.7), BK.y + 22 * math.sin(ae + 0.7), 790)),
         Vector((BK.x + 4, BK.y + 40, 905)),
         Vector((BK.x + 10, BK.y + 150, 990))]                     # out over the spire, heading north

dense = catmull(ctrl)
# resample to an even 1 m spacing
path = [dense[0]]
acc = 0.0
for i in range(1, len(dense)):
    a, b = dense[i - 1], dense[i]
    seg = (b - a).length
    while acc + seg >= 1.0:
        t = (1.0 - acc) / seg
        a = a + (b - a) * t
        seg = (b - a).length
        path.append(a.copy())
        acc = 0.0
    acc += seg
path.append(dense[-1])
L = len(path) - 1

def at(s):
    s = max(0.0, min(L, s))
    i = int(s); f = s - i
    if i >= L:
        return path[-1].copy()
    return path[i].lerp(path[i + 1], f)

def tangent(s):
    a, b = at(s - 2), at(s + 2)
    if (b - a).length < 1e-6:
        return Vector((0, 1, 0))
    return (b - a).normalized()

def ease(u):
    u = max(0.0, min(1.0, u))
    return 0.62 * u + 0.38 * (u * u * (3 - 2 * u))

def head_s(f):
    return L * ease((f - 1) / (ARROW_END - 1))

# Arrow body: a thick tube that draws itself
cu = bpy.data.curves.new("ArrowLine", "CURVE")
cu.dimensions = "3D"
cu.bevel_depth = 2.4
cu.bevel_resolution = 4
cu.use_fill_caps = True
cu.bevel_factor_mapping_end = "SPLINE"   # points are 1 m apart, so spline = length
sp = cu.splines.new("POLY")
sp.points.add(len(path) - 1)
for i, p in enumerate(path):
    sp.points[i].co = (p.x, p.y, p.z, 1)
line = bpy.data.objects.new("ArrowLine", cu)
link(line, C_HERO)
cu.materials.append(mat("red"))

# Arrow head: a flat, notched arrowhead (like a chart's "up" arrow) riding the tip of the line.
# Keyed later, once the camera exists, so its flat face always turns towards the camera.
def arrowhead(name, size=1.0, thick=3.2):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    outline = [(0, 19), (14, -7), (0, -1), (-14, -7)]      # tip, wing, notch, wing (forward = +Y)
    vs = [bm.verts.new((x * size, y * size, -thick / 2)) for x, y in outline]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, thick), verts=[v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    link(ob, C_HERO)
    return assign(ob, "red")

head = arrowhead("ArrowHead")
head.scale = (1, 1, 1); head.keyframe_insert("scale", frame=REVEAL_START)
head.scale = (2.2, 2.2, 2.2); head.keyframe_insert("scale", frame=FRAMES - 10)
head.rotation_mode = "QUATERNION"
for f in range(1, FRAMES + 1):
    cu.bevel_factor_end = head_s(f) / L
    cu.keyframe_insert("bevel_factor_end", frame=f)
# thicken the line for the wide reveal so it still reads from far away
cu.bevel_depth = 2.4; cu.keyframe_insert("bevel_depth", frame=REVEAL_START)
cu.bevel_depth = 5.5; cu.keyframe_insert("bevel_depth", frame=FRAMES - 10)

def path_clearance(x, y, hw):
    """Lowest arrow height passing over this footprint, or None if it never does."""
    lo = None
    for p in path[::4]:
        if abs(p.x - x) < hw + 22 and abs(p.y - y) < hw + 22:
            lo = p.z if lo is None else min(lo, p.z)
    return lo

# ---------- City ----------
box("Ground", (0, 300, -0.5), (60000, 60000, 1), "ground")
box("SheikhZayedRoad", (0, 300, 0.1), (56, 3000, 0.2), "road")
dash = box("LaneDash", (-9, -1100, 0.25), (1.2, 10, 0.1), "white")
arr = dash.modifiers.new("lanes", "ARRAY"); arr.count = 120; arr.relative_offset_displace = (0, 2.4, 0)
dash2 = box("LaneDash2", (9, -1100, 0.25), (1.2, 10, 0.1), "white")
arr = dash2.modifiers.new("lanes", "ARRAY"); arr.count = 120; arr.relative_offset_displace = (0, 2.4, 0)

def tower(name, x, y, w, d, h):
    lo = path_clearance(x, y, max(w, d) / 2)
    if lo is not None and h > lo - 28:
        h = max(18, lo - 28)
    box(name, (x, y, h / 2), (w, d, h), "building")
    if h > 140 and random.random() < 0.5:   # stepped crown
        box(name + "_crown", (x, y, h + 9), (w * 0.62, d * 0.62, 18), "building")
    return h

# Sheikh Zayed Road towers, both sides
for side in (-1, 1):
    y = -560
    while y < 1000:
        w = random.uniform(26, 40); d = random.uniform(26, 40)
        x = side * random.uniform(52, 70)
        if not (side == 1 and y > 120):          # leave the corridor to Burj Khalifa open
            tower(f"SZR_{side}_{int(y)}", x, y, w, d, random.uniform(90, 330))
        y += d + random.uniform(10, 22)
# second row and downtown blocks
for i in range(90):
    x = random.uniform(-520, 620); y = random.uniform(-600, 1300)
    if abs(x) < 110: continue
    if (Vector((x, y, 0)) - BK).length < 190: continue
    tower(f"Block_{i}", x, y, random.uniform(24, 46), random.uniform(24, 46), random.uniform(40, 230))
# far skyline ring, fills the horizon
for i in range(140):
    a = random.uniform(0, 2 * math.pi); r = random.uniform(1500, 2600)
    box(f"Far_{i}", (BK.x + r * math.cos(a), BK.y + r * math.sin(a), 0), (60, 60, random.uniform(60, 360)), "building").location.z = 0

# Dubai Fountain lake and Dubai Mall
lake = cyl("FountainLake", (BK.x - 20, BK.y - 170, 0.15), 120, 0.3, "water", verts=64)
lake.scale = (1.6, 0.55, 1)
box("DubaiMall", (BK.x + 210, BK.y - 120, 14), (220, 140, 28), "building")

# Burj Khalifa: a Y-shaped stepped tower (three wings around a core), then the spire
def burj():
    tiers = 16
    for t in range(tiers):
        z0_, z1_ = t * 38, (t + 1) * 38
        wing = 46 * (1 - t / tiers) ** 0.9 + 6
        wid = 17 * (1 - t / tiers * 0.55)
        for k in range(3):
            a = math.radians(90 + k * 120 + (t % 3) * 0)
            cx = BK.x + math.cos(a) * wing / 2
            cy = BK.y + math.sin(a) * wing / 2
            b = box(f"BK_wing_{t}_{k}", (cx, cy, (z0_ + z1_) / 2), (wing, wid, z1_ - z0_), "tower")
            b.rotation_euler.z = a
        cyl(f"BK_core_{t}", (BK.x, BK.y, (z0_ + z1_) / 2), 13 * (1 - t / tiers * 0.6), z1_ - z0_, "tower", verts=24)
    top = tiers * 38
    cyl("BK_spire", (BK.x, BK.y, top + (828 - top) / 2), 4.5, 828 - top, "tower", verts=16, r2=0.4)
burj()

# ---------- Aqeeq mark as a crown sign on a tower facing the road ----------
def aqeeq_crown():
    svg = os.path.join(ROOT, "assets", "logo.svg")
    if not os.path.exists(svg):
        return
    before = set(bpy.data.objects)
    bpy.ops.import_curve.svg(filepath=svg)
    new = [o for o in bpy.data.objects if o not in before]
    keep = []
    for o in new:
        m = o.active_material
        col = m.diffuse_color if m else (0, 0, 0, 1)
        if col[0] > 0.4 and col[1] < 0.2:     # the red symbol only, not the wordmark
            keep.append(o)
        else:
            bpy.data.objects.remove(o, do_unlink=True)
    if not keep:
        return
    for o in keep:
        o.data.extrude = 0.004
        o.data.materials.clear(); o.data.materials.append(mat("red"))
    # measure, then scale to ~34 m tall and stand it on the roof of a tower beside the road
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in keep for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), 0))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), 0))
    piv = bpy.data.objects.new("AqeeqMark", None); link(piv, C_UI)
    for o in keep:
        link(o, C_UI)
        o.parent = piv
        o.location -= (mn + mx) / 2
    s = 34 / max(1e-6, (mx.y - mn.y))
    piv.scale = (s, s, s * 400)
    h = tower("AqeeqTower", -66, 60, 34, 34, 150)
    piv.location = (-66, 60, h + 22)
    piv.rotation_euler = (math.radians(90), 0, math.radians(-90 + 25))  # faces the oncoming camera
aqeeq_crown()

# ---------- Marketing UI: floating cards that always face the camera ----------
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
link(cam, C_CAM)
cards = []

def card(name, loc):
    e = bpy.data.objects.new(name, None)
    e.location = loc
    link(e, C_UI)
    con = e.constraints.new("TRACK_TO")
    con.target = cam; con.track_axis = "TRACK_Z"; con.up_axis = "UP_Y"
    cards.append(e)
    return e

def child(ob, parent, local):
    ob.parent = parent
    ob.location = local
    return ob

def pill(name, parent, w, h, m, local=(0, 0, 0)):
    return child(box(name, (0, 0, 0), (w, h, 1.2), m, C_UI, bevel=min(w, h) * 0.49), parent, local)

# 1. Search bar: "marketing agency dubai" with a #1 badge
c = card("UI_Search", (-46, -300, 42))
pill("search_bar", c, 74, 13, "white")
child(cyl("search_icon", (0, 0, 0), 2.6, 1.0, "red", C_UI, rot=(0, 0, 0)), c, (-29, 0, 0.9))
child(text("search_txt", "marketing agency dubai", (0, 0, 0), 4.2, "ink", align="LEFT"), c, (-23, -0.2, 0.8))
b = pill("rank_badge", c, 14, 14, "red", (44, 0, 0))
child(text("rank_txt", "#1", (0, 0, 0), 6, "white"), c, (44, -0.2, 0.9))

# 2. Reach chip
c = card("UI_Reach", (52, -90, 76))
pill("reach_pill", c, 50, 13, "red")
child(text("reach_txt", "+248% REACH", (0, 0, 0), 5, "white"), c, (0, -0.2, 0.8))

# 3. Video card (social / videography)
c = card("UI_Video", (-54, 120, 112))
pill("video_card", c, 44, 27, "ink")
child(cyl("play", (0, 0, 0), 6, 1.0, "red", C_UI, verts=3, rot=(0, 0, math.radians(0))), c, (0, 2, 0.9))
pill("video_bar", c, 34, 2.2, "white", (0, -9.5, 0.8))
pill("video_prog", c, 14, 2.3, "red", (-10, -9.5, 1.0))

# 4. Bar chart on a rooftop (results)
h = tower("ChartTower", -96, 330, 40, 40, 120)
for i, bh in enumerate((14, 26, 42)):
    box(f"chart_bar_{i}", (-108 + i * 12, 330, h + bh / 2), (8, 8, bh), "red", C_UI)

# 5. Map pin (local SEO / Google Maps)
h = tower("PinTower", 96, 400, 36, 36, 110)
cyl("pin_tip", (96, 400, h + 11), 0.0, 22, "red", C_UI, r2=7.5).rotation_euler = (0, 0, 0)
sphere("pin_head", (96, 400, h + 26), 9, "red")
sphere("pin_dot", (96, 392, h + 27), 3.4, "white")

# 6. Cards orbiting Burj Khalifa
for name, label, ang, z, m, tm in [
    ("UI_Lead", "NEW LEAD", a0 + 1.4, 330, "white", "ink"),
    ("UI_ROAS", "ROAS 6.2x", a0 + 3.3, 470, "red", "white"),
    ("UI_Likes", "12.4K", a0 + 5.6, 610, "white", "ink"),
]:
    r = 150
    c = card(name, (BK.x + r * math.cos(ang), BK.y + r * math.sin(ang), z))
    c.scale = (1.8, 1.8, 1.8)
    pill(name + "_pill", c, 46, 14, m)
    child(text(name + "_txt", label, (0, 0, 0), 5.2, tm), c, (3, -0.2, 0.8))
    child(sphere(name + "_dot", (0, 0, 0), 2.6, "red" if m == "white" else "white"), c, (-17, 0, 0.9))

# ---------- Camera: FPV chase, then pull back for the reveal ----------
cam.data.lens = 24
cam.data.clip_start = 0.5
cam.data.clip_end = 60000
tgt = bpy.data.objects.new("CamTarget", None); link(tgt, C_CAM)
con = cam.constraints.new("TRACK_TO")
con.target = tgt; con.track_axis = "TRACK_NEGATIVE_Z"; con.up_axis = "UP_Y"

WIDE_POS = Vector((BK.x + 720, BK.y - 960, 420))
WIDE_TGT = Vector((BK.x, BK.y + 40, 540))
LAG, UP, SIDE = 60, 24, 26   # off to the side, so the arrow reads in profile

def smooth(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)

prev = None
for f in range(1, FRAMES + 1):
    s = head_s(f)
    sl = s - LAG
    if sl < 0:
        base = at(0) + tangent(0) * sl
        t = tangent(0)
    else:
        base, t = at(sl), tangent(sl)
    side = t.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
    chase = base + Vector((0, 0, UP)) + side * SIDE
    look = at(s + 45)
    # Near the tower: orbit outside it and look in, so the red line is seen wrapping Burj Khalifa
    hp = at(s)
    rel = Vector((hp.x - BK.x, hp.y - BK.y, 0))
    d = rel.length
    w = smooth((260 - d) / 110)
    if w > 0:
        ang = math.atan2(rel.y, rel.x) - 0.55
        orb = Vector((BK.x + (d + 150) * math.cos(ang), BK.y + (d + 150) * math.sin(ang), hp.z - 25))
        orb_look = hp.lerp(Vector((BK.x, BK.y, hp.z + 20)), 0.45)
        chase = chase.lerp(orb, w)
        look = look.lerp(orb_look, w)
    k = smooth((f - REVEAL_START) / (FRAMES - REVEAL_START - 6))
    pos = chase.lerp(WIDE_POS, k)
    tg = look.lerp(WIDE_TGT, k)
    if prev is not None:                    # light damping, keeps it smooth like a drone
        pos = prev.lerp(pos, 0.55)
    prev = pos
    cam.location = pos; cam.keyframe_insert("location", frame=f)
    tgt.location = tg; tgt.keyframe_insert("location", frame=f)
scene.camera = cam

# Key the arrowhead: points along the line, flat face turned to the camera
cfc = cam.animation_data.action.fcurves
for f in range(1, FRAMES + 1):
    sh_ = head_s(f)
    t = tangent(sh_)
    p = at(sh_) + t * 2
    c = Vector([cfc[i].evaluate(f) for i in range(3)])
    v = c - p
    n = v - t * v.dot(t)
    n = n.normalized() if n.length > 1e-4 else Vector((0, 0, 1))
    x = t.cross(n).normalized()
    head.location = p
    head.rotation_quaternion = Matrix((x, t, n)).transposed().to_quaternion()
    head.keyframe_insert("location", frame=f)
    head.keyframe_insert("rotation_quaternion", frame=f)

# Cards pop in as the camera approaches
for e in cards + [o for o in bpy.data.objects if o.name.startswith(("chart_bar", "pin_"))]:
    first = None
    for f in range(1, FRAMES + 1):
        cam_loc = cam.animation_data.action.fcurves
        p = Vector([cam_loc[i].evaluate(f) for i in range(3)])
        if (p - e.matrix_world.translation if e.parent is None else p - e.location).length < 320:
            first = f; break
    if first is None or first < 3:
        continue
    sc = e.scale.copy()
    e.scale = sc * 0.001; e.keyframe_insert("scale", frame=first - 1)
    e.scale = sc * 1.12; e.keyframe_insert("scale", frame=first + 5)
    e.scale = sc; e.keyframe_insert("scale", frame=first + 9)

# Constant-speed camera keys (no Bezier ease between per-frame keys)
for ob in (cam, tgt, head, line):
    ad = ob.animation_data if ob.type != "CURVE" else ob.data.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"

# ---------- Look: clean greybox, brand red pops ----------
world = bpy.data.worlds.new("Paper"); world.color = lin(PAL["paper"])[:3]
scene.world = world
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light = "FLAT"            # graphic look: colour stays true to the palette
sh.color_type = "MATERIAL"
sh.show_shadows = False
sh.show_cavity = True
sh.cavity_type = "BOTH"
sh.show_object_outline = True
sh.object_outline_color = lin(PAL["mute"])[:3]
scene.display.shadow_focus = 0.6
scene.display.light_direction = (0.45, -0.35, 0.82)
scene.display.render_aa = "8"
scene.view_settings.view_transform = "Standard"

def render(w, h, step=1, tag="preview"):
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    scene.frame_step = step
    os.makedirs(os.path.join(OUT, tag), exist_ok=True)
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(OUT, tag, "f_")
    bpy.ops.render.render(animation=True)

os.makedirs(OUT, exist_ok=True)
if "--save" in ARGS or "--render-preview" in ARGS or "--render-full" in ARGS:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "scene01_burj_khalifa.blend"))
if "--render-preview" in ARGS:
    render(960, 540, tag="preview")
if "--render-full" in ARGS:
    render(1920, 1080, tag="full")
if "--still" in ARGS:   # e.g. --still 20,100,160
    for f in map(int, ARGS[ARGS.index("--still") + 1].split(",")):
        scene.frame_set(f)
        scene.render.resolution_x, scene.render.resolution_y = 960, 540
        scene.render.filepath = os.path.join(OUT, f"still_{f:03d}.png")
        bpy.ops.render.render(write_still=True)
