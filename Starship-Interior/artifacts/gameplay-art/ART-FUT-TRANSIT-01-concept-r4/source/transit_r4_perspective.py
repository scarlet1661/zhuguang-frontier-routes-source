# ART-FUT-TRANSIT-01 r4 (Claude, MAIN-185 item 5): a few CPU PERSPECTIVE references from the cameras in the current source (Codex D6), with
# a per-pixel depth buffer - replaces r3's orthographic "chase" percentages, which are not reused. Does not change any project camera.
#   default orbit  : eye UE (2255.956, -1824.305, 1192.050) cm looking at (0, 0, 100) cm, FOV property 52 deg - a FRONT-OBLIQUE view
#   pilot seat     : eye UE (725, 0, 187) cm, facing +X, FOV property 76 deg (focus 42 deg)
#   rear reference : NOT a source preset - the default orbit distance and elevation turned to straight behind, for comparison only
# FOV reading: UCameraComponent FieldOfView taken as the HORIZONTAL angle (UE's default MaintainXFOV axis constraint); frames are 16:9
# (1600 x 900), so the vertical angle follows from the aspect; other aspects keep the horizontal angle. The project's real aspect / DPI /
# axis constraint is not read here (runtime capture still needed). The orbit's 22 cm collision sphere sweep can shorten the distance near
# walls - not simulated (open space). Geometry = the CURRENT-IMPORT set (reference-membership.json); canopy panes n01810-n01812 are treated
# as transparent (by name - materials are unnamed in the dump). Visible pixels = candidate depth in front of the ship's depth at that pixel.
# Usage: python transit_r4_perspective.py <k01_tris.npz> <k01.json> <reference-membership.json> <engineering-data.json> <clearance-r4.json> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image
NPZ, JS, MEMB, ENG, CLR, OUT = sys.argv[1:7]; os.makedirs(OUT, exist_ok=True)
T = np.load(NPZ)["tris"].astype(np.float64); OB = json.load(open(JS, encoding="utf-8"))["objects"]; MB = {o["referenceObject"]: o for o in json.load(open(MEMB, encoding="utf-8"))["objects"]}
CAM = json.load(open(ENG, encoding="utf-8"))["camera"]; CAND = json.load(open(CLR, encoding="utf-8"))["candidates"]
GLASS = ("n01810 ", "n01811 ", "n01812 ")
OBJ = np.concatenate([np.full(o["triangles"], k) for k, o in enumerate(OB)])
cur = np.array([MB[o["name"]]["currentImportedAndBound"] for o in OB])[OBJ]; glass = np.array([o["name"].startswith(GLASS) for o in OB])[OBJ]
SHIP = T[cur & ~glass]; assert int(cur.sum()) == 275300
def ue2b(p): return np.array([p[1], p[0], p[2]], float) / 100.0                      # UE ship-relative cm (X fwd, Y right, Z up) -> Blender m (x right, y fwd, z up)
W, H = 1600, 900
def basis(eye, fwd):
    f = fwd / np.linalg.norm(fwd); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); return np.array([r, u, f])
ctr = ue2b(CAM["orbitCenter"]); e0 = ue2b(CAM["defaultOrbitEyeCm"]); d0 = np.linalg.norm(e0 - ctr); el = math.asin((e0 - ctr)[2] / d0)
CAMS = {"default orbit (source preset)": {"eye": e0, "fwd": ctr - e0, "hfov": CAM["orbitFovDegrees"], "ue": {"eye": CAM["defaultOrbitEyeCm"], "target": CAM["orbitCenter"]}},
        "pilot seat (source preset)": {"eye": ue2b(CAM["seatEye"]), "fwd": ue2b([100 * v for v in CAM["seatForward"]]), "hfov": CAM["seatFovDegrees"], "ue": {"eye": CAM["seatEye"], "forward": CAM["seatForward"]},
                                       "alsoFocusFov": CAM["focusFovDegrees"]},
        "rear reference (not a preset)": {"eye": ctr + d0 * np.array([0, -math.cos(el), math.sin(el)]), "fwd": None, "hfov": CAM["orbitFovDegrees"], "ue": "default orbit distance %.1f cm and elevation %.2f deg, azimuth straight behind" % (d0 * 100, math.degrees(el))}}
