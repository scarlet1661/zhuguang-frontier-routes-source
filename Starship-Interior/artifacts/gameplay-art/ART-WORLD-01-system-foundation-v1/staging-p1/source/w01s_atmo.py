# ART-WORLD-01-P1 (Claude): the agri_world atmosphere for the approach slice, evaluated with the FLIGHT-01 parameter set (atmosphere.json,
# frozen, read by path) and the FLIGHT-01 reference model (fl_atmo.py: exponential Rayleigh / Mie, absorption tent, Rayleigh +
# Cornette-Shanks phase, single scattering x (1 + multiScatteringFactor)). Extensions for layering, not a new model:
#   sun_T     a transmittance LUT T(height, cos sun zenith) so every sample sees the reddened sun without a sub-march;
#   ap_lut    per frame, a low-resolution camera-space table of in-scattered light and transmittance at log-spaced distances (1 m .. 3000
#             km) - the SAME table hazes the sky, the planet shell, the cloud shell and the frozen Qinghe terrain at its rendered depth,
#             so no layer brightens differently at a handoff.
# Units: km and 1/km, planet-centred. Radiance scale: sun illuminance = pi, so a lit Lambert surface reads albedo * cos (as w01_far).
# CPU concept: not UE SkyAtmosphere.
import math
import numpy as np


