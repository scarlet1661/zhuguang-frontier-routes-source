# ART-GP-006D (Claude, MAIN-180): Qinghe terrain material sample - original procedural textures (numpy only, fixed seeds, no external
# image of any kind). Every map is periodic by construction (FFT noise, wrapped Voronoi), so it tiles without seams.
# Layers follow the terrain vertex-colour contract Col: R rock, G field, B wet; "base" is the dry ground where the weights leave room.
#   T_QH_<Layer>_BC_2k.png   2048, 8-bit sRGB RGB      base colour
#   T_QH_<Layer>_R_2k.png    2048, 8-bit linear L      roughness
#   T_QH_<Layer>_H_2k.png    2048, 16-bit linear L     height for blending only (0..1 = the metre range in the stats; never displacement)
#   T_QH_<Layer>_N_2k.png    2048, 8-bit linear RGB    tangent-space normal, DirectX convention (R = +X right, G = -Y: green lit from below), from H
#   T_QH_Macro_1k.png        1024, 8-bit linear RGB    large-scale variation (R 400 m patches, G mid, B fine) - tile 400 m
#   T_QH_FieldParcel_2k.png  2048, 8-bit linear RGB    field parcels, tile 240 m: R parcel random (crop palette), G distance to parcel edge (0..1 = 0..4 m), B second random
# Real tile sizes: Base 6 m, Rock 4 m, Field 8 m (11 crop rows, 0.727 m apart, along U), Wet 6 m.
# MAIN-180 memory rule (r2 of this script): ONE layer per process (--layers), any --size (512 for the style check, 2048 for the set), every
# layer built inside its own function so its arrays are released, and the process caps itself with a Windows job object (--cap-gb): an
# allocation over the cap fails with MemoryError instead of eating the machine. Peak working set / peak commit go to the stats json.
# (the r1 run of this script once broadcast (N, N) x (N, N, 1) to N^3 in lerp and reached ~131 GB private commit before it was stopped -
#  it slowed Codex's compile; the lerp fix stays, and the cap now bounds any future mistake.) The pixel maths is unchanged from r1, so a
# 2048 run reproduces the r1 files byte for byte.
# r5 (MAIN-181 field anti-repeat): two small LOOKUP layers for the contour-parcel field variant, independent of --size (data, not images):
#   T_QH_ParcelBands_LUT.png   2048 x 1, 8-bit linear RGBA, texel k = site radius k..k+1 m: R = metres from the band's inner edge to the
#                              texel start (s0), G = band width w (m), B = band id, A = half the band's base parcel length (L / 2, m);
#                              band edges are whole metres, so a NEAREST lookup never straddles an edge; terrace risers (r 302-306,
#                              560-590, 830-865 m, ART-GP-006C) are bands of their own, plateau bands are 24-50 m wide, parcels 80-200 m
#   T_QH_ParcelRandom_LUT.png  256 x 256, 8-bit linear RGBA random bytes (seed 72): PNG row = band id, column = parcel index mod 255,
#                              column 255 = the band's own randoms
#   Every r1 layer function is untouched (same maths, same seeds), so r1 / r2 files stay valid; r5 does not regenerate them.
# Usage: python gen_terrain_textures.py --out <dir> --stats <json> [--size 2048] [--layers Base,Rock,Field,Wet,Macro,Parcel,ParcelBands,ParcelRandom] [--cap-gb 4]
import sys, os, json, hashlib, time, argparse, ctypes
import ctypes.wintypes as wt
import numpy as np
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--stats", required=True); ap.add_argument("--size", type=int, default=2048)
ap.add_argument("--layers", default="Base,Rock,Field,Wet,Macro,Parcel"); ap.add_argument("--cap-gb", type=float, default=4.0)
ap.add_argument("--allow-uncapped", action="store_true", help="run even if the job-object cap cannot be applied (deliberate only)"); ARGS = ap.parse_args()
OUT = ARGS.out; os.makedirs(OUT, exist_ok=True); N = ARGS.size; SUF = "2k" if N == 2048 else str(N)
TILE = {"Base": 6.0, "Rock": 4.0, "Field": 8.0, "Wet": 6.0}
# ------------------------------------------------------------------ memory: self-imposed job-object cap and peak counters (Windows)
K32 = ctypes.windll.kernel32; K32.GetCurrentProcess.restype = wt.HANDLE; K32.CreateJobObjectW.restype = wt.HANDLE   # handles typed: the pseudo handle -1
K32.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]; K32.SetInformationJobObject.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD]   # overflows an int
K32.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.DWORD]
class _PMC(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t), ("PrivateUsage", ctypes.c_size_t)]
class _BASIC(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong), ("LimitFlags", wt.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wt.DWORD), ("Affinity", ctypes.c_size_t), ("PriorityClass", wt.DWORD), ("SchedulingClass", wt.DWORD)]
class _IO(ctypes.Structure): _fields_ = [(k, ctypes.c_ulonglong) for k in ("R", "W", "O", "RT", "WT", "OT")]
class _EXT(ctypes.Structure): _fields_ = [("Basic", _BASIC), ("Io", _IO), ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]
def mem():
    c = _PMC(); c.cb = ctypes.sizeof(c); K32.K32GetProcessMemoryInfo(K32.GetCurrentProcess(), ctypes.byref(c), c.cb)
    return {"peakWorkingSetMB": round(c.PeakWorkingSetSize / 2 ** 20, 1), "peakCommitMB": round(c.PeakPagefileUsage / 2 ** 20, 1), "privateNowMB": round(c.PrivateUsage / 2 ** 20, 1)}