CAMS["rear reference (not a preset)"]["fwd"] = ctr - CAMS["rear reference (not a preset)"]["eye"]
def boxtris(b):
    x0, x1 = b["x"]; y0, y1 = b["y"]; z0, z1 = b["z"]; P = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([[P[a], P[b_], P[c]] for q in F for a, b_, c in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))])
SHOW = {"C2": "JC-C2 尾部收纳（不加长）", "A2": "JC-A2 低矮背脊整流罩", "A2f": "JC-A2f 背脊贴合（不超运行时整船高度）"}
LIGHT = np.array([.35, .5, .8]); LIGHT /= np.linalg.norm(LIGHT); NEAR = .05
def clip_near(V):
    """V: (n,3,3) camera-space triangles -> triangles with every vertex at depth >= NEAR (polygon clip + fan)"""
    z = V[..., 2]; allin = (z >= NEAR).all(1); some = (z >= NEAR).any(1) & ~allin; out = [V[allin]]; src = [np.nonzero(allin)[0]]
    for k in np.nonzero(some)[0]:
        P, Q = list(V[k]), []
        for i in range(3):
            a, b = P[i], P[(i + 1) % 3]
            if a[2] >= NEAR: Q.append(a)
            if (a[2] >= NEAR) != (b[2] >= NEAR): Q.append(a + (NEAR - a[2]) / (b[2] - a[2]) * (b - a))
        for i in range(1, len(Q) - 1): out.append(np.array([[Q[0], Q[i], Q[i + 1]]])); src.append(np.array([k]))
    return np.concatenate(out), np.concatenate(src)
def raster(tris, cam, shade=True):
    """returns (inverse-depth buffer, rgb float or None) for world triangles"""
    R = basis(cam["eye"], cam["fwd"]); fx = (W / 2) / math.tan(math.radians(cam["hfov"]) / 2)
    V = (tris - cam["eye"]) @ R.T; V, src = clip_near(V)
    X = W / 2 + fx * V[..., 0] / V[..., 2]; Y = H / 2 - fx * V[..., 1] / V[..., 2]; IZ = 1 / V[..., 2]
    vis = ~((X.max(1) < 0) | (X.min(1) > W) | (Y.max(1) < 0) | (Y.min(1) > H))
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]); ln = np.linalg.norm(n, axis=1); ln[ln == 0] = 1; lam = .28 + .72 * np.abs((n / ln[:, None]) @ LIGHT)
    zb = np.zeros((H, W)); img = np.zeros((H, W)) if shade else None
    for i in np.nonzero(vis)[0]:
        x, y, iz = X[i], Y[i], IZ[i]; x0, x1 = max(int(math.floor(x.min())), 0), min(int(math.ceil(x.max())), W - 1); y0, y1 = max(int(math.floor(y.min())), 0), min(int(math.ceil(y.max())), H - 1)
        if x0 > x1 or y0 > y1: continue
        den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(den) < 1e-12: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den; b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den; c = 1 - a - b
        m = (a >= 0) & (b >= 0) & (c >= 0)
        if not m.any(): continue
        z = a * iz[0] + b * iz[1] + c * iz[2]; sub = zb[y0:y1 + 1, x0:x1 + 1]; w = m & (z > sub); sub[w] = z[w]
        if shade: img[y0:y1 + 1, x0:x1 + 1][w] = lam[src[i]]
    return zb, img