class Atmo:
    def __init__(self, p, sun_illuminance=math.pi):
        self.Rg = p['bottomRadiusKm']; self.Rt = self.Rg + p['atmosphereHeightKm']
        self.bR = np.array(p['rayleighScatteringPerKm']); self.HR = p['rayleighScaleHeightKm']
        self.bMs = np.array(p['mieScatteringPerKm']); self.bMa = np.array(p['mieAbsorptionPerKm']); self.HM = p['mieScaleHeightKm']; self.g = p['mieAnisotropy']
        self.bO = np.array(p['absorptionPerKm']); self.tip = p['absorptionTipAltitudeKm']; self.hw = max(p['absorptionHalfWidthKm'], 1e-6)
        self.ms = p['multiScatteringFactor']; self.sunI = sun_illuminance
        self._build_T()

    def ext(self, h):
        h = np.maximum(h, -5.0)                                           # below-ground samples (masked later) must not overflow
        a, b, c = np.exp(-h / self.HR), np.exp(-h / self.HM), np.maximum(0, 1 - np.abs(h - self.tip) / self.hw)
        return a[..., None] * self.bR + b[..., None] * (self.bMs + self.bMa) + c[..., None] * self.bO

    def _build_T(self, nh=96, nmu=192, steps=96):
        """T(h, mu): transmittance from height h toward a direction with cos zenith mu up to the atmosphere top (0 where the ground blocks)"""
        hs = np.linspace(0, self.Rt - self.Rg, nh); mus = np.linspace(-1, 1, nmu); Hh, MU = np.meshgrid(hs, mus, indexing='ij')
        r = self.Rg + Hh; b = r * MU; disc = b * b - (r * r - self.Rt * self.Rt); tmax = -b + np.sqrt(np.maximum(disc, 0))
        dg = b * b - (r * r - self.Rg * self.Rg); ground = (dg >= 0) & (-b - np.sqrt(np.maximum(dg, 0)) > 0)
        tau = np.zeros(Hh.shape + (3,)); ds = tmax / steps
        for i in range(steps):
            t = (i + 0.5) * ds; rr = np.sqrt(r * r + t * t + 2 * r * t * MU); tau += self.ext(rr - self.Rg) * ds[..., None]
        T = np.exp(-tau); T[ground] = 0.0
        self.T_h, self.T_mu, self.T = hs, mus, T

    def sun_T(self, x, sun):
        """transmittance toward the sun from planet-centred points x (km)"""
        r = np.linalg.norm(x, axis=-1); h = np.clip(r - self.Rg, 0, self.Rt - self.Rg); mu = np.clip((x @ sun) / np.maximum(r, 1e-9), -1, 1)
        fh = h / (self.Rt - self.Rg) * (len(self.T_h) - 1); fm = (mu + 1) / 2 * (len(self.T_mu) - 1)
        i0 = np.clip(np.floor(fh).astype(int), 0, len(self.T_h) - 2); j0 = np.clip(np.floor(fm).astype(int), 0, len(self.T_mu) - 2)
        a = (fh - i0)[..., None]; b = (fm - j0)[..., None]
        return (self.T[i0, j0] * (1 - a) * (1 - b) + self.T[i0 + 1, j0] * a * (1 - b) + self.T[i0, j0 + 1] * (1 - a) * b + self.T[i0 + 1, j0 + 1] * a * b)

    def phase(self, mu):
        g = self.g; PR = 3 / (16 * math.pi) * (1 + mu ** 2)
        PM = 3 / (8 * math.pi) * (1 - g * g) * (1 + mu ** 2) / ((2 + g * g) * np.power(np.maximum(1 + g * g - 2 * g * mu, 1e-6), 1.5))
        return PR, PM

    def ap_lut(self, cam, D, sun, nb=72, dmin=1e-3, dmax=3000.0):
        """D: (n, 3) unit rays from the planet-centred camera cam (km). Returns bin distances (nb,), in-scatter (n, nb, 3) and transmittance
        (n, nb, 3) accumulated from the camera to each bin distance; marching stops at the atmosphere exit or the sea-level ground."""
        n = D.shape[0]; dist = dmin * (dmax / dmin) ** (np.arange(nb) / (nb - 1)); O = np.broadcast_to(cam, D.shape)
        b = D @ cam; c = cam @ cam
        disc_t = b * b - (c - self.Rt ** 2); t_in = np.maximum(-b - np.sqrt(np.maximum(disc_t, 0)), 0); t_out = np.where(disc_t > 0, -b + np.sqrt(np.maximum(disc_t, 0)), 0)
        disc_g = b * b - (c - self.Rg ** 2); tg = np.where(disc_g > 0, -b - np.sqrt(np.maximum(disc_g, 0)), np.inf); tg = np.where(tg > 0, tg, np.inf)
        t_end = np.minimum(t_out, tg)
        PR, PM = self.phase(D @ sun)
        L = np.zeros((n, nb, 3)); TT = np.ones((n, nb, 3)); acc = np.zeros((n, 3)); tau = np.zeros((n, 3)); prev = np.zeros(n)
        for k in range(nb):
            t1 = np.minimum(dist[k], t_end); t0 = np.clip(prev, t_in, None); seg = np.maximum(t1 - t0, 0)
            tm = t0 + seg / 2; x = O + D * tm[:, None]; h = np.linalg.norm(x, axis=-1) - self.Rg
            e = self.ext(np.maximum(h, 0)); a, bb = np.exp(-np.maximum(h, 0) / self.HR), np.exp(-np.maximum(h, 0) / self.HM)
            sc = (a[:, None] * self.bR * PR[:, None] + bb[:, None] * self.bMs * PM[:, None]) * (1 + self.ms)
            acc = acc + np.exp(-(tau + e * (seg / 2)[:, None])) * self.sun_T(x, sun) * sc * seg[:, None] * self.sunI
            tau = tau + e * seg[:, None]; L[:, k] = acc; TT[:, k] = np.exp(-tau); prev = np.maximum(prev, dist[k])
        return dist, L, TT, t_end

    @staticmethod
    def sample(dist, L, TT, idx, d):
        """per-pixel lookup: idx = LUT ray index per pixel (n_px,), d = depth km per pixel; log-distance interpolation"""
        nb = len(dist); f = np.log(np.clip(d, dist[0], dist[-1]) / dist[0]) / np.log(dist[-1] / dist[0]) * (nb - 1)
        k0 = np.clip(np.floor(f).astype(int), 0, nb - 2); w = (f - k0)[:, None]
        return L[idx, k0] * (1 - w) + L[idx, k0 + 1] * w, TT[idx, k0] * (1 - w) + TT[idx, k0 + 1] * w