JOB = K32.CreateJobObjectW(None, None); _e = _EXT(); _e.Basic.LimitFlags = 0x100; _e.ProcessMemoryLimit = int(ARGS.cap_gb * 2 ** 30)   # JOB_OBJECT_LIMIT_PROCESS_MEMORY
CAPPED = bool(K32.SetInformationJobObject(JOB, 9, ctypes.byref(_e), ctypes.sizeof(_e)) and K32.AssignProcessToJobObject(JOB, K32.GetCurrentProcess()))
if os.environ.get("QH_SIMULATE_CAP_FAIL") == "1": CAPPED = False                              # test hook for the fail-stop below
if not CAPPED and not ARGS.allow_uncapped:                                                       # MAIN-181 tool fix: r2 only recorded CAPPED=false and went on -
    sys.stderr.write("CAP_NOT_APPLIED: the job-object memory cap could not be set (GetLastError %d) - refusing to run uncapped\n" % K32.GetLastError())
    sys.exit(3)                                                                                  # now it stops before allocating anything
# ------------------------------------------------------------------ helpers (unchanged maths)
def fnoise(n, lo, hi, seed, beta=1.0, aniso=(1.0, 1.0)):
    """Periodic noise with energy between lo and hi cycles per tile, amplitude ~ f^-beta; zero mean, unit std."""
    rng = np.random.default_rng(seed); f = np.fft.fftfreq(n) * n; fx, fy = np.meshgrid(f, f)
    r = np.sqrt((fx * aniso[0]) ** 2 + (fy * aniso[1]) ** 2); amp = np.where((r >= lo) & (r <= hi), 1.0 / np.maximum(r, 1) ** beta, 0.0)
    out = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * amp)); out -= out.mean(); return out / (out.std() + 1e-12)
