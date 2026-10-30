# ART-GP-006-ROBOT P1 (Claude): texture-space helpers shared by r006p1_bake.py (normal-convention calibration) and r006p1_textures.py.
# Arrays are indexed [Y, X] with Y up (Blender UV v up); images are flipped to rows-down only when saved.
import numpy as np


def height_to_normal_dx(H, px_per_cm, same=None):
    """Tangent-space DirectX normal from a height field H (cm) on the atlas (Y up). OpenGL n = (-dH/du, -dH/dv, 1); DirectX flips green:
    n = (-dH/du, +dH/dv, 1). Differences only between texels of one island (same[y, x] = island id), so island borders never tilt."""
    if same is None:
        same = np.zeros(H.shape, np.int32)
    def grad(axis):
        Hp, Hm = np.roll(H, -1, axis), np.roll(H, 1, axis); Sp, Sm = np.roll(same, -1, axis), np.roll(same, 1, axis)
        okp, okm = Sp == same, Sm == same
        g = np.where(okp & okm, (Hp - Hm) / 2.0, np.where(okp, Hp - H, np.where(okm, H - Hm, 0.0)))
        return g * px_per_cm
    gx, gy = grad(1), grad(0)
    n = np.stack([-gx, gy, np.ones_like(H)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def encode_normal(n):
    return np.clip(np.round((n * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)


def dome(X, Y, cx, cy, r, h):
    """smooth dome bump (cm): h (1 - (d / r)^2)^2 inside r"""
    d2 = ((X - cx) ** 2 + (Y - cy) ** 2) / (r * r)
    return np.where(d2 < 1.0, h * (1.0 - d2) ** 2, 0.0)
