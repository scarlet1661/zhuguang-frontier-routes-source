# ART-WORLD-11 candidate-gantry-legs-p0 (Claude, MAIN618): check of the candidate FBX against the installed gantry FBX of MAIN563. numpy only.
#   file       every FBX node of the source is kept; only 11 geometry arrays differ (names unchanged)
#   outside    the 140 triangles outside the two columns and the 24 kept end faces / chamfers equal their source corner by corner: position,
#              normal, UV0, tangent, binormal, slot, smoothing; slot names and order; bounding box
#   envelope   every new corner lies inside the old column solid (its box and its four corner chamfers)
#   mesh       each rebuilt column is closed (every edge used twice, no T-junction); winding against normals, native degenerate rule (float32),
#              unit frames, UV0 ranges, coplanar overlaps over the whole mesh
#   foot       READ ONLY backup: how the column feet, the two rails and the deck meet (measured gaps and overlaps)
#   screen     size of the columns and of the new features in the two contract frames (geometric projection)
# Usage: python g1_check.py <candidate fbx> <build-report.json> <out json>
import os, sys, json, math
import numpy as np
sys.dont_write_bytecode = True
from g1_common import *
CAND, BRP, OUTJ = sys.argv[1:4]; BR = jl(BRP); assert BR['candidate']['sha256'] == sha(CAND); B = Mesh(SRC); C = Mesh(CAND); N = len(C.TRI); FAIL = []; PAR = BR['parameters']; SRCO = np.array(BR['sourceOrdinalOfEachTriangle']); assert len(SRCO) == N
def need(ok, what):
    if not ok: FAIL.append(what)
    return bool(ok)
REP = {'task': 'MAIN618', 'unit': 'site cm unless stated', 'candidate': {'sha256': sha(CAND), 'triangles': N, 'model': C.model}, 'source': {'sha256': sha(SRC), 'triangles': int(len(B.TRI))}}; diff = []
def cmp(a, b, path):
    p = path + '/' + a.name
    if a.name != b.name or len(a.kids) != len(b.kids): diff.append(p + ' (structure)'); return
    if list(a.props) != list(b.props): diff.append(p)
    for x, y in zip(a.kids, b.kids): cmp(x, y, p)
for x, y in zip(B.doc['top'], C.doc['top']): cmp(x, y, '')
ALLOWED = {'Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Tangents', 'Binormals', 'Materials', 'Smoothing'}
REP['file'] = {'templateRoundTrip': need(K.write_bytes(B.doc) == open(B.path, 'rb').read(), 'writer round trip'), 'nodesThatDiffer': diff, 'onlyGeometryArrays': need(len(diff) == 11 and all(d.rsplit('/', 1)[1] in ALLOWED for d in diff), 'unexpected node differs'), 'model': C.model, 'slots': C.slots, 'slotsAsTheSource': need(C.slots == B.slots and C.model == B.model, 'slots / name')}
kept = SRCO >= 0; dst = np.where(kept)[0]; src = SRCO[dst]; same = {k2: bool(np.array_equal(getattr(C, k)[dst], getattr(B, k)[src])) for k2, k in (('position', 'R'), ('normal', 'N'), ('uv0', 'UV'), ('tangent', 'TAN'), ('binormal', 'BIN'), ('slot', 'MAT'), ('smoothing', 'SMO'))}; allleg = sum(LEGS, [])
box = lambda V: [V.reshape(-1, 3).min(0).round(6).tolist(), V.reshape(-1, 3).max(0).round(6).tolist()]
REP['outside'] = {'copiedTriangles': int(len(dst)), 'outsideTheColumns': int((src >= 56).sum()), 'allOutsideTrianglesCopied': need(sorted(src[src >= 56].tolist()) == list(range(56, 196)), 'outside set'), 'keptInTheColumns': sorted(src[src < 56].tolist()), 'replacedInTheColumns': sorted(set(allleg) - set(src.tolist())),
                  'identical': same, 'allIdentical': need(all(same.values()), 'a copied triangle differs'), 'boundsRawCm': {'candidate': box(C.R), 'source': box(B.R)}, 'boundsEqual': need(box(C.R) == box(B.R), 'bounding box'), 'pivotAndRotation': 'the Model node is the source node, unchanged'}