def blur(a, s):
    n = a.shape[0]; f = np.fft.fftfreq(n); fx, fy = np.meshgrid(f, f)
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * s) ** 2 * (fx * fx + fy * fy))))
def sstep(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def voronoi(n, gx, gy, seed, tile, jitter=0.9, metric=(1.0, 1.0), warp=None):
    """Wrapped jittered-grid Voronoi on [0,1)^2 with gx x gy cells; distances in metres (tile size, optional anisotropy); warp = periodic
    (du, dv) offsets of the lookup point (wiggly cell edges). Returns F1, F2, per-cell random a, per-cell random b."""
    rng = np.random.default_rng(seed); px, py = (np.arange(gx)[:, None] + .5 + jitter * (rng.random((gx, gy)) - .5)) / gx, (np.arange(gy)[None, :] + .5 + jitter * (rng.random((gx, gy)) - .5)) / gy
    ra, rb = rng.random((gx, gy)), rng.random((gx, gy))
    v, u = np.meshgrid((np.arange(n) + .5) / n, (np.arange(n) + .5) / n, indexing="ij")              # v rows, u columns
    if warp is not None: u, v = (u + warp[0]) % 1, (v + warp[1]) % 1
    ci, cj = np.floor(u * gx).astype(int), np.floor(v * gy).astype(int)
    F1 = np.full((n, n), 9e9); F2 = np.full((n, n), 9e9); A = np.zeros((n, n)); Bv = np.zeros((n, n))
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            i, j = (ci + di) % gx, (cj + dj) % gy; du = (u - px[i, j] + .5) % 1 - .5; dv = (v - py[i, j] + .5) % 1 - .5
            d = np.hypot(du * tile * metric[0], dv * tile * metric[1]); closer = d < F1
            F2 = np.where(closer, F1, np.minimum(F2, d)); A = np.where(closer, ra[i, j], A); Bv = np.where(closer, rb[i, j], Bv); F1 = np.where(closer, d, F1)
    return F1, F2, A, Bv
def lerp(a, b, t):                                                                                     # colour (3,) / (N, N, 3) with a 2-D t: add the channel axis;
    if np.ndim(t) == 2 and (np.ndim(a) in (1, 3) or np.ndim(b) in (1, 3)): t = np.asarray(t)[..., None]   # scalar maps stay 2-D (r1's first run broadcast
    return a + (b - a) * t                                                                             # (N, N) x (N, N, 1) to N^3 - see header)
def C(*rgb): return np.array(rgb, float) / 255.0                                                     # sRGB 0..1
def to_lin(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def normal_dx(h, tile, strength=1.0):
    px = tile / h.shape[0]; dhx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px); dhy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px)   # rows go DOWN the image
    n = np.dstack([-dhx * strength, -dhy * strength, np.ones_like(h)]); return n / np.linalg.norm(n, axis=2)[..., None]   # DirectX: G = -dh/d(row)
def seam(a):
    """Seam check: wrap-around neighbour difference against interior neighbour difference (1 = no visible seam)."""
    a = a.astype(float); a = a if a.ndim == 2 else a.mean(2); inner = np.abs(np.diff(a, axis=1)).mean()
    return round(float(np.abs(a[:, 0] - a[:, -1]).mean() / (inner + 1e-9)), 3), round(float(np.abs(a[0, :] - a[-1, :]).mean() / (np.abs(np.diff(a, axis=0)).mean() + 1e-9)), 3)
