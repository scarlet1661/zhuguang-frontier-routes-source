# ART-GP-007-P1 interceptor greybox v1 (Claude, MAIN220): shell definitions in pure numpy (no Blender).
# Proportions come from the frozen concept ART-GP-007-interceptor-concept source/gp007_common.py interceptor() (read only), scaled to the
# 12 m sample: 1 concept metre = S cm (contract proportionalScaleFromConcept 0.69164265129683).  Concept frame: x starboard, y forward,
# z up (m).  Build frame = Blender cm: +X forward, +Y port, +Z up (right-handed); UE = (x, -y, z).  Every shell is closed; joints between
# shells are embedded (no coplanar contact), moving parts keep functional gaps.  Construction sizes (lips, gaps, plate thickness) are in
# final cm; CM converts them to concept metres.  Suffix _l = port (UE -Y), _r = starboard (UE +Y).
import math
import numpy as np
S = 1200.0 / 17.35; CM = 1.0 / S
J = -6.7                                                     # hull / main drive joint station (concept y; concept had -6.0, moved aft so the pylon roots sit on the hull only)
def P(xc, yc, zc): return (S * yc, -S * xc, S * zc)
def octa(w, h, cx=0.0, cz=0.0, ch=0.28):                     # chamfered rectangle (as the concept), counter-clockwise in (x, z)
    a, b, c = w / 2, h / 2, min(w, h) * ch
    return [(cx - a + c, cz - b), (cx + a - c, cz - b), (cx + a, cz - b + c), (cx + a, cz + b - c), (cx + a - c, cz + b), (cx - a + c, cz + b), (cx - a, cz + b - c), (cx - a, cz - b + c)]
def rect(x0, x1, z0, z1): return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
def ngon(r, cx, cz, n=12): return [(cx + r * math.cos(2 * math.pi * k / n + math.pi / n), cz + r * math.sin(2 * math.pi * k / n + math.pi / n)) for k in range(n)]
def ring_y(yc, sec): return [P(x, yc, z) for x, z in sec]    # section in (x, z) at station y
def ring_x(xc, sec): return [P(xc, y, z) for y, z in sec]    # section in (y, z) at station x (plates across x)
def ring_z(zc, sec): return [P(x, y, zc) for x, y in sec]    # plan in (x, y) at height z
def inset(poly, d):                                          # convex counter-clockwise polygon, every edge moved inward by d
    n, L, out = len(poly), [], []
    for i in range(n):
        p, q = np.array(poly[i], float), np.array(poly[(i + 1) % n], float); t = (q - p) / np.linalg.norm(q - p); L.append((p + d * np.array([-t[1], t[0]]), t))
    for i in range(n):
        (p1, t1), (p2, t2) = L[i - 1], L[i]; a = np.linalg.solve(np.array([t1, -t2]).T, p2 - p1)[0]; out.append(tuple(p1 + a * t1))
    return out
class Shell:
    def __init__(s, name): s.name, s.V, s.F, s.M = name, [], [], []
def chain(name, rings, roles, cap0, cap1):
    """Rings with equal point count and angular order joined by quads; roles[k] = role of band k (string or one per quad); caps at both ends."""
    sh = Shell(name); R, n = [], len(rings[0])
    for r in rings: R.append(list(range(len(sh.V), len(sh.V) + n))); sh.V += [tuple(float(c) for c in p) for p in r]
    for k in range(len(R) - 1):
        for i in range(n):
            j = (i + 1) % n; sh.F.append((R[k][i], R[k][j], R[k + 1][j], R[k + 1][i])); sh.M.append(roles[k] if isinstance(roles[k], str) else roles[k][i])
    if cap0: sh.F.append(tuple(reversed(R[0]))); sh.M.append(cap0)
    if cap1: sh.F.append(tuple(R[-1])); sh.M.append(cap1)
    return orient(sh)
def signed_volume(V, F):
    V = np.asarray(V, float); s = 0.0
    for f in F:
        for k in range(1, len(f) - 1): s += float(np.dot(V[f[0]], np.cross(V[f[k]], V[f[k + 1]])))
    return s / 6.0
def orient(sh):
    if signed_volume(sh.V, sh.F) < 0: sh.F = [tuple(reversed(f)) for f in sh.F]
    return sh
def box(name, x0, x1, y0, y1, z0, z1, bands, caps="hull"):    # bands: bottom, +x side, top, -x side
    return chain(name, [ring_y(y0, rect(x0, x1, z0, z1)), ring_y(y1, rect(x0, x1, z0, z1))], [bands], caps, caps)
