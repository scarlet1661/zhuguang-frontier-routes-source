import sys, os, json
import numpy as np
sys.path.insert(0, r"c:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-06-industrial-port-v1\candidate-berth-door-frame-p0\source")
import f_common as C

r = C.rows()
p0_fbx = r"c:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-06-industrial-port-v1\candidate-berth-door-frame-p0\fbx\SM_W06I_SpineWallsFrame.fbx"
p1_fbx = os.path.join(r"C:\Users\A\.gemini\antigravity\brain\e7e31391-1ce7-4dd2-bb89-eba22d6ba060\scratch\opt25\doorframe\out\fbx", "SM_W06I_SpineWallsFrame.fbx")

def load_scene(fbx004):
    S = {}
    for k in ('004', '005', '006', '021'):
        V, T, _, _ = C.readfbx(fbx004 if k == '004' else C.SRC[k])
        S[k] = C.to_ue(V, r[k])[T]
    return S

def raster_wh(objs, W, H):
    f, r_, u = C.basis()
    FO = (W / 2.0) / np.tan(np.radians(C.FOV / 2.0))
    depth = np.full((H, W), np.inf)
    oid = np.full((H, W), -1, np.int16)
    tri = np.full((H, W), -1, np.int32)
    for k, T in enumerate(objs):
        c = T - C.EYE
        z = c @ f
        ok = (z > 1).all(1)
        idx = np.flatnonzero(ok)
        c, z = c[ok], z[ok]
        xy = np.stack([W / 2.0 + FO * (c @ r_) / z, H / 2.0 - FO * (c @ u) / z], -1)
        lo = np.maximum(0, np.ceil(xy.min(1) - .5).astype(int))
        hi = np.minimum([W - 1, H - 1], np.floor(xy.max(1) - .5).astype(int))
        for i in np.flatnonzero((hi >= lo).all(1)):
            x0, y0 = lo[i]; x1, y1 = hi[i] + 1
            a, b, cc = xy[i]; uu, vv = b - a, cc - a
            det = uu[0] * vv[1] - uu[1] * vv[0]
            if abs(det) < 1e-12: continue
            yy, xx = np.mgrid[y0:y1, x0:x1]
            px, py = xx + .5 - a[0], yy + .5 - a[1]
            s = (px * vv[1] - py * vv[0]) / det
            t = (uu[0] * py - uu[1] * px) / det
            ins = (s >= 0) & (t >= 0) & (s + t <= 1)
            if not ins.any(): continue
            dd = np.where(ins, 1.0 / ((1 - s - t) / z[i, 0] + s / z[i, 1] + t / z[i, 2]), np.inf)
            cur = depth[y0:y1, x0:x1]
            win = dd < cur
            cur[win] = dd[win]
            oid[y0:y1, x0:x1][win] = k
            tri[y0:y1, x0:x1][win] = idx[i]
    return depth, oid, tri

names = ['004', '005', '006', '021']
S0 = load_scene(p0_fbx)
S1 = load_scene(p1_fbx)

def get_runs(oid_col, y0):
    runs = []
    for dy, v in enumerate(oid_col):
        y = y0 + dy
        lbl = names[v] if v >= 0 else 'none'
        if not runs or runs[-1][0] != lbl:
            runs.append([lbl, y, y])
        else:
            runs[-1][2] = y
    return runs

def count_006_between_004_and_005(col_oid):
    # Find first 004 hit and first 005 hit below it; count any 006 pixels strictly between first 004 and first 005
    idx4 = np.flatnonzero(col_oid == 0)
    idx5 = np.flatnonzero(col_oid == 1)
    if len(idx4) == 0 or len(idx5) == 0:
        return 0
    y4_start = int(idx4[0])
    y5_start = int(idx5[idx5 > y4_start][0]) if np.any(idx5 > y4_start) else -1
    if y5_start < 0:
        return 0
    return int(np.sum(col_oid[y4_start:y5_start] == 2))

report = {"720p": {}, "1080p": {}}

