# ART-UI-12 motion stage (Claude): three-lamp occlusion re-check on the MAIN386 originals (white lamps; Review386/originals-for-claude.json,
# path + SHA). The P0 package is read only.
#  1. Every lamp marker of every chase sample (phase-*.json presentationMetrics.samples[].markers, ship-relative cm) is projected with the
#     production chase camera (eye -4000,0,1100 cm, pitch -9, horizontal FOV 64; checked against the recorded gate projection).
#  2. Its glow is measured in a window above the projected beacon base: peak linear luminance, pixels >= 5 % of (peak - background)
#     8-connected to it, grown by the P0 margin (16 px @720 / 24 px @1080). A lamp under the installed top-left pane is mirrored from its
#     partner about the screen centre (the gate projects to W/2 in every chase frame).
#  3. Every P0 HUD rect of every state and tier (staging-p0/data/shots.json) is tested against the measured lamp keeps, the P0 keep union
#     with beacon silhouettes, and the ship box measured on these frames.
#  4. For practice-near and practice-arrived it writes pane-removed bases (same treatment as P0: fill with the surrounding space colour), so
#     the P0 page can be shown over them.
# Usage: python u12m_occlusion386.py <游戏 root> <P0 staging dir> <out dir>
import sys, os, json, glob, hashlib, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT, P0, OUT = sys.argv[1:4]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
EV = os.path.join(ROOT, "Starship-Unreal-Lab", "Automation", "Evidence", "Review386"); IDX = os.path.join(EV, "originals-for-claude.json")
listed = {os.path.normcase(os.path.normpath(i["path"])): i["sha256"] for i in json.load(open(IDX, encoding="utf-8"))["images"]}
KEEP = json.load(open(os.path.join(P0, "data", "keep-measured.json"), encoding="utf-8")); SHOTS = json.load(open(os.path.join(P0, "data", "shots.json"), encoding="utf-8"))
PANE = {8: {"720": (16, 16, 352, 411), "1080": (24, 24, 534, 620)}, 7: {"720": (16, 16, 352, 375), "1080": (24, 24, 534, 566)}, 6: {"720": (16, 16, 352, 340), "1080": (24, 24, 534, 512)}}
CHASE = {"practice-depart": 6, "practice-damaged": 8, "practice-approach": 8, "practice-paused": 8, "practice-near": 7, "practice-arrived": 6, "practice-return": 6}
inter = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
def lin(a):
    a = a / 255.0; return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def project(p, W, H):
    pit = math.radians(-9.0); F = (math.cos(pit), 0.0, math.sin(pit)); U = (-math.sin(pit), 0.0, math.cos(pit)); E = (-4000.0, 0.0, 1100.0)
    d = [p[i] - E[i] for i in range(3)]; depth = sum(d[i] * F[i] for i in range(3)); up = sum(d[i] * U[i] for i in range(3)); f = (W / 2) / math.tan(math.radians(32))
    return W / 2 + f * d[1] / depth, H / 2 - f * up / depth, depth
def glow(L, win, m, W, H):
    x0, y0, x1, y1 = [int(round(v)) for v in win]; x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0: return None, 0, 0
    w = L[y0:y1, x0:x1]; iy, ix = (int(v) for v in np.unravel_index(int(np.argmax(w)), w.shape)); peak = float(w[iy, ix]); bg = float(np.median(w))
    if peak - bg < 0.02: return None, peak, bg
    thr = bg + 0.05 * (peak - bg); seen = np.zeros(w.shape, bool); st = [(iy, ix)]; seen[iy, ix] = True; ys, xs = [iy], [ix]
    while st:
        y, x = st.pop()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                v, u = y + dy, x + dx
                if 0 <= v < w.shape[0] and 0 <= u < w.shape[1] and not seen[v, u] and w[v, u] >= thr:
                    seen[v, u] = True; st.append((v, u)); ys.append(v); xs.append(u)
    g = [min(xs) + x0, min(ys) + y0, max(xs) + x0 + 1, max(ys) + y0 + 1]
    return [max(0, g[0] - m), max(0, g[1] - m), min(W, g[2] + m), min(H, g[3] + m)], peak, bg
