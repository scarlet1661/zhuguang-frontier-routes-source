# ART-GP-008-P1 combat feedback (Claude, MAIN223): procedural generator for the five effect textures, pure numpy + PIL, CPU only.
# Every frame is drawn as an emission field in cm (cell x = (u - pivotU) * cellLength along +X, y lateral) at a supersampled cell of
# 512 px: intensity I (summed primitives) and heat h (1 = white-hot core).  Luminance = 0.45 + 0.55 h (neutral, R = G = B, tintable),
# alpha = 1 - exp(-gain I) (soft, never thresholded), both multiplied by a cell window that forces alpha 0 within the margin.
# Downsampling to the standard (256 px cell) and low (128 px cell) tiers averages premultiplied colour, then un-premultiplies; RGB of
# transparent texels is bled outward from the visible ones inside each cell (no black fringes).  Straight alpha, no bloom, no tint.
# Outputs <out>/textures/{standard,low}/T_GP008_<id>.png, <out>/effects.json, <out>/frame-metrics.json.
# Usage: python gp008_fx.py <params json> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image
PRM, OUT = sys.argv[1], sys.argv[2]; P = json.load(open(PRM, encoding="utf-8")); SS = P["supersample"]; MARG = P["marginFraction"]; GAIN = P["alphaGain"]
for t in ("standard", "low"): os.makedirs(os.path.join(OUT, "textures", t), exist_ok=True)
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def h2(ix, iy, seed):                                            # integer lattice hash -> [0, 1)
    h = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF; return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0
def vnoise(x, y, seed, px=None):                                 # value noise, optionally periodic in x with integer period px
    x0, y0 = np.floor(x), np.floor(y); fx, fy = x - x0, y - y0; fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    ix0, iy0 = x0.astype(np.int64), y0.astype(np.int64); ix1, iy1 = ix0 + 1, iy0 + 1
    if px: ix0, ix1 = np.mod(ix0, px), np.mod(ix1, px)
    a, b, c, d = h2(ix0, iy0, seed), h2(ix1, iy0, seed), h2(ix0, iy1, seed), h2(ix1, iy1, seed)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy
def fbm(x, y, seed, oct=4, px=None):
    s, amp, tot = 0.0, 0.5, 0.0
    for o in range(oct): s = s + amp * vnoise(x * 2 ** o, y * 2 ** o, seed + o * 101, px * 2 ** o if px else None); tot += amp; amp *= 0.5
    return s / tot
def grid(e):
    u = (np.arange(SS) + .5) / SS; v = (np.arange(SS) + .5) / SS; pu, pv = e["pivot"]
    X = np.broadcast_to((u[None, :] - pu) * e["cellLengthCm"], (SS, SS)); Y = np.broadcast_to((pv - v[:, None]) * e["cellWidthCm"], (SS, SS))
    win = (sstep(MARG, MARG + .03, u) * sstep(MARG, MARG + .03, 1 - u))[None, :] * (sstep(MARG, MARG + .03, v) * sstep(MARG, MARG + .03, 1 - v))[:, None]
    return X, Y, win
class Field:
    def __init__(s): s.I = np.zeros((SS, SS)); s.H = np.zeros((SS, SS))
    def add(s, I, heat): s.I = s.I + I; s.H = s.H + I * heat
    def out(s, win):
        heat = np.where(s.I > 1e-9, s.H / np.maximum(s.I, 1e-9), 0.0); a = (1 - np.exp(-GAIN * s.I)) * win; lum = 0.45 + 0.55 * np.clip(heat, 0, 1)
        return lum, a * sstep(.004, .03, a)                       # soft toe: invisible Gaussian tails (< 0.4 %) roll off to 0, visible edges unchanged
def streak(X, Y, p0, p1, w):                                      # soft line segment (cm), Gaussian falloff of width w
    d = np.array(p1) - np.array(p0); L2 = max(float(d @ d), 1e-9); t = np.clip(((X - p0[0]) * d[0] + (Y - p0[1]) * d[1]) / L2, 0, 1)
    dx, dy = X - (p0[0] + t * d[0]), Y - (p0[1] + t * d[1]); return np.exp(-(dx * dx + dy * dy) / (w * w))
