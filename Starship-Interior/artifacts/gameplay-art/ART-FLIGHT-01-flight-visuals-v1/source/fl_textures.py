# ART-FLIGHT-01 (Claude): procedural textures of the flight visual kit, CPU only, deterministic (fixed seeds), numpy + Pillow.
# Every texture is a single-channel 8-bit PNG (grayscale = emissive mask / opacity, linear, no sRGB) unless stated; colour comes from the
# material Tint parameters in effects.json / markers.json, so one mask serves every level and tint. Flipbooks are row-major, left to right,
# top to bottom, frame 0 at the top left. Tileable textures are periodic by construction (inverse FFT of a random spectrum).
#   T_FX_Streak          64 x 512   soft streak, bright head at v = 0, tail to v = 1 (cruise sheath streak cards)
#   T_FX_Mote            64 x 64    soft round mote (charge motes, buoy far glint core)
#   T_FX_Ring            512 x 512  machined field ring: annulus with 24 soft segment marks (charge / exit ring)
#   T_FX_SheathFlow      256 x 256  tileable flow noise, stretched 1:4 along v (cruise sheath scroll, loop seamless in u and v)
#   T_FX_ExitBurst       1024 x 1024 4 x 4 flipbook, 16 frames at 16 fps (1.0 s): outer ring widening and thinning to zero (ExitCompleted;
#                        also CruiseStarted at 20 fps = 0.8 s); nothing inside radius 0.55 of the cell (the pilot's central view stays clear)
#   T_FX_InterruptBurst  1024 x 1024 4 x 4 flipbook, 16 frames at 32 fps (0.5 s): ring breaking into drifting shards, fading to zero
#   T_MK_BeaconHalo      128 x 128  buoy beacon halo sprite (near) and far identification point
# Usage: python fl_textures.py <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
META = {}


def save(name, a, kind, **kw):
    a = np.clip(a, 0.0, 1.0)
    Image.fromarray((a * 255.0 + 0.5).astype(np.uint8), 'L').save(os.path.join(OUT, name + '.png'), optimize=True)
    META[name] = dict(file=name + '.png', width=int(a.shape[1]), height=int(a.shape[0]), channels='L8', colorSpace='linear', sRGB=False, kind=kind, **kw)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def edge_fade(a, px):
    """The outer px pixels are exactly zero, then a soft ramp over the next px pixels (sprite / cell margin: no hard edge, no bleed)."""
    h, w = a.shape; yy, xx = np.mgrid[0:h, 0:w]
    d = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]).astype(np.float64)
    return a * smoothstep(float(px) - 1.0, 2.0 * px, d)


# streak: Gaussian across u, bright head near v 0.06, exponential tail
h, w = 512, 64
v = (np.arange(h) + 0.5) / h; u = (np.arange(w) + 0.5) / w - 0.5
across = np.exp(-(u / 0.16) ** 2)
along = smoothstep(0.0, 0.06, v) * np.exp(-np.maximum(v - 0.06, 0) / 0.32)
save('T_FX_Streak', edge_fade(np.outer(along, across), 2), 'mask', pivot='head at top centre (v 0)', marginPx=2)
# mote
n = 64; c = (np.arange(n) + 0.5) / n - 0.5; r = np.hypot(*np.meshgrid(c, c))
save('T_FX_Mote', edge_fade(np.exp(-(r / 0.17) ** 2), 2), 'mask', pivot='centre', marginPx=2)
# ring with segment marks
n = 512; c = (np.arange(n) + 0.5) / n - 0.5; X, Y = np.meshgrid(c, c); r = np.hypot(X, Y) * 2; th = np.arctan2(Y, X)
band = np.exp(-((r - 0.80) / 0.035) ** 2) + 0.35 * np.exp(-((r - 0.70) / 0.012) ** 2)
marks = smoothstep(0.80, 0.97, np.cos(th * 24)) * np.exp(-((r - 0.88) / 0.02) ** 2) * 0.8
save('T_FX_Ring', edge_fade(band + marks, 4), 'mask', pivot='centre; ring radius 0.80 of half size', marginPx=4, segments=24)
# tileable flow noise (periodic spectrum), anisotropic 1:4 (streaks run along v)
rng = np.random.default_rng(23301); n = 256
fx = np.fft.fftfreq(n)[None, :]; fy = np.fft.fftfreq(n)[:, None]
k = np.sqrt((fx * 1.0) ** 2 + (fy * 4.0) ** 2); k[0, 0] = 1.0               # slow along v (down the rows): streaks run vertically
spec = (rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))) / (k ** 1.5) * (1 - np.exp(-(k / 0.03) ** 2)); spec[0, 0] = 0
f = np.real(np.fft.ifft2(spec))
f = (f - f.min()) / (f.max() - f.min())
save('T_FX_SheathFlow', smoothstep(0.35, 0.85, f), 'mask', tileable=True, scroll='v', loopSeam='periodic in u and v (inverse FFT)')
# flipbooks