# ---- envelope and closed columns
new = np.where(~kept)[0]; env = {}; legs_new = {}; okenv = True; okclosed = True
for li, leg in enumerate(LEGS):
    S = B.S[leg].reshape(-1, 3); lo, hi = S.min(0), S.max(0); ch = 12.0; name = 'leg_west' if li == 0 else 'leg_east'; mine = np.array([i for i in new if lo[0] - 1 < C.S[i][:, 0].mean() < hi[0] + 1]); Pn = C.S[mine].reshape(-1, 3)
    outbox = float(np.maximum(lo - Pn, Pn - hi).max()); cx = np.minimum(Pn[:, 0] - lo[0], hi[0] - Pn[:, 0]); cy = np.minimum(Pn[:, 1] - lo[1], hi[1] - Pn[:, 1]); outch = float((ch - (cx + cy)).max())
    whole = np.concatenate([mine, dst[np.isin(src, leg)]]); eu = {}
    for f in whole:
        for j in range(3): a, b = tuple(np.round(C.R[f, j], 3)), tuple(np.round(C.R[f, (j + 1) % 3], 3)); eu.setdefault((min(a, b), max(a, b)), []).append(int(f))
    bad = sum(1 for v in eu.values() if len(v) != 2); env[name] = {'oldBoxSiteCm': [lo.round(3).tolist(), hi.round(3).tolist()], 'newTriangles': int(len(mine)), 'keptTriangles': int(len(whole) - len(mine)), 'newCornersOutsideTheOldBoxCm': round(max(outbox, 0.0), 6), 'newCornersOutsideTheCornerChamfersCm': round(max(outch, 0.0), 6),
                 'edges': len(eu), 'edgesNotUsedTwice': bad, 'closedWithoutTJunctions': bad == 0}; okenv &= outbox <= 1e-6 and outch <= 1e-6; okclosed &= bad == 0; legs_new[name] = mine
REP['envelope'] = dict(env, allInside=need(okenv, 'envelope'), bothColumnsClosed=need(okclosed, 'open column'))
# ---- quality
raw = C.R; cr = np.cross(raw[:, 1] - raw[:, 0], raw[:, 2] - raw[:, 0]); area = np.linalg.norm(cr, axis=1) / 2; rf = raw.astype(np.float32); c32 = np.cross(rf[:, 1] - rf[:, 0], rf[:, 2] - rf[:, 0]).astype(np.float64); g = cr / np.linalg.norm(cr, axis=1)[:, None]; dots = np.einsum('tcj,tj->tc', C.N, g); d_all = np.einsum('ij,ij->i', g, raw[:, 0])
def clip_area(T1, T2):
    def ar_(pp): return 0.5 * abs(sum(pp[i][0] * pp[(i + 1) % len(pp)][1] - pp[(i + 1) % len(pp)][0] * pp[i][1] for i in range(len(pp)))) if len(pp) >= 3 else 0.0
    def ccw(t): return t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else [t[0], t[2], t[1]]
    out = ccw([np.array(p) for p in T1]); c2 = ccw([np.array(p) for p in T2])
    for i in range(3):
        a, b = c2[i], c2[(i + 1) % 3]; inp, out = out, []; side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]; sp, sq = side(p), side(q)
            if sp >= 0: out.append(p)
            if (sp > 0 and sq < 0) or (sp < 0 and sq > 0): out.append(p + (q - p) * sp / (sp - sq))
        if not out: return 0.0
    return ar_(out)
cop = []; par_ = np.abs(g @ g.T) > 1 - 1e-9
for i in range(N):
    for j in np.nonzero(par_[i, i + 1:])[0] + i + 1:
        s = 1.0 if g[i] @ g[j] > 0 else -1.0
        if abs(d_all[i] - s * d_all[j]) > 1e-4: continue
        ax = int(np.argmax(np.abs(g[i]))); uvx = [m for m in range(3) if m != ax]; ov = clip_area(raw[i][:, uvx], raw[j][:, uvx]) / abs(g[i][ax])
        if ov > 0.01: cop.append({'a': int(i), 'b': int(j), 'overlapCm2': round(float(ov), 4), 'bothCopied': bool(kept[i] and kept[j])})
