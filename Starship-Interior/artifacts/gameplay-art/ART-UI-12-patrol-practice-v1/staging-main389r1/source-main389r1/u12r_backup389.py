# ART-UI-12 MAIN389 backup (Claude), read only, on the Review389 same-version originals (index a1fd10ff, client d3c86528):
#  - title keyboard selection after 返回开始界面: which menu item carries the focus outline on hud-return (both tiers);
#  - pause / result end state of the patch drill: the three exits keep the same ids and rects on hud-paused, hud-arrived and hud-missed;
#    hud-paused (window focus loss) is the only one with 继续; reduced-motion records show no live cue on the end frames;
#  - reduced-motion end state: motion-reduced against the other end frames over the status card, the band strip and the ready strip
#    (same method as staging-main389 u12r_backup388.py, now on the MAIN389 originals).
# Usage: python u12r_backup389.py <游戏 root> <work dir>   (expects data/input389.json from u12r_input389.py)
import sys, os, json, hashlib
import numpy as np
from PIL import Image
ROOT, W = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
EV = os.path.join(ROOT, "Starship-Unreal-Lab", "Automation", "Evidence", "Review389"); SH = os.path.join(EV, "terminal", "shipping")
IDX = os.path.join(EV, "originals-for-claude.json"); assert sha(IDX).startswith("a1fd10ff"), "Review389 index changed"
def load(p):
    b = open(p, "rb").read(); return json.loads(b.decode("utf-16") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else b.decode("utf-8-sig"))
listed = {os.path.normcase(os.path.normpath(i["path"])): i["sha256"] for i in load(IDX)["images"]}
def img(tier, v):
    p = os.path.join(SH, tier, v + ".png"); assert sha(p) == listed[os.path.normcase(os.path.normpath(p))], p
    return np.asarray(Image.open(p).convert("RGB")).astype(float)
S = {"720": 720 / 1080, "1080": 1.0}; Y = {"720": 1010.08, "1080": 1009.0}
strip = lambda t, x, y, w, h: [int(round(q * S[t])) for q in (x, y, x + w, y + h)]
geo = load(os.path.join(W, "data", "input389.json"))["geometry"]
res = {"titleOutline": {}, "exits": {}, "reducedEndState": {}}
for t in ("720", "1080"):
    a = img(t, "hud-return"); k = S[t]
    # outline = 3 SU border of the item box (x 128..131); sample its middle row against the art just left of it (x 120..126)
    for it in geo["title" + t]:
        y = int(round((it["y"][0] + it["y"][1]) / 2 * k))
        ring = a[y, int(round(128.5 * k)):int(round(130.5 * k)) + 1].mean(0); art = a[y, int(round(120 * k)):int(round(126 * k))].mean(0)
        res["titleOutline"].setdefault(t, []).append({"item": it["item"], "ring": [round(float(v)) for v in ring], "artLeft": [round(float(v)) for v in art],
                                                      "outlined": bool(ring[2] > 180 and ring[2] - art[2] > 60)})
    out = [x["item"] for x in res["titleOutline"][t] if x["outlined"]]
    assert out == ["继续航程"], ("focus outline", t, res["titleOutline"][t])
    rec = {s["file"].replace("\\", "/").split("/")[-1][:-4]: s for s in load(os.path.join(SH, t, "phase-112.json"))["presentationMetrics"]["samples"]}
    exits = {}
    for v in ("hud-paused", "hud-arrived", "hud-missed"):
        cs = rec[v]["layout"]["controls"]
        exits[v] = {"exits": [(c["id"], round(c["x"], 1), round(c["y"], 1), c["w"], c["h"]) for c in cs if c["id"] in ("practice:patch", "practice:light", "practice:back")],
                    "resume": any(c["id"] == "practice:pause" and c["y"] > 900 and c["x"] > 1300 for c in cs)}
    assert exits["hud-paused"]["exits"] == exits["hud-arrived"]["exits"] == exits["hud-missed"]["exits"] and len(exits["hud-paused"]["exits"]) == 3, ("exits", t, exits)
    assert exits["hud-paused"]["resume"] and not exits["hud-arrived"]["resume"] and not exits["hud-missed"]["resume"], ("继续 only on the pause card", t, exits)
    res["exits"][t] = exits
    red = img(t, "motion-reduced"); band = strip(t, 330, 902, 140, 28); ready = strip(t, 724 + 4, Y[t] + 4, 10, 39); card = strip(t, 24, 888, 476, 168)
    for other in ("motion-rapid-end", "motion-arrival-end", "motion-resumed"):
        d = np.abs(red - img(t, other)).max(axis=2); c = d[card[1]:card[3], card[0]:card[2]]
        res["reducedEndState"]["%s/%s" % (t, other)] = {"statusCardMax": int(c.max()), "statusCardPixels": int((c > 0).sum()), "statusCardInteriorPixels": int((c[3:-3, 3:-3] > 0).sum()),
            "bandStripMax": int(d[band[1]:band[3], band[0]:band[2]].max()), "readyStripMax": int(d[ready[1]:ready[3], ready[0]:ready[2]].max())}
    m = {s["file"].replace("\\", "/").split("/")[-1][:-4]: s["layout"].get("motion") for s in load(os.path.join(SH, t, "phase-113.json"))["presentationMetrics"]["samples"]}
    res.setdefault("reducedRecord", {})[t] = m["motion-reduced"]
    assert m["motion-reduced"]["reduced"] is True and m["motion-reduced"]["stageLeft"] == 0 and m["motion-reduced"]["readyLeft"] == 0, ("reduced record", t, m["motion-reduced"])
json.dump(res, open(os.path.join(W, "data", "backup389.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
for t in ("720", "1080"): print("OUTLINE", t, [(x["item"], x["ring"], x["outlined"]) for x in res["titleOutline"][t]])
for k_, v in res["reducedEndState"].items(): print("REDUCED", k_, v)
print("EXITS", json.dumps(res["exits"]["720"]["hud-paused"], ensure_ascii=False))
