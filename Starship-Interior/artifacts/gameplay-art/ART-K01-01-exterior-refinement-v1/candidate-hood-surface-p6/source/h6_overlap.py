# ART-K01-01 hood surface (Claude, MAIN588) backup, read only: exact classification of the suspected overlap between part_02460 / part_02461 and part_02464 that the
# MAIN587 stop report saw as 365 changed first-hit pixels. Source triangles only (batch FBX, ship cm); no render, no mesh edit.
# For every triangle pair whose boxes come within 0.5 cm:
#   coplanar overlap  - planes equal (normals parallel within 0.5 deg, plane distance < 0.02 cm) and the two triangles overlap in that plane by more than 0.05 cm2;
#   ordered layers    - parallel, 0.02 cm <= plane distance <= 0.5 cm, and they overlap in projection by more than 0.05 cm2 (one lies just above the other);
#   intersection      - not parallel and the triangles cut through each other along more than 0.1 cm.
# Normal-view visibility = pixels of the ordinary approach pose whose first hit is one of the faces involved (id map of h6_scene.py, geometry only).
# Usage: python h6_overlap.py <ids npz> <ids names json> <out json>
import sys, os, json, hashlib, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k1_fbx
IDS, IDN, OUT = sys.argv[1:4]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-hood-surface-main588.json'); CT = jl(CONP); MAN = jl(os.path.join(LAB, 'SourceData', 'import-manifest.json')); PARTS = {p['id']: p for p in MAN['parts']}; MATN = {m['id']: m['name'] for m in MAN['materials']}
A_IDS, B_ID = ['part_02460', 'part_02461'], 'part_02464'; SRC = {os.path.basename(s['path']): s for s in CT['sources']}
def load(pid):
    fb = PARTS[pid]['fbx']; assert sha(SRC[fb]['path']) == SRC[fb]['sha256']; mm = k1_fbx.batch_models(SRC[fb]['path'], {pid})[pid]; assert np.all(mm['sizes'] == 3)
    V = mm['V'] * np.array([100.0, -100.0, 100.0]) + np.array(PARTS[pid]['origin']); T = V[mm['corners']].reshape(-1, 3, 3); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ar = 0.5 * np.linalg.norm(n, axis=1)
    cn = (mm['N'].reshape(-1, 3, 3) * np.array([1, -1, 1])).mean(1); n = np.where((np.einsum('ij,ij->i', n, cn) < 0)[:, None], -n, n); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return {'T': T, 'n': n, 'area': ar, 'mat': mm['mat'], 'slots': mm['slots']}
