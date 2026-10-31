# ART-WORLD-01-P0 (Claude): deterministic 3D value-noise fBm evaluated on unit-sphere points (seamless on equirect maps, no pole pinch),
# plus the equirect grid helpers. Pure numpy; seeds fix every result.
import numpy as np


def equirect_dirs(w, h):
    """unit vectors of pixel centres in the BODY frame: x = prime meridian, y = north (spin axis), z = x cross y... (lon east from x toward -z)"""
    lon = (np.arange(w) + 0.5) / w * 2 * np.pi - np.pi
    lat = np.pi / 2 - (np.arange(h) + 0.5) / h * np.pi
    lo, la = np.meshgrid(lon, lat)
    return np.stack([np.cos(la) * np.cos(lo), np.sin(la), -np.cos(la) * np.sin(lo)], -1), lo, la


def body_dir_to_lonlat(d):
    d = np.asarray(d, float)
    return np.arctan2(-d[..., 2], d[..., 0]), np.arcsin(np.clip(d[..., 1], -1, 1))


class ValueNoise:
    def __init__(self, seed, size=256):
        r = np.random.default_rng(seed)
        self.p = r.permutation(size).astype(np.int64); self.v = r.random(size); self.n = size

    def _h(self, i, j, k):
        n = self.n; p = self.p
        return self.v[p[(p[(p[i % n] + j) % n] + k) % n]]

    def __call__(self, x):
        x = np.asarray(x, float); f = np.floor(x); i = f.astype(np.int64); t = x - f; s = t * t * (3 - 2 * t)
        out = 0
        for dx in (0, 1):
            wx = s[..., 0] if dx else 1 - s[..., 0]
            for dy in (0, 1):
                wy = s[..., 1] if dy else 1 - s[..., 1]
                for dz in (0, 1):
                    wz = s[..., 2] if dz else 1 - s[..., 2]
                    out = out + wx * wy * wz * self._h(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz)
        return out


def fbm(noise, p, base_freq, octaves, gain=0.5, lac=2.0, warp=None):
    p = np.asarray(p, float) * base_freq
    if warp is not None:
        p = p + warp
    amp, tot, norm = 1.0, 0.0, 0.0
    for o in range(octaves):
        tot = tot + amp * noise(p * (lac ** o) + o * 17.13); norm += amp; amp *= gain
    return tot / norm
