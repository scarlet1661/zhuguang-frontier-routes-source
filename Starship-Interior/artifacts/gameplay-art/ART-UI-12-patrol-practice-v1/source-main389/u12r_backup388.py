# ART-UI-12 MAIN388 close-out (Claude), backup checks on the Review388 originals (read only):
#  - reduced-motion end state: where Codex's 1-level difference (inspection/reduced-terminal-pixels.json) actually is, and that the
#    stage-band strip and the amber control strip are pixel-identical;
#  - painted cue strength on the probe first frames (band / lift alpha against the same probe's end frame) vs the recorded progress;
#  (F388-01 status and the same-class button sweep are in u12r_focus389.py.)
# Usage: python u12r_backup388.py <游戏 root> <work dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
ROOT, W = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
EV = os.path.join(ROOT, "Starship-Unreal-Lab", "Automation", "Evidence", "Review388"); SH = os.path.join(EV, "terminal", "shipping")
PRJ = os.path.join(ROOT, "Starship-Unreal-Lab", "Plugins", "WayfarerRuntime", "Source", "WayfarerRuntime", "Private")
INDEX = json.load(open(os.path.join(EV, "originals-for-claude.json"), encoding="utf-8")); listed = {os.path.normcase(os.path.normpath(i["path"])): i["sha256"] for i in INDEX["images"]}
def load(p):
    b = open(p, "rb").read(); return json.loads(b.decode("utf-16") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else b.decode("utf-8-sig"))
def img(tier, v):
    p = os.path.join(SH, tier, v + ".png"); assert sha(p) == listed[os.path.normcase(os.path.normpath(p))], p
    return np.asarray(Image.open(p).convert("RGB")).astype(float)
S = {"720": 720 / 1080, "1080": 1.0}; Y = {"720": 1010.08, "1080": 1009.0}
strip = lambda t, x, y, w, h: [int(round(q * S[t])) for q in (x, y, x + w, y + h)]
res = {"reducedEndState": {}, "probeFirstFrames": {}, "f388_01": {}}
for t in ("720", "1080"):
    red = img(t, "motion-reduced"); band = strip(t, 330, 902, 140, 28); ready = strip(t, 724 + 4, Y[t] + 4, 10, 39)
    for other in ("motion-rapid-end", "motion-arrival-end", "motion-resumed"):
        o = img(t, other); d = np.abs(red - o).max(axis=2); card = strip(t, 24, 888, 476, 168); c = d[card[1]:card[3], card[0]:card[2]]
        ys, xs = np.nonzero(c)
        inner = c[3:-3, 3:-3]                     # card inset by 3 px: everything except the rounded, anti-aliased border
        res["reducedEndState"]["%s/%s" % (t, other)] = {"statusCardMax": int(c.max()), "statusCardPixels": int(len(ys)), "statusCardInteriorPixels": int((inner > 0).sum()),
            "statusCardDiffBox": [int(xs.min()) + card[0], int(ys.min()) + card[1], int(xs.max()) + card[0] + 1, int(ys.max()) + card[1] + 1] if len(ys) else None,
            "bandStripMax": int(d[band[1]:band[3], band[0]:band[2]].max()), "readyStripMax": int(d[ready[1]:ready[3], ready[0]:ready[2]].max())}
TINT = {"motion-hit": np.array([255, 138, 114.]), "motion-arrival": np.array([233, 239, 237.]), "motion-blocked": np.array([233, 239, 237.]), "motion-rapid": np.array([233, 239, 237.])}
COL = {"motion-hit": 516, "motion-arrival": 724, "motion-blocked": 932, "motion-rapid": 724}
def alpha(c, base, tint):
    d = tint - base; m = np.abs(d) > 20; return round(float(np.median((c - base)[m] / d[m])), 3)
for t in ("720", "1080"):
    rec = {s["file"].replace("\\", "/").split("/")[-1][:-4]: s for s in load(os.path.join(SH, t, "phase-113.json"))["presentationMetrics"]["samples"]}
    for v in TINT:
        a, e = img(t, v), img(t, v + "-end"); b = strip(t, 330, 902, 140, 28); r = strip(t, COL[v] + 4, Y[t] + 4, 10, 39)
        m = rec[v]["layout"]["motion"]
        sp, rp = m["stageProgress"], m["readyProgress"]
        res["probeFirstFrames"]["%s/%s" % (t, v)] = {
            "bandAlpha": alpha(a[b[1]:b[3], b[0]:b[2]].reshape(-1, 3).mean(0), e[b[1]:b[3], b[0]:b[2]].reshape(-1, 3).mean(0), TINT[v]),
            "liftAlpha": alpha(a[r[1]:r[3], r[0]:r[2]].reshape(-1, 3).mean(0), e[r[1]:r[3], r[0]:r[2]].reshape(-1, 3).mean(0), np.array([255, 255, 255.])),
            "recordedStageProgress": round(sp, 3), "recordedReadyProgress": round(rp, 3),
            "expectedBandAlpha": round(0.20 * (1 - sp) ** 3, 3), "expectedLiftAlpha": round(0.32 * (1 - rp) ** 3, 3)}
del res["f388_01"]   # F388-01 is being fixed in the MAIN389 working tree; its status lives in data/focus389.json (u12r_focus389.py)
json.dump(res, open(os.path.join(W, "data", "backup388.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
for k, v in res["reducedEndState"].items(): print("REDUCED", k, v)
for k, v in res["probeFirstFrames"].items(): print("PROBE", k, v)
