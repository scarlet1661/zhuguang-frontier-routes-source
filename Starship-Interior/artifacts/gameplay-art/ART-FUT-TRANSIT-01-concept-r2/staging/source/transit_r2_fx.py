# ART-FUT-TRANSIT-01 r2 (Claude, MAIN-182 / MAIN-183): the quantum effect layer as TEXT-FREE additive layers plus the parametric time curves
# that drive them - a module used by the r2 board scripts. Concept only (numpy + PIL on the CPU); not an effect asset, not Unreal.
# Two drivers, never mixed:
#   continuous  f(Phase, PhaseProgress p)          - drawn while ShowQuantum; frozen (p held) while Animate = false; a load / resume /
#                                                    view change shows the state at p directly (no entry burst)
#   one-shot    f(Cue, tau = seconds since the cue) - only for a Cue the consumer received with AllowCues; dropped / cleared on any
#                                                    BlockReason; never replayed on load, never triggered by Phase == manual alone
# Colours and shapes are r1's (cold cyan-white radial streaks, outside the central ellipse). All values are CANDIDATES.
import math
import numpy as np
from PIL import Image, ImageDraw
QCOL = np.array([.55, .85, 1.0]); AMBER = np.array([1.0, .55, .15])
def sstep(e0, e1, x): t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
# ---------------------------------------------------------------- time curves (scalars; p = PhaseProgress 0..1, tau in seconds)
CURVES = {
 "charge":  {"driver": "PhaseProgress", "ringIntensity": "smoothstep(0, 0.2, p) * (0.5 + 0.5 p)", "ringRadius (x safe-ellipse)": "lerp(1.50, 1.28, smoothstep(0, 1, p))",
             "convergingParticles": "count ~ p, length 0.06"},
 "cruise":  {"driver": "PhaseProgress", "streakIntensity": "smoothstep(0, 0.04, p)", "streakLength": "0.55 (constant)", "note": "a load into mid-cruise starts at full intensity - no charge / entry replay"},
 "exit":    {"driver": "PhaseProgress", "streakLength": "0.55 * (1 - smoothstep(0, 0.8, p))", "streakIntensity": "1 - smoothstep(0.2, 1.0, p)"},
 "CruiseStarted": {"driver": "tau", "durationS": 0.8, "streakLengthBoost": "1 + 0.3 * (1 - smoothstep(0, 0.8, tau))", "note": "length only - no brightness pulse"},
 "ExitCompleted": {"driver": "tau", "durationS": 1.0, "ringIntensity": "0.6 * smoothstep(0, 0.12, tau) * (1 - smoothstep(0.12, 1.0, tau))", "ringRadius": "lerp(1.10, 1.60, smoothstep(0, 1.0, tau))"},
 "Interrupted": {"driver": "tau", "durationS": 0.5, "edgeIntensity": "0.35 * smoothstep(0, 0.08, tau) * (1 - smoothstep(0.08, 0.5, tau))", "streaks": "broken into dashes, intensity 0.55 * (1 - smoothstep(0, 0.4, tau))",
                 "note": "only Cue == Interrupted (user Stop / pilot input from an ANIMATED quantum phase); Phase == manual alone never plays it"},
 "ChargeStarted": {"driver": "tau", "durationS": 0, "note": "no one-shot picture - the continuous charge ramp starts at p = 0"},
 "ExitStarted": {"driver": "tau", "durationS": 0, "note": "no one-shot picture - the continuous exit curve takes over"},
 "clear": {"save_failed / read_only / invalid_source": "every effect layer to 0 linearly in 0.15 s - not the exit picture, not the interrupt picture; the real save-error HUD stays",
           "interior_view": "cockpit-space effect off at once (cabin view); navigation continues", "paused / panel / report": "frozen at the current p; one-shots in flight are cleared"}}