# ---------------------------------------------------------------- effects (each returns 16 (lum, alpha) supersampled frames)
def muzzle(e):
    X, Y, win = grid(e); rng = np.random.default_rng(e["seed"]); n = e["frames"]; T = e["durationSeconds"]; frames = []
    plen = 1 + 0.2 * (rng.random(len(e["petalsDeg"])) - .5) * 2
    sp = [(math.radians(rng.normal(0, e["sparkSpreadDeg"])), rng.uniform(*e["sparkSpeedCmS"]), rng.uniform(.6, 1.0)) for _ in range(e["sparks"])]
    for k in range(n):
        s = k / (n - 1); t = s * T; g = .6 + .4 * min(1.0, s / .1); sz = g * (1 - .45 * sstep(.1, 1, s)); env = (.75 + .25 * min(1.0, s / .07)) * (1 - sstep(.05, .95, s)) ** 1.4
        F = Field(); nz = .7 + .6 * fbm(X / 5 + k * 1.7, Y / 5, e["seed"] + k)
        F.add(1.4 * env * np.exp(-(((X - 2) ** 2 + Y ** 2) / 4.5 ** 2)), 1.0)
        F.add(1.1 * env * np.exp(-((X - 14 * sz) / (16 * sz)) ** 2 - (Y / (5.5 * sz * (1 + np.clip(X, 0, None) / 40))) ** 2) * sstep(-4, 1, X) * nz, .9)
        F.add(.6 * env * np.exp(-((X - 34 * sz) / (22 * sz)) ** 2 - (Y / (3 * sz)) ** 2) * nz, .7)
        for a, pl in zip(e["petalsDeg"], plen):
            r = math.radians(a); S_ = X * math.cos(r) + Y * math.sin(r); Q = -X * math.sin(r) + Y * math.cos(r)
            F.add(.55 * env * np.exp(-((S_ - 9 * sz * pl) / (9 * sz * pl)) ** 2 - (Q / (2.2 * sz)) ** 2) * (S_ > 0) * nz, .8)
        for th, v, b in sp:                                      # a few fast flecks, gone by 40 % of the flash
            if k == 0 or s > .4: continue
            d1 = v * t; d0 = max(0.0, v * (t - .5 * T / (n - 1))); c, sn = math.cos(th), math.sin(th)
            F.add(.6 * b * (1 - s / .4) * streak(X, Y, (d0 * c, d0 * sn), (d1 * c, d1 * sn), .6), 1.0)
        frames.append(F.out(win))
    return frames
def sparks(X, Y, sp, t, dt, drag, gain=1.0, jitter=0.0):
    F_I, F_H = np.zeros((SS, SS)), np.zeros((SS, SS))
    for s in sp:
        age = t - s["t0"]
        if age <= 0 or age > s["life"]: continue
        def pos(a):
            a = max(a, 0.0); r = s["v"] / drag * (1 - math.exp(-drag * a)); off = jitter * math.sin(s["f"] * a + s["ph"]) * min(1.0, a / .02)
            c, sn = math.cos(s["th"]), math.sin(s["th"]); return (r * c - off * sn, r * sn + off * c)
        fl = 1 - age / s["life"]; I = gain * s["b"] * fl ** 1.3 * (.8 * streak(X, Y, pos(age - dt), pos(age), .7) + .12 * streak(X, Y, pos(age - dt), pos(age), 1.2))
        F_I += I; F_H += I * (1 - .6 * (1 - fl))
    return F_I, F_H
def metal_hit(e):
    X, Y, win = grid(e); rng = np.random.default_rng(e["seed"]); n = e["frames"]; T = e["durationSeconds"]; dt = T / (n - 1); frames = []
    sp = [{"th": math.radians(float(np.clip(rng.normal(0, e["spreadDeg"]), -e["maxAngleDeg"], e["maxAngleDeg"]))), "v": rng.uniform(*e["speedCmS"]), "life": rng.uniform(*e["lifeS"]),
           "t0": rng.uniform(0, .03), "b": rng.uniform(.7, 1.3), "f": 0.0, "ph": 0.0} for _ in range(e["sparks"])]
    R = np.sqrt(X ** 2 + Y ** 2)
    for k in range(n):
        t = k * dt; F = Field(); fi, fh = sparks(X, Y, sp, t, dt, e["dragPerS"]); F.I += fi; F.H += fh
        F.add(1.5 * max(0.0, 1 - t / (.25 * T)) ** 1.5 * np.exp(-(R / 7) ** 2), 1.0); F.add(.8 * max(0.0, 1 - t / (.6 * T)) * np.exp(-(R / 2.5) ** 2), 1.0)
        frames.append(F.out(win))
    return frames
