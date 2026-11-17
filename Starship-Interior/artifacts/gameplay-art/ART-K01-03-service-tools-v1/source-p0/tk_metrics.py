# ART-K01-03 service tools candidate-p0 (Claude, MAIN595): numbers behind the before / after pictures of tk_render.py (no rendering).
# ART-K01-02 sp_metrics.py with the MAIN595 contract. Per camera and group: the pixels whose first hit is a part of the group (before or
# after id map), display luminance (Rec.709 weights on the 8 bit picture values) before and after on those pixels, the mean absolute
# change, the share of those pixels that changed by more than 8 / 255, and the same change on every other pixel of the frame.
# With the ordinary-capture index of the contract, the client pictures rear-after / board-after (tools and handwheel unchanged in them)
# are verified against their index hash, registered to the CPU "before" by the best integer shift inside the group's pixel box, and read on
# the group's pixels: client luminance against CPU luminance. A level comparison only, not an engine result of the candidate.
# Usage: python tk_metrics.py <Starship-Unreal-Lab dir> <views dir> <out json> [<originals-for-claude.json>]
import sys, os, json, hashlib
import numpy as np
from PIL import Image
LAB, V, OUTP = sys.argv[1:4]; ORIGX = sys.argv[4] if len(sys.argv) > 4 else ""
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import tk_config as C
CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", C.CONTRACT), encoding="utf-8")); REP = {"note": "CPU preview pictures, 1280 x 720; not engine captures", "cameras": {}}
Wt = np.array([0.2126, 0.7152, 0.0722])
def lum(path): return np.asarray(Image.open(path).convert("RGB"), float) @ Wt
def pic(cam, var): return os.path.join(V, "TK_%s_%s_720.png" % (cam, var))
def ids(cam, var):
    z = np.load(os.path.join(V, "%s_%s_ids.npz" % (cam, var))); names = json.load(open(os.path.join(V, "%s_%s_ids-names.json" % (cam, var)))); return z["ids"], [int(x) for x in z["box"]], {int(k): v for k, v in names.items()}
client = {}
if ORIGX:
    ox = json.load(open(ORIGX, encoding="utf-8")); REP["ordinaryCapture"] = {"index": "Starship-Unreal-Lab/Automation/Evidence/Workbay594/originals-for-claude.json", "indexSha256": hashlib.sha256(open(ORIGX, "rb").read()).hexdigest(), "images": {}}
    assert REP["ordinaryCapture"]["indexSha256"] == CON["evidence"]["sha256"], "not the index named by the contract"
    for cam in ("rear", "board"):
        e = next(i for i in ox["images"] if i["height"] == 720 and i["state"] == cam + "-after"); h = hashlib.sha256(open(e["path"], "rb").read()).hexdigest(); assert h == e["sha256"]; client[cam] = lum(e["path"]); REP["ordinaryCapture"]["images"][cam] = {"state": e["state"], "sha256": h}
def best_shift(A, B, box, rng=16):
    x0, y0, x1, y1 = box; a = A[y0:y1, x0:x1]; a = (a - a.mean()) / max(a.std(), 1e-9); best = (-2.0, 0, 0)
    for dy in range(-rng, rng + 1):
        for dx in range(-rng, rng + 1):
            if y0 + dy < 0 or x0 + dx < 0: continue
            b = B[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
            if b.shape != a.shape: continue
            r = float((a * (b - b.mean()) / max(b.std(), 1e-9)).mean())
            if r > best[0]: best = (r, dx, dy)
    return best
for cam in [c["name"] for c in CON["cameras"]]:
    idb, box, nb = ids(cam, "before"); x0, y0, x1, y1 = box; R = REP["cameras"][cam] = {"idBox": box}; Lb = lum(pic(cam, "before"))
    for g in ("main", "backup"):
        ida, _, na = ids(cam, g); srcn = {p["id"]: p["name"] for p in CON["parts"] if p["group"] == g}
        kb = [k for k, n in nb.items() if any(n == "SRC_%s_%s" % (pid, nm) for pid, nm in srcn.items())]
        ka = [k for k, n in na.items() if (n.startswith(C.PREFIX) and any(("_%s_" % nm) in n for nm in srcn.values())) or any(n == "BACKUP_PREVIEW_%s" % pid for pid in srcn)]
        mb = np.zeros((720, 1280), bool); mb[y0:y1, x0:x1] = np.isin(idb, kb); m = mb.copy(); m[y0:y1, x0:x1] |= np.isin(ida, ka)
        R[g] = {"groupPixels": int(m.sum()), "shareOfFrame": round(float(m.mean()), 5), "pixelsBefore": int(np.isin(idb, kb).sum()), "pixelsAfter": int(np.isin(ida, ka).sum())}
        La = lum(pic(cam, g)); d = np.abs(La - Lb)
        if m.any():
            R[g].update({"luminanceBefore": round(float(Lb[m].mean()), 2), "luminanceAfter": round(float(La[m].mean()), 2), "meanAbsChange": round(float(d[m].mean()), 2), "shareChangedOver8": round(float((d[m] > 8).mean()), 4)})
            ys, xs = np.nonzero(mb)
            if cam in client and len(ys):
                bb = (max(0, xs.min() - 20), max(0, ys.min() - 20), min(1280, xs.max() + 21), min(720, ys.max() + 21)); r_, dx, dy = best_shift(Lb, client[cam], bb); cs = np.roll(client[cam], (-dy, -dx), (0, 1))
                R[g]["clientOnBeforeMask"] = {"registrationBox": [int(v) for v in bb], "bestShiftPx": [dx, dy], "correlation": round(r_, 4), "pixels": int(mb.sum()), "clientLuminance": round(float(cs[mb].mean()), 2), "cpuBeforeLuminance": round(float(Lb[mb].mean()), 2),
                                           "clientOverCpu": round(float(cs[mb].mean() / Lb[mb].mean()), 3)}
        R[g]["restOfFrameMeanAbsChange"] = round(float(d[~m].mean()), 3); R[g]["restOfFrameShareChangedOver8"] = round(float((d[~m] > 8).mean()), 5)
json.dump(REP, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for cam, R in REP["cameras"].items():
    for g in ("main", "backup"): print(cam, g, R[g])
