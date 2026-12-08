# ART-UI-12 (Claude): occlusion check on the MAIN385 production chase originals (Review385 terminal-r2, path + SHA from
# Review385/originals-for-claude.json). Two modes:
#  measure <游戏 root> <keepclear.json> <out json>
#    For every chase lamp of u12_keepclear.json (Review383 chase variant C = the camera MAIN385 adopted), re-measure the glow on the Review385
#    original of the same clock: peak in the stored rect, pixels >= 5 % of the peak linear luminance 8-connected to it, grown by the margin
#    (16 px @720 / 24 px @1080). A lamp under the installed top-left pane is reported as hidden (the stored mirror estimate stays). Also
#    measures the ship box (bright hull pixels, rows / columns with >= 3 of them) on every chase original.
#  hud <measured json> <shots.json> <out json>
#    Every drawn HUD rect of every state and tier (plates, buttons, chips, text) against: the per-lamp keep rects (stored and measured), the
#    all-camera keep union with beacon silhouettes, and the measured ship box. Writes the overlaps (expected: none).
import sys, os, json, hashlib
import numpy as np
from PIL import Image
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
PANE = {8: {"720": (16, 16, 352, 411), "1080": (24, 24, 534, 620)}, 7: {"720": (16, 16, 352, 375), "1080": (24, 24, 534, 566)},
        6: {"720": (16, 16, 352, 340), "1080": (24, 24, 534, 512)}}
CHASE = [("practice-damaged", 17.6, 8), ("practice-approach", 25.1, 8), ("practice-paused", 25.1, 8), ("practice-near", 46.7, 7), ("practice-arrived", 47.72, 6),
         ("practice-return", 47.72, 6), ("practice-depart", 0.0, 6)]
inter = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
def iou(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0: return 0.0
    i = w * h; return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)
def lin(a):
    a = a / 255.0; return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def glow(L, rect, m, W, H):
    x0, y0, x1, y1 = rect; sx0, sy0, sx1, sy1 = max(0, x0 - m), max(0, y0 - m), min(W, x1 + m), min(H, y1 + m)
    win = L[sy0:sy1, sx0:sx1]; core = L[y0:y1, x0:x1]
    iy, ix = (int(v) for v in np.unravel_index(int(np.argmax(core)), core.shape)); peak = float(core[iy, ix]); py, px_ = iy + y0 - sy0, ix + x0 - sx0
    bg = float(np.median(win)); thr = bg + 0.05 * (peak - bg)
    if peak - bg < 0.02: return None, peak, bg
    seen = np.zeros(win.shape, bool); st = [(py, px_)]; seen[py, px_] = True; ys, xs = [py], [px_]
    while st:
        y, x = st.pop()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                v, u = y + dy, x + dx
                if 0 <= v < win.shape[0] and 0 <= u < win.shape[1] and not seen[v, u] and win[v, u] >= thr:
                    seen[v, u] = True; st.append((v, u)); ys.append(v); xs.append(u)
    gb = [min(xs) + sx0, min(ys) + sy0, max(xs) + sx0 + 1, max(ys) + sy0 + 1]
    return [max(0, gb[0] - m), max(0, gb[1] - m), min(W, gb[2] + m), min(H, gb[3] + m)], peak, bg
def shipbox(a, W, H):
    mx = a.max(axis=2); reg = np.zeros(mx.shape, bool); reg[int(H * .45):int(H * .95), int(W * .3):int(W * .75)] = True; mask = (mx > 70) & reg   # x >= 0.3 W clears the installed pane
    rows = np.where(mask.sum(axis=1) >= 3)[0]; cols = np.where(mask.sum(axis=0) >= 3)[0]
    return [int(cols.min()), int(rows.min()), int(cols.max()) + 1, int(rows.max()) + 1]