for tag, W, H, cols, yrange in [
    ("720p",  1280, 720,  [545, 640, 700],       (260, 340)),
    ("1080p", 1920, 1080, [817, 818, 960, 1050], (390, 510)),
]:
    _, o0, _ = raster_wh([S0[k] for k in names], W, H)
    _, o1, _ = raster_wh([S1[k] for k in names], W, H)
    y0, y1 = yrange
    print(f"\n=== {tag} ({W}x{H}) ===")
    for x in cols:
        r0 = get_runs(o0[y0:y1+1, x], y0)
        r1 = get_runs(o1[y0:y1+1, x], y0)
        leak0 = count_006_between_004_and_005(o0[:, x])
        leak1 = count_006_between_004_and_005(o1[:, x])
        print(f"  X={x:4d} p0 (006_leak={leak0:2d}px): " + ", ".join(f"{l}:{a}-{b}({b-a+1}px)" for l, a, b in r0))
        print(f"  X={x:4d} p1 (006_leak={leak1:2d}px): " + ", ".join(f"{l}:{a}-{b}({b-a+1}px)" for l, a, b in r1))
        report[tag][str(x)] = {
            "p0_runs": [{"piece": l, "y": [a, b], "px": b-a+1} for l, a, b in r0],
            "p1_runs": [{"piece": l, "y": [a, b], "px": b-a+1} for l, a, b in r1],
            "p0_006_leak_px": leak0,
            "p1_006_leak_px": leak1,
        }
    # Sweep ALL columns where 005 is visible beneath 004
    leaks_all_p0 = sum(count_006_between_004_and_005(o0[:, x]) for x in range(W))
    leaks_all_p1 = sum(count_006_between_004_and_005(o1[:, x]) for x in range(W))
    bad_cols_p1 = [x for x in range(W) if count_006_between_004_and_005(o1[:, x]) > 0]
    print(f"  FULL-WIDTH SWEEP {tag}: p0 total 006-leak pixels={leaks_all_p0} -> p1 total 006-leak pixels={leaks_all_p1} (bad_cols={bad_cols_p1})")
    report[tag]["fullWidthLeakPx"] = {"p0": leaks_all_p0, "p1": leaks_all_p1, "p1BadCols": bad_cols_p1}

    # Check 021 sign pixels completely identical between p0 and p1
    sign_diff = int(np.sum((o0 == 3) != (o1 == 3)))
    print(f"  SIGN 021 PIXEL DIFF ({tag}): {sign_diff} px (0 means 100% unobstructed & identical)")
    report[tag]["sign021PixelDiff"] = sign_diff

    # Check jamb measuring line (y=405 at 720p, y=608 at 1080p) identical between p0 and p1!
    y_jamb = 405 if H == 720 else 608
    jamb_diff = int(np.sum(o0[y_jamb, :] != o1[y_jamb, :]))
    print(f"  JAMB LINE Y={y_jamb} PIXEL DIFF ({tag}): {jamb_diff} px (0 means left/right jambs 100% preserved)")
    report[tag]["jambLinePixelDiff"] = {"y": y_jamb, "diffPx": jamb_diff}

# Self-coplanar check on p1 FBX (same logic as coplanar-check.json)
V1, T1, _, _ = C.readfbx(p1_fbx)
P1 = C.to_ue(V1, r['004'])[T1]
N1 = np.cross(P1[:,1]-P1[:,0], P1[:,2]-P1[:,0])
L1 = np.linalg.norm(N1, axis=1)
N1 = N1 / np.maximum(L1, 1e-12)[:, None]
D1 = (N1 * P1[:,0]).sum(1)

def tri2d_overlap_area(a, b):
    # Sutherland-Hodgman clip of 2D triangle a by 2D triangle b
    poly = list(a)
    for i in range(3):
        p0, p1 = b[i], b[(i+1)%3]
        e = p1 - p0
        out = []
        if not poly: return 0.0
        for j in range(len(poly)):
            s, t = poly[j], poly[(j+1)%len(poly)]
            cs = e[0]*(s[1]-p0[1]) - e[1]*(s[0]-p0[0])
            ct = e[0]*(t[1]-p0[1]) - e[1]*(t[0]-p0[0])
            if cs >= -1e-9:
                out.append(s)
            if (cs >= -1e-9) != (ct >= -1e-9):
                u = cs / (cs - ct)
                out.append(s + u * (t - s))
        poly = out
    if len(poly) < 3: return 0.0
    area = 0.0
    for i in range(1, len(poly)-1):
        v1 = poly[i] - poly[0]; v2 = poly[i+1] - poly[0]
        area += v1[0]*v2[1] - v1[1]*v2[0]
    return abs(area) * 0.5

cop_pairs = 0
max_ov_mm2 = 0.0
for i in range(len(P1)):
    for j in range(i+1, len(P1)):
        dot = abs(N1[i] @ N1[j])
        if dot < 0.9999: continue
        sgn = 1.0 if (N1[i] @ N1[j]) >= 0 else -1.0
        if abs(D1[i] - sgn * D1[j]) > 1e-3: continue
        cop_pairs += 1
        # Project onto dominant plane
        ax = int(np.argmax(np.abs(N1[i])))
        dims = [d for d in (0,1,2) if d != ax]
        a2 = P1[i][:, dims]; b2 = P1[j][:, dims]
        if a2[:,0].max() <= b2[:,0].min() + 1e-6 or b2[:,0].max() <= a2[:,0].min() + 1e-6: continue
        if a2[:,1].max() <= b2[:,1].min() + 1e-6 or b2[:,1].max() <= a2[:,1].min() + 1e-6: continue
        # Ensure CCW winding for clipper
        if (b2[1,0]-b2[0,0])*(b2[2,1]-b2[0,1]) - (b2[1,1]-b2[0,1])*(b2[2,0]-b2[0,0]) < 0:
            b2 = b2[[0,2,1]]
        ov_cm2 = tri2d_overlap_area(a2, b2)
        ov_mm2 = ov_cm2 * 100.0
        if ov_mm2 > max_ov_mm2: max_ov_mm2 = ov_mm2

print(f"\n=== SELF COPLANAR CHECK (p1) ===")
print(f"  coplanarPairs={cop_pairs}, maxOverlapMm2={max_ov_mm2:.6f}, passed={max_ov_mm2 < 1e-3}")
report["coplanarCheck"] = {"coplanarPairs": cop_pairs, "maxOverlapMm2": round(max_ov_mm2, 6), "passed": max_ov_mm2 < 1e-3}

json.dump(report, open(os.path.join(r"C:\Users\A\.gemini\antigravity\brain\e7e31391-1ce7-4dd2-bb89-eba22d6ba060\scratch\opt25\doorframe", "hit_verify_p1.json"), "w"), indent=2)