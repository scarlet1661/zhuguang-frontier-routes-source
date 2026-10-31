# ART-GP-010-P1-A (Claude, MAIN248): material roles, part / LOD composition and the barrel_rest chamfer on top of the frozen P0 geometry
# (k01d_design.py, unchanged). numpy only, so the Blender build, the renders and the checker share it.
# - The 12 held shells (contract heldShells) keep their P0 vertices and faces in all three LODs (no refinement, no reduction).
# - barrel_rest (no heldBy) gets a 0.5 cm edge chamfer on its 4 top and 4 vertical edges in LOD0, cut inside the P0 box: the bounding box,
#   pivot and convex-hull collision intent stay; the P0 box hull exceeds the chamfered solid by at most 0.5 * sqrt(3) / 2 = 0.433 cm, so the
#   collision-fix2 shape stays inside the 0.50 cm excess rule. LOD1 / LOD2 use the P0 box.
# - Each face takes a semantic role: P0 dark faces -> recess (Seals), others by shell. Roles are the four opaque slot names.
import math, itertools
import numpy as np
import k01d_design as D

SLOTS = ('armour', 'structure', 'machined', 'recess')
ROLE = {'plinth': 'structure', 'race': 'machined', 'drum': 'armour', 'bracket_port': 'structure', 'bracket_stbd': 'structure',
        'barrel_rest': 'structure', 'arm_port': 'armour', 'arm_stbd': 'armour', 'cradle': 'armour', 'trunnion_port': 'machined',
        'trunnion_stbd': 'machined', 'barrel_port': 'machined', 'barrel_stbd': 'machined'}
HELD = ('plinth', 'race', 'drum', 'bracket_port', 'bracket_stbd', 'arm_port', 'arm_stbd', 'cradle', 'trunnion_port', 'trunnion_stbd',
        'barrel_port', 'barrel_stbd')
CHAMFER = 0.5
LODS = (0, 1, 2)
PIDS = ('base_T1', 'base_T2', 'yaw', 'arm', 'carrier', 'barrels')


def rest_box():
    """the P0 barrel_rest box in the yaw frame: (x0, x1), (y0, y1), (z0, z1)"""
    z0 = D.P['yawZ']
    return (tuple(D.P['restX']), (-D.P['restY'], D.P['restY']), (16.0 - z0, D.P['restTop'] - z0))


def rest_planes(c=CHAMFER):
    """half-spaces n . p <= d of the chamfered rest: 6 box faces + 4 top-edge and 4 vertical-edge chamfers"""
    (x0, x1), (y0, y1), (z0, z1) = rest_box(); H = []
    for ax, lo, hi in ((0, x0, x1), (1, y0, y1), (2, z0, z1)):
        n = np.zeros(3); n[ax] = 1.0; H.append((n.copy(), hi, 'box+%s' % 'xyz'[ax])); H.append((-n, -lo, 'box-%s' % 'xyz'[ax]))
    for ax, lo, hi in ((0, x0, x1), (1, y0, y1)):                        # top edges: s * p_ax + z <= s * bound + z1 - c
        for s, b in ((1.0, hi), (-1.0, lo)):
            n = np.zeros(3); n[ax] = s; n[2] = 1.0; H.append((n / math.sqrt(2), (s * b + z1 - c) / math.sqrt(2), 'top%s%s' % ('+' if s > 0 else '-', 'xy'[ax])))
    for sx, bx in ((1.0, x1), (-1.0, x0)):                               # vertical edges: sx * x + sy * y <= sx * bx + sy * by - c
        for sy, by in ((1.0, y1), (-1.0, y0)):
            n = np.array([sx, sy, 0.0]); H.append((n / math.sqrt(2), (sx * bx + sy * by - c) / math.sqrt(2), 'vert%s%s' % ('+' if sx > 0 else '-', '+' if sy > 0 else '-')))
    return H


