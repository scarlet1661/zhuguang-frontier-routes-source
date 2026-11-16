# ART-K01-01 MAIN577 large panels - backup (Claude, read-only): joint table between the p2 candidate panel and the existing trim / seam backing / RCS mounts /
# cockpit frame. Reuses the same build data (candidate FBX, recessed faces) and the original neighbours from the manifest batch FBX; no mesh, no render.
# Per neighbour within the domain box + 40 cm: batch FBX and SHA, closest points source domain <-> part and candidate domain <-> part (ship cm), gap or contact kept,
# and whether the candidate opens a new gap (a part touching an area that is now recessed) or a new intersection. Missing categories are listed as gaps in evidence.
# Usage: python l2_joints.py <build dir> <out json>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K; import k1_fbx
BD, OUTJ = sys.argv[1:3]
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-large-panels-main577.json'); CT = jl(CONP); MAIN = CT['main']
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-backup-p0')); import b4_gaps as G
sys.path.insert(0, os.path.join(LAB, 'Tools', 'Surface577')); import mesh_distance as MD
REP = jl(os.path.join(BD, 'build-report.json')); assert REP['contract']['sha256'] == sha(CONP)
MAN = jl(os.path.join(LAB, 'SourceData', 'import-manifest.json')); PART = [p for p in MAN['parts'] if p['id'] == 'part_02484'][0]; ORG = np.array(PART['origin'], float); SC = np.array([100.0, -100.0, 100.0])
def load(path):
    g = [x for x in [n for n in K.read(path)['top'] if n.name == 'Objects'][0].kids if x.name == 'Geometry'][0]; a = lambda nd: K.value(nd.props[0])
    V = a(g.one('Vertices')).reshape(-1, 3); P = a(g.one('PolygonVertexIndex')); C = P.copy(); C[2::3] = -C[2::3] - 1; return (V[C] * SC + ORG).reshape(-1, 3, 3)
SRC = load(MAIN['mesh']['path']); CAND = load(os.path.join(BD, REP['mesh']['fbx'])); assert sha(os.path.join(BD, REP['mesh']['fbx'])) == REP['mesh']['sha256']
DOM = sorted(MAIN['sourceTriangles']); CM = jl(os.path.join(BD, 'change-map.json')); chg = {c['sourceTriangle'] for c in CM['changed']}
RZ = np.load(os.path.join(BD, 'recess.npz')); AFF = RZ['affected']; srcd = SRC[DOM]
# candidate domain = every replacement triangle (change map) + the untouched domain triangles (identical to the source)
CD = np.concatenate([CAND[[r['candidateTriangle'] for c in CM['changed'] for r in c['replacedBy']]], SRC[[f for f in DOM if f not in chg]]])
lo, hi = srcd.reshape(-1, 3).min(0) - 40, srcd.reshape(-1, 3).max(0) + 40
nb = [p for p in MAN['parts'] if p['id'] != 'part_02484' and np.all(np.array(p['boundsMin']) <= hi) and np.all(np.array(p['boundsMax']) >= lo)]
byb = {}
for p in nb: byb.setdefault(p['fbx'], []).append(p)
CAT = {'trim': ('Belt', 'Trim', 'Rail', 'Cap'), 'seamBacking': ('JointBacking', 'Seam', 'backing'), 'rcsMount': ('RCS',), 'cockpitFrame': ('Cockpit', 'Canopy', 'Frame', 'Window', 'Glass')}
rows = []
for fb, ps in byb.items():
    fp = os.path.join(LAB, 'SourceData', 'FBX', fb); mm = k1_fbx.batch_models(fp, {p['id'] for p in ps}); hsh = sha(fp)
    for p in ps:
        m = mm[p['id']]; Tn = m['V'][m['corners'][k1_fbx.triangles(m)]] * SC + np.array(p['origin']); sel = np.all(Tn.min(1) <= hi, 1) & np.all(Tn.max(1) >= lo, 1)
        if not sel.any(): continue
        Tn = Tn[sel]; ds = MD.mesh_dist(srcd, Tn, G.tri_dist); dc = MD.mesh_dist(CD, Tn, G.tri_dist); dr = MD.mesh_dist(AFF, Tn, G.tri_dist)
        cats = [c for c, keys in CAT.items() if any(k.lower() in p['name'].lower() for k in keys)]
        state = 'contact kept' if ds[0] == 0 and dc[0] == 0 else ('gap kept' if abs(ds[0] - dc[0]) < 1e-6 else ('gap changed (recess side)' if dc[0] > 0 else 'NEW CONTACT'))
        rows.append({'part': p['id'], 'name': p['name'], 'categories': cats, 'batchFbx': {'path': rel(fp), 'sha256': hsh}, 'sourceMinCm': round(ds[0], 3), 'sourcePointPanelCm': np.round(ds[3], 1).tolist(), 'sourcePointPartCm': np.round(ds[4], 1).tolist(),
                     'candidateMinCm': round(dc[0], 3), 'candidatePointPanelCm': np.round(dc[3], 1).tolist(), 'toRecessedAreaCm': round(dr[0], 3), 'state': state,
                     'newGap': bool(dr[0] < 1.0), 'newIntersection': bool(dc[0] == 0 and ds[0] > 0)})
rows.sort(key=lambda r: r['sourceMinCm'])
missing = [c for c in CAT if not any(c in r['categories'] for r in rows)]
issues = [r for r in rows if r['newGap'] or r['newIntersection']]
OUT = {'schema': 'l2-joints/1', 'task': 'MAIN577 large panels backup (read-only)', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'candidate': {'fbx': REP['mesh']['sha256'], 'source': MAIN['mesh']['sha256']},
       'rule': 'exact triangle distances (Tools/Surface577/mesh_distance + b4_gaps.tri_dist) between the source domain / candidate domain / recessed source area and each original part; parts from the manifest batch FBX',
       'rows': rows, 'categoriesMissing': missing, 'issues': issues, 'decision': 'no new gap or intersection in range' if not issues else 'STOP: listed issues need perimeter / neighbour scope',
       'limits': 'original part geometry only (no native import); perimeter and every shared vertex are unchanged by construction, so perimeter contacts keep their exact source points'}
json.dump(OUT, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for r in rows: print(r['name'][:28].ljust(28), r['categories'], r['sourceMinCm'], r['candidateMinCm'], r['toRecessedAreaCm'], r['state'])
print('missing', missing, 'issues', len(issues))