M = {p: load(p) for p in A_IDS + [B_ID]}
def clip_area(P, Q):                                                                     # area of the intersection of two 2D triangles (Sutherland-Hodgman)
    def ccw(t): return t if (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[1, 1] - t[0, 1]) * (t[2, 0] - t[0, 0]) > 0 else t[::-1]
    poly = [tuple(p) for p in ccw(P)]; Q = ccw(Q)
    for i in range(3):
        a, b = Q[i], Q[(i + 1) % 3]; side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]); out = []
        for j in range(len(poly)):
            p, q = poly[j], poly[(j + 1) % len(poly)]; sp, sq = side(p), side(q)
            if sp >= 0: out.append(p)
            if (sp >= 0) != (sq >= 0): t = sp / (sp - sq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        poly = out
        if len(poly) < 3: return 0.0
    x = np.array(poly); return 0.5 * abs(float(np.dot(x[:, 0], np.roll(x[:, 1], -1)) - np.dot(x[:, 1], np.roll(x[:, 0], -1))))
def cut_len(Ta, na, Tb, nb):                                                             # length of the segment where two non-parallel triangles cut each other
    def interval(T, n0, d0, line_d, line_p):
        s = (T - line_p) @ line_d; dist = T @ n0 - d0; pts = []
        for i in range(3):
            j = (i + 1) % 3
            if (dist[i] > 0) != (dist[j] > 0): t = dist[i] / (dist[i] - dist[j]); pts.append(s[i] + t * (s[j] - s[i]))
        return (min(pts), max(pts)) if len(pts) == 2 else None
    ld = np.cross(na, nb); L = np.linalg.norm(ld)
    if L < 1e-9: return 0.0
    ld /= L; da, db = float(na @ Ta[0]), float(nb @ Tb[0]); lp = np.linalg.lstsq(np.stack([na, nb, ld]), np.array([da, db, 0.0]), rcond=None)[0]
    ia = interval(Ta, nb, db, ld, lp); ib = interval(Tb, na, da, ld, lp)
    if ia is None or ib is None: return 0.0
    return max(0.0, min(ia[1], ib[1]) - max(ia[0], ib[0]))
COS = math.cos(math.radians(0.5)); rows = []; B = M[B_ID]; blo, bhi = B['T'].min(1), B['T'].max(1)
for a in A_IDS:
    A = M[a]; alo, ahi = A['T'].min(1), A['T'].max(1)
    for i in range(len(A['T'])):
        near = np.where(np.all(alo[i] - 0.5 <= bhi, 1) & np.all(ahi[i] + 0.5 >= blo, 1))[0]
        for j in near:
            Ta, Tb, na, nb = A['T'][i], B['T'][j], A['n'][i], B['n'][j]; dot = float(na @ nb)
            if abs(dot) > COS:
                dist = float(np.mean((Tb - Ta[0]) @ na)); u = Ta[1] - Ta[0]; u /= np.linalg.norm(u); v = np.cross(na, u); ov = clip_area(np.stack([(Ta - Ta[0]) @ u, (Ta - Ta[0]) @ v], 1), np.stack([(Tb - Ta[0]) @ u, (Tb - Ta[0]) @ v], 1))
                if ov > 0.05 and abs(dist) <= 0.5: rows.append({'a': a, 'faceA': int(i), 'faceB': int(j), 'relation': 'coplanar overlap' if abs(dist) < 0.02 else 'ordered layers', 'planeDistanceCm': round(dist, 4), 'overlapCm2': round(ov, 2), 'facing': 'same' if dot > 0 else 'opposite'})
            else:
                cl = cut_len(Ta, na, Tb, nb)
                if cl > 0.1: rows.append({'a': a, 'faceA': int(i), 'faceB': int(j), 'relation': 'intersection', 'cutLengthCm': round(cl, 2), 'angleDeg': round(math.degrees(math.acos(max(-1.0, min(1.0, dot)))), 1)})
Z = np.load(IDS); NAMES = json.load(open(IDN)); PA, FA = Z['part'], Z['face']
def vis(pid, faces):
    if pid not in NAMES or not faces: return 0
    return int(((PA == NAMES.index(pid)) & np.isin(FA, sorted(faces))).sum())
summ = {}
for a in A_IDS:
    for relation in ('coplanar overlap', 'ordered layers', 'intersection'):
        rs = [r for r in rows if r['a'] == a and r['relation'] == relation]
        if not rs: continue
        fa = sorted({r['faceA'] for r in rs}); fb = sorted({r['faceB'] for r in rs})
        e = {'pairs': len(rs), 'facesA': fa, 'facesB': fb, 'slotsA': sorted({MATN[M[a]['slots'][M[a]['mat'][f]]] for f in fa}), 'slotsB': sorted({MATN[B['slots'][B['mat'][f]]] for f in fb}), 'visiblePixels720': {a: vis(a, fa), B_ID: vis(B_ID, fb)}}
        if relation != 'intersection': e['overlapCm2'] = round(sum(r['overlapCm2'] for r in rs), 1); e['planeDistanceCmRange'] = [min(r['planeDistanceCm'] for r in rs), max(r['planeDistanceCm'] for r in rs)]; e['facing'] = sorted({r['facing'] for r in rs})
        else: e['cutLengthCm'] = round(sum(r['cutLengthCm'] for r in rs), 1)
        summ['%s x %s: %s' % (a, B_ID, relation)] = e
tot = {k: sum(1 for r in rows if r['relation'] == k) for k in ('coplanar overlap', 'ordered layers', 'intersection')}; copl_vis = sum(v['visiblePixels720'][k.split(' x ')[0]] + v['visiblePixels720'][B_ID] for k, v in summ.items() if k.endswith('coplanar overlap'))
OUTJ = {'schema': 'h6-overlap/1', 'task': 'MAIN588 backup (read-only)', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'scope': 'part_02460 / part_02461 against part_02464 only',
        'parts': {p: {'component': PARTS[p].get('name'), 'fbx': PARTS[p]['fbx'], 'triangles': int(len(M[p]['T'])), 'slots': [MATN[s] for s in M[p]['slots']], 'visiblePixels720': int((PA == NAMES.index(p)).sum()) if p in NAMES else 0} for p in A_IDS + [B_ID]},
        'method': 'source triangles in ship cm; pair tests as in the header of h6_overlap.py (thresholds: 0.5 deg, 0.02 cm coplanar, 0.5 cm layer, 0.05 cm2 overlap, 0.1 cm cut); visibility from the per-pixel first-hit id map at the ordinary approach pose (geometry only, no image render)',
        'totals': tot, 'summary': summ, 'pairs': sorted(rows, key=lambda r: -(r.get('overlapCm2', 0) + r.get('cutLengthCm', 0)))[:60], 'pairsListed': min(60, len(rows)), 'pairsTotal': len(rows),
        'mainObservation587': 'the MAIN587 stop report saw 365 pixels whose first hit moved between part_02460 / part_02461 and part_02464 when the object order of the CPU scene changed',
        'reading': None, 'runtimeFlicker': 'unproven', 'limits': ['source geometry only: the client depth buffer, draw order and any depth bias are not examined', 'one ordinary pose for the visibility counts'], 'flags': {'newResources': False, 'imageRendered': False, 'meshChanged': False}}
same = sum(1 for r in rows if r['relation'] == 'coplanar overlap' and r['facing'] == 'same'); opp = tot['coplanar overlap'] - same; TWO = {m['name']: bool(m.get('twoSided')) for m in MAN['materials'] if m['name'] in ('HullPaint', 'HullGraphite')}
OUTJ['coplanarFacing'] = {'sameFacingPairs': same, 'oppositeFacingPairs': opp, 'manifestTwoSided': TWO}
if tot['coplanar overlap'] and not same:
    OUTJ['reading'] = ('Exactly coplanar, overlapping faces exist in the source: %d pairs, %d visible pixels at the normal pose on the faces involved. In every pair the two faces look in OPPOSITE directions (back to back, plane distance 0), and both materials are single-sided in the manifest (%s). '
                       'A ray cast ignores facing and hits both at the same depth, which explains the changed first hit in the MAIN587 CPU id maps. With back-face culling only one face of a pair is drawn from any viewpoint, so the source gives no evidence of flicker; the client was not tested: unproven. '
                       'The %d intersections (%0.0f cm of cut in total) are short and almost hidden at the normal pose.') % (tot['coplanar overlap'], copl_vis, TWO, tot['intersection'], sum(r.get('cutLengthCm', 0) for r in rows))
elif tot['coplanar overlap']:
    OUTJ['reading'] = 'Exactly coplanar, overlapping faces exist in the source (%d pairs, of which %d look the same way; %d visible pixels at the normal pose belong to faces involved). Same-facing coplanar faces can fight for depth in a rasteriser; whether the client shows it was not tested: unproven.' % (tot['coplanar overlap'], same, copl_vis)
elif tot['ordered layers'] or tot['intersection']:
    OUTJ['reading'] = 'No exactly coplanar overlap; %d ordered-layer pairs and %d intersections exist (see summary). Runtime flicker is unproven.' % (tot['ordered layers'], tot['intersection'])
else: OUTJ['reading'] = 'No coplanar overlap, close layer or intersection found between these parts with the stated thresholds; the changed first hit is not explained by the source geometry. Unproven.'
os.makedirs(os.path.dirname(OUT), exist_ok=True); json.dump(OUTJ, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('H6_OVERLAP', tot); print(json.dumps({k: {x: v[x] for x in v if x not in ('facesA', 'facesB')} | {'nA': len(v['facesA']), 'nB': len(v['facesB'])} for k, v in summ.items()}, ensure_ascii=False)); print(OUTJ['reading']); print(json.dumps(OUTJ['parts'], ensure_ascii=False))