if sys.argv[1] == "measure":
    ROOT, KC, OUT = sys.argv[2:5]
    EV = os.path.join(ROOT, "Starship-Unreal-Lab", "Automation", "Evidence"); IDX = os.path.join(EV, "Review385", "originals-for-claude.json")
    listed = {os.path.normcase(os.path.normpath(i["path"])): i["sha256"] for i in json.load(open(IDX, encoding="utf-8"))["images"]}
    kc = json.load(open(KC, encoding="utf-8")); res = {"index": os.path.relpath(IDX, ROOT).replace("\\", "/"), "indexSha256": sha(IDX), "rule": kc["rule"], "tiers": {}}
    for tier in ("720", "1080"):
        k = kc["tiers"][tier]; m = k["marginPx"]; T = {"frames": [], "lamps": [], "ship": None, "keepUnionAll": k["keepUnionAll"],
                                                      "keepUnionInclSilhouettes": k["keepUnionInclSilhouettes"], "chaseStored": k["keepPerCamera"]["chase"]}
        boxes = []
        for view, clock, n in CHASE:
            src = os.path.join(EV, "Review385", "terminal-r2", "shipping", tier, view + ".png"); key = os.path.normcase(os.path.normpath(src))
            assert key in listed and sha(src) == listed[key], ("Review385 original / SHA", src)
            a = np.asarray(Image.open(src).convert("RGB")).astype(np.float64); H, W, _ = a.shape; L = lin(a) @ np.array([0.2126, 0.7152, 0.0722])
            sb = shipbox(a, W, H); boxes.append(sb); T["frames"].append({"file": view + ".png", "clock": clock, "sha256": listed[key], "ship": sb}); got = []
            for name, rect in sorted(k["keepPerLamp"].items()):   # L, R before T: a T peak that is really the L / R glow is not a separate lamp
                c, cam, lamp = name.split("-");
                if cam != "chase" or abs(float(c) - clock) > 0.01: continue
                if inter([rect[0] + m, rect[1] + m, rect[2] - m, rect[3] - m], PANE[n][tier]):
                    T["lamps"].append({"lamp": name, "file": view + ".png", "stored": rect, "measured": None, "status": "hidden under the installed pane; stored estimate kept"}); continue
                g, peak, bg = glow(L, rect, m, W, H)
                if g is None: T["lamps"].append({"lamp": name, "file": view + ".png", "stored": rect, "measured": None, "status": "not visible (peak %.4f, background %.4f)" % (peak, bg)}); continue
                same = [o for o, r_ in got if iou(g, r_) >= 0.6]
                if same: T["lamps"].append({"lamp": name, "file": view + ".png", "stored": rect, "measured": None, "status": "no separate glow (brightest pixel is lamp %s); stored rect kept" % same[0]}); continue
                got.append((name, g))
                inside = g[0] >= rect[0] - 1 and g[1] >= rect[1] - 1 and g[2] <= rect[2] + 1 and g[3] <= rect[3] + 1
                T["lamps"].append({"lamp": name, "file": view + ".png", "stored": rect, "measured": g, "peak": round(peak, 4), "status": "inside stored keep" if inside else "OUTSIDE stored keep"})
        T["ship"] = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
        res["tiers"][tier] = T
    res["passed"] = all(l["status"] != "OUTSIDE stored keep" for t in res["tiers"].values() for l in t["lamps"])
    os.makedirs(os.path.dirname(OUT), exist_ok=True); json.dump(res, open(OUT, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    for t, T in res["tiers"].items():
        print("U12_MEASURE", t, "ship", T["ship"], "lamps", [(l["lamp"], l["status"][:24], l["measured"]) for l in T["lamps"]])
    print("U12_MEASURE passed", res["passed"])
else:
    MEAS, SHOTS, OUT = sys.argv[2:5]
    me = json.load(open(MEAS, encoding="utf-8")); sh = json.load(open(SHOTS, encoding="utf-8")); out = {"overlaps": [], "checked": 0}
    for key, rects in sh["rects"].items():
        tier = key.split("/")[0]; T = me["tiers"][tier]
        zones = [("keepUnionAll", T["keepUnionAll"]), ("keepUnionInclSilhouettes", T["keepUnionInclSilhouettes"]), ("ship", T["ship"])]
        zones += [("lamp:" + l["lamp"], l["measured"] or l["stored"]) for l in T["lamps"]]
        for r in rects:
            box = [r["x0"], r["y0"], r["x1"], r["y1"]]
            for zn, z in zones:
                out["checked"] += 1
                if inter(box, z): out["overlaps"].append({"state": key, "element": r["cls"] + ":" + r["text"], "rect": box, "zone": zn, "zoneRect": z})
    out["passed"] = not out["overlaps"]; json.dump(out, open(OUT, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print("U12_HUD_OCCLUSION checked", out["checked"], "overlaps", len(out["overlaps"]), [(o["state"], o["element"], o["zone"]) for o in out["overlaps"][:8]])
