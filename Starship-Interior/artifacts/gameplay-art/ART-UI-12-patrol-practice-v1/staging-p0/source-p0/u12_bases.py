# ART-UI-12 (Claude): bases for the clickable sample, all from the MAIN385 production chase camera (Review385 terminal-r2, ordinary
# Shipping 2ba44b08...). Every original still carries the installed top-left drill pane, so a base is derived from one original by removing
# that pane's rect (+ margin): outside views fill it with the surrounding space colour (what was under it, e.g. the top of the left beacon at
# 47.72 s, is not invented), interior views blur it into the scene; nothing else is touched. The source path + SHA are checked against
# Review385/originals-for-claude.json first. bases.json also records what the source shows (clock, view, stage, paused, result), so the page
# can label a base "同时刻原图派生" only when the shown state is the captured one, and "示意" otherwise. Nothing is presented as a native screenshot.
# Usage: python u12_bases.py <游戏 root> <out dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
ROOT, OUT = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
EV = os.path.join(ROOT, "Starship-Unreal-Lab", "Automation", "Evidence")
IDX = os.path.join(EV, "Review385", "originals-for-claude.json")
listed = {os.path.normcase(os.path.normpath(i["path"])): i["sha256"] for i in json.load(open(IDX, encoding="utf-8"))["images"]}
PANE = {8: {"720": (16, 16, 352, 411), "1080": (24, 24, 534, 620)}, 7: {"720": (16, 16, 352, 375), "1080": (24, 24, 534, 566)},
        6: {"720": (16, 16, 352, 340), "1080": (24, 24, 534, 512)}}
# id: (view file, installed pane button count, what the original shows; phase-111.json presentationMetrics.samples + the pane text)
BASES = {
 "depart":   ("practice-depart",   6, {"clock": 0.0,   "view": "out",     "stage": "none",    "balanced": False, "paused": False, "result": "Pursuing"}),
 "damaged":  ("practice-damaged",  8, {"clock": 17.6,  "view": "out",     "stage": "EnRoute", "balanced": True,  "paused": False, "result": "Pursuing"}),
 "approach": ("practice-approach", 8, {"clock": 25.1,  "view": "out",     "stage": "EnRoute", "balanced": True,  "paused": False, "result": "Pursuing"}),
 "paused":   ("practice-paused",   8, {"clock": 25.1,  "view": "out",     "stage": "EnRoute", "balanced": True,  "paused": True,  "result": "Pursuing"}),
 "near":     ("practice-near",     7, {"clock": 46.7,  "view": "out",     "stage": "Limited", "balanced": True,  "paused": False, "result": "Pursuing"}),
 "arrived":  ("practice-arrived",  6, {"clock": 47.72, "view": "out",     "stage": "Limited", "balanced": True,  "paused": False, "result": "Patrol"}),
 "console":  ("practice-console",  6, {"clock": 47.72, "view": "console", "stage": "Limited", "balanced": True,  "paused": False, "result": "Patrol"}),
 "locker":   ("practice-locker",   6, {"clock": 47.72, "view": "locker",  "stage": "Limited", "balanced": True,  "paused": False, "result": "Patrol"}),
}
os.makedirs(OUT, exist_ok=True); rows = []
for bid, (view, n, shows) in BASES.items():
    for tier in ("720", "1080"):
        src = os.path.join(EV, "Review385", "terminal-r2", "shipping", tier, view + ".png"); key = os.path.normcase(os.path.normpath(src))
        assert key in listed, ("frame not in Review385/originals-for-claude.json", src); h = sha(src); assert h == listed[key], ("evidence SHA mismatch", src)
        im = Image.open(src).convert("RGB"); W, H = im.size; assert (W, H) == ((1280, 720) if tier == "720" else (1920, 1080)), (src, im.size)
        # solid over the pane + its 1 px outline (pane rect + e), feathered by e outside that, so no trace of the outline survives
        x0, y0, x1, y1 = PANE[n][tier]; e = 2 if tier == "720" else 3; m = 3 * e; box = (max(0, x0 - m), max(0, y0 - m), min(W, x1 + m), min(H, y1 + m))
        mask = Image.new("L", (box[2] - box[0], box[3] - box[1]), 0)
        ImageDraw.Draw(mask).rectangle((x0 - e - box[0], y0 - e - box[1], x1 + e - 1 - box[0], y1 + e - 1 - box[1]), fill=255); feather = e
        if shows["view"] == "out":    # space behind the pane: fill with the median of a 12 px ring around it (stars under the pane are lost, nothing is invented)
            ring = 12 if tier == "720" else 18; ox = (max(0, box[0] - ring), max(0, box[1] - ring), min(W, box[2] + ring), min(H, box[3] + ring))
            arr = np.asarray(im.crop(ox)).reshape(-1, 3); inner = np.zeros((ox[3] - ox[1], ox[2] - ox[0]), bool)
            inner[box[1] - ox[1]:box[3] - ox[1], box[0] - ox[0]:box[2] - ox[0]] = True
            fill = tuple(int(v) for v in np.median(arr[~inner.reshape(-1)], axis=0)); patch = Image.new("RGB", mask.size, fill); how = "fill %s" % (fill,)
        else:                          # interior views: blur the pane area into the scene behind it
            r = 22 if tier == "720" else 33; how = "blur"
            patch = Image.eval(im.crop(box).filter(ImageFilter.GaussianBlur(r)).filter(ImageFilter.GaussianBlur(r)), lambda v: int(v * 0.82))
        mk = mask.filter(ImageFilter.GaussianBlur(feather)); mk = Image.fromarray(np.maximum(np.asarray(mk), np.asarray(mask)))   # blur only grows outward
        im.paste(patch, box[:2], mk)
        dst = os.path.join(OUT, "%s-%s.png" % (bid, tier)); im.save(dst)
        rows.append({"id": bid, "tier": tier, "file": view + ".png", "shows": shows, "paneButtons": n, "source": os.path.relpath(src, ROOT).replace("\\", "/"),
                     "sourceSha256": h, "sourceIndex": os.path.relpath(IDX, ROOT).replace("\\", "/"), "sourceIndexSha256": sha(IDX), "paneRect": list(box), "paneTreatment": how,
                     "out": os.path.basename(dst), "outSha256": sha(dst)})
json.dump(rows, open(os.path.join(OUT, "bases.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("U12_BASES", len(rows), "index", sha(IDX)[:8])
