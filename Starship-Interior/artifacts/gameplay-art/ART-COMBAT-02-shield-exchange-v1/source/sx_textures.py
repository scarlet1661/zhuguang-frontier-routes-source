# ART-COMBAT-02 (Claude): the few new effect textures of the shield-exchange greybox (white or grey, tinted in the shader). Everything else
# reuses the frozen GP008 cards (muzzle, tracer, metal_hit, thrust). Proposal art for the 4B optional shield sample, not engine assets.
#   T_SX_shield_hit      shield hit, normal motion: hex cells lit around the hit point, bright core, a ring, radial falloff (on the shield surface)
#   T_SX_shield_static   shield hit, reduced motion: one hexagon outline and a small core, no glow - a static mark of where the shield took it
#   T_SX_shield_field    the local shield surface around a hit: faint hex lattice fading out (shows the curvature, never a whole bubble)
#   T_SX_armor_static    armour hit, reduced motion: a ring with four ticks laid on the plate (replaces the spark burst)
#   T_SX_scorch          the graze streak on the plate (alpha only; dark in the shader), both modes
#   T_SX_trail           a round's path: alpha ramps up toward the head (u = 1), soft edges across
# Usage: python sx_textures.py <out dir>
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
N = 512


def save(name, a):
    a = np.clip(a, 0, 1); rgba = np.dstack([np.ones_like(a), np.ones_like(a), np.ones_like(a), a])
    Image.fromarray((rgba * 255).astype(np.uint8), 'RGBA').save(os.path.join(OUT, name + '.png'))


yy, xx = np.mgrid[0:N, 0:N]; u = (xx + .5) / N * 2 - 1; v = (yy + .5) / N * 2 - 1; r = np.hypot(u, v)


def hex_lines(size, width):
    """distance-to-edge field of a pointy hex lattice (cell circumradius = size in uv units): 1 on the lines, 0 inside"""
    q = (math.sqrt(3) / 3 * u - 1 / 3 * v) / size; rr = (2 / 3 * v) / size; s = -q - rr
    rq, rr_, rs = np.round(q), np.round(rr), np.round(s)
    dq, dr, ds = np.abs(rq - q), np.abs(rr_ - rr), np.abs(rs - s)
    m1 = (dq > dr) & (dq > ds); m2 = (~m1) & (dr > ds)
    rq = np.where(m1, -rr_ - rs, rq); rr_ = np.where(m2, -rq - rs, rr_)
    cx = size * math.sqrt(3) * (rq + rr_ / 2); cy = size * 1.5 * rr_
    du, dv = u - cx, v - cy                                                      # local offset from the cell centre
    a = np.zeros_like(u)
    for k in range(6):                                                           # distance to the six edges
        ang = math.radians(60 * k); a = np.maximum(a, du * math.cos(ang) + dv * math.sin(ang))
    edge = size * math.sqrt(3) / 2
    return np.clip(1 - (edge - a) / width, 0, 1)


lines = hex_lines(0.16, 0.035)
hit = lines * np.exp(-(r / 0.55) ** 2) * 0.9 + np.exp(-(r / 0.13) ** 2) + 0.55 * np.exp(-((r - 0.62) / 0.05) ** 2)
save('T_SX_shield_hit', hit * (r < 1))
img = Image.new('L', (N, N), 0); d = ImageDraw.Draw(img)
hexpts = [(N / 2 + 0.78 * N / 2 * math.cos(math.radians(60 * k + 30)), N / 2 + 0.78 * N / 2 * math.sin(math.radians(60 * k + 30))) for k in range(7)]
d.line(hexpts, fill=255, width=14, joint='curve'); d.ellipse((N / 2 - 26, N / 2 - 26, N / 2 + 26, N / 2 + 26), fill=255)
save('T_SX_shield_static', np.asarray(img.filter(ImageFilter.GaussianBlur(1.2))) / 255.0)
save('T_SX_shield_field', hex_lines(0.11, 0.025) * np.clip(1 - r, 0, 1) ** 1.6 * 0.8)
img = Image.new('L', (N, N), 0); d = ImageDraw.Draw(img)
d.ellipse((N * 0.2, N * 0.2, N * 0.8, N * 0.8), outline=255, width=22)
for k in range(4):
    a = math.radians(45 + 90 * k); c, s = math.cos(a), math.sin(a)
    d.line((N / 2 + c * N * 0.33, N / 2 + s * N * 0.33, N / 2 + c * N * 0.47, N / 2 + s * N * 0.47), fill=255, width=22)
save('T_SX_armor_static', np.asarray(img.filter(ImageFilter.GaussianBlur(1.2))) / 255.0)
rng = np.random.default_rng(7); ux = (xx + .5) / N; vy = (yy + .5) / N * 2 - 1
noise = np.asarray(Image.fromarray((rng.random((64, 64)) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC)) / 255.0
width = 0.18 + 0.32 * ux ** 0.7                                                  # narrow where it bit, fanning out along the graze
save('T_SX_scorch', np.clip(1 - np.abs(vy) / width, 0, 1) ** 0.8 * np.clip(ux * 6, 0, 1) * np.clip((1 - ux) * 2.5, 0, 1) * (0.55 + 0.45 * noise))
save('T_SX_trail', ux ** 2.2 * np.exp(-(vy / 0.45) ** 2))
print('SX_TEXTURES', sorted(os.listdir(OUT)))
