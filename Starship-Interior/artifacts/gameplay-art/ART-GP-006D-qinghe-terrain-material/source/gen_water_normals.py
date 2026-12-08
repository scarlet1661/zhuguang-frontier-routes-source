# ART-GP-006D r4 (Claude, MAIN-180 "glass / river: parameters AND a sample"): the two panning detail normals the river option W1 needs -
# original, periodic (FFT spectrum), fixed seeds, no external image. Same memory rule as gen_terrain_textures.py r2: one map per process,
# Windows job-object cap, single-thread BLAS from the driver, peak memory in the stats.
#   T_QH_WaterRipple_N_<size>.png  tile 3 m   short wind / current ripples, crests across the flow (flow along image V)
#   T_QH_WaterSwell_N_<size>.png   tile 11 m  long, low swell / boils of a slow river
# 8-bit linear RGB, tangent-space DirectX (R = +X, G = -Y), built from a height field at the real tile size (amplitudes in the stats).
# Usage: python gen_water_normals.py --out <dir> --stats <json> --size 1024 --maps Ripple|Swell [--cap-gb 2]
import os, json, hashlib, time, argparse, ctypes
import ctypes.wintypes as wt
import numpy as np
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--stats", required=True); ap.add_argument("--size", type=int, default=1024)
ap.add_argument("--maps", default="Ripple,Swell"); ap.add_argument("--cap-gb", type=float, default=2.0); ap.add_argument("--allow-uncapped", action="store_true")
A = ap.parse_args(); os.makedirs(A.out, exist_ok=True); N = A.size
SUF = {1024: "1k", 2048: "2k"}.get(N, str(N))
K32 = ctypes.windll.kernel32; K32.GetCurrentProcess.restype = wt.HANDLE; K32.CreateJobObjectW.restype = wt.HANDLE
K32.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]; K32.SetInformationJobObject.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD]; K32.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.DWORD]
class _PMC(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD)] + [(k, ctypes.c_size_t) for k in ("PeakWorkingSetSize", "WorkingSetSize", "QPP", "QP", "QPNP", "QNP", "PagefileUsage", "PeakPagefileUsage", "PrivateUsage")]
class _BASIC(ctypes.Structure):
    _fields_ = [("a", ctypes.c_longlong), ("b", ctypes.c_longlong), ("LimitFlags", wt.DWORD), ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("e", wt.DWORD), ("f", ctypes.c_size_t), ("g", wt.DWORD), ("h", wt.DWORD)]
class _EXT(ctypes.Structure): _fields_ = [("Basic", _BASIC)] + [(k, ctypes.c_ulonglong) for k in ("i1", "i2", "i3", "i4", "i5", "i6")] + [(k, ctypes.c_size_t) for k in ("ProcessMemoryLimit", "JobMemoryLimit", "P1", "P2")]
def mem():
    c = _PMC(); c.cb = ctypes.sizeof(c); K32.K32GetProcessMemoryInfo(K32.GetCurrentProcess(), ctypes.byref(c), c.cb)
    return {"peakWorkingSetMB": round(c.PeakWorkingSetSize / 2 ** 20, 1), "peakCommitMB": round(c.PeakPagefileUsage / 2 ** 20, 1)}
JOB = K32.CreateJobObjectW(None, None); _e = _EXT(); _e.Basic.LimitFlags = 0x100; _e.ProcessMemoryLimit = int(A.cap_gb * 2 ** 30)
CAPPED = bool(K32.SetInformationJobObject(JOB, 9, ctypes.byref(_e), ctypes.sizeof(_e)) and K32.AssignProcessToJobObject(JOB, K32.GetCurrentProcess()))
if os.environ.get("QH_SIMULATE_CAP_FAIL") == "1": CAPPED = False                              # test hook for the fail-stop below
if not CAPPED and not A.allow_uncapped:                                                          # MAIN-181 tool fix: stop instead of running uncapped
    import sys; sys.stderr.write("CAP_NOT_APPLIED: the job-object memory cap could not be set (GetLastError %d) - refusing to run uncapped\n" % K32.GetLastError()); sys.exit(3)
def fnoise(n, lo, hi, seed, beta=1.0, aniso=(1.0, 1.0)):
    rng = np.random.default_rng(seed); f = np.fft.fftfreq(n) * n; fx, fy = np.meshgrid(f, f)
    r = np.sqrt((fx * aniso[0]) ** 2 + (fy * aniso[1]) ** 2); amp = np.where((r >= lo) & (r <= hi), 1.0 / np.maximum(r, 1) ** beta, 0.0)
    out = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * amp)); out -= out.mean(); return out / (out.std() + 1e-12)
def normal_dx(h, tile):
    px = tile / h.shape[0]; dhx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px); dhy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px)
    n = np.dstack([-dhx, -dhy, np.ones_like(h)]); return n / np.linalg.norm(n, axis=2)[..., None]
SPEC = {"Ripple": {"tileM": 3.0, "amplitudeM": .0015, "bands": [(6, 40, 71, 1.4, (1.0, .45)), (30, 120, 72, 1.0, (1.0, .6))], "weights": [1.0, .25],   # first try 4 mm / 0.35:
                                                                                                                                                        # mean slope 15 deg - too choppy for a slow river
                   "notes": "short ripples, crests across the flow (frequency anisotropy 0.45 along U)"},
         "Swell": {"tileM": 11.0, "amplitudeM": .018, "bands": [(1, 6, 81, 1.6, (1.0, .7)), (5, 18, 82, 1.2, (1.0, .8))], "weights": [1.0, .4],
                   "notes": "long low swell and slow boils"}}
stats, files = {}, {}
for name in A.maps.split(","):
    t0 = time.time(); s = SPEC[name]; h = sum(w * fnoise(N, lo, hi, seed, beta, an) for w, (lo, hi, seed, beta, an) in zip(s["weights"], s["bands"]))
    h = h / h.std() * s["amplitudeM"]; n = normal_dx(h, s["tileM"]); fn = "T_QH_Water%s_N_%s.png" % (name, SUF); p = os.path.join(A.out, fn)
    Image.fromarray(np.clip((n * .5 + .5) * 255 + .5, 0, 255).astype(np.uint8), "RGB").save(p); files[fn] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    slope = np.degrees(np.arccos(np.clip(n[..., 2], -1, 1)))
    stats[name] = {"file": fn, "tileM": s["tileM"], "heightStdM": s["amplitudeM"], "slopeDegMeanP99": [round(float(slope.mean()), 3), round(float(np.percentile(slope, 99)), 3)],
                   "seamRatio": round(float(np.abs(n[:, 0, 0] - n[:, -1, 0]).mean() / (np.abs(np.diff(n[..., 0], axis=1)).mean() + 1e-12)), 3), "notes": s["notes"], **mem(), "seconds": round(time.time() - t0, 1)}
    print("WATER", name, N, stats[name]["slopeDegMeanP99"], stats[name]["seamRatio"], mem(), flush=True)
json.dump({"generator": "gen_water_normals.py (FFT height spectrum, fixed seeds 71-82); no external image", "size": N, "maps": stats, "files": files, "memory": {"capGB": A.cap_gb, "capApplied": CAPPED, "processPeak": mem()}},
          open(A.stats, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("WATER_OK", N, A.maps, CAPPED, flush=True)
