# ART-WORLD-01-P0 (Claude, MAIN253): shared constants and float64 helpers for the first-system layout and motion-reference prototype.
# System space = the runtime WFStellar space: metres, float64, +Y up (snapshot ART-WORLD-01-system-main253-snapshot.json, pinned SHA).
# Location frames carry up / back / right (right x up = back: right-handed); a local point (back, right, up) metres maps to UE cm as
# 100 * (-back, right, up) after the float64 subtraction of the frame origin (snapshot "localToUECm"). Blender near layers use system
# axes re-centred on a float64 anchor and turned +Y up -> Blender +Z up: blender = (x, -z, y) metres (a proper rotation, no mirror).
import os, json, hashlib, math
import numpy as np

GA = 'Starship-Interior/artifacts/gameplay-art/'
KIT = GA + 'ART-WORLD-01-system-foundation-v1'
AC = 'Starship-Unreal-Lab/Docs/ArtContracts/'
CONTRACT = (AC + 'ART-WORLD-01-system-foundation-main253.json', None)
SNAPSHOT = (AC + 'ART-WORLD-01-system-main253-snapshot.json', '3dbd826070cda28756be93fa0ae8cccd3f769bdcb99c11b5d64b984633e4b4fe')
PLAN = 'Starship-Unreal-Lab/Docs/总体策划.md'
FLIGHT01 = GA + 'ART-FLIGHT-01-flight-visuals-v1/staging-p1'
AU = 1.495978707e11
RSUN, LSUN_W, MSUN = 6.957e8, 3.828e26, 1.98847e30
G = 6.6743e-11


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def load_json(*p):
    return json.load(open(os.path.join(*p), encoding='utf-8'))


def snapshot(root):
    p = os.path.join(root, SNAPSHOT[0])
    if sha(p) != SNAPSHOT[1]:
        raise SystemExit('snapshot SHA changed: %s' % p)
    return load_json(p)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def frame_matrix(fr):
    """rows = UE axes (X forward = -back, Y right, Z up) expressed in system coordinates"""
    return np.array([-np.asarray(fr['back'], float), np.asarray(fr['right'], float), np.asarray(fr['up'], float)])


def sys_to_local_ue_m(fr, p):
    """system metres -> the location's UE axes in metres (X forward, Y right, Z up), float64 subtraction first"""
    return frame_matrix(fr) @ (np.asarray(p, float) - np.asarray(fr['origin'], float))


def local_ue_m_to_sys(fr, q):
    return np.asarray(fr['origin'], float) + frame_matrix(fr).T @ np.asarray(q, float)


def to_blender(v):
    v = np.asarray(v, float)
    return np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1)


def look_rotation(forward, up_hint):
    """camera basis (right, up, forward) as rows; forward / up in the same space"""
    f = unit(forward); r = np.cross(f, up_hint)
    if np.linalg.norm(r) < 1e-9:
        r = np.cross(f, [1.0, 0.0, 0.0] if abs(f[0]) < 0.9 else [0.0, 0.0, 1.0])
    r = unit(r); u = np.cross(r, f)
    return np.array([r, u, f])


def angular_diameter_deg(radius, distance):
    return math.degrees(2 * math.asin(min(1.0, radius / distance)))


def segment_point_distance(a, b, p):
    a, b, p = (np.asarray(x, float) for x in (a, b, p)); ab = b - a; t = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
    return float(np.linalg.norm(a + t * ab - p)), float(t)
