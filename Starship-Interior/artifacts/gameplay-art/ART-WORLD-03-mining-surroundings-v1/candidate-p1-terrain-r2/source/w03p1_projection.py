# ART-WORLD-03 P1 terrain r2 (Claude): camera helpers shared by the far LOD checks (the same geometry as w03p1_switch_check.py).
import math
import numpy as np


def scale(hfov, width, ref_w=1920, ref_hfov=52.0):
    """MAIN277: threshold multiplier; narrow fields of view and wide viewports only push the switch out"""
    return max(1.0, width / ref_w) * max(1.0, math.tan(math.radians(ref_hfov / 2)) / math.tan(math.radians(hfov / 2)))


def focal(hfov, width):
    return (width / 2) / math.tan(math.radians(hfov / 2))


def box_dist(P, lo, hi):
    d = np.maximum(np.maximum(lo - P, 0), P - hi); return np.linalg.norm(d, axis=-1)


def cam_from(Q, dirs, D, lo, hi):
    """for each direction: the nearest camera on the ray from Q that is D from the box (bisection; box distance grows along the ray)"""
    t0 = np.zeros(len(dirs)); t1 = np.full(len(dirs), D + float(np.linalg.norm(hi - lo)) + 10.0)
    for _ in range(50):
        tm = 0.5 * (t0 + t1); inside = box_dist(Q + tm[:, None] * dirs, lo, hi) < D; t0 = np.where(inside, tm, t0); t1 = np.where(inside, t1, tm)
    return Q + t1[:, None] * dirs


def basis_for(C, Q, pu, pv, f):
    """no-roll cameras at C (n x 3) that image Q at pixel (pu, pv) (x right, y up from the centre): yaw / pitch in closed form"""
    w = Q - C; w = w / np.linalg.norm(w, axis=-1, keepdims=True); d = np.array([pu, pv, f], float); d /= np.linalg.norm(d)
    Rr = math.hypot(d[1], d[2]); ph = math.atan2(d[1], d[2]); th = np.arcsin(np.clip(w[:, 2] / Rr, -1, 1)) - ph
    Aa = d[2] * np.cos(th) - d[1] * np.sin(th); ps = np.arctan2(w[:, 1], w[:, 0]) - np.arctan2(-d[0], Aa)
    L = np.c_[np.cos(th) * np.cos(ps), np.cos(th) * np.sin(ps), np.sin(th)]; r = np.c_[np.sin(ps), -np.cos(ps), np.zeros(len(ps))]; u = np.cross(r, L)
    return L, r, u


def project(P, C, L, r, u, f):
    v = P - C; zc = (v * L).sum(-1); return f * (v * r).sum(-1) / zc, f * (v * u).sum(-1) / zc, zc


def image_positions(hfov, width, k=0.98):
    """centre, four edge midpoints, four corners (16:9), as (pu, pv) pixel offsets from the centre"""
    W2, H2 = width / 2, (width * 9 // 16) / 2
    return [(0, 0)] + [(s * k * W2, 0) for s in (-1, 1)] + [(0, s * k * H2) for s in (-1, 1)] + [(sx * k * W2, sy * k * H2) for sx in (-1, 1) for sy in (-1, 1)]


AZ = np.radians(np.arange(0, 360, 15)); EL = np.radians([0, 10, 25, 45, 70, 89])
DIRS = np.array([[math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)] for e in EL for a in AZ])


def worst_shot(Q, dz, D, lo, hi, hfov, width):
    """largest projected pixel shift of the point Q when its height changes by dz, cameras D from the box (144 directions, 9 image
    positions); returns (px, camera, image position)"""
    f = focal(hfov, width); Cs = cam_from(Q, DIRS, D, lo, hi); best = (0.0, None, None, None)
    for pu, pv in image_positions(hfov, width):
        L, r, u = basis_for(Cs, Q, pu, pv, f); x0, y0, z0 = project(Q, Cs, L, r, u, f); x1, y1, _ = project(Q + np.array([0, 0, dz]), Cs, L, r, u, f)
        px = np.hypot(x1 - x0, y1 - y0); px[z0 <= 0] = 0; i = int(np.argmax(px))
        if px[i] > best[0]:
            best = (float(px[i]), Cs[i], (pu, pv), L[i])
    return best
