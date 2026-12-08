# ART-UI-12 legacy panes (Claude): base metadata for the candidate sample. No image is written or copied: the page shows each Review390
# original by its own path and covers the installed old pane with a flat patch drawn in HTML. For every original used (path + SHA checked
# against Review390/originals-for-claude.json first) this records:
#   pane   the old drill pane rect in px, scanned on the image (dark teal panel + 1 px rule from the top-left Root padding)
#   fill   the median colour of a ring just outside the pane (what the page paints over it; nothing under the pane is invented)
#   ship   the bbox of the largest bright component outside the pane (block flood fill), and whether it runs on under the pane, where
#          its pixels do not exist in the original
# Usage: python lp_bases.py <游戏 root> <out json>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
ROOT, OUT = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
EV = os.path.join(ROOT, "Starship-Unreal-Lab", "Automation", "Evidence", "Review390")
IDX = os.path.join(EV, "originals-for-claude.json")
listed = {os.path.normcase(os.path.normpath(i["path"])): i["sha256"] for i in json.load(open(IDX, encoding="utf-8"))["images"]}
PANES = {"light": 10, "shield": 7, "limp": 8}     # installed pane buttons (phase-114 controls) -> expected pane height
NAMES = ["light-start", "light-paused", "shield-start", "shield-paused", "shield-result", "limp-start", "limp-paused", "limp-result", "hud-depart", "hud-paused", "hud-missed"]
rows = []
for tier in ("720", "1080"):
    k = 0.666 if tier == "720" else 1.0
    for n in NAMES:
        src = os.path.join(EV, "terminal", "shipping", tier, n + ".png"); key = os.path.normcase(os.path.normpath(src))
        assert key in listed, ("not in Review390/originals-for-claude.json", src); h = sha(src); assert h == listed[key], ("SHA mismatch", src)
        im = np.asarray(Image.open(src).convert("RGB")).astype(np.int32); H, W, _ = im.shape
        assert (W, H) == ((1280, 720) if tier == "720" else (1920, 1080)), (src, W, H)
        row = {"id": n, "tier": tier, "path": os.path.relpath(src, ROOT).replace("\\", "/"), "sha256": h}
        lum = (im[..., 0] * 299 + im[..., 1] * 587 + im[..., 2] * 114) // 1000
        pane = None
        if not n.startswith("hud-"):
            x0 = y0 = 16 if tier == "720" else 24
            panel = lambda p: p.max() < 80 and p[2] > p[0] + 5 and p[1] > p[0] + 3     # dark teal panel or its rule, not space / stars
            x = x0 + 4
            while x + 1 < W and panel(im[y0 + 4, x + 1]): x += 1
            y = y0 + 4
            while y + 1 < H and panel(im[y + 1, x0 + 4]): y += 1
            pane = [x0, y0, x + 1, y + 1]
            nb = PANES[n.split("-")[0]]; want = round(24 * k + (488 + (nb - 6) * 54) * k)     # P0 u12_bases.py pane table, extended
            assert abs(pane[3] - want) <= 4, (n, tier, pane, want)
            assert abs(pane[2] - (352 if tier == "720" else 534)) <= 3, (n, tier, pane)
            e = 2 if tier == "720" else 3; m = 3 * e; ring = 12 if tier == "720" else 18
            bx = (max(0, pane[0] - m), max(0, pane[1] - m), min(W, pane[2] + m), min(H, pane[3] + m))
            ox = (max(0, bx[0] - ring), max(0, bx[1] - ring), min(W, bx[2] + ring), min(H, bx[3] + ring))
            sub = im[ox[1]:ox[3], ox[0]:ox[2]].reshape(-1, 3); inner = np.zeros((ox[3] - ox[1], ox[2] - ox[0]), bool)
            inner[bx[1] - ox[1]:bx[3] - ox[1], bx[0] - ox[0]:bx[2] - ox[0]] = True
            fill = [int(v) for v in np.median(sub[~inner.reshape(-1)], axis=0)]
            row.update({"pane": pane, "paneButtons": nb, "feather": e, "fill": "#%02x%02x%02x" % tuple(fill)})
        B = 8 if tier == "720" else 12; gh, gw = H // B, W // B
        bright = (lum > 30)[:gh * B, :gw * B].reshape(gh, B, gw, B).sum(axis=(1, 3)) >= (B * B) // 4
        if pane: bright[pane[1] // B:-(-pane[3] // B), pane[0] // B:-(-pane[2] // B)] = False
        seen = np.zeros_like(bright); best = []
        for gy in range(gh):
            for gx in range(gw):
                if bright[gy, gx] and not seen[gy, gx]:
                    st = [(gy, gx)]; seen[gy, gx] = True; cells = []
                    while st:
                        cy, cx = st.pop(); cells.append((cy, cx))
                        for dy in (-1, 0, 1):
                            for dx in (-1, 0, 1):
                                ny, nx = cy + dy, cx + dx
                                if 0 <= ny < gh and 0 <= nx < gw and bright[ny, nx] and not seen[ny, nx]: seen[ny, nx] = True; st.append((ny, nx))
                    if len(cells) > len(best): best = cells
        ys = [c[0] for c in best]; xs = [c[1] for c in best]
        ship = [min(xs) * B, min(ys) * B, (max(xs) + 1) * B, (max(ys) + 1) * B]
        row["ship"] = ship; row["shipSU"] = [round(v / k, 1) for v in ship]
        row["shipUnderPane"] = bool(pane and ship[0] <= pane[2] + B and ship[1] < pane[3] + B and ship[3] > pane[1])
        rows.append(row)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump({"index": os.path.relpath(IDX, ROOT).replace("\\", "/"), "indexSha256": sha(IDX), "copied": 0, "bases": rows},
          open(OUT, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
for r in rows: print(r["tier"], r["id"], r.get("pane"), r.get("fill"), "ship", r["ship"], "under" if r["shipUnderPane"] else "")
print("LP_BASES", len(rows), "index", sha(IDX)[:8])
