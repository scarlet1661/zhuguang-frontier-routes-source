# ART-FUT-SHIP-ROLES-01 (Claude, concept): role-silhouette PROPORTION MODELS for the reserve ship rows of ArtRequests (伯劳 SHRIKE,
# 信天翁 ALBATROSS, 鹳 STORK, 白鹭 EGRET) plus loaders for the existing K-01 / 雪鸮 C-03 v2.1 / 雨燕 S-02 v1 triangles and the GP-007
# interceptor. Lofts and extrusions only, to compare silhouettes at one scale - NOT installable meshes: no collision, sockets, LOD, UV.
# Every size here is a proportion assumption; ArtRequests freezes nothing until Codex gives the ship-type interface.
# World frame = Blender metres of the K-01 source: x starboard, y forward (nose +y), z up.
import json, math
import numpy as np
from gp007_common import octa, rect, loft, ext_x, ext_z, mirror_x, _cap_sides, interceptor, soup, k01
def keyed(keys, cx=0.0):                      # consecutive (y, w, h, cz) octa sections -> one continuous loft
    t = []
    for (y0, w0, h0, c0), (y1, w1, h1, c1) in zip(keys, keys[1:]): t += loft(y0, octa(w0, h0, cx=cx, cz=c0), y1, octa(w1, h1, cx=cx, cz=c1))
    return t
def circ(cx, cy, r, n=20): return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
def loft_z(z0, s0, z1, s1): return _cap_sides([(x, y, z0) for x, y in s0], [(x, y, z1) for x, y in s1])          # sections in (x, y) at two z
def dome(cx, cy, z0, rings):                  # rings: [(dz, r)] from the base up
    t, prev = [], None
    for dz, r in rings:
        if prev is not None: t += loft_z(z0 + prev[0], circ(cx, cy, prev[1]), z0 + dz, circ(cx, cy, r))
        prev = (dz, r)
    return t
def rot_xy(poly, hinge, a):
    c, s = math.cos(a), math.sin(a); hx, hy = hinge
    return [(hx + (x - hx) * c - (y - hy) * s, hy + (x - hx) * s + (y - hy) * c) for x, y in poly]
class Parts(dict):
    def add(self, name, tag, tris, both=False): self[name] = (tag, tris + (mirror_x(tris) if both else []))
# ---------------------------------------------------------------- 伯劳 SHRIKE: light escort. Inverted wedge - armoured bow "shield" widest
# forward of mid-ship, a raised citadel (crew + power) with a dark canopy "mask", one fire-control mast, two hardpoint ENVELOPES (one dorsal
# fore, one ventral aft), twin drives tucked inside the hull width. No outboard pods and no swept fin, so it cannot read as the GP-007 trident.
def shield(w, h, cz, droop, tip=.45):
    """Bow-armour section in (x, z), same 8-point order as octa: a raised centre and sloped armour faces running down to thin shoulder tips
    that droop `droop` m below the keel line - from the front the bow reads as a wide 'Λ', not a box (v2, see README failure record)."""
    zb, zt, a, c = cz - h / 2, cz + h / 2, w / 2, w * .22
    return [(-c, zb), (c, zb), (a, zb - droop), (a, zb - droop + tip), (c, zt), (-c, zt), (-a, zb - droop + tip), (-a, zb - droop)]
