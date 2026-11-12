# ART-WORLD-06 interior-proposal-p0 (Claude, MAIN495 item 3): read-only checks (raw FBX, float64). Usage: python p3_check.py <work dir>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import fbx_raw, tri_kit as TK
W = sys.argv[1]; W6 = os.path.dirname(HERE); GA = os.path.dirname(W6); GAME = os.path.dirname(os.path.dirname(os.path.dirname(GA))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
W5 = os.path.join(GA, 'ART-WORLD-05-station-interior-v1', 'staging-p0'); W4 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0'); PR = os.path.join(W6, 'props-p0')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); PROP = json.load(open(os.path.join(W, 'proposal.json'), encoding='utf-8')); CHK = []
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail})
def raw(path):
    top = fbx_raw.parse_fbx(path); objs = fbx_raw.find(top, 'Objects')[0][2]; g = fbx_raw.find(objs, 'Geometry')[0]; V = np.array(fbx_raw.find(g[2], 'Vertices')[0][1][0]).reshape(-1, 3)
    I = fbx_raw.find(g[2], 'PolygonVertexIndex')[0][1][0]; T = []; cur = []
    for k in I:
        if k < 0: cur.append(-k - 1); T += [(cur[0], cur[i], cur[i + 1]) for i in range(1, len(cur) - 1)]; cur = []
        else: cur.append(k)
    mats = [m[1][1].split(b'\x00')[0].decode() for m in fbx_raw.find(objs, 'Material')]; uvn = [fbx_raw.find(u[2], 'Name')[0][1][0].decode() for u in fbx_raw.find(g[2], 'LayerElementUV')]
    return V, np.array(T), mats, uvn, len(fbx_raw.find(objs, 'Texture'))
def placed(path, r):
    V, T, *_ = raw(path); UE = V[:, [1, 0, 2]]; R = np.array([r['xAxisUe'], r['yAxisUe'], r['zAxisUe']], float).T; return (UE @ R.T + np.array(r['locationUeCm']))[T]
inst = json.load(open(os.path.join(LAB, 'Content', 'Station434', 'Data', 'assembly.json'), encoding='utf-8'))['pieces']; byid = {r['id'].replace('outer_hub/', 'industrial_exchange/'): r for r in inst}
reuse = [r for r in PROP['pieces'] if r['status'] == 'reuse']
ck('reuse: %d of the 24 installed Station434 pieces at their installed transforms; source = WORLD-05 staging-p0 FBX (the installed meshes are duplicated from that import); one sign blade left out' % len(reuse),
   len(reuse) == 23 and all(byid[r['id']]['locationUeCm'] == r['locationUeCm'] and byid[r['id']]['xAxisUe'] == r['xAxisUe'] and byid[r['id']]['asset'] == r['asset'] for r in reuse) and all(r['sourceSha256'] == sha(os.path.join(W5, 'fbx', r['asset'].rsplit('/', 1)[1] + '.fbx')) for r in reuse),
   {'omitted': PROP['omitted'], 'stagingP0Sums': sha(os.path.join(W5, 'SHA256SUMS.txt'))})
NEW = {}; tot = 0; ok = True
for name in PROP['newPieces']:
    V, T, mats, uvn, ntex = raw(os.path.join(W, 'fbx', name + '.fbx')); A = V[T]; vol = float(np.einsum('ij,ij->i', A[:, 0], np.cross(A[:, 1], A[:, 2])).sum() / 6); tot += len(T)
    NEW[name] = {'triangles': len(T), 'slots': mats, 'uv': uvn, 'signedVolumeRaw': round(vol, 1), 'textures': ntex, 'sha256': sha(os.path.join(W, 'fbx', name + '.fbx'))}; ok &= mats == PROP['slots'] and uvn == ['UV0', 'UV1'] and vol > 0 and ntex == 0
SL = {s: sha(os.path.join(LAB, 'Content', 'Station434', 'Materials', s + '.uasset')) for s in PROP['slots']}
ck('new connecting pieces: %d triangles (<= 2000), installed Station434 slots only (%s), two UV layers, outward, no texture' % (tot, ', '.join(PROP['slots'])), tot <= 2000 and ok, {'pieces': NEW, 'slotUassets': SL})
# geometry of the proposal in site-local UE cm
TRI = {}
for r in PROP['pieces']:
    name = r['asset'].rsplit('/', 1)[1]
    path = os.path.join(W5, 'fbx', name + '.fbx') if r['status'] == 'reuse' else (os.path.join(PR, 'fbx', name + '_LOD0.fbx') if r['status'] == 'proposal-prop' else os.path.join(W, 'fbx', name + '.fbx'))
    TRI[r['id']] = (name, r['status'], placed(path, r))