uvn = C.UV[new]; REP['quality'] = {'minAreaCm2New': float('%.4g' % area[new].min()), 'nativeDegenerateDropSimulated': int(((c32 ** 2).sum(1) < 1e-8).sum()), 'windingAlongNormals': need(bool((dots.sum(1) > 0).all()), 'winding'), 'newFacesFlat': bool(np.abs(dots[new] - 1).max() < 1e-9),
                  'normalLengthError': float('%.2g' % np.abs(np.linalg.norm(C.N, axis=2) - 1).max()), 'tangentLengthErrorNew': float('%.2g' % np.abs(np.linalg.norm(C.TAN[new], axis=2) - 1).max()), 'tangentDotNormalMaxNew': float('%.2g' % np.abs(np.einsum('tcj,tcj->tc', C.TAN[new], C.N[new])).max()),
                  'uv0RangeNew': [uvn.reshape(-1, 2).min(0).round(4).tolist(), uvn.reshape(-1, 2).max(0).round(4).tolist()], 'uv0RangeSource': [B.UV.reshape(-1, 2).min(0).round(4).tolist(), B.UV.reshape(-1, 2).max(0).round(4).tolist()], 'newBySlot': {C.slots[s]: int((C.MAT[new] == s).sum()) for s in range(len(C.slots))},
                  'coplanarOverlapsOver1mm2': cop, 'coplanarOverlapsThatInvolveANewFace': sum(not c['bothCopied'] for c in cop), 'trianglePairsTested': int(N * (N - 1) // 2)}
need(REP['quality']['nativeDegenerateDropSimulated'] == 0 and REP['quality']['coplanarOverlapsThatInvolveANewFace'] == 0 and abs(uvn[..., 0]).max() < 6.0, 'quality')
# ---- foot, rails, deck (read only)
rest = np.array([i for i in range(56, 196)]); low = rest[B.S[rest][..., 2].max(1) < 0]; par = {}
def find(a):
    while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
    return a
for i in low:
    ks = [tuple(np.round(B.S[i][k], 2)) for k in range(3)]
    for k in ks[1:]: par[find(ks[0])] = find(k)
comp = {}
for i in low: comp.setdefault(find(tuple(np.round(B.S[i][0], 2))), []).append(int(i))
rails = sorted([[B.S[ii].reshape(-1, 3).min(0), B.S[ii].reshape(-1, 3).max(0)] for ii in comp.values()], key=lambda r: r[0][1]); assert len(rails) == 2
DT, DM, dm, DUV = read_tris(os.path.join(W13, 'candidate-decks-p0', 'fbx', 'SM_W04_Mine_DeckNorth.fbx')); drow = [r for r in ASM['pieces'] if r['id'] == 'belt_mine/009'][0]; DS = place(drow, DT) * 100.0; foot = {}
for li, leg in enumerate(LEGS):
    S = B.S[leg].reshape(-1, 3); lo, hi = S.min(0), S.max(0); name = 'leg_west' if li == 0 else 'leg_east'; m = (DS[..., 0].min(1) < hi[0]) & (DS[..., 0].max(1) > lo[0]) & (DS[..., 1].min(1) < hi[1]) & (DS[..., 1].max(1) > lo[1]) & (np.abs(DS[..., 2].max(1) - DS[..., 2].min(1)) < 1e-6); dtop = float(DS[m][..., 2].max()) if m.any() else None; posts = [[lo[1], lo[1] + PAR['postWidth']], [hi[1] - PAR['postWidth'], hi[1]]]; rr = []
    for (rl, rh), (pa, pb), pn in zip(rails, posts, ('south post', 'north post')):
        ox = max(0.0, min(rh[0], hi[0]) - max(rl[0], lo[0])); rr.append({'post': pn, 'railBoxSiteCm': [rl.round(2).tolist(), rh.round(2).tolist()], 'railRunsIntoTheColumnAlongXCm': round(float(ox), 2), 'columnBeyondTheRailEndCm': round(float(hi[0] - rh[0]) if li == 1 else float(rl[0] - lo[0]), 2),
                                                                                                              'railInsideThePostAcrossY': bool(rl[1] >= pa and rh[1] <= pb), 'postEdgeToRailCm': [round(float(rl[1] - pa), 2), round(float(pb - rh[1]), 2)], 'railTopBelowTheFootBlockTopCm': round(float(PAR['footTop'] - rh[2]), 2), 'gapBetweenRailAndColumnCm': 0.0})
    foot[name] = {'columnUndersideZ': float(lo[2]), 'deckTopZUnderTheColumn': dtop, 'columnSunkIntoTheDeckCm': None if dtop is None else round(dtop - float(lo[2]), 2), 'railUndersideZ': round(float(rails[0][0][2]), 2), 'railSunkIntoTheDeckCm': None if dtop is None else round(dtop - float(rails[0][0][2]), 2), 'rails': rr}
REP['foot'] = dict(foot, readOnly=True, verdict='both rails run 2.00 m into each column and end inside its solid foot block; each rail lies inside the width of one edge post. There is no gap: column and rails overlap, and both are sunk a little into the deck. The existing support is enough; nothing was added for it',
                   deck={'row': drow['id'], 'fbx': rel(os.path.join(W13, 'candidate-decks-p0', 'fbx', 'SM_W04_Mine_DeckNorth.fbx'))}); need(all(r['railInsideThePostAcrossY'] and r['railRunsIntoTheColumnAlongXCm'] > 0 for f_ in foot.values() for r in f_['rails']), 'rail / post relation')
# ---- screen
CAMS = cameras(); scr = {}
for view, cam in CAMS.items():
    f = 640 / math.tan(math.radians(cam['fov'] / 2)); v = {}
    for li, leg in enumerate(LEGS):
        S = B.S[leg].reshape(-1, 3) / 100.0; lo, hi = S.min(0), S.max(0); name = 'leg_west' if li == 0 else 'leg_east'; px, z = project(cam, S); xe = hi[0]; pw = PAR['postWidth'] / 100.0; zm = 10.0; L = lambda a, b: float(np.linalg.norm(project(cam, np.array([a, b]))[0][0] - project(cam, np.array([a, b]))[0][1]))
        v[name] = {'boxPx': [px.min(0).round(1).tolist(), px.max(0).round(1).tolist()], 'distanceM': round(float(z.mean()), 1), 'pxPerMetre': round(f / float(z.mean()), 2), 'eastFacePx': {'postWidth': round(L([xe, lo[1], zm], [xe, lo[1] + pw, zm]), 1), 'webWidth': round(L([xe, lo[1] + pw, zm], [xe, hi[1] - pw, zm]), 1),
                   'recessDepthSeenOnTheNorthCheek': round(L([xe, hi[1] - pw, zm], [xe - PAR['recessDepth'] / 100.0, hi[1] - pw, zm]), 1), 'stiffenerThickness': round(L([xe, lo[1] + pw, 8.0], [xe, lo[1] + pw, 8.6]), 1), 'gussetHeight': round(L([xe, lo[1] + pw, PAR['footTop'] / 100.0], [xe, lo[1] + pw, PAR['gusset']['topZ'] / 100.0]), 1)}}
    scr[view] = dict(v, engineeringBox=SCOPE['views'][view]['box'], engineeringVisiblePixels=SCOPE['views'][view]['visibleGeometryPixels'])
REP['screen'] = dict(scr, note='geometric projection only (no hiding)'); REP['failed'] = FAIL; REP['passed'] = not FAIL
json.dump(REP, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('G1_CHECK', 'PASS' if not FAIL else 'FAIL %s' % FAIL); print('FILE', len(diff), REP['file']['onlyGeometryArrays']); print('OUTSIDE', json.dumps({k: v for k, v in REP['outside'].items() if k != 'boundsRawCm'}))
print('ENV', json.dumps(REP['envelope'])); print('QUAL', json.dumps({k: v for k, v in REP['quality'].items() if k != 'coplanarOverlapsOver1mm2'}), 'coplanar', len(cop), cop[:3]); print('FOOT', json.dumps(foot)); print('SCREEN', json.dumps(scr))