def charge(p): return {"ring": float(sstep(0, .2, p) * (.5 + .5 * p)), "radius": float(1.5 + (1.28 - 1.5) * sstep(0, 1, p)), "particles": float(p)}
def cruise(p): return {"streak": float(sstep(0, .04, p)), "length": .55}
def exitc(p): return {"streak": float(1 - sstep(.2, 1.0, p)), "length": float(.55 * (1 - sstep(0, .8, p)))}
def cue_exit_completed(tau): return {"ring": float(.6 * sstep(0, .12, tau) * (1 - sstep(.12, 1.0, tau))), "radius": float(1.1 + .5 * sstep(0, 1.0, tau))}
def cue_interrupted(tau): return {"edge": float(.35 * sstep(0, .08, tau) * (1 - sstep(.08, .5, tau))), "streak": float(.55 * (1 - sstep(0, .4, tau)))}
def cue_cruise_started(tau): return {"lengthBoost": float(1 + .3 * (1 - sstep(0, .8, tau)))}
# ---------------------------------------------------------------- additive layer (scene-linear RGB, black = nothing), resolution-free
class Frame:
    def __init__(s, W, H):
        s.W, s.H = W, H; s.Y, s.X = np.mgrid[0:H, 0:W].astype(np.float32); s.CX, s.CY = W / 2, H * .46; s.RX, s.RY = .30 * W, .28 * H
        s.SAFE = ((s.X - s.CX) / s.RX) ** 2 + ((s.Y - s.CY) / s.RY) ** 2; s.PERI = np.clip((np.sqrt(s.SAFE) - 1.0) / .35, 0, 1)
    def streaks(s, seed, n, length, gain, broken=False):
        rng = np.random.default_rng(seed); ang = rng.random(n) * 2 * math.pi; r0 = (rng.random(n) ** .6) * .75 + .32
        lay = Image.new("F", (s.W, s.H), 0); d = ImageDraw.Draw(lay); k = s.W / 1280
        for a, r in zip(ang, r0):
            ca, sa = math.cos(a), math.sin(a); r1 = r * (1 + length * (.6 + .8 * rng.random()))
            segs = [(r, r1)] if not broken else [(r + j * (r1 - r) / 5, r + (j + .55) * (r1 - r) / 5) for j in range(0, 5, 2)]
            for s0, s1 in segs: d.line([(s.CX + ca * s0 * s.RX * 1.6, s.CY + sa * s0 * s.RY * 1.6), (s.CX + ca * s1 * s.RX * 1.6, s.CY + sa * s1 * s.RY * 1.6)], fill=float(.25 + .5 * rng.random()), width=max(1, int(round((1 + rng.random() * 1.6) * k))))
        return (np.asarray(lay, np.float32) * s.PERI * gain)[..., None] * QCOL
    def ring(s, rad, width, gain):
        d = np.sqrt(((s.X - s.CX) / (s.RX * 1.6)) ** 2 + ((s.Y - s.CY) / (s.RY * 1.6)) ** 2); return (np.exp(-((d - rad) / width) ** 2) * gain * np.clip(s.PERI * 1.5, 0, 1))[..., None] * QCOL
    def edge(s, gain):
        e = np.clip((np.sqrt(((s.X - s.CX) / (s.W * .55)) ** 2 + ((s.Y - s.CY) / (s.H * .55)) ** 2) - .75) / .4, 0, 1) ** 2; return (e * gain)[..., None] * AMBER
    def layer(s, phase=None, p=0.0, cue=None, tau=0.0, preset="standard"):
        """additive layer for a continuous state (phase, p) plus an optional one-shot (cue, tau); preset scales gain and streak count"""
        out = np.zeros((s.H, s.W, 3), np.float32); g, cn = PRESETS[preset]["gain"], PRESETS[preset]["count"]
        if g == 0: return out
        boost = cue_cruise_started(tau)["lengthBoost"] if cue == "CruiseStarted" else 1.0; n = lambda k: max(1, int(round(k * cn)))
        if phase == "charge":                                                                     # two rings 0.14 apart; at p = 1 they sit on r1's 0.80 / 0.94
            c = charge(p); r_ = c["radius"] / 1.6; out += s.ring(r_, .03, .14 * c["ring"] * g) + s.ring(r_ + .14, .025, .09 * c["ring"] * g) + s.streaks(11, n(260 * c["particles"]), .06, .35 * g)
        elif phase == "cruise": c = cruise(p); out += s.streaks(12, n(900), c["length"] * boost, c["streak"] * g) + s.ring(1.15, .25, .06 * c["streak"] * g)
        elif phase == "exit": c = exitc(p); out += s.streaks(13, n(400), max(c["length"], .02), .40 * c["streak"] * g)
        if cue == "ExitCompleted": c = cue_exit_completed(tau); out += s.ring(c["radius"] / 1.6, .08, c["ring"] * .42 * g)
        if cue == "Interrupted": c = cue_interrupted(tau); out += s.edge(c["edge"] * g) + s.streaks(14, n(500), .30, c["streak"] * g, broken=True)
        return out
# intensity tiers (candidates; no runtime option exists yet): r1 = the r1 concept frames; standard = proposed default; low / off = comfort options
PRESETS = {"r1": {"gain": 1.0, "count": 1.0}, "standard": {"gain": .5, "count": .7}, "low": {"gain": .25, "count": .45}, "off": {"gain": 0.0, "count": 0.0}}
def lin(srgb8): c = np.asarray(srgb8, np.float32) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def enc(linear): c = np.clip(linear, 0, 1); return (np.where(c <= .0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - .055) * 255 + .5).astype(np.uint8)
def rel_lum(linear): return linear[..., 0] * .2126 + linear[..., 1] * .7152 + linear[..., 2] * .0722   # WCAG relative luminance of display-linear values