def shrike():
    P = Parts()
    P.add("hull_aft", "hull", keyed([(-9.0, 6.6, 2.4, 1.1), (-7.5, 6.8, 2.6, 1.1), (-4.0, 7.4, 2.8, 1.1), (0.0, 9.0, 2.8, 1.1)]))
    S = [(0.0, shield(9.0, 2.8, 1.1, 0.0)), (2.5, shield(10.8, 2.6, 1.05, .35)), (5.0, shield(10.6, 2.6, 1.0, .45)), (7.5, shield(7.0, 2.4, .9, .3)),
         (9.5, octa(3.2, 1.6, cz=.3)), (11.0, octa(.8, .5, cz=-.45))]
    P.add("bow_shield", "armour", sum((loft(y0, s0, y1, s1) for (y0, s0), (y1, s1) in zip(S, S[1:])), []))
    P.add("citadel", "citadel", keyed([(-5.0, 3.6, 1.2, 2.9), (-3.5, 4.4, 1.6, 3.0), (3.0, 4.4, 1.6, 3.0), (4.6, 3.6, 1.2, 2.8)]))
    P.add("canopy_mask", "canopy", loft(3.0, [(-1.9, 3.0), (1.9, 3.0), (1.5, 3.75), (-1.5, 3.75)], 4.7, [(-1.6, 2.5), (1.6, 2.5), (1.2, 3.1), (-1.2, 3.1)]))
    P.add("fc_mast", "sensor", ext_x([(-2.4, 3.7), (-1.0, 3.7), (-1.6, 4.35), (-2.4, 4.35)], -.14, .14) + ext_z([(-.35, -2.6), (.35, -2.6), (.35, -1.5), (-.35, -1.5)], 4.3, 4.6))
    P.add("maint_spine", "maint", ext_z([(-.8, -8.6), (.8, -8.6), (.8, -5.0), (-.8, -5.0)], 2.2, 2.6))
    P.add("radiators", "maint", ext_x([(-7.0, .7), (-4.0, .7), (-4.0, 1.6), (-7.0, 1.6)], 3.42, 3.58), both=True)
    P.add("h1_ring", "hardpoint", ext_z(circ(0, 6.2, .85), 2.05, 2.5) + dome(0, 6.2, 2.5, [(0, .8), (.25, .65), (.38, .3)]) + loft(6.6, rect(-.09, .09, 2.6, 2.75), 8.2, rect(-.08, .08, 2.61, 2.74)))
    P.add("h2_ring", "hardpoint", ext_z(circ(0, -5.0, .85), -.75, -.25) + loft(-6.6, rect(-.09, .09, -.62, -.47), -5.4, rect(-.08, .08, -.61, -.48)))
    P.add("drive_cowls", "propulsion", keyed([(-10.6, 2.2, 2.1, 1.2), (-7.0, 2.4, 2.3, 1.2)], cx=2.0), both=True)
    P.add("nozzles", "nozzle", keyed([(-11.0, 1.7, 1.6, 1.2), (-10.6, 1.9, 1.8, 1.2)], cx=2.0), both=True)
    return P
# ---------------------------------------------------------------- 信天翁 ALBATROSS: light long-range survey. Longest light hull (long-range
# life support), observation dome behind the cockpit, dorsal sensor spine with a dish, two long narrow passive sensor arrays mounted HIGH on the
# back that sweep back about their trailing-root hinge to lie flat on the back either side of the spine for ports / landing (like the bird's
# folded wings), so the stowed planform is just the hull. Two ventral probe tubes, a stowed sampling arm, one main drive.
# v2: v1 (30.4 m, flank-mounted arrays stowed along the aft flanks, 12.3 m wide) overlapped 雪鸮 C-03 at the same scale - see README.
ARRAY_DEPLOYED = [(1.4, 2.1), (14.4, -1.7), (14.4, -2.7), (1.4, 0.4)]          # starboard array plate (x, y), z 3.45..3.58 on the back
ARRAY_HINGE = (1.4, 0.4)                                                       # trailing-root corner, on a dorsal root fairing
ARRAY_Z = (3.45, 3.58)
def array_stow_angle():                                                        # rotate so the trailing edge runs straight aft
    (hx, hy), (tx, ty) = ARRAY_HINGE, ARRAY_DEPLOYED[2]
    return -math.pi / 2 - math.atan2(ty - hy, tx - hx)
def array_poly(f):                                                             # f = 0 deployed .. 1 stowed
    return rot_xy(ARRAY_DEPLOYED, ARRAY_HINGE, f * array_stow_angle())
