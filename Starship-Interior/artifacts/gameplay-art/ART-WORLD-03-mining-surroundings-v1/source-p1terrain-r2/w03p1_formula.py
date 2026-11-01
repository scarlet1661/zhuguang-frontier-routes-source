# ART-WORLD-03 P1 terrain r2 (Claude): the candidate height function = the P0 Ground with the dump-ramp clamp faded out over
# FADE m beyond s = L + 5 m (MAIN277 c: 10 m, accepted for the next candidate). Unchanged for s <= L + 5 m, at the ramp start and
# everywhere else (pit, pad, preserved zones); see w03p1_ramp_fade.py for the comparison that chose 10 m.
import numpy as np


def fade_ground(K, root, fade):
    R = K.DUMP_RAMP; a, b = np.array(R['a']), np.array(R['b']); L = float(np.linalg.norm(b - a)); u = (b - a) / L; nv = np.array([-u[1], u[0]])

    class FadeGround(K.Ground):
        FADE = float(fade)

        def ramp_clamp(self, P, H):
            s = (P - a) @ u; l = np.abs((P - a) @ nv); rh = R['h0'] + (R['h1'] - R['h0']) * np.clip((s - R['flat']) / (L - R['flat']), 0, 1)
            ex = np.maximum(l - R['hw'], 0); Hc = np.where(l <= R['hw'], rh, np.clip(H, rh - ex * R['fill'], rh + ex * R['cut']))
            w = np.where(s <= -5, 0.0, np.where(s < L + 5, 1.0, 1.0 - K.smooth(L + 5, L + 5 + self.FADE, s)))
            return H + w * (Hc - H)
    return FadeGround(root) if fade > 0 else K.Ground(root)