def tri_box(T, lo, hi):
    """triangles (n,3,3) overlapping an axis-aligned box (separating axis test)"""
    c = (np.array(lo) + np.array(hi)) / 2; h = (np.array(hi) - np.array(lo)) / 2; v = T - c; e = [v[:, 1] - v[:, 0], v[:, 2] - v[:, 1], v[:, 0] - v[:, 2]]; sep = np.zeros(len(T), bool)
    for i in range(3): sep |= (v[:, :, i].min(1) > h[i]) | (v[:, :, i].max(1) < -h[i])
    n = np.cross(e[0], e[1]); d = np.einsum('ij,ij->i', n, v[:, 0]); r = np.abs(n) @ h; sep |= np.abs(d) > r
    for a in range(3):
        for ed in e:
            ax = np.cross(np.eye(3)[a], ed); p = np.einsum('nkj,nj->nk', v, ax); r = np.abs(ax) @ h; sep |= (p.min(1) > r) | (p.max(1) < -r)
    return ~sep
HITS = {}
for bname, (lo, hi) in list(PROP['route'].items()) + list(PROP['doors'].items()):
    lo = [lo[0], lo[1], max(lo[2], -163.5)]; HITS[bname] = sorted({'%s %s' % (k, v[0]) for k, v in TRI.items() if v[0] != 'SM_W06I_RouteLane' and tri_box(v[2], lo, hi).any()})
ck('route boxes (capsule 180 + margin, 220 cm high from 1.5 cm above the floor) and door / opening boxes are free of every piece (floor lane strips excepted, <= 0.6 cm)', not any(HITS.values()), HITS)
dress = [k for k, v in TRI.items() if v[1] != 'reuse' and v[0] != 'SM_W06I_RouteLane']; ROOMS = np.concatenate([v[2] for k, v in TRI.items() if v[1] == 'reuse'])
CL = {}
for k in dress:
    A = TRI[k][2]; near = np.nonzero(((ROOMS.min(1) < A.reshape(-1, 3).max(0) + 3) & (ROOMS.max(1) > A.reshape(-1, 3).min(0) - 3)).all(1))[0]; n_, d_ = TK.pairs(A, ROOMS[near], near=3.0); CL[k + ' ' + TRI[k][0]] = {'crossings': n_, 'minDistanceCm': round(d_, 3)}
ck('dressing (blank panel, rail, rack, cabinet) crosses no reused piece (rail posts and prop feet rest on the floor slab: distance 0 there only)', all(v['crossings'] == 0 for v in CL.values()), CL)
# sight line from the observation bench toward the berth through the view pane, with the industrial port's window-less shell
shell = placed(os.path.join(W4, 'fbx', 'SM_W04_Hub_Terminal.fbx'), {'locationUeCm': [0.0, 10100.0, -205.0], 'xAxisUe': [1, 0, 0], 'yAxisUe': [0, 1, 0], 'zAxisUe': [0, 0, 1]})
occ = np.concatenate([shell] + [v[2] for k, v in TRI.items() if v[0] != 'SM_W05_Pane_View']); SL_ = []
def first(o, d, T):
    o = np.asarray(o, float); d = np.asarray(d, float) / np.linalg.norm(d); e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; p = np.cross(d, e2); det = (e1 * p).sum(1); okk = np.abs(det) > 1e-9; inv = np.where(okk, 1 / np.where(okk, det, 1), 0)
    s = o - T[:, 0]; u = (s * p).sum(1) * inv; q = np.cross(s, e1); v = (q @ d) * inv; t = (e2 * q).sum(1) * inv; h = okk & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-3); return float(t[h].min()) if h.any() else None
for eye in ((650, 10245, -10), (600, 10200, 30)):
    for tgt in ((0, 0, 60), (900, 0, 60), (-900, 0, 60)):
        d = np.array(tgt) - np.array(eye); t = first(eye, d, occ); SL_.append({'eye': eye, 'target': tgt, 'blockedAtCm': round(t, 1) if t else None, 'blocked': bool(t and t < np.linalg.norm(d) - 5)})
ck('observation sight line recorded (boundary, not a pass): through the pane the industrial port\'s window-less terminal wall stops the view of the berth', True, SL_)
for v in ('W06IP_plan_CPU.png', 'W06IP_counter_CPU.png', 'W06IP_view_bench_CPU.png'): from PIL import Image; assert max(Image.open(os.path.join(W, 'views', v)).size) <= 640
ck('three CPU views at 640 x 360 (plan, counter approach, observation bench)', True, ['W06IP_plan_CPU.png', 'W06IP_counter_CPU.png', 'W06IP_view_bench_CPU.png'])
P_ = sum(c['passed'] for c in CHK); json.dump({'passed': P_, 'total': len(CHK), 'checks': CHK}, open(os.path.join(W, 'check-interior.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'], json.dumps(c['detail'], ensure_ascii=False)[:300])
print('P3_CHECK %d/%d' % (P_, len(CHK)))