def albatross(arrays="stowed"):
    P = Parts()
    P.add("hull_fore", "hull", keyed([(9.0, 6.2, 3.4, 1.6), (12.5, 5.4, 3.2, 1.6), (15.0, 3.0, 2.2, 1.5), (17.0, .6, .5, 1.4)]))
    P.add("habitat", "habitat", keyed([(-6.0, 6.2, 3.4, 1.6), (9.0, 6.2, 3.4, 1.6)]))
    P.add("hull_aft", "hull", keyed([(-14.5, 4.6, 2.8, 1.6), (-11.0, 5.4, 3.0, 1.6), (-6.0, 6.2, 3.4, 1.6)]))
    P.add("canopy", "canopy", loft(12.4, [(-2.0, 3.05), (2.0, 3.05), (1.6, 3.35), (-1.6, 3.35)], 14.4, [(-1.2, 2.65), (1.2, 2.65), (.9, 2.85), (-.9, 2.85)]))
    P.add("obs_dome", "observe", dome(0, 10.6, 3.2, [(0, 1.3), (.55, 1.15), (.9, .8), (1.05, .3)]))
    P.add("sensor_spine", "sensor", ext_x([(-12.0, 3.2), (6.8, 3.2), (6.3, 3.65), (-11.5, 3.65)], -.3, .3) + ext_z(circ(0, 5.0, 1.5), 3.65, 3.85))
    P.add("array_root", "array", ext_z([(1.1, 0.0), (1.75, 0.0), (1.75, 2.6), (1.1, 2.6)], 3.25, 3.5), both=True)
    f = {"deployed": 0.0, "stowed": 1.0}[arrays]
    P.add("arrays", "array", ext_z(array_poly(f), *ARRAY_Z), both=True)
    P.add("probe_tubes", "probe", keyed([(7.0, .8, .8, -.3), (12.5, .8, .8, -.15)], cx=1.1), both=True)
    P.add("sample_arm", "sample", ext_z([(-.35, -10.5), (.35, -10.5), (.35, -5.0), (-.35, -5.0)], -.55, -.05))
    P.add("main_drive", "propulsion", keyed([(-17.0, 3.0, 2.8, 1.6), (-14.5, 3.6, 3.0, 1.6)]))
    P.add("nozzle", "nozzle", keyed([(-17.4, 2.4, 2.2, 1.6), (-17.0, 2.8, 2.6, 1.6)]))
    return P
# ---------------------------------------------------------------- 鹳 STORK: medium engineering (far reserve). Spine with an open forward
# repair cradle (the "bill"), ONE crane boom raised over it, a workshop block, crew block with a raised bridge, three drives. The cradle and
# boom are the two tool modules that have a gameplay object behind them (repair another ship / lift construction modules); no extra arms.
def stork():
    P = Parts()
    P.add("drives", "propulsion", keyed([(-31.0, 12.0, 7.5, 4.2), (-25.0, 14.0, 9.0, 4.5)]))
    for i, cx in enumerate((-4.0, 0.0, 4.0)): P.add("nozzle%d" % i, "nozzle", keyed([(-32.0, 2.6, 2.6, 4.2), (-31.0, 3.0, 3.0, 4.2)], cx=cx))
    P.add("crew_block", "crew", keyed([(-25.0, 14.0, 9.0, 4.5), (-10.0, 14.0, 9.0, 4.5)]))
    P.add("bridge", "bridge", keyed([(-20.0, 6.0, 3.4, 10.5), (-13.0, 6.0, 3.4, 10.5), (-11.5, 4.5, 2.4, 10.3)]))
    P.add("bridge_glass", "canopy", loft(-12.9, [(-2.6, 10.2), (2.6, 10.2), (2.2, 11.0), (-2.2, 11.0)], -11.6, [(-2.0, 9.9), (2.0, 9.9), (1.6, 10.6), (-1.6, 10.6)]))
    P.add("workshop", "workshop", keyed([(-10.0, 14.0, 9.0, 4.5), (5.0, 14.0, 8.0, 4.2), (7.0, 11.0, 6.0, 3.8)]))
    P.add("keel_spine", "hull", keyed([(7.0, 4.0, 3.6, 2.8), (30.0, 3.4, 3.0, 2.6)]))
    P.add("cradle_arms", "cradle", keyed([(6.0, 2.4, 4.4, 3.0), (28.0, 2.4, 4.4, 3.0), (31.0, 1.2, 2.6, 2.6)], cx=8.4), both=True)
    beams = []
    for yc in (10.0, 18.0, 26.0): beams += loft(yc - .5, rect(-8.4, 8.4, .9, 1.7), yc + .5, rect(-8.4, 8.4, .9, 1.7))
    P.add("cradle_beams", "cradle", beams)
    P.add("boom", "boom", ext_z([(-.6, 1.0), (.6, 1.0), (.6, 3.0), (-.6, 3.0)], 8.2, 10.0) + loft(2.0, rect(-.5, .5, 8.5, 9.5), 30.0, rect(-.4, .4, 15.1, 15.9))
          + ext_z([(-.08, 29.9), (.08, 29.9), (.08, 30.1), (-.08, 30.1)], 9.0, 15.1))
    return P
