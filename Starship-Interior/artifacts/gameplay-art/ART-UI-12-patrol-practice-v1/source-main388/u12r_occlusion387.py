# ART-UI-12 MAIN388 (Claude): three-lamp occlusion record on the MAIN387 same-version originals (Review387/originals-for-claude.json,
# path + SHA; installed P0 compact HUD, ordinary Shipping b5f544f9). Replaces the Review386 mirrored estimate: every lamp is measured
# directly on the frame. Nothing is redrawn; the originals are read only and not copied.
#  1. Lamp cores = near-neutral white components (linear luminance >= 0.55, saturation <= 0.10) outside the ship box and the HUD, sorted into
#     left / right / top by the gate symmetry (the gate projects to x = W/2). Glow = pixels >= background + 5 % of (peak - background),
#     8-connected to the core; keep = glow + the P0 margin (16 px @720 / 24 px @1080). Beacon silhouette = everything brighter than the
#     space floor connected to the core below it (mast, panels).
#  2. HUD rects of every drill frame come from the client's own record (phase-112.json presentationMetrics: control rects in Slate units,
#     text rects in pixels) plus the panels of WayfarerPracticeHUD387.inl (status card 476x168 at 24/24, action columns from x 516 with the
#     36 SU reason line above, pause 560x230 / result 560x139 card at right 24 / bottom 24).
#  3. Every HUD rect of every drill state is tested against every lamp keep and beacon silhouette of every chase frame (states and lamp
#     positions are independent, so the union is compared).
# Usage: python u12r_occlusion387.py <游戏 root> <out dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
ROOT, OUT = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
EV = os.path.join(ROOT, "Starship-Unreal-Lab", "Automation", "Evidence", "Review387"); IDX = os.path.join(EV, "originals-for-claude.json")
INDEX = json.load(open(IDX, encoding="utf-8")); listed = {os.path.normcase(os.path.normpath(i["path"])): i["sha256"] for i in INDEX["images"]}
assert sha(IDX).startswith("68756dc2") and INDEX["executableSHA"].startswith("b5f544f9"), "Review387 index changed"
OUTSIDE = ["depart", "damaged", "balanced", "enroute", "blocked", "permission", "limited", "paused", "near", "arrived", "missed"]
INSIDE = ["console", "taken", "isolating", "isolated", "bypass", "locker"]
inter = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
def lin(a):
    a = a / 255.0; return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def load_phase(tier):
    raw = open(os.path.join(EV, "terminal", "shipping", tier, "phase-112.json"), "rb").read()
    return json.loads(raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig"))
def grow(mask, seeds):
    H, W = mask.shape; seen = np.zeros(mask.shape, bool); st = []; ys, xs = [], []
    for y, x in seeds:
        if mask[y, x] and not seen[y, x]: seen[y, x] = True; st.append((y, x)); ys.append(y); xs.append(x)
    while st:
        y, x = st.pop()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                v, u = y + dy, x + dx
                if 0 <= v < H and 0 <= u < W and mask[v, u] and not seen[v, u]: seen[v, u] = True; st.append((v, u)); ys.append(v); xs.append(u)
    return (int(min(xs)), int(min(ys)), int(max(xs)) + 1, int(max(ys)) + 1, len(xs)) if xs else None
def components(mask):
    out, left = [], mask.copy()
    for y, x in zip(*np.nonzero(mask)):
        if not left[y, x]: continue
        b = grow(left, [(y, x)]); left[b[1]:b[3], b[0]:b[2]] &= ~mask[b[1]:b[3], b[0]:b[2]]; out.append(b)
    return out
def shipbox(a, W, H):
    mx = a.max(axis=2); reg = np.zeros(mx.shape, bool); reg[int(H * .45):int(H * .95), int(W * .3):int(W * .75)] = True; m = (mx > 70) & reg
    rows = np.where(m.sum(axis=1) >= 3)[0]; cols = np.where(m.sum(axis=0) >= 3)[0]
    return [int(cols.min()), int(rows.min()), int(cols.max()) + 1, int(rows.max()) + 1]
def hud_rects(smp, S, view):
    lay, R = smp["layout"], []
    for c in lay["controls"]: R.append({"what": "control " + c["id"], "r": [c["x"] * S, c["y"] * S, (c["x"] + c["w"]) * S, (c["y"] + c["h"]) * S]})
    for t in smp["texts"]:
        if t["text"]: R.append({"what": "text " + t["text"], "r": [t["x"], t["y"], t["x"] + t["w"], t["y"] + t["h"]]})
    R.append({"what": "status card", "r": [24 * S, 888 * S, 500 * S, 1056 * S]})
    ids = {c["id"] for c in lay["controls"]}
    if "practice:patch" in ids and any(c["id"] == "practice:light" for c in lay["controls"]):
        h = 230 if any(t["text"].startswith("演练已暂停") for t in smp["texts"]) else 139; bot = 949 if lay.get("narrow") else 1056
        R.append({"what": "pause card" if h == 230 else "result card", "r": [1336 * S, (bot - h) * S, 1896 * S, bot * S]})
    return [dict(x, r=[round(v, 1) for v in x["r"]], view=view) for x in R]
res = {"index": os.path.relpath(IDX, ROOT).replace("\\", "/"), "indexSha256": sha(IDX), "client": INDEX["executableSHA"], "method": "direct measurement; no mirrored estimate", "tiers": {}}
for tier in ("720", "1080"):
    W, H = (1280, 720) if tier == "720" else (1920, 1080); s = W / 1280; S = H / 1080; m = 16 if tier == "720" else 24
    samples = {x["file"].split("/")[-1].split("\\")[-1][4:-4]: x for x in load_phase(tier)["presentationMetrics"]["samples"]}
    T = {"frames": [], "lamps": [], "hud": []}; ships = []
    for view in OUTSIDE + INSIDE:
        src = os.path.join(EV, "terminal", "shipping", tier, "hud-%s.png" % view); key = os.path.normcase(os.path.normpath(src))
        assert key in listed and sha(src) == listed[key], ("Review387 original / SHA", src)
        smp = samples[view]; hr = hud_rects(smp, S, view); T["hud"] += hr
        T["frames"].append({"file": "hud-%s.png" % view, "sha256": listed[key], "clock": round(smp["clock"], 2), "stage": smp["layout"]["stage"],
                            "syntheticBlockedProbe": smp["syntheticBlockedProbe"], "view": "outside" if view in OUTSIDE else "interior"})
        if view not in OUTSIDE: continue
        a = np.asarray(Image.open(src).convert("RGB")).astype(np.float64); L = lin(a) @ np.array([0.2126, 0.7152, 0.0722])
        sat = (a.max(2) - a.min(2)) / np.maximum(a.max(2), 1); hudm = np.zeros((H, W), bool)
        for x in hr:
            x0, y0, x1, y1 = [int(round(v)) for v in x["r"]]; hudm[max(0, y0 - 2):y1 + 2, max(0, x0 - 2):x1 + 2] = True
        sb = shipbox(np.where(hudm[..., None], 0, a), W, H); ships.append(sb); T["frames"][-1]["ship"] = sb     # HUD pixels do not count as ship
        block = hudm.copy(); block[sb[1]:sb[3], sb[0]:sb[2]] = True
        cores = [c for c in components((L >= 0.55) & (sat <= 0.10) & ~block) if c[4] <= 60 * s * s]
        ctr = lambda c: ((c[0] + c[2]) / 2, (c[1] + c[3]) / 2)
        cores.sort(key=lambda c: ctr(c)[1]); names = {}
        if len(cores) == 3: names = {id(cores[0]): "top", **{id(c): ("left" if ctr(c)[0] < W / 2 else "right") for c in cores[1:]}}
        else:                              # fewer than three: a pair at one height is left/right, a core on the axis above it is the top lamp
            for c in cores:
                cx, cy = ctr(c); twin = [o for o in cores if o is not c and abs(ctr(o)[1] - cy) <= 3 * s]
                names[id(c)] = ("left" if cx < W / 2 else "right") if twin or abs(cx - W / 2) > 3 * s else "top"
        found = []
        for c in cores:
            cx, cy = ctr(c); side = names[id(c)]
            win = [int(max(0, cx - 40 * s)), int(max(0, cy - 40 * s)), int(min(W, cx + 40 * s)), int(min(H, cy + 40 * s))]
            w = L[win[1]:win[3], win[0]:win[2]]; peak = float(L[c[1]:c[3], c[0]:c[2]].max()); bg = float(np.median(w))
            thr = bg + 0.05 * (peak - bg); g = np.zeros((H, W), bool); g[win[1]:win[3], win[0]:win[2]] = w >= thr; g &= ~block
            gb = grow(g, [(y, x) for y in range(c[1], c[3]) for x in range(c[0], c[2])])
            keep = [max(0, gb[0] - m), max(0, gb[1] - m), min(W, gb[2] + m), min(H, gb[3] + m)]
            bw = [int(max(0, cx - 80 * s)), int(max(0, cy - 20 * s)), int(min(W, cx + 80 * s)), int(min(H, cy + 130 * s))]
            fl = np.zeros((H, W), bool); fl[bw[1]:bw[3], bw[0]:bw[2]] = L[bw[1]:bw[3], bw[0]:bw[2]] >= 0.006; fl &= ~block
            bb = grow(fl, [(y, x) for y in range(c[1], c[3]) for x in range(c[0], c[2])])
            found.append({"lamp": side, "file": "hud-%s.png" % view, "clock": round(smp["clock"], 2), "core": list(c[:4]), "peak": round(peak, 4), "background": round(bg, 5),
                          "glow": list(gb[:4]), "keep": keep, "beacon": list(bb[:4]), "beaconPixels": bb[4]})
        sides = sorted(f["lamp"] for f in found)
        assert len(sides) == len(set(sides)), ("two cores on one side", view, tier, found)
        T["lamps"] += found
        T["frames"][-1]["lampsFound"] = sides
        if found and "top" not in sides:   # anything left on the gate axis at the top edge is reported, lit or not
            x0, x1, y1 = int(W / 2 - 40 * s), int(W / 2 + 40 * s), int(60 * s); win = a[0:y1, x0:x1].max(axis=2); ys, xs = np.nonzero(win > 40)
            T["frames"][-1]["topAxisPoint"] = ({"box": [int(xs.min()) + x0, int(ys.min()), int(xs.max()) + x0 + 1, int(ys.max()) + 1], "maxChannel": int(win.max()),
                                               "note": "dim point, not a lit lamp (lit cores saturate)"} if len(ys) else None)
    T["ship"] = [min(b[0] for b in ships), min(b[1] for b in ships), max(b[2] for b in ships), max(b[3] for b in ships)]
    cen = lambda l: ((l["core"][0] + l["core"][2]) / 2, (l["core"][1] + l["core"][3]) / 2)
    near = {l["lamp"]: cen(l) for l in T["lamps"] if l["file"] == "hud-near.png"}; arr = {l["lamp"]: cen(l) for l in T["lamps"] if l["file"] == "hud-arrived.png"}
    if len(near) == 3 and {"left", "right"} <= set(arr) and "top" not in arr:     # inference only: the top lamp keeps the near-frame proportion
        ratio = ((near["left"][1] + near["right"][1]) / 2 - near["top"][1]) / (near["right"][0] - near["left"][0])
        T["arrivedTopInferredY"] = round((arr["left"][1] + arr["right"][1]) / 2 - ratio * (arr["right"][0] - arr["left"][0]), 1)
    zones = [("lamp %s %s %.2f s keep" % (l["lamp"], l["file"], l["clock"]), l["keep"]) for l in T["lamps"]]
    zones += [("beacon %s %s %.2f s" % (l["lamp"], l["file"], l["clock"]), l["beacon"]) for l in T["lamps"]]
    rects = {}
    for x in T["hud"]: rects.setdefault((x["what"], tuple(x["r"])), []).append(x["view"])
    over, n = [], 0
    for (what, r), views in rects.items():
        for zn, z in zones:
            n += 1
            if inter(r, z): over.append({"element": what, "rect": list(r), "states": views, "zone": zn, "zoneRect": z})
    hud_top = min(r[1] for (_, r) in rects); top_rects = [list(r) for (_, r) in rects if r[1] == hud_top]
    T["check"] = {"distinctHudRects": len(rects), "zones": len(zones), "comparisons": n, "overlaps": over, "hudTopPx": round(hud_top, 1),
                  "hudTopSpanPx": [min(r[0] for r in top_rects), max(r[2] for r in top_rects)], "hudTopElements": sorted({w for (w, r) in rects if r[1] == hud_top}),
                  "lowestZoneBottomPx": max(z[3] for _, z in zones) if zones else None}
    T["check"]["gapPx"] = round(hud_top - T["check"]["lowestZoneBottomPx"], 1) if zones else None
    del T["hud"]; res["tiers"][tier] = T
res["passed"] = all(not T["check"]["overlaps"] for T in res["tiers"].values())
os.makedirs(OUT, exist_ok=True)
json.dump(res, open(os.path.join(OUT, "occlusion387.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
for t, T in res["tiers"].items():
    print("U12R_OCC387", t, "ship", T["ship"], "hud top", T["check"]["hudTopPx"], "lowest zone", T["check"]["lowestZoneBottomPx"], "gap", T["check"]["gapPx"],
          "rects", T["check"]["distinctHudRects"], "zones", T["check"]["zones"], "comparisons", T["check"]["comparisons"], "overlaps", len(T["check"]["overlaps"]))
    for f in T["frames"]:
        if "lampsFound" in f: print("   ", f["file"], f["clock"], f["lampsFound"])
    for l in T["lamps"]:
        if l["file"] in ("hud-near.png", "hud-arrived.png"): print("      ", l["file"], l["lamp"], "core", l["core"], "keep", l["keep"], "beacon", l["beacon"], "peak", l["peak"])
print("U12R_OCC387 passed", res["passed"])