def flip(frames, size=256, grid=4, clear=0.55):
    """Cells row-major; every texel inside radius `clear` (of the cell half-size) is forced to exactly 0 (pilot's central view)."""
    out = np.zeros((size * grid, size * grid)); c_ = (np.arange(size) + 0.5) / size - 0.5; rc = np.hypot(*np.meshgrid(c_, c_)) * 2
    for i, fr in enumerate(frames):
        rr, cc = divmod(i, grid); out[rr * size:(rr + 1) * size, cc * size:(cc + 1) * size] = edge_fade(fr * smoothstep(clear, clear + 0.05, rc), 3)
    return out


n = 256; c = (np.arange(n) + 0.5) / n - 0.5; X, Y = np.meshgrid(c, c); r = np.hypot(X, Y) * 2; th = np.arctan2(Y, X)
ex = []
for i in range(16):
    t = i / 15.0; rad = 0.64 + 0.26 * (1 - (1 - t) ** 2); wid = 0.06 * (1 - t) + 0.012       # ring only, never inside r 0.55 (pilot's centre)
    ex.append((1 - t) ** 1.5 * np.exp(-((r - rad) / wid) ** 2))
save('T_FX_ExitBurst', flip(ex), 'flipbook', grid=[4, 4], frames=16, frameOrder='row-major, top-left first', fps=16, durationS=1.0, lastFrameZero=True,
     clearInnerRadius=0.55)
rng = np.random.default_rng(23302); shards = rng.uniform(0, 2 * math.pi, 18); sw = rng.uniform(0.08, 0.22, 18); drift = rng.uniform(0.05, 0.25, 18)
it = []
for i in range(16):
    t = i / 15.0; img = np.zeros_like(r)
    for a0, w0, d0 in zip(shards, sw, drift):
        dth = np.angle(np.exp(1j * (th - a0)))
        img += np.exp(-(dth / (w0 * (1 - 0.5 * t))) ** 2) * np.exp(-((r - (0.62 + d0 * t)) / (0.03 + 0.03 * t)) ** 2)
    it.append(np.clip(img, 0, 1) * (1 - t) ** 1.8)
save('T_FX_InterruptBurst', flip(it), 'flipbook', grid=[4, 4], frames=16, frameOrder='row-major, top-left first', fps=32, durationS=0.5, lastFrameZero=True,
     clearInnerRadius=0.55)
# beacon halo
n = 128; c = (np.arange(n) + 0.5) / n - 0.5; X, Y = np.meshgrid(c, c); r = np.hypot(X, Y) * 2
halo = np.exp(-(r / 0.10) ** 2) + 0.35 * np.exp(-(r / 0.45) ** 2) + 0.25 * (np.exp(-(X / 0.012) ** 2) + np.exp(-(Y / 0.012) ** 2)) * np.exp(-(r / 0.7) ** 2)
save('T_MK_BeaconHalo', edge_fade(halo, 3), 'mask', pivot='centre', marginPx=3)
json.dump(META, open(os.path.join(OUT, 'textures.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('FL_TEXTURES_OK', sorted(META), flush=True)