# ---------------------------------------------------------------- 白鹭 EGRET: medium passenger / medical (far reserve). Slim white hull, the
# bridge carried forward on a narrow "neck", one passenger body with a window band and visible lifeboat pods (safety space), a slim fin.
def egret():
    P = Parts()
    P.add("bridge", "bridge", keyed([(30.0, .8, .6, 6.2), (28.0, 3.6, 2.6, 6.3), (24.0, 5.2, 3.6, 6.4), (20.0, 4.6, 3.2, 6.0)]))
    P.add("bridge_glass", "canopy", loft(26.2, [(-2.3, 7.2), (2.3, 7.2), (1.8, 7.9), (-1.8, 7.9)], 28.4, [(-1.4, 6.9), (1.4, 6.9), (1.0, 7.4), (-1.0, 7.4)]))
    P.add("neck", "crew", keyed([(20.0, 4.6, 3.2, 6.0), (13.0, 4.4, 3.6, 5.2)]))
    P.add("passenger_body", "passenger", keyed([(13.0, 4.4, 3.6, 5.2), (8.5, 11.0, 8.0, 4.6), (-16.0, 11.0, 8.0, 4.6)]))
    P.add("window_band", "canopy", ext_x([(-14.0, 5.2), (6.0, 5.2), (6.0, 5.8), (-14.0, 5.8)], 5.42, 5.6), both=True)
    pods = []
    for yc in (-13.0, -8.0, -3.0, 2.0): pods += ext_x([(yc - 1.5, 3.2), (yc + 1.5, 3.2), (yc + 1.5, 4.4), (yc - 1.5, 4.4)], 5.3, 5.85)
    P.add("lifeboats", "lifeboat", pods, both=True)
    P.add("aft", "propulsion", keyed([(-16.0, 11.0, 8.0, 4.6), (-24.0, 9.0, 6.6, 4.6), (-27.0, 8.0, 6.0, 4.6)]))
    P.add("nozzles", "nozzle", keyed([(-28.5, 2.6, 2.6, 4.4), (-27.0, 3.0, 3.0, 4.4)], cx=2.4), both=True)
    P.add("fin", "hull", ext_x([(-26.0, 8.4), (-17.0, 8.4), (-21.0, 12.0), (-25.5, 12.0)], -.2, .2))
    return P
# ---------------------------------------------------------------- existing ships (read-only triangle dumps)
def dumped(npz, js, keep):
    T = np.load(npz)["tris"].astype(np.float64); OB = json.load(open(js, encoding="utf-8"))["objects"]; sel, k = [], 0
    for o in OB:
        if o["collections"][0] in keep: sel.append(np.arange(k, k + o["triangles"]))
        k += o["triangles"]
    assert k == len(T); return T[np.concatenate(sel)]
def bounds(T):
    A = T.reshape(-1, 3); return A.min(0), A.max(0)