def zbot(y):                                                 # hull lower centreline (concept z) from the loft sections
    if y <= 3.0: return 0.0
    if y <= 5.5: return 0.15 * (y - 3.0) / 2.5
    return 0.15 + 0.42 * (y - 5.5) / 3.0
YM = 6.2 - 3 * CM                                            # barrel muzzles 3 cm inside the barrel-port face (closed pose)
TRAVEL = (7.6 - YM) * S                                      # candidate slide to the concept's deployed muzzle station y 7.6
G_DOOR, T_DOOR, R_DOOR = .5 * CM, 3 * CM, .5 * CM            # door edge gap, plate thickness, recess above the bay floor
RB, RT = 4.5 * CM, 5.5 * CM                                  # barrel / barrel-port radius (12-gons, same phase)
def build():
    C = {}
    hull = chain("hull_body", [ring_y(J, octa(2.4, 1.8, cz=.9)), ring_y(3.0, octa(2.4, 1.8, cz=.9)), ring_y(5.5, octa(1.8, 1.4, cz=.85)),
                               ring_y(8.5 - 4 * CM, octa(.55, .42, cz=.78)), ring_y(8.5, octa(.55 - 6 * CM, .42 - 6 * CM, cz=.78))], ["hull"] * 4, "hull", "hull")
    canopy = chain("canopy", [ring_y(2.8, [(-.62, 1.75), (.62, 1.75), (.46, 2.16), (-.46, 2.16)]), ring_y(5.15, [(-.48, 1.50), (.48, 1.50), (.2, 1.62), (-.2, 1.62)])],
                   [["hull", "dark", "dark", "dark"]], "hull", "dark")
    plan, pc = [(1.1, -6.6), (3.7, -7.0), (3.7, -4.0), (1.1, -2.6)], 4 * CM
    def pylon(name, pl): return chain(name, [ring_z(.75, inset(pl, pc)), ring_z(.75 + pc, pl), ring_z(1.05 - pc, pl), ring_z(1.05, inset(pl, pc))], ["hull"] * 3, "hull", "hull")
    C["hull"] = [hull, canopy, pylon("pylon_l", [(-x, y) for x, y in reversed(plan)]), pylon("pylon_r", plan)]
    def pod(name, cx):
        l = 4 * CM; sec = lambda w, y: ring_y(y, octa(w, w, cx=cx, cz=.9))
        return chain(name, [sec(.55, -0.3), sec(1.2, -1.5), sec(1.2, -8.0), sec(1.05, -8.0), sec(.9, -8.4), sec(.9 - 2 * l, -8.4), sec(.9 - 2 * l, -8.4 + 30 * CM)],
                     ["metal"] * 5 + ["dark"], "metal", "dark")
    C["drive_l"], C["drive_r"] = [pod("pod_l", -4.2)], [pod("pod_r", 4.2)]
    l, jw, jh, ins = 4 * CM, 2.14, 1.74, 4 * CM
    C["drive_main"] = [chain("main_drive", [ring_y(J + 8 * CM, octa(jw - 2 * ins, jh - 2 * ins, cz=.9)), ring_y(J - 1.5 * CM, octa(jw - 2 * ins, jh - 2 * ins, cz=.9)),
                                            ring_y(J - 1.5 * CM, octa(jw, jh, cz=.9)), ring_y(-8.5, octa(2.0, 1.9, cz=.9)), ring_y(-8.5, octa(1.7, 1.6, cz=.9)),
                                            ring_y(-8.85, octa(1.45, 1.35, cz=.9)), ring_y(-8.85, octa(1.45 - 2 * l, 1.35 - 2 * l, cz=.9)),
                                            ring_y(-8.85 + 40 * CM, octa(1.45 - 2 * l, 1.35 - 2 * l, cz=.9))], ["dark"] + ["metal"] * 5 + ["dark"], "dark", "dark")]
    fin = [(-4.4 + .2 / 1.5 * .06, 1.74), (-1.85, 1.74), (-1.85, 1.8 + .65 * 1.5 / 2.2), (-3.4, 3.3), (-4.6, 3.3)]   # root trimmed to clear the hump by 3.5 cm
    C["sensor"] = [chain("sensor_fin", [ring_x(-.12, fin), ring_x(.12, fin)], ["hull"], "hull", "hull")]
    xs = lambda z: .91 - .31 * (z - 1.5) / .86                 # hump side line (concept side extended below the hull top)
    full, end = [(-.91, 1.5), (.91, 1.5), (.6, 2.36), (-.6, 2.36)], [(-.91, 1.5), (.91, 1.5), (xs(2.12), 2.12), (-xs(2.12), 2.12)]
    C["power"] = [chain("reactor_hump", [ring_y(-1.8, end), ring_y(-1.5, full), ring_y(1.3, full), ring_y(1.6, end)], ["metal"] * 3, "metal", "metal")]
    rad = [(-6.5 - .4 / .9 * .07, .98), (-3.9 + .4 / .9 * .07, .98), (-4.3, 1.95), (-6.1, 1.95)]
    for cid, sx in (("cooling_l", -1), ("cooling_r", 1)):
        C[cid] = [chain("%s_%s" % (cid, k), [ring_x(sx * xc - .05, rad), ring_x(sx * xc + .05, rad)], ["metal"], "metal", "metal") for k, xc in (("inner", 2.0), ("outer", 2.9))]
    def wsec(hw, zb, zt, cb): return [(-hw + cb, zb), (hw - cb, zb), (hw, zb + cb), (hw, zt), (-hw, zt), (-hw, zb + cb)]
    hw = lambda y: .6 + (.5 - .6) * (y - 2.6) / 3.6
    blister = chain("weapon_housing", [ring_y(2.1, wsec(.42, .04, .16, .06)), ring_y(2.9, wsec(hw(2.9), -.42, zbot(2.9) + .1, .1)),
                                       ring_y(5.7, wsec(hw(5.7), -.42, zbot(5.7) + .1, .1)), ring_y(6.2, wsec(.5, -.34, zbot(6.2) + .1, .1))], ["hull"] * 3, "hull", "hull")
    cutters = [box("cut_bay", -.36, .36, 3.3, 5.5, -.50, -.05, ["dark"] * 4, "dark")]
    cutters += [chain("cut_port_%s" % s, [ring_y(5.45, ngon(RT, sx * .18, -.20)), ring_y(6.30, ngon(RT, sx * .18, -.20))], ["dark"], "dark", "dark") for s, sx in (("l", -1), ("r", 1))]
    C["weapon_body"] = {"base": blister, "cutters": cutters, "extra": [box("slide_rail", -.08, .08, 3.35, 5.45, -.11, -.01, ["metal"] * 4, "metal")]}   # top 2.8 cm into the housing, clear of the hull underside
    C["weapon_barrels"] = [box("barrel_carriage", -.30, .30, 3.4, 3.9, -.33, -.09, ["metal"] * 4, "metal")] + \
        [chain("barrel_%s" % s, [ring_y(3.6, ngon(RB, sx * .18, -.20)), ring_y(YM, ngon(RB, sx * .18, -.20))], ["metal"], "metal", "dark") for s, sx in (("l", -1), ("r", 1))]
    zf = -.42 + R_DOOR
    C["weapon_door_l"] = [box("door_l", -(.36 - G_DOOR), -.25 * CM, 3.3 + G_DOOR, 5.5 - G_DOOR, zf, zf + T_DOOR, ["hull", "hull", "dark", "hull"])]
    C["weapon_door_r"] = [box("door_r", .25 * CM, .36 - G_DOOR, 3.3 + G_DOOR, 5.5 - G_DOOR, zf, zf + T_DOOR, ["hull", "hull", "dark", "hull"])]
    MK = {"thrust_main": ("drive_main", P(0, -8.85, .9), (-1, 0, 0), "main nozzle exit plane centre; forward = out of the exhaust"),
          "thrust_l": ("drive_l", P(-4.2, -8.4, .9), (-1, 0, 0), "port pod nozzle exit plane centre"),
          "thrust_r": ("drive_r", P(4.2, -8.4, .9), (-1, 0, 0), "starboard pod nozzle exit plane centre"),
          "muzzle_l": ("weapon_barrels", P(-.18, YM, -.20), (1, 0, 0), "port barrel muzzle centre, closed pose (3 cm inside the port face)"),
          "muzzle_r": ("weapon_barrels", P(.18, YM, -.20), (1, 0, 0), "starboard barrel muzzle centre, closed pose"),
          "sensor_origin": ("sensor", P(0, -4.0, 3.15), (1, 0, 0), "sensor reference inside the dorsal fin, 10.4 cm under the fin top")}
    HG = {"weapon_door_l": {"type": "revolute", "point": P(-(.36 - G_DOOR), 4.4, zf), "axis": (1, 0, 0), "freeEdge": P(-.25 * CM, 4.4, zf), "blenderSign": 1},
          "weapon_door_r": {"type": "revolute", "point": P(.36 - G_DOOR, 4.4, zf), "axis": (1, 0, 0), "freeEdge": P(.25 * CM, 4.4, zf), "blenderSign": -1},
          "weapon_barrels": {"type": "prismatic", "point": P(0, 3.65, -.21), "axis": (1, 0, 0), "travelCm": TRAVEL}}
    return C, MK, HG
