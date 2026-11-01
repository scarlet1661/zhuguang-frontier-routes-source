# ART-WORLD-03 P1 terrain trial (Claude): Blender stage (background, CPU only; launched through freight-art-v132/run_bl.ps1).
# Rebuilds the eight terrain chunks at LOD0 / LOD1 / LOD2 on the P0 layout (a trial, not formal P1 geometry):
#   - base: the P0 formula build (frozen staging-p0/source/w03_build.py output in <work>/base) gives the formula vertices and borders
#   - pit: the spiral bench block rebuilt from its formula at 180 / 90 / 45 steps per turn, plus the steps where a toe / crest /
#     rim-spiral / floor chord would leave 90 % of the lateral tolerance (same steps every turn); its rim zone zips onto the kept
#     block-ring nodes (every block-ring node on a chunk border stays)
#   - everything else: constrained Delaunay (mathutils.geometry.delaunay_2d_cdt) of the locked border loop, the pit hole ring and the
#     constraint lines of that LOD (dump tiers / ramp / dam analytic lines, 石脊 crest and ledge lines), then greedy insertion, worst
#     first, of candidates (near LOD0: P0 formula vertices + a 2 m lattice on the height function; LOD1 / LOD2: LOD0 vertices + the
#     lattice on the LOD0 surface) until each is within its tolerance (flat zones exact, never traded) or a safety cap of 2 x the
#     prep plan budget is reached; the triangles each chunk needed are reported and the plan budgets are checked separately
#   - far LOD0 is the P0 far chunk unchanged (its budget is the P0 count and it already holds the 石脊 hard edges)
#   - corner normals over all 8 chunks of one LOD (angle weighted, 32 deg crease); smooth locked nodes take the shared reference
#     normal of prep-p1/data/seam-normals.json, so any LOD mix shades continuously across a seam
#   - FBX per chunk and LOD: the P0 / build_agp005b.py convention (RZ(-90), -Y forward, FBX_SCALE_UNITS) plus tangents
#   r2 (MAIN277): the height function carries the 10 m ramp-top fade (w03p1_formula.py), so the ramp-end step lines find nothing;
#   near LOD0 candidates take their heights from it; dump faces get the delivered MI_W03_DumpRock; budgets come from the prep
#   candidate given (accepted near budgets), near and far caps are arguments (1.0 = hold the budget); zero tangents of the export are
#   repaired afterwards by the driver (w03p1_fbx_tangents.py, E277-01)
# Outputs: <work>/lod<N>/mesh/<unit>.npz + data/build.json, <work>/fbx/<unit>_LOD<N>.fbx, <work>/data/trial-lods.json
# Usage: blender -b --python w03p1_terrain.py -- <P0 source dir> <prep dir> <work dir> <游戏 root> [far cap 2.0] [near cap 2.0] [fade m 0]
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
argv = sys.argv[sys.argv.index('--') + 1:]; P0SRC, PREP, WORK, ROOT = argv[:4]
sys.path.insert(0, P0SRC); sys.path.insert(0, os.path.dirname(os.path.realpath(__file__))); sys.dont_write_bytecode = True
import w03_kit as K, w03p1_formula as WF
FADE = float(argv[6]) if len(argv) > 6 else 0.0
G = WF.fade_ground(K, ROOT, FADE)
CFG = json.load(open(os.path.join(PREP, 'config', 'p1_params.json'), encoding='utf-8'))
J = lambda n: json.load(open(os.path.join(PREP, 'data', n), encoding='utf-8'))
LB, BE, SN, LP = J('locked-borders-lod.json'), J('bench-edges.json'), J('seam-normals.json'), J('lod-plan.json')
B0 = json.load(open(os.path.join(WORK, 'base', 'data', 'build.json'), encoding='utf-8')); SLOTS = dict(B0['slots'], dumprock='MI_W03_DumpRock')
BUD = {u['unit']: [u['LOD0'], u['LOD1'], u['LOD2']] for u in LP['units']}
STRIDE = [CFG['pit']['stepsPerTurnByLod'][0] // s for s in CFG['pit']['stepsPerTurnByLod']]
# vertical tolerances (m) per LOD: natural ground near / far = the prep height-error budget (LOD0: trial choice), flat zones exact,
# dump / ramp / dam surroundings tighter than the 0.25 / 1.0 m line tolerance
TOL = {'near': [0.15] + CFG['heightErrorBudgetM']['near'][1:], 'far': [0.5] + CFG['heightErrorBudgetM']['far'][1:], 'flat': [0.002] * 3,
       'works': [0.15] + CFG['analyticLineToleranceM'][1:]}
LINE_DP, RIDGE_DP = [0.05, 0.1, 0.5], [0.25, 1.0, 4.0]       # Douglas-Peucker (3D, m) of the analytic lines / 石脊 lines per LOD
KEEP_OFF = 1.0                                              # constraint lines stay >= 1 m inside the chunk / outside the pit hole
MARGIN = 0.75                                               # LOD1 / LOD2 insert at 75 % of the budget: room for the error between samples
CAP = float(argv[5]) if len(argv) > 5 else 2.0              # near cap as a multiple of the prep budget (2.0 = build to tolerance and report
                                                            # the triangles needed; 1.0 = hold the budget)
FAR_CAP = float(argv[4]) if len(argv) > 4 else 2.0          # far chunks: 1.0 = hold the plan budget and report the error it leaves
REF = {}                                                    # LOD0 chunk meshes: the reference surface of LOD1 / LOD2
UVM, CREASE = 4.0, CFG['normals']['creaseDeg']
base = {}
for u in B0['units']:
    if u['group'] in ('nearTerrain', 'farTerrain'):
        z = np.load(os.path.join(WORK, 'base', u['npz'])); base[u['unit']] = {'V': z['V'].astype(np.float64), 'F': z['F'].astype(np.int64), 'S': z['S'], 'rec': u}
f32 = lambda P: np.asarray(P, np.float32).astype(np.float64)


def boundary_loop(F):
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); _, inv, c = np.unique(np.sort(E, 1), axis=0, return_inverse=True, return_counts=True)
    bd = E[c[inv.reshape(-1)] == 1]; nxt = {int(a): int(b) for a, b in bd}; start = int(bd[0, 0]); loop = [start]; cur = nxt[start]
    while cur != start:
        loop.append(cur); cur = nxt[cur]
    if len(loop) != len(bd):
        raise SystemExit('chunk border is not one loop')
    return loop


