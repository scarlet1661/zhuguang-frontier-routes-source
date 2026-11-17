# ART-K01-02 service pump candidate-p0 (Claude, MAIN590): numbers behind the before / after pictures of sp_render.py (no rendering).
# Per camera and group: the pixels whose first hit is a part of the group (before or after id map), display luminance (Rec.709 weights on
# the 8 bit picture values) before and after on those pixels, the mean absolute change, the share of those pixels that changed by more
# than 8 / 255, and the same change on every other pixel of the frame (render noise and bounce light only). Pixel counts per part and
# per source label. A camera with id maps only (walk_approach: blocked by a partition) gets the pixel counts alone.
# With the ordinary-capture index of the native note, the client picture "service-after" (same camera definition, pump unchanged) is
# verified against its index hash, registered to the CPU "before" by the best integer shift, and read on the group's pixel mask: client
# luminance against CPU luminance (the file is read in place, never copied). A level comparison only, not an engine result of the candidate.
# Usage: python sp_metrics.py <Starship-Unreal-Lab dir> <views dir> <out json> [<originals-for-claude.json>]
import sys, os, json, hashlib
import numpy as np
from PIL import Image
LAB, V, OUTP = sys.argv[1:4]; ORIGX = sys.argv[4] if len(sys.argv) > 4 else ""
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import sp_config as C
CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", C.CONTRACT), encoding="utf-8")); REP = {"note": "CPU preview pictures, 1280 x 720; not engine captures", "cameras": {}}
W = np.array([0.2126, 0.7152, 0.0722])
def lum(path): return np.asarray(Image.open(path).convert("RGB"), float) @ W
def pic(cam, var): return os.path.join(V, "SP_%s_%s_720.png" % (cam, var))
def ids(cam, var):
    z = np.load(os.path.join(V, "%s_%s_ids.npz" % (cam, var))); names = json.load(open(os.path.join(V, "%s_%s_ids-names.json" % (cam, var)))); return z["ids"], [int(x) for x in z["box"]], {int(k): v for k, v in names.items()}
client = None
if ORIGX:
    ox = json.load(open(ORIGX, encoding="utf-8")); e = next(i for i in ox["images"] if i["height"] == 720 and i["state"] == "service-after"); h = hashlib.sha256(open(e["path"], "rb").read()).hexdigest()
    assert h == e["sha256"], "ordinary capture differs from its index"; client = lum(e["path"]); assert client.shape == (720, 1280)
    REP["ordinaryCapture"] = {"index": "Starship-Unreal-Lab/Automation/Evidence/Workbay589/originals-for-claude.json", "indexSha256": hashlib.sha256(open(ORIGX, "rb").read()).hexdigest(), "state": "service-after (720)", "sha256": h,
                              "note": "client picture with the pump unchanged and DETAIL-03 P1 installed; registered to the CPU 'before' by the integer shift with the best luminance correlation inside the id box"}
def best_shift(A, B, box, rng=12):                           # integer shift (dx, dy) of B against A with the highest normalised luminance correlation inside the box
    x0, y0, x1, y1 = box; a = A[y0:y1, x0:x1]; a = (a - a.mean()) / a.std(); best = (-2.0, 0, 0)
    for dy in range(-rng, rng + 1):
        for dx in range(-rng, rng + 1):
            b = B[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
            if b.shape != a.shape: continue
            r = float((a * (b - b.mean()) / b.std()).mean())
            if r > best[0]: best = (r, dx, dy)
    return best
for cam in [c["name"] for c in CON["cameras"]]:
    idb, box, nb = ids(cam, "before"); x0, y0, x1, y1 = box; R = REP["cameras"][cam] = {"idBox": box, "rendered": os.path.exists(pic(cam, "before"))}; Lb = lum(pic(cam, "before")) if R["rendered"] else None
    for g in ("main", "backup"):
        ida, _, na = ids(cam, g); srcn = {p["id"]: p["name"] for p in CON["parts"] if p["group"] == g}
        kb = [k for k, n in nb.items() if any(n == "SRC_%s_%s" % (pid, nm) for pid, nm in srcn.items())]; ka = [k for k, n in na.items() if n.startswith(C.PREFIX) and any(("_%s_" % nm) in n for nm in srcn.values())]
        m = np.zeros((720, 1280), bool); m[y0:y1, x0:x1] = np.isin(idb, kb) | np.isin(ida, ka)
        per = {nm: {"before": int((idb == next((k for k, n in nb.items() if n == "SRC_%s_%s" % (pid, nm)), -9)).sum()), "after": int((ida == next((k for k, n in na.items() if n.startswith(C.PREFIX) and ("_%s_" % nm) in n), -9)).sum())} for pid, nm in srcn.items()}
        lab = sorted({n for n in list(nb.values()) + list(na.values()) if n.startswith("LABEL_")})
        R[g] = {"groupPixels": int(m.sum()), "shareOfFrame": round(float(m.mean()), 5), "pixelsByPart": per,
                "labelPixels": {n[6:]: {"before": int((idb == next((k for k, x in nb.items() if x == n), -9)).sum()), "after": int((ida == next((k for k, x in na.items() if x == n), -9)).sum())} for n in lab}}
        if not R["rendered"]: continue
        La = lum(pic(cam, g)); d = np.abs(La - Lb)
        if m.any():
            R[g].update({"luminanceBefore": round(float(Lb[m].mean()), 2), "luminanceAfter": round(float(La[m].mean()), 2), "meanAbsChange": round(float(d[m].mean()), 2), "shareChangedOver8": round(float((d[m] > 8).mean()), 4)})
            if client is not None and cam == "service_aisle":
                r_, dx, dy = best_shift(Lb, client, box); mb = np.zeros((720, 1280), bool); mb[y0:y1, x0:x1] = np.isin(idb, kb); cs = np.roll(client, (-dy, -dx), (0, 1))
                REP["ordinaryCapture"]["registration"] = {"bestShiftPx": [dx, dy], "correlation": round(r_, 4), "searchPx": 12}
                R[g]["clientOnBeforeMask"] = {"pixels": int(mb.sum()), "clientLuminance": round(float(cs[mb].mean()), 2), "cpuBeforeLuminance": round(float(Lb[mb].mean()), 2), "clientOverCpu": round(float(cs[mb].mean() / Lb[mb].mean()), 3)}
        R[g]["restOfFrameMeanAbsChange"] = round(float(d[~m].mean()), 3); R[g]["restOfFrameShareChangedOver8"] = round(float((d[~m] > 8).mean()), 5)
json.dump(REP, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for cam, R in REP["cameras"].items():
    for g in ("main", "backup"): print(cam, g, {k: v for k, v in R[g].items() if k != "pixelsByPart"}, {k[-4:]: (v["before"], v["after"]) for k, v in R[g]["pixelsByPart"].items()})