def chamfered_rest(c=CHAMFER):
    """exact half-space intersection: vertices from plane triples, one convex polygon per plane, top face dark (pad) as in P0"""
    H = rest_planes(c); pts = []
    for a, b, d in itertools.combinations(range(len(H)), 3):
        A = np.array([H[a][0], H[b][0], H[d][0]])
        if abs(np.linalg.det(A)) < 1e-9:
            continue
        p = np.linalg.solve(A, [H[a][1], H[b][1], H[d][1]])
        if all(n @ p <= dd + 1e-9 for n, dd, _ in H) and not any(np.allclose(p, q, atol=1e-9) for q in pts):
            pts.append(p)
    V = np.array(pts); F, M = [], []
    for n, dd, tag in H:
        on = [i for i in range(len(V)) if abs(V[i] @ n - dd) < 1e-9]
        if len(on) < 3:
            continue
        cen = V[on].mean(0); u = V[on[0]] - cen; u /= np.linalg.norm(u); w = np.cross(n, u)
        on.sort(key=lambda i: math.atan2((V[i] - cen) @ w, (V[i] - cen) @ u))   # counter-clockwise about the outward normal
        F.append(tuple(on)); M.append(1 if tag == 'box+z' else 0)
    return D.orient(D.Shell(V, F, M, 'barrel_rest'))


def lod_parts(lod):
    """part id (base_T1 / base_T2 / yaw / arm / carrier / barrels) -> shells for this LOD; held shells are the P0 shells"""
    sites = SITES()
    out = {'base_T1': D.parts(sites['T1']['plinth']['bottomVertexZSiteCm'])['base'], 'base_T2': D.parts(sites['T2']['plinth']['bottomVertexZSiteCm'])['base']}
    com = D.parts()
    for pid in ('yaw', 'arm', 'carrier', 'barrels'):
        out[pid] = [chamfered_rest() if (lod == 0 and s.name == 'barrel_rest') else s for s in com[pid]]
    return out


_SITES = {}


def SITES(path=None):
    """sites.json of the frozen P0 package (the contract G3 sites carry the same plinth heights); set once with SITES(path)"""
    import json
    if path:
        _SITES['d'] = json.load(open(path, encoding='utf-8'))
    return _SITES['d']


def shape_vertices(s):
    """collision-proposal shape -> vertices in its part's B frame (box: 8 corners with zero rotation; convex: the listed points)"""
    ue = np.array([1.0, -1.0, 1.0])
    if s['shape'] == 'box':
        if any(abs(v) > 1e-9 for v in (s.get('rotationDegrees') or {}).values()):
            raise ValueError('rotated box %s' % s['id'])
        c, h = np.array(s['centreCm']) * ue, np.array(s['halfExtentCm'])
        return np.array([c + h * [i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)])
    return np.array(s['verticesCm']) * ue


def face_roles(shell):
    return ['recess' if m == 1 else ROLE[shell.name] for m in shell.M]


def lod_status(name, lod):
    if name in HELD:
        return 'P0 geometry reused (held shell, not final art)'
    return 'chamfered 0.5 cm inside the P0 box' if lod == 0 else 'P0 box reused (small part, LOD reuse allowed)'


def triangles(shells):
    return int(sum(len(f) - 2 for s in shells for f in s.F))


# hazard decal candidates (design only; Codex owns the decal material; not exported, no geometry slot). Yaw-frame B coordinates (cm).
DECALS = [
    {'id': 'hz_hinge_port', 'part': 'yaw', 'shell': 'bracket_port', 'centreB': [0.0, 38.0, 11.0], 'normalB': [0.0, 1.0, 0.0], 'sizeCm': [14.0, 6.0],
     'why': 'arm hinge pinch zone, outer bracket face (port)'},
    {'id': 'hz_hinge_stbd', 'part': 'yaw', 'shell': 'bracket_stbd', 'centreB': [0.0, -38.0, 11.0], 'normalB': [0.0, -1.0, 0.0], 'sizeCm': [14.0, 6.0],
     'why': 'arm hinge pinch zone, outer bracket face (starboard)'},
    {'id': 'hz_rest_front', 'part': 'yaw', 'shell': 'barrel_rest', 'centreB': [72.0, 0.0, 11.5], 'normalB': [1.0, 0.0, 0.0], 'sizeCm': [24.0, 4.0],
     'why': 'stow rest: barrels close onto the pad'},
]
