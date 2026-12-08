# ART-UI-12 legacy panes (Claude): what the candidate covers on each same-version original, against the installed old pane.
#  ship pixels  pixels of the measured ship bbox (lp_bases.py) with luma > 30, outside the old pane (pixels under the pane do not exist);
#               counted under each candidate panel / button of that state (shots.json rects, SU -> px)
#  screen share area of the candidate HUD rects vs the installed old pane rect, per state
# Usage: python lp_occlusion.py <游戏 root> <work dir>
import sys, os, json
import numpy as np
from PIL import Image
ROOT, W = sys.argv[1:3]
BA = {(b["id"], b["tier"]): b for b in json.load(open(os.path.join(W, "data", "bases.json"), encoding="utf-8"))["bases"]}
SH = json.load(open(os.path.join(W, "shots", "shots.json"), encoding="utf-8")); DA = json.load(open(os.path.join(W, "data", "legacy-data.json"), encoding="utf-8"))
out = {"rule": "ship = luma > 30 inside the measured ship bbox, outside the old pane; candidate rects from shots.json", "states": {}}
for key, rects in SH["rects"].items():
    tier, sid = key.split("/"); st = DA["state"][sid]; b = BA[(st["base"], tier)]; k = 1.0 if tier == "1080" else 0.666
    im = np.asarray(Image.open(os.path.join(ROOT, b["path"])).convert("RGB")).astype(np.int32); H, Wd, _ = im.shape
    lum = (im[..., 0] * 299 + im[..., 1] * 587 + im[..., 2] * 114) // 1000
    ship = np.zeros((H, Wd), bool); x0, y0, x1, y1 = b["ship"]; ship[y0:y1, x0:x1] = lum[y0:y1, x0:x1] > 30
    if b.get("pane"): px0, py0, px1, py1 = b["pane"]; ship[py0:py1, px0:px1] = False
    covered, area, items = np.zeros((H, Wd), bool), 0, []
    for r in rects:
        if r["cls"] == "mask" or r["cls"] == "t": continue
        a = [int(round(v * k)) for v in (r["x0"], r["y0"], r["x1"], r["y1"])]; a = [max(0, a[0]), max(0, a[1]), min(Wd, a[2]), min(H, a[3])]
        hit = int(ship[a[1]:a[3], a[0]:a[2]].sum()); covered[a[1]:a[3], a[0]:a[2]] = True
        if r["cls"].startswith("plate") or hit: items.append({"cls": r["cls"], "text": r["text"][:12], "rectPx": a, "shipPixels": hit})
    pane = b.get("pane"); pa = (pane[2] - pane[0]) * (pane[3] - pane[1]) if pane else 0
    out["states"][key] = {"base": st["base"], "shipPixelsUnderCandidate": int((covered & ship).sum()), "shipPixelsTotal": int(ship.sum()),
                          "candidateSharePct": round(100 * covered.sum() / (H * Wd), 2), "oldPaneSharePct": round(100 * pa / (H * Wd), 2), "items": items,
                          "shipRunsUnderOldPane": b["shipUnderPane"]}
json.dump(out, open(os.path.join(W, "data", "occlusion.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
for key, v in out["states"].items():
    print("%-22s ship %5d/%6d under HUD  share %5.2f%% (old pane %5.2f%%)  %s" % (key, v["shipPixelsUnderCandidate"], v["shipPixelsTotal"], v["candidateSharePct"], v["oldPaneSharePct"],
          "; ".join("%s %s %d" % (i["cls"], i["text"], i["shipPixels"]) for i in v["items"] if i["shipPixels"])))
print("LP_OCCLUSION", len(out["states"]))