def shipbox(a, W, H):
    mx = a.max(axis=2); reg = np.zeros(mx.shape, bool); reg[int(H * .45):int(H * .95), int(W * .3):int(W * .75)] = True; mask = (mx > 70) & reg
    rows = np.where(mask.sum(axis=1) >= 3)[0]; cols = np.where(mask.sum(axis=0) >= 3)[0]
    return [int(cols.min()), int(rows.min()), int(cols.max()) + 1, int(rows.max()) + 1]
res = {"index": os.path.relpath(IDX, ROOT).replace("\\", "/"), "indexSha256": sha(IDX), "client": json.load(open(IDX, encoding="utf-8"))["executableSHA"], "tiers": {}}
os.makedirs(os.path.join(OUT, "bases386"), exist_ok=True)
for tier in ("720", "1080"):
    W, H = (1280, 720) if tier == "720" else (1920, 1080); s = 1.0 if tier == "720" else 1.5; m = 16 if tier == "720" else 24
    ph = glob.glob(os.path.join(EV, "terminal", "shipping", tier, "phase-*.json"))[0]; raw = open(ph, "rb").read()
    samples = {x["file"][:-4]: x for x in json.loads(raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig"))["presentationMetrics"]["samples"]}
    T = {"frames": [], "lamps": [], "ship": None}; ships = []
    for view, n in CHASE.items():
        src = os.path.join(EV, "terminal", "shipping", tier, view + ".png"); key = os.path.normcase(os.path.normpath(src))
        assert key in listed and sha(src) == listed[key], ("Review386 original / SHA", src)
        smp = samples[view]; a = np.asarray(Image.open(src).convert("RGB")).astype(np.float64); L = lin(a) @ np.array([0.2126, 0.7152, 0.0722])
        gx, gy, _ = project((next(mk["positionCm"][0] for mk in smp["markers"] if mk["id"].startswith("range/patrol/0/")), 0, 0), W, H)
        assert abs(gx - smp["gateX"]) < 1.0 and abs(gy - smp["gateY"]) < 1.0, ("camera model vs recorded gate", view, gx, gy, smp["gateX"], smp["gateY"])
        sb = shipbox(a, W, H); ships.append(sb); pane = PANE[n][tier]
        T["frames"].append({"file": view + ".png", "clock": round(smp["clock"], 2), "paused": smp["paused"], "result": smp["practiceResult"], "sha256": listed[key], "ship": sb,
                            "gateProjected": [round(gx, 1), round(gy, 1)], "gateRecorded": [smp["gateX"], smp["gateY"]]})
        got = {}
        for mk in smp["markers"]:
            if not mk["id"].startswith("range/patrol/0/") or mk.get("hidden"): continue
            bx, by, depth = project(mk["positionCm"], W, H); side = mk["side"]
            rec = {"lamp": side, "file": view + ".png", "clock": round(smp["clock"], 2), "base": [round(bx, 1), round(by, 1)], "intensity": mk["intensity"], "tint": mk["tint"]}
            if depth <= 0 or not (-40 * s <= bx <= W + 40 * s) or by < -10 * s: rec.update(status="off screen"); T["lamps"].append(rec); continue
            win = [bx - 40 * s, by - 90 * s, bx + 40 * s, by + 15 * s]
            if inter([max(0, win[0]), max(0, win[1]), win[2], win[3]], pane) and inter([bx - 4 * s, by - 60 * s, bx + 4 * s, by], pane):
                rec.update(status="under the installed pane"); T["lamps"].append(rec); continue
            g, peak, bg = glow(L, win, m, W, H)
            if g is None: rec.update(status="no glow (peak %.4f)" % peak); T["lamps"].append(rec); continue
            rec.update(status="measured", keep=g, peak=round(peak, 4)); got[side] = g; T["lamps"].append(rec)
        for rec in T["lamps"]:
            if rec["file"] == view + ".png" and rec["status"] == "under the installed pane":
                o = got.get({"left": "right", "right": "left"}.get(rec["lamp"], ""))
                if o: rec.update(status="under the installed pane; mirrored from the %s lamp" % {"left": "right", "right": "left"}[rec["lamp"]], keep=[W - o[2], o[1], W - o[0], o[3]])
        if view in ("practice-near", "practice-arrived"):      # pane-removed base for the over-P0 evidence images (space-colour fill, as P0)
            im = Image.open(src).convert("RGB"); x0, y0, x1, y1 = pane; e = 2 if tier == "720" else 3; mm = 3 * e
            box = (max(0, x0 - mm), max(0, y0 - mm), min(W, x1 + mm), min(H, y1 + mm)); ring = 12 if tier == "720" else 18
            ox = (max(0, box[0] - ring), max(0, box[1] - ring), min(W, box[2] + ring), min(H, box[3] + ring)); arr = np.asarray(im.crop(ox)).reshape(-1, 3)
            inner = np.zeros((ox[3] - ox[1], ox[2] - ox[0]), bool); inner[box[1] - ox[1]:box[3] - ox[1], box[0] - ox[0]:box[2] - ox[0]] = True
            fill = tuple(int(v) for v in np.median(arr[~inner.reshape(-1)], axis=0)); mask = Image.new("L", (box[2] - box[0], box[3] - box[1]), 0)
            ImageDraw.Draw(mask).rectangle((x0 - e - box[0], y0 - e - box[1], x1 + e - 1 - box[0], y1 + e - 1 - box[1]), fill=255)
            mk_ = Image.fromarray(np.maximum(np.asarray(mask.filter(ImageFilter.GaussianBlur(e))), np.asarray(mask))); im.paste(Image.new("RGB", mask.size, fill), box[:2], mk_)
            dst = os.path.join(OUT, "bases386", "%s-%s.png" % (view.split("-")[1], tier)); im.save(dst)
            T.setdefault("bases", []).append({"file": os.path.basename(dst), "source": os.path.relpath(src, ROOT).replace("\\", "/"), "sourceSha256": listed[key], "sha256": sha(dst), "paneFill": fill})
    T["ship"] = [min(b[0] for b in ships), min(b[1] for b in ships), max(b[2] for b in ships), max(b[3] for b in ships)]
    K = KEEP["tiers"][tier]; zones = [("P0 keep union + beacon silhouettes", K["keepUnionInclSilhouettes"]), ("ship (Review386)", T["ship"])]
    zones += [("lamp %s %s %.2f s" % (l["lamp"], l["file"], l["clock"]), l["keep"]) for l in T["lamps"] if l.get("keep")]
    over, n = [], 0
    for key, rects in SHOTS["rects"].items():
        if not key.startswith(tier + "/"): continue
        for r in rects:
            b = [r["x0"], r["y0"], r["x1"], r["y1"]]
            for zn, z in zones:
                n += 1
                if inter(b, z): over.append({"state": key, "element": r["text"], "zone": zn})
    T["hud"] = {"comparisons": n, "overlaps": over, "hudTopPx": min(r["y0"] for k, v in SHOTS["rects"].items() if k.startswith(tier + "/") for r in v),
                "lowestLampKeepPx": max(l["keep"][3] for l in T["lamps"] if l.get("keep"))}
    res["tiers"][tier] = T
res["passed"] = all(not T["hud"]["overlaps"] for T in res["tiers"].values())
json.dump(res, open(os.path.join(OUT, "occlusion386.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
for t, T in res["tiers"].items():
    print("U12M_OCC386", t, "ship", T["ship"], "hud top", T["hud"]["hudTopPx"], "lowest lamp keep", T["hud"]["lowestLampKeepPx"], "comparisons", T["hud"]["comparisons"], "overlaps", len(T["hud"]["overlaps"]))
    for l in T["lamps"]:
        if l["file"] in ("practice-near.png", "practice-arrived.png"): print("   ", l["file"], l["lamp"], l["status"], l.get("keep"), l.get("intensity"))
print("U12M_OCC386 passed", res["passed"])