def tiling_contrast(bc):
    """Low-frequency contrast inside one tile (std of the 8 x 8 block means of linear luminance / mean): high = blotches that read as repeats."""
    n = bc.shape[0]; L = to_lin(bc) @ np.array([.2126, .7152, .0722]); b = L.reshape(8, n // 8, 8, n // 8).mean((1, 3)); return round(float(b.std() / L.mean()), 4)
stats, files, memlog = {}, {}, {}
def save(name, arr, mode, bits=8):
    p = os.path.join(OUT, name)
    if bits == 16: Image.fromarray(np.clip(arr * 65535 + .5, 0, 65535).astype(np.uint16)).save(p)
    else: Image.fromarray(np.clip(arr * 255 + .5, 0, 255).astype(np.uint8), mode).save(p)
    files[name] = hashlib.sha256(open(p, "rb").read()).hexdigest()
def emit(layer, bc, rough, h, nstrength=1.0, notes=""):
    lo, hi = float(h.min()), float(h.max()); n = normal_dx(h, TILE[layer], nstrength)
    save("T_QH_%s_BC_%s.png" % (layer, SUF), bc, "RGB"); save("T_QH_%s_R_%s.png" % (layer, SUF), rough, "L"); save("T_QH_%s_H_%s.png" % (layer, SUF), (h - lo) / (hi - lo), None, 16)
    save("T_QH_%s_N_%s.png" % (layer, SUF), n * .5 + .5, "RGB")
    lin = to_lin(bc); stats[layer] = {"tileM": TILE[layer], "metresPerPixel": round(TILE[layer] / N, 5), "heightRangeM": [round(lo, 5), round(hi, 5)], "normalStrength": nstrength,
                                     "meanBaseColorSRGB8": [int(round(v)) for v in (bc.reshape(-1, 3).mean(0) * 255)], "meanAlbedoLinear": [round(float(v), 4) for v in lin.reshape(-1, 3).mean(0)],
                                     "albedoLinearP02P98": [round(float(np.percentile(lin.mean(2), 2)), 4), round(float(np.percentile(lin.mean(2), 98)), 4)],
                                     "meanRoughness": round(float(rough.mean()), 3), "roughnessP02P98": [round(float(np.percentile(rough, 2)), 3), round(float(np.percentile(rough, 98)), 3)],
                                     "seamRatioUV": seam(bc), "tileLowFrequencyContrast": tiling_contrast(bc), "notes": notes}
    print("TEX", layer, N, stats[layer]["meanBaseColorSRGB8"], stats[layer]["meanRoughness"], stats[layer]["seamRatioUV"], stats[layer]["tileLowFrequencyContrast"], flush=True)
# ------------------------------------------------------------------ layers: one function each, so every intermediate array dies with it
def layer_base():
    # (r1 history: tile-scale blotches repeated in a 3 x 3 tiling and pebbles read as white salt; then the base read orange / desert-like in
    #  the CPU previews - now muted olive-khaki with more dry grass, large variation from T_QH_Macro)
    T = TILE["Base"]; m1 = fnoise(N, 2, 10, 11, 1.2); m2 = fnoise(N, 12, 60, 12, 1.0); fine = fnoise(N, 120, 700, 13, .6)
    F1, F2, A, Bc = voronoi(N, 90, 90, 14, T); prad = .006 + .018 * Bc ** 2
    pebh = np.where(F1 < prad, np.sqrt(np.clip(1 - (F1 / prad) ** 2, 0, 1)), 0) * (A < .18)
    c1, c2, _, _ = voronoi(N, 14, 14, 15, T, warp=(.006 * fnoise(N, 8, 40, 19), .006 * fnoise(N, 8, 40, 20))); crk = sstep(.004, .0, c2 - c1) * sstep(-.2, .6, fnoise(N, 2, 8, 16))
    t1, _, tA, tB = voronoi(N, 40, 40, 17, T); tuft = (tA < .32) * sstep(.07 + .04 * tB, .0, t1) * (.5 + .5 * np.clip(fnoise(N, 300, 900, 18, .3), -1, 1))
    h = .004 * m1 + .003 * m2 + .0012 * fine + .012 * pebh - .004 * crk + .008 * tuft
    soil = lerp(C(106, 97, 76), C(130, 118, 91), sstep(-2.0, 2.0, .35 * m1 + m2)); soil = soil * (1 + .06 * np.clip(fine, -2, 2))[..., None]
    pebc = lerp(lerp(C(100, 96, 86), C(142, 134, 116), A / .18), C(118, 104, 82), .3 * Bc); bc = lerp(soil, pebc, sstep(.02, .25, pebh))
    bc = lerp(bc, C(80, 70, 54), crk * .8); bc = lerp(bc, lerp(C(146, 136, 94), C(104, 112, 66), tB), np.clip(tuft * 1.6, 0, 1))
    ao = np.clip(1 + 10 * (blur(h, 4) - h) * 0 + 6 * (h - blur(h, 6)), .75, 1.08); bc = np.clip(bc * ao[..., None], 0, 1)
    rough = np.clip(.88 + .03 * fine - .14 * (pebh > .05) + .05 * crk - .06 * np.clip(tuft, 0, 1), 0, 1)
    emit("Base", bc, rough, h, 1.0, "dry compacted earth with pebbles, hairline cracks and sparse straw tufts; covers what R/G/B leave (pad plain, hill slopes)")
def layer_rock():
    # (r1 history: straight Voronoi joints read as paving slabs - joints are warped, partial and fewer; 13 strata of random thickness)
    T = TILE["Rock"]; v = (np.arange(N)[:, None] + .5) / N * np.ones((1, N)); warp = .035 * fnoise(N, 1, 4, 21, 1.5) + .008 * fnoise(N, 4, 16, 22)
    NB = 13; rng = np.random.default_rng(23); brk = np.sort(rng.random(NB)); vv = (v + warp) % 1
    band = (np.searchsorted(brk, vv, side="right") - 1) % NB; lo_ = brk[band]; hi_ = np.where(band + 1 < NB, brk[(band + 1) % NB], brk[0] + 1)
    lo_ = np.where(vv < brk[0], brk[-1] - 1, lo_); hi_ = np.where(vv < brk[0], brk[0], hi_); frac = (vv - lo_) / (hi_ - lo_)
    hard, tint = rng.random(NB), rng.random(NB)
    prof = sstep(0, .12, frac) * sstep(1, .82, frac)                                                   # rounded band edges
    j1, j2, jA, jB = voronoi(N, 6, 4, 24, T, metric=(1.0, 1.8), warp=(.02 * fnoise(N, 3, 20, 30, 1.2), .012 * fnoise(N, 3, 20, 31, 1.2)))
    joint = sstep(.007, .0, j2 - j1) * sstep(-.3, .5, fnoise(N, 2, 10, 32))
    grain = fnoise(N, 30, 500, 25, .7); lump = fnoise(N, 4, 30, 26, 1.1)
    h = .022 * prof * (.4 + .6 * hard[band]) + .010 * lump + .0025 * grain - .03 * joint + .006 * (jA - .5)
    base = lerp(C(104, 96, 86), C(142, 130, 114), tint[band]); base = lerp(base, C(122, 104, 84), .35 * sstep(-.5, 1.5, fnoise(N, 2, 9, 27)))  # warm iron staining
    cav = np.clip((blur(h, 5) - h) * 60, 0, 1); bc = base * (1 + .06 * np.clip(grain, -2, 2))[..., None]
    bc = lerp(bc, C(78, 70, 62), np.clip(cav * 1.2 + joint * .8, 0, 1)); bc = lerp(bc, C(150, 136, 112), np.clip((h - blur(h, 8)) * 40, 0, .35))   # crevice dust / lit edges
    lich = sstep(1.3, 2.0, fnoise(N, 8, 40, 28)) * (1 - joint) * sstep(.3, .9, prof); rust = sstep(1.9, 2.4, fnoise(N, 10, 50, 29))
    bc = lerp(bc, C(112, 114, 82), lich * .85); bc = lerp(bc, C(152, 108, 62), rust * .6); bc = np.clip(bc, 0, 1)
    rough = np.clip(.82 + .04 * grain - .06 * prof * hard[band] + .08 * cav + .05 * lich, 0, 1)
    emit("Rock", bc, rough, h, 1.0, "layered sedimentary face, strata horizontal in the image (V = world up under box / triplanar projection), joints, crevice dust, olive lichen and iron stain")
def layer_field():
    T = TILE["Field"]; NR = 11; y = (np.arange(N)[:, None] + .5) / N * np.ones((1, N))
    rw = y * NR + .04 * fnoise(N, 1, 6, 31, 1.5); rf = rw - np.floor(rw) - .5                           # distance to row centre in row units
    plant = fnoise(N, 40, 160, 32, .8, aniso=(.6, 1.0)); clumps = sstep(-.6, .6, plant + .6 * fnoise(N, 8, 30, 33))
    width = .27 + .09 * clumps; canopy = sstep(width, width * .5, np.abs(rf)) * sstep(-1.4, -.3, plant)   # ~55 % canopy (r1 history: an earlier set read dark brown from afar)
    leaf = fnoise(N, 200, 900, 34, .4); furrow = np.cos(2 * np.pi * rf) * .5 + .5; clod = fnoise(N, 60, 400, 35, .7)
    h = .03 * furrow + .004 * clod + .05 * canopy * (.6 + .4 * np.clip(leaf, -1.5, 1.5))
    soil = lerp(C(74, 56, 42), C(102, 80, 58), sstep(-1, 1.5, fnoise(N, 3, 20, 36) + .4 * clod)); soil = lerp(soil, C(64, 48, 36), (1 - furrow) * .5)
    yellow = sstep(1.0, 1.8, fnoise(N, 3, 12, 37)); green = lerp(C(72, 102, 40), C(106, 130, 54), sstep(-1.5, 1.5, leaf + plant))
    green = lerp(green, C(142, 134, 66), yellow * .75); soil = soil * (1 + .10 * np.clip(clod, -2, 2))[..., None]   # clod contrast between rows
    bc = lerp(soil, green, canopy); bc = np.clip(bc * (1 + .04 * np.clip(leaf, -2, 2))[..., None], 0, 1)
    rough = np.clip(.90 - .24 * canopy + .03 * clod, 0, 1)
    emit("Field", bc, rough, h, 1.0, "11 crop rows per 8 m tile (0.727 m apart) running along U, ridged furrows of dark loam, patchy yellowing; parcel tint / edges come from T_QH_FieldParcel")
def layer_wet():
    # (r1 history: puddles first ~25 % near-black blobs, then ~8 % repeating discs - now ~2-3 % with narrow mud rims; the material keeps them only in part of the wet ground)
    T = TILE["Wet"]; pud = fnoise(N, 3, 12, 41, 1.1); pmask = sstep(1.95, 2.15, pud); mud = sstep(1.6, 1.95, pud) * (1 - pmask)
    g1, _, gA, gB = voronoi(N, 70, 70, 42, T); sedge = sstep(.035 + .02 * gB, .0, g1) * (gA < .75); blades = fnoise(N, 250, 900, 43, .3, aniso=(1.0, .35))
    moss = sstep(-.2, .8, fnoise(N, 10, 40, 44)); grass = np.clip(sedge * (.7 + .3 * np.clip(blades, -1, 1)) + .35 * moss, 0, 1) * (1 - pmask) * (1 - .6 * mud)
    h = .006 * fnoise(N, 6, 40, 45) + .03 * grass + .002 * blades * (1 - pmask) - .012 * mud * 0
    h = np.where(pmask > .5, h.min() - .004, h * (1 - pmask) + (h.min() - .004) * pmask)                 # water lies flat in the puddles
    bc = lerp(C(64, 54, 40), C(52, 44, 34), mud); bc = lerp(bc, lerp(C(62, 82, 40), C(88, 104, 52), sstep(-1, 1, blades + fnoise(N, 4, 20, 46))), grass)
    bc = lerp(bc, C(70, 92, 48), moss * .35 * (1 - pmask)); bc = lerp(bc, C(50, 56, 50), pmask)
    bc = bc * (1 + .16 * np.clip(blades, -2, 2) * (1 - pmask))[..., None]; bc = np.clip(bc, 0, 1)    # blade-scale contrast
    rough = np.clip(lerp(np.full((N, N), .80), np.full((N, N), .45), mud) * (1 - pmask) + .07 * pmask - .05 * grass, .04, 1)
    emit("Wet", bc, rough, h, 1.0, "dark moist soil, sedge clumps and moss, mud rims and standing puddles (roughness 0.07, flat height) - reads wet from walking distance")
def layer_macro():
    M = N // 2; mac = np.dstack([sstep(-2.2, 2.2, fnoise(M, 1, 6, 51, 1.2)), sstep(-2.2, 2.2, fnoise(M, 5, 24, 52, 1.0)), sstep(-2.2, 2.2, fnoise(M, 20, 80, 53, .8))])
    name = "T_QH_Macro_%s.png" % ("1k" if M == 1024 else str(M)); p = os.path.join(OUT, name); Image.fromarray((mac * 255 + .5).astype(np.uint8), "RGB").save(p)
    files[name] = hashlib.sha256(open(p, "rb").read()).hexdigest(); print("TEX Macro", M, flush=True)
def layer_parcel():
    # rectangular strip parcels (r1 history: Voronoi cells read as a honeycomb from above): bands 25-45 m across V, each cut along U into
    # 40-110 m lengths with its own offset; long axis along U = along the crop rows of T_QH_Field
    rng = np.random.default_rng(61); TP = 240.0; w_ = []
    while sum(w_) < TP: w_.append(rng.uniform(25, 45))
    w_ = np.array(w_) * TP / sum(w_); vb = np.concatenate([[0], np.cumsum(w_)]) / TP
    vy = (np.arange(N) + .5) / N; ux = (np.arange(N) + .5) / N; PA = np.zeros((N, N)); PB = np.zeros((N, N)); PE = np.zeros((N, N))
    for k in range(len(w_)):
        rows = (vy >= vb[k]) & (vy < vb[k + 1]); s_ = []
        while sum(s_) < TP: s_.append(rng.uniform(40, 110))
        s_ = np.array(s_) * TP / sum(s_); ub = np.concatenate([[0], np.cumsum(s_)]) / TP; off = rng.random(); ra, rb2 = rng.random(len(s_)), rng.random(len(s_))
        uu = (ux + off) % 1; seg = np.clip(np.searchsorted(ub, uu, side="right") - 1, 0, len(s_) - 1)
        du = np.minimum(uu - ub[seg], ub[seg + 1] - uu) * TP; dv = np.minimum(vy[rows] - vb[k], vb[k + 1] - vy[rows]) * TP
        PA[rows] = ra[seg][None, :]; PB[rows] = rb2[seg][None, :]; PE[rows] = np.minimum(du[None, :], dv[:, None])
    par = np.dstack([PA, np.clip(PE / 4.0, 0, 1), PB]); name = "T_QH_FieldParcel_%s.png" % SUF; p = os.path.join(OUT, name); Image.fromarray((par * 255 + .5).astype(np.uint8), "RGB").save(p)
    files[name] = hashlib.sha256(open(p, "rb").read()).hexdigest(); print("TEX Parcel", N, flush=True)
def layer_parcel_bands():
    # r5: concentric field bands that follow the ART-GP-006C terraces (site origin = terrace centre); non-field spans are split into
    # pieces of at most 255 m so every value fits a byte
    rng = np.random.default_rng(71); NL = 2048; lut = np.zeros((1, NL, 4), np.uint8); bid = 0; bands = []
    spans = [(0, 151, 0), (151, 302, 0), (302, 306, 0), (306, 560, 1), (560, 590, 0), (590, 830, 1), (830, 865, 0), (865, 1100, 1), (1100, 1350, 1), (1350, 1600, 1), (1600, 1824, 1), (1824, 2048, 1)]
    for lo, hi, field in spans:
        if field:
            w_ = []
            while sum(w_) < hi - lo: w_.append(rng.uniform(26, 50))
            e = np.round(np.cumsum(np.array(w_) * (hi - lo) / sum(w_))).astype(int); e[-1] = hi - lo; widths = np.diff(np.r_[0, e])
        else: widths = np.array([hi - lo])
        start = lo
        for w in widths:
            L = rng.uniform(80, 200)                                                                # (first try 46-120 m: median 78 m read blocky at 2 km)
            lut[0, start:start + w] = np.stack([np.arange(w), np.full(w, w), np.full(w, bid), np.full(w, int(round(L / 2)))], 1)
            bands.append({"id": bid, "innerM": int(start), "widthM": int(w), "field": bool(field), "parcelLengthM": 2 * int(round(L / 2))}); bid += 1; start += w
    assert int(lut[0, :, 1].min()) > 0 and bid < 255 and int(lut[0, :, 0].max()) < 255
    p = os.path.join(OUT, "T_QH_ParcelBands_LUT.png"); Image.fromarray(lut, "RGBA").save(p); files["T_QH_ParcelBands_LUT.png"] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    stats["ParcelBands"] = {"size": [NL, 1], "bands": bands, "fieldBandWidthM": [min(b["widthM"] for b in bands if b["field"]), max(b["widthM"] for b in bands if b["field"])]}
    print("TEX ParcelBands", bid, "bands", flush=True)
def layer_parcel_random():
    p = os.path.join(OUT, "T_QH_ParcelRandom_LUT.png"); Image.fromarray(np.random.default_rng(72).integers(0, 256, (256, 256, 4), dtype=np.uint8), "RGBA").save(p)
    files["T_QH_ParcelRandom_LUT.png"] = hashlib.sha256(open(p, "rb").read()).hexdigest(); stats["ParcelRandom"] = {"size": [256, 256]}; print("TEX ParcelRandom", flush=True)
FN = {"Base": layer_base, "Rock": layer_rock, "Field": layer_field, "Wet": layer_wet, "Macro": layer_macro, "Parcel": layer_parcel, "ParcelBands": layer_parcel_bands, "ParcelRandom": layer_parcel_random}
for name in ARGS.layers.split(","):
    t0 = time.time(); FN[name](); memlog[name] = dict(mem(), seconds=round(time.time() - t0, 1))   # peaks are cumulative per process: run one layer per process
json.dump({"generator": "gen_terrain_textures.py r5 (numpy FFT noise + wrapped Voronoi, fixed seeds 11-61; r5 lookup layers seeds 71 / 72; one layer per process, job-object cap); no external image used",
           "size": N, "layers": stats, "files": files, "memory": {"capGB": ARGS.cap_gb, "capApplied": CAPPED, "perStep": memlog, "processPeak": mem()}},
          open(ARGS.stats, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("GEN_OK", N, ARGS.layers, json.dumps(mem()), "capped", CAPPED, flush=True)