def fault_spark(e):
    X, Y, win = grid(e); rng = np.random.default_rng(e["seed"]); n = e["frames"]; T = e["durationSeconds"]; dt = T / (n - 1); frames = []; sp = []
    for t0, cnt, gn in zip(e["burstsS"], e["burstCounts"], e["burstGain"]):
        sp += [{"th": math.radians(rng.uniform(-e["maxAngleDeg"], e["maxAngleDeg"])), "v": rng.uniform(*e["speedCmS"]), "life": rng.uniform(*e["lifeS"]), "t0": t0 + rng.uniform(0, .015),
                "b": gn * rng.uniform(.7, 1.2), "f": rng.uniform(60, 140), "ph": rng.uniform(0, 6.28)} for _ in range(cnt)]
    R = np.sqrt(X ** 2 + Y ** 2)
    for k in range(n):
        t = k * dt; F = Field(); fi, fh = sparks(X, Y, sp, t, dt, e["dragPerS"], 1.0, 1.5); F.I += fi; F.H += fh
        for t0, gn in zip(e["burstsS"], e["burstGain"]):
            a = t - t0
            if 0 <= a < .05: F.add(1.6 * gn * (1 - a / .05) * np.exp(-(R / 4) ** 2), 1.0)
        if t < e["flameS"]:
            env = sstep(0, .03, t) * (1 - sstep(.06, e["flameS"], t)); nz = .55 + .9 * fbm(X / 4 - 30 * t, Y / 4, e["seed"] + 7)
            F.add(1.0 * env * np.exp(-((X - 12) / 15) ** 2 - (Y / (6 * (1 + np.clip(X, 0, None) / 30))) ** 2) * sstep(-3, 2, X) * nz, .55)
        frames.append(F.out(win))
    return frames
def thrust(e):
    X, Y, win = grid(e); n = e["frames"]; T = e["durationSeconds"]; frames = []; cx, cy = e["noiseCellCm"]; per = int(round(e["noisePeriodCm"] / cx)); v = e["noisePeriodCm"] / T
    Ya = np.abs(Y); Xc = np.clip(X, 0, None); Lb = e["fadeEndCm"]
    rc = e["coreRadiusCm"] * np.sqrt(np.clip(1 - Xc / e["coreLengthCm"], 0, 1)) + .5            # rounded "bullet" core
    rb = e["bodyRadiusCm"] * (1 + .12 * np.clip(Xc, 0, 40) / 40) * np.clip(1 - Xc / Lb, 0, 1) ** .75 + 2   # jet that narrows downstream
    start = sstep(-10, 8, X - .012 * Ya ** 2); fade = 1 - sstep(e["fadeStartCm"], e["fadeEndCm"], X); dia = 1 + .15 * np.cos(2 * np.pi * (X - 8) / 38) * np.exp(-Xc / 90)
    for k in range(n):
        t = k * T / n; fl = 1 + .05 * math.sin(2 * math.pi * 3 * t / T) + .03 * math.sin(2 * math.pi * 7 * t / T + 1.0)   # integer harmonics: periodic over T
        nz = fbm((X - v * t) / cx, Ya / cy, e["seed"], 4, per); F = Field()
        F.add(1.2 * fl * np.exp(-2 * (Ya / rc) ** 2) * start * dia * (1 - sstep(.55 * e["coreLengthCm"], e["coreLengthCm"], X)), 1.0)
        body = .65 * fl * np.exp(-1.8 * (Ya / rb) ** 2) * np.exp(-Xc / 130) * (.7 + .6 * nz) * start * fade * dia; F.add(body, .25 + .6 * np.exp(-Xc / 120))
        frames.append(F.out(win))
    return frames