RES, COL = {}, {"C2": (230, 120, 30), "A2": (40, 150, 220), "A2f": (40, 190, 150)}
for cname, cam in CAMS.items():
    zs, sh = raster(SHIP, cam); hull = zs > 0
    rgb = np.empty((H, W, 3)); rgb[:] = (.80, .84, .88); rgb[hull] = (np.clip(sh[hull], 0, 1)[:, None] * np.array([.62, .66, .70]) + .12)
    per = {}
    for k, name in SHOW.items():
        zc, _ = raster(boxtris(CAND[name]["boxM"]), cam, shade=False); proj = zc > 0; visible = proj & (zc > zs)
        R = basis(cam["eye"], cam["fwd"]); P = (boxtris(CAND[name]["boxM"]).reshape(-1, 3) - cam["eye"]) @ R.T
        fx = (W / 2) / math.tan(math.radians(cam["hfov"]) / 2); front = P[:, 2] > NEAR
        inside = front & (np.abs(fx * P[:, 0] / np.where(front, P[:, 2], 1)) <= W / 2) & (np.abs(fx * P[:, 1] / np.where(front, P[:, 2], 1)) <= H / 2)
        per[k] = {"candidate": name, "projectedPixels": int(proj.sum()), "visiblePixels": int(visible.sum()), "visibleOfProjected": round(float(visible.sum() / proj.sum()), 4) if proj.any() else None,
                  "visibleOfFrame": round(float(visible.sum()) / (W * H), 5), "cornersInFrontOfCamera": int(front.sum() // 3), "anyCornerInsideFrame": bool(inside.any()),
                  "distanceToBoxCentreM": round(float(np.linalg.norm(np.array([np.mean(CAND[name]["boxM"][a]) for a in "xyz"]) - cam["eye"])), 2)}
        if k != "A2f":
            c = np.array(COL[k]) / 255; rgb[visible] = c; occl = proj & ~visible
            hatch = ((np.add.outer(np.arange(H), np.arange(W)) // 4) % 2 == 0) & occl; rgb[hatch] = .55 * rgb[hatch] + .45 * c
    if "alsoFocusFov" in cam:
        R = basis(cam["eye"], cam["fwd"]); fxf = (W / 2) / math.tan(math.radians(cam["alsoFocusFov"]) / 2)
        for k, name in SHOW.items():
            P = (boxtris(CAND[name]["boxM"]).reshape(-1, 3) - cam["eye"]) @ R.T; front = P[:, 2] > NEAR
            per[k]["focusFov42AnyCornerInsideFrame"] = bool((front & (np.abs(fxf * P[:, 0] / np.where(front, P[:, 2], 1)) <= W / 2) & (np.abs(fxf * P[:, 1] / np.where(front, P[:, 2], 1)) <= H / 2)).any())
    fn = {"default orbit (source preset)": "persp-default-orbit.png", "pilot seat (source preset)": "persp-pilot-seat.png", "rear reference (not a preset)": "persp-rear-reference.png"}[cname]
    Image.fromarray((np.clip(rgb, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, fn))
    vf = 2 * math.degrees(math.atan(math.tan(math.radians(cam["hfov"]) / 2) * H / W))
    RES[cname] = {"image": fn, "eyeBlenderM": [round(v, 4) for v in cam["eye"]], "lookDirBlender": [round(v, 4) for v in cam["fwd"] / np.linalg.norm(cam["fwd"])], "ue": cam["ue"],
                  "hfovDeg": cam["hfov"], "vfovDegAt16x9": round(vf, 2), "shipPixels": int(hull.sum()), "candidates": per}
    print(cname, {k: (v["visiblePixels"], v["projectedPixels"], v["visibleOfProjected"]) for k, v in per.items()}, flush=True)
json.dump({"conceptOnly": True, "unrealVerified": False, "frame": [W, H], "aspect": "16:9 assumed", "fovReading": "UCameraComponent FieldOfView as horizontal angle (MaintainXFOV); the vertical angle depends on the aspect - 4:3 and 21:9 keep the horizontal angle",
           "geometry": "current-import set (275300 triangles) minus canopy panes n01810-n01812 (transparent, by name)", "method": "per-pixel inverse-depth buffer, near plane %.2f m with polygon clipping; candidate visible where it is in front of the ship depth" % NEAR,
           "notSimulated": ["22 cm orbit collision sphere sweep (can shorten the distance near hangar walls)", "real aspect / DPI / axis constraint", "HUD layers, post-process, lighting"],
           "cameras": RES, "orthographicR3PercentagesReused": False}, open(os.path.join(OUT, "perspective-r4.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("PERSPECTIVE_OK")