for n, b in base.items():                                  # locked nodes = the whole border loop (bit-identical float32 keys)
    keys = {tuple(r): i for i, r in enumerate(f32(b['V']).tolist())}
    try:
        b['locked'] = [keys[tuple(v)] for v in LB['lockedNodesB'][n]]
    except KeyError as e:
        raise SystemExit('%s: locked node %s missing from the base build' % (n, e))
    b['loop'] = boundary_loop(b['F'])
    if set(b['loop']) != set(b['locked']):
        raise SystemExit('%s: border loop != locked nodes' % n)
    b['poly'] = b['V'][b['loop'], :2]


# ------------------------------------------------------------------ pit block from its formula: kept angle steps per turn (every s-th of the
# 180, plus the steps where a chord of the toe / crest / rim spiral / floor loop would leave the lateral tolerance; the same steps every turn)
ring, th0, delta = K.pit_block(); Kn = len(ring); Jn = K.PIT['turns'] * Kn
P_, B_, h_, rho0, DIR = K.PIT['P'], K.PIT['B'], K.PIT['h'], K.PIT['rho0'], K.PIT['dir']
jj = np.arange(Jn + 1); ph = 2 * np.pi * (jj // Kn) + delta[jj % Kn]; ang = th0 + DIR * np.mod(ph, 2 * np.pi)
rho_o = rho0 - P_ * ph / (2 * np.pi); zr = K.GG - h_ * ph / (2 * np.pi)
PIT_LINES = [K.pit_point(rho_o, ang), K.pit_point(rho_o - B_, ang)]                                  # toe (O), crest (N): every step
GV_LINE = K.pit_point(rho0 - B_ * ph[:Kn + 1] / (2 * np.pi), ang[:Kn + 1])                          # rim spiral at ground level (first turn)
FV_LINE = K.pit_point(rho_o[Jn - Kn:] - B_ - (P_ - B_) * (ph[Jn] - ph[Jn - Kn:]) / (2 * np.pi), ang[Jn - Kn:])   # floor loop (last turn)


def pit_steps(s, tol):
    ks = list(range(0, Kn + 1, s))
    while True:
        add = set()
        for k, k2 in zip(ks[:-1], ks[1:]):
            if k2 - k < 2:
                continue
            segs = [(L_, t * Kn + k, t * Kn + k2) for L_ in PIT_LINES for t in range(Jn // Kn)] + [(GV_LINE, k, k2), (FV_LINE, k, k2)]
            for L_, a, b in segs:
                d = L_[b] - L_[a]; Q = L_[a + 1:b] - L_[a]
                if np.abs(Q[:, 0] * d[1] - Q[:, 1] * d[0]).max() / np.linalg.norm(d) > tol:
                    add.add((k + k2) // 2); break
        if not add:
            return ks[:-1]
        ks = sorted(set(ks) | add)


def pit_mesh(ks, nw):
    T = K.PIT['turns']; V, key = [], {}

    def v(k, xyz):
        if k not in key:
            key[k] = len(V); V.append(np.asarray(xyz, float))
        return key[k]
    O = lambda j: v(('O', j), np.r_[K.pit_point(rho_o[[j]], ang[[j]])[0], zr[j]])
    N = lambda j: v(('N', j), np.r_[K.pit_point(rho_o[[j]] - B_, ang[[j]])[0], zr[j]])
    Gv = lambda j: O(0) if j == 0 else N(0) if j == Kn else v(('G', j), np.r_[K.pit_point(np.array([rho0 - B_ * ph[j] / (2 * np.pi)]), ang[[j]])[0], K.GG])
    rf = lambda j: rho_o[j] - B_ - (P_ - B_) * (ph[Jn] - ph[j]) / (2 * np.pi)
    Fv = lambda j: O(Jn) if j == Jn - Kn else N(Jn) if j == Jn else v(('F', j), np.r_[K.pit_point(np.array([rf(j)]), ang[[j]])[0], zr[Jn]])
    nkey = {tuple(np.round(p[:2], 6)): i for i, p in enumerate(nw['V'].tolist())}; locked = set(nw['locked'])
    ring_i = [nkey[(round(K.grid_x(a), 6), round(K.grid_x(b), 6))] for a, b in ring]
    keep = sorted(set(ks) | {k for k in range(Kn) if ring_i[k] in locked})               # block-ring nodes on the chunk border always stay
    R = lambda k: v(('R', k), nw['V'][ring_i[k]])
    js = [t * Kn + k for t in range(T) for k in ks] + [Jn]; quads = []
    for j, j2 in zip(js[:-1], js[1:]):
        quads.append(((O(j), O(j2), N(j2), N(j)), 'bench'))
        if j < Jn - Kn:
            quads.append(((N(j), N(j2), O(j2 + Kn), O(j + Kn)), 'rock'))
        else:
            quads.append(((N(j), N(j2), Fv(j2), Fv(j)), 'rock'))
        if j < Kn:
            quads.append(((Gv(j), Gv(j2), O(j2), O(j)), 'rock'))
    tris, slots = [], []
    for qd, sl in quads:
        q = [x for i, x in enumerate(qd) if qd[i] != qd[(i + 1) % len(qd)]]
        for k in range(1, len(q) - 1):
            tris.append((q[0], q[k], q[k + 1])); slots.append(sl)
    A = [(R(k), delta[k]) for k in keep]; Bq = [(Gv(j), delta[j]) for j in ks]               # rim zone: zip ring / ground rim by pit angle
    i = j = 0
    while i < len(A) - 1 or j < len(Bq) - 1:
        if j >= len(Bq) - 1 or (i < len(A) - 1 and A[i + 1][1] <= Bq[j + 1][1]):
            tris.append((Bq[j][0], A[i][0], A[i + 1][0])); i += 1
        else:
            tris.append((Bq[j][0], A[i][0], Bq[j + 1][0])); j += 1
        slots.append(None)
    pent = (Bq[-1][0], A[-1][0], A[0][0], O(0), N(0))                               # closes the zone at the entrance (as P0)
    for k in range(1, 4):
        tris.append((pent[0], pent[k], pent[k + 1])); slots.append(None)
    floor = [Fv(Jn - Kn + k) for k in ks] + [Fv(Jn)]; fc = v(('C',), np.r_[np.mean([V[k][:2] for k in floor], 0), zr[Jn]])
    for a, b in zip(floor[:-1], floor[1:]):
        tris.append((fc, a, b)); slots.append('bench')
    tris.append((fc, floor[-1], floor[0])); slots.append('bench')
    V = np.array(V); T3 = np.array(tris, int)
    if DIR < 0:
        T3 = T3[:, ::-1]
    P3 = V[T3]; pa = (P3[:, 1, 0] - P3[:, 0, 0]) * (P3[:, 2, 1] - P3[:, 0, 1]) - (P3[:, 1, 1] - P3[:, 0, 1]) * (P3[:, 2, 0] - P3[:, 0, 0])
    if not np.all(pa > 1e-6):
        raise SystemExit('pit (%d steps per turn): %d triangles folded or degenerate in plan' % (len(ks), int((pa <= 1e-6).sum())))
    ring_local = [key[('R', k)] for k in keep]
    return V, T3, slots, ring_local, ring_i, keep


# ------------------------------------------------------------------ constraint lines
def lattice(poly, hole, step):
    (x0, y0), (x1, y1) = poly.min(0), poly.max(0)
    X, Y = np.meshgrid(np.arange(math.floor(x0 / step) * step + step / 2, x1, step), np.arange(math.floor(y0 / step) * step + step / 2, y1, step))
    P = np.c_[X.ravel(), Y.ravel()]; P = P[K.poly_dist(P, poly) < -0.5]
    return P[K.poly_dist(P, hole) > 0.5] if hole is not None else P


def densify(P, step):
    out = [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        n = max(1, int(math.ceil(np.linalg.norm(b[:2] - a[:2]) / step)))
        out += [a + (b - a) * t for t in np.arange(1, n + 1) / n]
    return np.array(out)


def dp3(P, tol):
    keep = np.zeros(len(P), bool); keep[0] = keep[-1] = True; st = [(0, len(P) - 1)]
    while st:
        a, b = st.pop()
        if b <= a + 1:
            continue
        d = P[b] - P[a]; L = np.linalg.norm(d); X = P[a + 1:b] - P[a]
        dist = np.linalg.norm(np.cross(X, d / L), axis=1) if L > 1e-9 else np.linalg.norm(X, axis=1)
        k = int(np.argmax(dist))
        if dist[k] > tol:
            keep[a + 1 + k] = True; st += [(a, a + 1 + k), (a + 1 + k, b)]
    return P[keep]


def clip_runs(P, poly, hole):
    ok = K.poly_dist(P[:, :2], poly) < -KEEP_OFF
    if hole is not None:
        ok &= K.poly_dist(P[:, :2], hole) > KEEP_OFF
    runs, cur = [], []
    for p, o in zip(P, ok):
        if o:
            cur.append(p)
        elif cur:
            runs.append(np.array(cur)); cur = []
    if cur:
        runs.append(np.array(cur))
    return [r for r in runs if len(r) >= 2]


def ramp_end_steps():
    """the P0 height function switches the dump-ramp clamp off at s = -5 m and s = L + 5 m: beside the road that is a vertical step
    (up to ~5.8 m at the top end). A line pair 0.6 m apart across each cut keeps the step at one place in every LOD instead of
    each LOD smearing it differently; removing the step itself is a formula fix for formal P1."""
    R = K.DUMP_RAMP; a, b = np.array(R['a']), np.array(R['b']); L = np.linalg.norm(b - a); u = (b - a) / L; nv = np.array([-u[1], u[0]])
    ls = np.arange(-80.0, 80.01, 2.0); out = []
    for k, (se, sg) in enumerate(((-5.0, -1.0), (L + 5.0, 1.0))):                # sg: the side where the clamp is off
        Pi = a + (se - 0.3 * sg) * u + ls[:, None] * nv; Po = a + (se + 0.3 * sg) * u + ls[:, None] * nv
        zi, zo = G.height(Pi), G.height(Po); st = np.abs(zi - zo) > 0.05
        st = st | np.r_[st[1:], False] | np.r_[False, st[:-1]]                     # one sample of run-out on each side
        runs, cur = [], []
        for i, s_ in enumerate(st):
            if s_:
                cur.append(i)
            elif cur:
                runs.append(cur); cur = []
        if cur:
            runs.append(cur)
        for r in runs:
            if len(r) >= 2:
                out += [('rampEndStep%d_in' % k, np.c_[Pi[r], zi[r]]), ('rampEndStep%d_out' % k, np.c_[Po[r], zo[r]])]
    return out


RAMP_STEPS = ramp_end_steps() if FADE <= 0 else []        # with the fade there is no step; the 0.6 m pair test would only flag steep slope


def fade_kink_lines():
    """r2: inside the ramp-top fade the clamp's slope breaks (road edges, cut crest / fill toe) fade out gradually but stay kinks; carry
    them from s = L + 0.5 m (just past the end of the P0 analytic lines at s <= L: no near-coincident constraint points, which is what
    made the E277-01 slivers) to the end of the fade as constraint lines"""
    if FADE <= 0:
        return []
    R = K.DUMP_RAMP; a, b = np.array(R['a']), np.array(R['b']); L = float(np.linalg.norm(b - a)); u = (b - a) / L; nv = np.array([-u[1], u[0]])
    ss = np.arange(L + 0.5, L + 5.0 + FADE + 0.01, 1.0); ls = np.arange(0.0, 60.0, 0.05); out = []
    for side in (1.0, -1.0):
        edge, clipb = [], []
        for s in ss:
            P = a + s * u + side * (R['hw'] + ls)[:, None] * nv
            free = 1 - np.maximum(1 - K.smooth(K.FLAT_IN, K.FLAT_IN + K.FLAT_BLEND, G.zone_distance(P, skip=('pond',))), 0); H = G.dump(P) * free
            rh = R['h0'] + (R['h1'] - R['h0']) * np.clip((s - R['flat']) / (L - R['flat']), 0, 1); lo, hi = rh - ls * R['fill'], rh + ls * R['cut']
            inside = (H >= lo - 1e-9) & (H <= hi + 1e-9) & (ls > 0)
            edge.append(P[0])
            if inside.any():
                clipb.append(P[int(np.argmax(inside))])
        for nm, pts in (('fadeRoadEdge', edge), ('fadeClipBreak', clipb)):
            if len(pts) >= 2:
                Q = np.array(pts); out.append(('%s%+d' % (nm, int(side)), np.c_[Q, G.height(Q)]))
    return out


RAMP_STEPS = RAMP_STEPS + fade_kink_lines()                 # every LOD (the step lines are empty once the fade is in the function)


def line_lods(nm):
    """dam lines and the ramp cut crest / fill toe to LOD1 (plan); the dump tier crests / toes stay in LOD2 too (the plan allows the
    plateau rim only, but without them the 37.6 deg tier kinks leave > 1 m between samples)"""
    if nm.startswith('dam') or nm.endswith(('cutCrest', 'fillToe')):
        return (0, 1)
    return (0, 1, 2)


def constraint_lines(unit, lod, poly, hole):
    """(simplified polylines used as CDT edges, dense points for the candidate exclusion, names)"""
    lines, dense, names = [], [], []
    for nm, ln in BE['analyticLines'].items():
        if lod not in line_lods(nm):
            continue
        P = densify(np.array(ln['pointsB'], float), 2.0); P[:, 2] = G.height(P[:, :2])
        for r in clip_runs(P, poly, hole):
            lines.append(dp3(r, LINE_DP[lod])); dense.append(r); names.append(nm)
    for nm, P in RAMP_STEPS:                               # every LOD
        for r in clip_runs(P, poly, hole):
            lines.append(dp3(r, LINE_DP[lod])); dense.append(r); names.append(nm)
    for kind in ('crest', 'toe'):
        for k, pl in enumerate(BE['classes']['shiji'][kind]['polylinesB']):
            P = np.array(pl, float); L = float(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1).sum())
            if lod == 2 and (kind == 'toe' or L < 150.0):
                continue                                   # LOD2 keeps the crest line only (ledges to LOD1)
            for r in clip_runs(P, poly, hole):
                lines.append(dp3(r, RIDGE_DP[lod])); dense.append(densify(r, 2.0)); names.append('shiji_%s_%d' % (kind, k))
    return lines, dense, names


# ------------------------------------------------------------------ one chunk at one LOD
def classify(V, F, base_slots):
    """P0 slot rule (w03_build.classify): dump faces / tops, ramp, dam, natural rock vs regolith by slope; pit triangles keep theirs"""
    T3 = V[F]; c = T3.mean(1); n = np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]
    sl = np.degrees(np.arccos(np.clip(np.abs(n[:, 2]), 0, 1))); S = np.array(base_slots, object); free = S == None
    dump_in = K.rrect_sdf(c[:, :2], K.DUMP['c'], K.DUMP['half'], K.DUMP['corner']) < 1.0
    R = K.DUMP_RAMP; a, b = np.array(R['a']), np.array(R['b']); u = (b - a) / np.linalg.norm(b - a); s = (c[:, :2] - a) @ u
    ramp = (np.abs((c[:, :2] - a) @ np.array([-u[1], u[0]])) <= R['hw']) & (s >= 0) & (s <= np.linalg.norm(b - a))
    dpond = K.poly_dist(c[:, :2], G.pond); dam = (dpond > K.DAM['flat']) & (dpond < K.DAM['flat'] + K.DAM['rise'] + K.DAM['crest'] + K.DAM['fall'])
    S[free & dump_in] = np.where(sl[free & dump_in] > 20, 'dumprock', 'dumptop'); S[free & ramp] = 'bench'; S[free & ~dump_in & ~ramp & dam] = 'dumptop'
    rest = free & ~dump_in & ~ramp & ~dam; S[rest] = np.where(sl[rest] > 28, 'rock', 'regolith')
    return list(S)


def tol_class(P, near):
    """per-point vertical tolerance class: flat (installed zones + 12 m margin + 2 m, graded pit apron), works (dump / ramp / dam), natural"""
    flat = (G.zone_distance(P) <= K.FLAT_IN + 2.0) | (G.pit_rim_distance(P) <= K.PIT_APRON[0])
    R = K.DUMP_RAMP; a, b = np.array(R['a']), np.array(R['b']); L = np.linalg.norm(b - a); u = (b - a) / L; s = (P - a) @ u
    works = (K.rrect_sdf(P, K.DUMP['c'], K.DUMP['half'], K.DUMP['corner']) < 20) | ((np.abs((P - a) @ np.array([-u[1], u[0]])) < R['hw'] + 40) & (s > -10) & (s < L + 10))
    works |= np.abs(K.poly_dist(P, G.pond)) < K.DAM['flat'] + K.DAM['rise'] + K.DAM['crest'] + K.DAM['fall'] + 6
    return np.where(flat, 'flat', np.where(works, 'works', 'near' if near else 'far'))


def build_chunk(unit, lod):
    t0 = time.time(); b = base[unit]; V0 = b['V']; near = 'Near' in unit; poly = b['poly']; hole = None; pit = None
    if lod == 0 and not near:                              # far LOD0 = the P0 far chunk unchanged (budget = P0 count; it holds the 石脊 edges)
        st = {'unit': unit, 'lod': 0, 'triangles': int(len(b['F'])), 'budget': BUD[unit][0], 'source': 'P0 far chunk unchanged', 'seconds': 0.0}
        print('W03P1_CHUNK', json.dumps(st, ensure_ascii=False), flush=True)
        return V0.copy(), b['F'].copy(), [b['rec']['slotKeys'][k] for k in b['S']], st
    fixed = [V0[b['loop']]]; nl = len(b['loop']); edges = [(k, (k + 1) % nl) for k in range(nl)]
    if unit == 'SM_W03_Near_NW':
        ks = pit_steps(STRIDE[lod], 0.9 * CFG['pit']['crestToeLateralToleranceM'][lod]) if lod else list(range(Kn))
        pit = pit_mesh(ks, b); Vp, Tp, Sp, ring_local, ring_i, keep = pit; hole = Vp[ring_local, :2]
        # the hole ring as constraint edges: its nodes are input points (locked ones on the chunk border by their loop index)
        lk = {tuple(V0[i]): idx for idx, i in enumerate(b['loop'])}; idx_of = {}; base_n = nl
        for k in ring_local:
            if tuple(Vp[k]) in lk:
                idx_of[k] = lk[tuple(Vp[k])]
            else:
                idx_of[k] = base_n; base_n += 1; fixed.append(Vp[[k]])
        nr = len(ring_local); edges += [(idx_of[ring_local[k]], idx_of[ring_local[(k + 1) % nr]]) for k in range(nr)]
    lines, dense, names = constraint_lines(unit, lod, poly, hole)
    off = sum(len(f) for f in fixed)
    for L_ in lines:
        fixed.append(L_); edges += [(off + k, off + k + 1) for k in range(len(L_) - 1)]; off += len(L_)
    FX = np.vstack(fixed)
    # candidates, outside the pit hole and >= 1 m from every fixed point / constraint line:
    #   LOD0   the P0 formula vertices + a plan lattice (near 2 m) on the height function
    #   LOD1/2 the LOD0 chunk vertices + the lattice (near 2 m, far 16 m) on the LOD0 surface (errors are measured between vertices too)
    # reference surface: near LOD0 = the height function; far LOD0 = the P0 far surface (its budget is the P0 count; the formula's
    # far range is sharper than any 8948-triangle chunk); LOD1 / LOD2 = the LOD0 chunk. Flat-zone lattice points always take the
    # height function (exactly GG there), never an interpolated surface.
    Lp = lattice(poly, hole, 2.0 if near else 16.0); lflat = tol_class(Lp, near) == 'flat'
    if lod == 0 and near:                                  # heights from the candidate function (equal to P0 outside the ramp-top fade)
        inner = np.setdiff1d(np.arange(len(V0)), b['loop']); C = np.vstack([np.c_[V0[inner, :2], G.height(V0[inner, :2])], np.c_[Lp, G.height(Lp)]])
    else:
        RV, RF = (V0, b['F']) if lod == 0 else REF[unit]; onb = {tuple(V0[i]) for i in b['loop']}; rv = RV[[tuple(v) not in onb for v in RV.tolist()]]
        tree0 = BVHTree.FromPolygons([tuple(v) for v in RV.tolist()], RF.tolist(), all_triangles=True); zt = float(RV[:, 2].max() + 50.0); zl = np.full(len(Lp), np.nan)
        for i, p in enumerate(Lp):
            r = tree0.ray_cast(Vector((p[0], p[1], zt)), Vector((0.0, 0.0, -1.0)))
            if r[0] is not None:
                zl[i] = r[0][2]
        if lflat.any():
            zl[lflat] = G.height(Lp[lflat])
        C = np.vstack([rv, np.c_[Lp, zl][np.isfinite(zl)]])
    if hole is not None:
        C = C[K.poly_dist(C[:, :2], hole) > 0.5]
    kd = KDTree(len(FX) + sum(len(d) for d in dense))
    for i, p in enumerate(np.vstack([FX] + dense) if dense else FX):
        kd.insert((float(p[0]), float(p[1]), 0.0), i)
    kd.balance()
    C = C[np.array([kd.find((float(p[0]), float(p[1]), 0.0))[2] >= KEEP_OFF for p in C], bool)] if len(C) else C
    cls = tol_class(C[:, :2], near); tol = np.array([TOL[c][lod] * (1.0 if lod == 0 or c == 'flat' else MARGIN) for c in cls])
    cap = CAP if near else FAR_CAP; budget = int(cap * BUD[unit][lod]) - (len(pit[1]) if pit else 0); ins = np.zeros(len(C), bool); rounds = 0; limited = False
    while True:
        P = np.vstack([FX, C[ins]]); out = delaunay_2d_cdt([Vector((float(x), float(y))) for x, y in P[:, :2]], edges, [], 0, 1e-6, True)
        ov, _, of, orig, _, _ = out; OV = np.zeros((len(ov), 3)); new = []
        for i, o in enumerate(orig):
            if o:
                OV[i] = P[o[0]]
            else:
                OV[i, :2] = (ov[i][0], ov[i][1]); new.append(i)
        if new:
            OV[new, 2] = G.height(OV[new, :2])
        T = np.array([f for f in of if len(f) == 3], int); cen = OV[T, :2].mean(1)
        keepT = K.poly_dist(cen, poly) < 0
        if hole is not None:
            keepT &= K.poly_dist(cen, hole) > 0
        T = T[keepT]; rounds += 1
        tree = BVHTree.FromPolygons([tuple(v) for v in OV.tolist()], T.tolist(), all_triangles=True); ztop = float(OV[:, 2].max() + C[:, 2].max() + 50.0)
        hit = np.full(len(C), -1); err = np.zeros(len(C))
        for i in np.nonzero(~ins)[0]:
            r = tree.ray_cast(Vector((C[i, 0], C[i, 1], ztop)), Vector((0.0, 0.0, -1.0)))
            if r[0] is not None:
                hit[i] = r[2]; err[i] = abs(r[0][2] - C[i, 2])
        ratio = np.where(hit >= 0, err / tol, 0.0); isflat = cls == 'flat'
        fl = np.nonzero(isflat & (ratio > 1.0))[0]; ot = np.nonzero(~isflat & (ratio > 1.0))[0]
        if (not len(fl) and not len(ot)) or rounds > 400:
            break

        def per_tri(ix):                                      # the worst candidate of each triangle
            o = ix[np.argsort(-ratio[ix])]; _, first = np.unique(hit[o], return_index=True); return o[np.sort(first)]
        # flat zones are never traded against the budget; elsewhere insert only the near-worst batch (close to one-at-a-time greedy)
        pick_f = per_tri(fl) if len(fl) else fl
        pick_o = per_tri(ot) if len(ot) else ot
        if len(pick_o):
            pick_o = pick_o[ratio[pick_o] >= max(1.0, 0.33 * ratio[pick_o].max())]
            room = (budget - len(T)) // 2 - len(pick_f)
            if room < len(pick_o):
                limited = True; pick_o = pick_o[np.argsort(-ratio[pick_o])][:max(room, 0)]
        if not len(pick_f) and not len(pick_o):
            break
        ins[pick_f] = True; ins[pick_o] = True
    # assemble: CDT part + pit (block-ring nodes shared through their coordinates)
    V = OV; F = T; S = [None] * len(T)
    if pit:
        Vp, Tp, Sp = pit[0], pit[1], pit[2]; at = {tuple(v): i for i, v in enumerate(V.tolist())}; mp = np.zeros(len(Vp), int); extra = []
        for k, v in enumerate(Vp.tolist()):
            if tuple(v) in at:
                mp[k] = at[tuple(v)]
            else:
                mp[k] = len(V) + len(extra); extra.append(v)
        V = np.vstack([V, np.array(extra)]); F = np.vstack([F, mp[Tp]]); S = S + list(Sp)
    T3 = V[F]; pa = (T3[:, 1, 0] - T3[:, 0, 0]) * (T3[:, 2, 1] - T3[:, 0, 1]) - (T3[:, 1, 1] - T3[:, 0, 1]) * (T3[:, 2, 0] - T3[:, 0, 0])
    F[pa < 0] = F[pa < 0][:, [0, 2, 1]]
    used = np.unique(F); rid = np.full(len(V), -1); rid[used] = np.arange(len(used)); V = V[used]; F = rid[F]
    S = classify(V, F, S)
    bdist = np.abs(K.poly_dist(OV[new, :2], poly)).min() if new else None
    res = {c: round(float((err[(cls == c) & ~ins & (hit >= 0)] / TOL[c][lod]).max()) if ((cls == c) & ~ins & (hit >= 0)).any() else 0.0, 3) for c in ('flat', 'works', 'near', 'far')}
    st = {'unit': unit, 'lod': lod, 'triangles': int(len(F)), 'budget': BUD[unit][lod], 'overPlan': int(len(F)) > BUD[unit][lod], 'capTriangles': int(cap * BUD[unit][lod]),
          'pitTriangles': int(len(pit[1])) if pit else 0,
          'pitStepsPerTurn': len(ks) if pit else None, 'rounds': rounds,
          'budgetLimited': limited, 'candidates': int(len(C)), 'inserted': int(ins.sum()), 'fixedPoints': int(len(FX)), 'constraintLines': len(lines),
          'constraintLineNames': sorted(set(n.split('_')[0] if n.startswith('shiji') else n for n in names)), 'cdtNewVertices': len(new),
          'newVertexMinBorderDistM': None if bdist is None else round(float(bdist), 4), 'worstErrorOverTolerance': res,
          'toleranceM': {c: TOL[c][lod] for c in ('flat', 'works', 'near' if near else 'far')}, 'seconds': round(time.time() - t0, 1)}
    print('W03P1_CHUNK', json.dumps(st, ensure_ascii=False), flush=True)
    return V, F, S, st


# ------------------------------------------------------------------ normals over all 8 chunks of one LOD
def corner_normals(parts):
    key = {}; TT = []
    for V, F in parts:
        g = np.array([key.setdefault(tuple(v), len(key)) for v in V.tolist()]); TT.append(g[F])
    CV = np.zeros((len(key), 3))
    for (V, F), Tg in zip(parts, TT):
        CV[Tg.ravel()] = V[F].reshape(-1, 3)
    cnt = [len(t) for t in TT]; TT = np.vstack(TT); PP = CV[TT]
    fn = np.cross(PP[:, 1] - PP[:, 0], PP[:, 2] - PP[:, 0]); fn /= np.linalg.norm(fn, axis=1)[:, None]
    ang = lambda a, b_, c: np.arccos(np.clip(((b_ - a) * (c - a)).sum(1) / (np.linalg.norm(b_ - a, axis=1) * np.linalg.norm(c - a, axis=1)), -1, 1))
    ca = np.c_[ang(PP[:, 0], PP[:, 1], PP[:, 2]), ang(PP[:, 1], PP[:, 2], PP[:, 0]), ang(PP[:, 2], PP[:, 0], PP[:, 1])].ravel()
    cv = TT.ravel(); cf = np.repeat(np.arange(len(TT)), 3); order = np.argsort(cv, kind='stable'); _, starts = np.unique(cv[order], return_index=True)
    CN = np.zeros((len(cv), 3)); cc = math.cos(math.radians(CREASE)); ends = np.r_[starts[1:], len(order)]
    for s0, s1 in zip(starts, ends):
        idx = order[s0:s1]; f = fn[cf[idx]]; acc = ((f @ f.T) > cc).astype(float) * ca[idx][None, :] @ f
        CN[idx] = acc / np.linalg.norm(acc, axis=1)[:, None]
    ref = {tuple(s['nodeB']): np.array(s['normalB']) / np.linalg.norm(s['normalB']) for s in SN['smoothNodes']}; k32 = f32(CV).tolist(); hits = 0
    for i, c in enumerate(cv.tolist()):
        r = ref.get(tuple(k32[c]))
        if r is not None:
            CN[i] = r; hits += 1
    return np.split(CN.reshape(-1, 3, 3), np.cumsum(cnt)[:-1]), hits


def uv_box(V, F):
    T3 = V[F]; nn = np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0]); ax = np.argmax(np.abs(nn), axis=1); UV = np.zeros((len(F), 3, 2))
    for k, (a, b_) in {0: (1, 2), 1: (0, 2), 2: (0, 1)}.items():
        m = ax == k; UV[m, :, 0] = T3[m][:, :, a] / UVM; UV[m, :, 1] = T3[m][:, :, b_] / UVM
    return UV


def export_fbx(name, V, F, si, slots, N, UV, path):
    me = bpy.data.meshes.new(name); Vr = np.c_[V[:, 1], -V[:, 0], V[:, 2]]; Nr = N.reshape(-1, 3); Nr = np.c_[Nr[:, 1], -Nr[:, 0], Nr[:, 2]]
    me.vertices.add(len(Vr)); me.vertices.foreach_set('co', Vr.ravel().astype(np.float32)); me.loops.add(3 * len(F)); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32))
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, 3 * len(F), 3, dtype=np.int32))
    for s in slots:
        me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
    me.polygons.foreach_set('material_index', np.asarray(si, np.int32)); me.update(calc_edges=True)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', UV.astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.normals_split_custom_set([tuple(n) for n in Nr])
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update()
    for x in bpy.context.view_layer.objects:
        x.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=False, mesh_smooth_type='OFF', use_tspace=True,
                             colors_type='NONE', add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
    bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(me)


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); stats = []
ORDER = ['SM_W03_Near_SW', 'SM_W03_Near_SE', 'SM_W03_Near_NW', 'SM_W03_Near_NE', 'SM_W03_Far_S', 'SM_W03_Far_E', 'SM_W03_Far_N', 'SM_W03_Far_W']
for lod in (0, 1, 2):
    built = {u: build_chunk(u, lod) for u in ORDER}; NN, hits = corner_normals([(built[u][0], built[u][1]) for u in ORDER])
    if lod == 0:
        REF.update({u: (built[u][0], built[u][1]) for u in ORDER})
    d = os.path.join(WORK, 'lod%d' % lod); os.makedirs(os.path.join(d, 'mesh'), exist_ok=True); os.makedirs(os.path.join(d, 'data'), exist_ok=True); recs = []
    for u, N in zip(ORDER, NN):
        V, F, S, st = built[u]; order = [k for k in SLOTS if k in set(S)]; si = np.array([order.index(s) for s in S], int); UV = uv_box(V, F)
        np.savez(os.path.join(d, 'mesh', u + '.npz'), V=V, F=F, S=si, UV=UV, N=N)
        recs.append({'unit': u, 'group': base[u]['rec']['group'], 'triangles': int(len(F)), 'vertices': int(len(V)), 'slotKeys': order, 'slots': [SLOTS[k] for k in order], 'npz': 'mesh/%s.npz' % u})
        export_fbx(u, V, F, si, [SLOTS[k] for k in order], N, UV, os.path.join(WORK, 'fbx', '%s_LOD%d.fbx' % (u, lod))); stats.append(st)
    stats.append({'lod': lod, 'smoothSeamCornersSet': hits})
    json.dump({'schema': 'w03p1-trial-lod/1', 'lod': lod, 'units': recs, 'slots': SLOTS}, open(os.path.join(d, 'data', 'build.json'), 'w', encoding='utf-8'), indent=1)
json.dump({'schema': 'w03p1-trial/1', 'note': 'trial on the P0 layout, not formal P1 geometry', 'tolerancesM': TOL, 'lineDP': LINE_DP, 'ridgeDP': RIDGE_DP,
           'nearCapOfPlan': CAP, 'farCapOfPlan': FAR_CAP, 'rampTopFadeM': FADE, 'rampEndStepLines': [n for n, _ in RAMP_STEPS],
           'pitStride': STRIDE, 'chunks': stats}, open(os.path.join(WORK, 'data', 'trial-lods.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('W03P1_TERRAIN_OK', sum(1 for s in stats if 'unit' in s), flush=True)