def tracer(e):
    W_, H_ = e["size"][0] * 4, e["size"][1] * 4; u = (np.arange(W_) + .5) / W_; v = (np.arange(H_) + .5) / H_; U, V = np.meshgrid(u, v); dv = V - .5
    ramp = np.clip((U - e["tailU"]) / (e["headU"] - e["tailU"]), 0, 1) ** e["rampPower"]; head = np.exp(-((U - e["headU"]) / .012) ** 2) * (U > e["headU"]); body = np.where(U <= e["headU"], ramp, head)
    I = body * (1.3 * np.exp(-(dv / e["coreSigmaV"]) ** 2) + e["glowWeight"] * np.exp(-(dv / e["glowSigmaV"]) ** 2))
    heat = np.exp(-(dv / e["coreSigmaV"]) ** 2) * (.5 + .5 * body)
    win = (sstep(MARG, MARG + .03, u) * sstep(MARG, MARG + .03, 1 - u))[None, :] * (sstep(e["marginV"], e["marginV"] + .05, v) * sstep(e["marginV"], e["marginV"] + .05, 1 - v))[:, None]
    a = (1 - np.exp(-GAIN * I)) * win; return 0.45 + .55 * np.clip(heat, 0, 1), a * sstep(.004, .03, a)
# ---------------------------------------------------------------- downsample (premultiplied), bleed RGB, atlas
def down(lum, a, f):
    h, w = a.shape; pm = (lum * a).reshape(h // f, f, w // f, f).mean((1, 3)); aa = a.reshape(h // f, f, w // f, f).mean((1, 3))
    return np.where(aa > 1e-6, pm / np.maximum(aa, 1e-6), 0.0), aa
def bleed(lum, a8):
    have = a8 > 0; out = lum.copy(); m = have.copy()
    if not m.any(): return np.full_like(lum, .6)
    for _ in range(lum.shape[0] + lum.shape[1]):                 # 4-neighbour fill: Manhattan reach needs up to h + w steps
        if m.all(): break
        acc = np.zeros_like(out); cnt = np.zeros_like(out)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sm = np.roll(m, (dy, dx), (0, 1)); sl = np.roll(out, (dy, dx), (0, 1))
            if dy == 1: sm[0, :] = False
            if dy == -1: sm[-1, :] = False
            if dx == 1: sm[:, 0] = False
            if dx == -1: sm[:, -1] = False
            acc += sl * sm; cnt += sm
        new = ~m & (cnt > 0); out[new] = acc[new] / cnt[new]; m |= new
    return out
def to8(x): return np.clip(np.round(x * 255), 0, 255).astype(np.uint8)
def cell_img(lum, a):
    a8 = to8(a); l = bleed(lum, a8); l8 = to8(l); return np.dstack([l8, l8, l8, a8])
EFF = {"muzzle": muzzle, "metal_hit": metal_hit, "fault_spark": fault_spark, "thrust": thrust}
META, MET = {"schema": "gp008-effects/1", "coordinates": "cm; +X forward / emission, +Y right, +Z up; origin = emitter or impact socket centre; scale 1",
             "uvConvention": "texture UV origin top-left (Unreal); +U = +X of the effect; V lateral, symmetric about 0.5",
             "runtime": {"implementation": "Codex builds Niagara / materials in Unreal; no engine assets here", "parameters": ["Tint", "Intensity", "SizeCm", "PlaybackRate", "Enabled"],
                         "defaultEnabled": False, "noScreenEffects": True, "noLights": True, "noSound": True, "collision": False,
                         "gameplay": "damage, fire rate, faction colour and trigger timing come from gameplay; nothing of it is baked here"},
             "effects": {}}, {}
for eid, e in P["effects"].items():
    if e["kind"] == "ribbon":
        lum, a = tracer(e); imgs = {}
        for tier, f in (("standard", 4), ("low", 8)):
            l, aa = down(lum, a, f); img = cell_img(l, aa); Image.fromarray(img, "RGBA").save(os.path.join(OUT, "textures", tier, "T_GP008_%s.png" % eid), optimize=True); imgs[tier] = img.shape
        META["effects"][eid] = {"kind": "ribbon", "files": {"standard": "textures/standard/T_GP008_%s.png" % eid, "low": "textures/low/T_GP008_%s.png" % eid},
            "size": {"standard": list(e["size"]), "low": list(e["lowSize"])}, "rows": 1, "columns": 1, "frames": 1, "fps": None, "loop": False, "durationSeconds": None,
            "pivotNormalized": [e["headU"], 0.5], "pivotMeaning": "head of the tracer (leading end, +X travel direction); tail toward u = %.2f" % e["tailU"],
            "nominalLengthCm": e["cellLengthCm"], "nominalWidthCm": e["cellWidthCm"], "alphaMode": "straight (not premultiplied)",
            "textureColorSpace": "RGB sRGB neutral luminance (R = G = B), alpha linear coverage", "lengthAxis": "U", "usage": "ribbon / beam stretched along U; speed and trajectory are not baked"}
        print("FX", eid, imgs, flush=True); continue
    fr = EFF[eid](e); r, c = e["rows"], e["columns"]; atl = {}
    for tier, f in (("standard", 2), ("low", 4)):
        cs = SS // f; A = np.zeros((r * cs, c * cs, 4), np.uint8)
        for k, (lum, a) in enumerate(fr):
            l, aa = down(lum, a, f); A[(k // c) * cs:(k // c + 1) * cs, (k % c) * cs:(k % c + 1) * cs] = cell_img(l, aa)
        Image.fromarray(A, "RGBA").save(os.path.join(OUT, "textures", tier, "T_GP008_%s.png" % eid), optimize=True); atl[tier] = A.shape
    MET[eid] = [{"frame": k, "alphaSum": float(a.sum() / SS ** 2), "alphaMax": float(a.max()), "covered": float((a > .02).mean())} for k, (_, a) in enumerate(fr)]
    META["effects"][eid] = {"kind": "flipbook", "files": {"standard": "textures/standard/T_GP008_%s.png" % eid, "low": "textures/low/T_GP008_%s.png" % eid},
        "size": {"standard": [1024, 1024], "low": [512, 512]}, "cellPx": {"standard": 256, "low": 128}, "rows": r, "columns": c, "frames": e["frames"],
        "frameOrder": "row-major from the top-left cell", "fps": round(e["frames"] / e["durationSeconds"], 4), "loop": e["loop"], "durationSeconds": e["durationSeconds"],
        "pivotNormalized": list(e["pivot"]), "nominalLengthCm": e["cellLengthCm"], "nominalWidthCm": e["cellWidthCm"], "alphaMode": "straight (not premultiplied)",
        "textureColorSpace": "RGB sRGB neutral luminance (R = G = B), alpha linear coverage"}
    print("FX", eid, atl, flush=True)
M = META["effects"]
M["muzzle"]["meaning"] = "short local muzzle flash, emitted along +X from the muzzle socket (pivot); one shot per playback"
M["metal_hit"]["meaning"] = "local spark burst on a struck surface; +X = outward surface normal at the impact point (pivot); single plane, no damage decal"
M["fault_spark"]["meaning"] = "equipment fault: three short spark bursts and a brief flame lick, non-looping; runtime decides how often to replay; +X = outward from the device surface"
M["thrust"]["meaning"] = "short exhaust plume along +X (= marker thrust_*.forward, the exhaust direction); seamless 16-frame loop; length can be cropped / scaled; thrust force is the opposite direction (engineering)"
M["thrust"]["loopNote"] = "frame 16 would equal frame 1: the noise flows one full period per loop and the flicker uses integer harmonics"
cm = P["effects"]["thrust"]["coneMesh"]
M["thrust"]["optionalMesh"] = {"fbx": "fbx/SM_GP008_ThrustCone.fbx", "source": "source/GP008_thrust_cone.blend", "purpose": "end-on / chase views where a plane billboard collapses to a line",
    "pivot": "nozzle exit centre, +X along the exhaust", "ringsXCm": cm["ringsXCm"], "ringsRadiusCm": cm["ringsRadiusCm"], "segments": cm["segments"], "open": True, "collision": False,
    "animation": False, "material": "M_GP008_ThrustCone (one slot)", "uv": "U = %.2f + x / %d cm (same placement as the sprite cell), V = %.2f..%.2f centre band of the cell (frames are vertically symmetric, so the wrap has no seam)" % (P["effects"]["thrust"]["pivot"][0], P["effects"]["thrust"]["cellLengthCm"], cm["bandV"][0], cm["bandV"][1]),
    "fbx_convention": "UnitScaleFactor 1, file cm, Blender -Y-forward axis convention (Lcl R 0,0,180 absorbed by the native import), UE = file x (1,-1,1)"}
json.dump(META, open(os.path.join(OUT, "effects.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(MET, open(os.path.join(OUT, "frame-metrics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("GP008_FX_OK", flush=True)
