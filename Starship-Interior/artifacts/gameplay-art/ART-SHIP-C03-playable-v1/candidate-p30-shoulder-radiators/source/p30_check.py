# ART-SHIP-C03 candidate-p30-shoulder-radiators (Claude, MAIN751): checks on the written hull FBX (read back from disk, raw float64).
#  1 scope        every face outside radiator_* / louvre_* equals the source face (position, normal, UV0, UV1, slot) in the same order
#  2 slots        slot list unchanged; new radiator_* faces on mat_0000, louvre_* faces on mat_0003 (as the originals)
#  3 envelope     every new vertex inside the original footprint: X -1020..-180, 0 <= d <= band width, -2 <= h <= 9 (frame of the original slabs)
#  4 shells       rails / end rails / tray / cross-members / blades are closed 2-manifold shells with positive volume (outward winding in UE);
#                 seats are open only where they sit inside the rail (d < rail width) or the tray (h < tray top)
#  5 t-junctions  no vertex of a piece lies inside an edge of the same piece
#  6 coplanar     exact in-plane clipping of every triangle pair that involves a new face (new-new and new-old): overlap <= 1 mm2
#  7 degenerate   min |cross|^2 of every new triangle > 1e-8 cm4 (UE import drop rule), flat normals unit and equal to the geometric normal
#  8 uv0          every new corner samples its swatch colour in BC / ORM (<= 3 levels) and the flat normal texel
#  9 neighbours   the new assembly boxes do not reach any piece other than the hull skin
# 10 mirror       (both sides) port and starboard assemblies mirror each other in Y
# Usage: python p30_check.py <work dir>
import sys, os, json, hashlib, collections
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import k6_fbxio as K
WORK = sys.argv[1]; SHIP = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-C03-playable-v1'
jl = lambda p: json.load(open(p, encoding='utf-8')); PM = jl(os.path.join(WORK, 'data', 'part-map.json')); UE = lambda a: np.asarray(a, float) * [1, -1, 1]
SRC = os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx'); DST = os.path.join(WORK, 'fbx', 'SM_C03_Hull.fbx'); assert hashlib.sha256(open(DST, 'rb').read()).hexdigest() == PM['fbx']['sha256']
def uvl(g, nm): return [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == nm][0]
def load(path):
    doc = K.read(path); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; st = np.r_[0, ends[:-1] + 1]
    ln = g.one('LayerElementNormal'); NC = K.value(ln.one('Normals').props[0]).reshape(-1, 3)[K.value(ln.one('NormalsIndex').props[0])]; MI = K.value(g.one('LayerElementMaterial').one('Materials').props[0])
    U0, U1 = uvl(g, b'UVMap'), uvl(g, b'UV1'); uv0 = K.value(U0.one('UV').props[0]).reshape(-1, 2)[K.value(U0.one('UVIndex').props[0])]; uv1 = K.value(U1.one('UV').props[0]).reshape(-1, 2)[K.value(U1.one('UVIndex').props[0])]
    top = {n_.name: n_ for n_ in doc['top']}; objs = top['Objects']; mats = {K.value(m.props[0]): K.value(m.props[1]).split(b'\x00')[0].decode() for m in objs.find('Material')}; mid = K.value(objs.find('Model')[0].props[0])
    slots = [mats[K.value(c.props[1])] for c in top['Connections'].find('C') if K.value(c.props[1]) in mats and K.value(c.props[2]) == mid]
    return [(V[cor[a:b + 1]], NC[a:b + 1], uv0[a:b + 1], uv1[a:b + 1], int(MI[f])) for f, (a, b) in enumerate(zip(st, ends))], slots
old, slots0 = load(SRC); new, slots1 = load(DST); FR = jl(os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1', 'reports', 'fbx-report.json'))['pieces']
res = collections.OrderedDict(); info = {}
# 1 scope
removed = set(PM['removedPieces']); pf_old = [None] * len(old)
for p, r in FR.items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): pf_old[f] = p
pf_new = [None] * len(new)
for p, r in PM['pieces'].items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): pf_new[f] = p
assert all(pf_new)
keep_old = [f for f in range(len(old)) if pf_old[f] not in removed]; keep_new = [f for f in range(len(new)) if PM['pieces'][pf_new[f]]['old'] is not None]
ok = len(keep_old) == len(keep_new) and all(pf_old[a] == pf_new[b] and all(np.array_equal(old[a][i], new[b][i]) for i in range(4)) and old[a][4] == new[b][4] for a, b in zip(keep_old, keep_new))
res['scope: faces outside radiator_* / louvre_* value-equal to the source, same order'] = bool(ok); info['keptFaces'] = len(keep_new); info['removedPieces'] = len(removed)
assert all(p.startswith(('radiator_', 'louvre_')) for p in removed) and all(p.startswith(('radiator_', 'louvre_')) for p, r in PM['pieces'].items() if r['old'] is None)
# 2 slots
NEWF = [f for f in range(len(new)) if PM['pieces'][pf_new[f]]['old'] is None]
res['slots: list unchanged, radiator_* on mat_0000, louvre_* on mat_0003'] = bool(slots0 == slots1 and all(slots1[new[f][4]] == ('mat_0003' if pf_new[f].startswith('louvre') else 'mat_0000') for f in NEWF))
# 3 envelope
prm = PM['parameters']; worst = {'x': 0.0, 'd': 0.0, 'h': 0.0}; hmax = -9; hmin = 9
for side, sinfo in PM['sidesInfo'].items():
    k = 1 if side == 'port' else 0; st = sinfo['stations']; xs = [s['x'] for s in st]
    for f in NEWF:
        if int(pf_new[f].split('_')[1]) != k: continue
        for q in UE(new[f][0]):
            i = min(6, max(0, int(np.floor((q[0] - xs[0]) / 120.0 + 1e-9)))); t = (q[0] - xs[i]) / 120.0; a, b = st[i], st[i + 1]
            O0 = (1 - t) * np.array(a['outboard']) + t * np.array(b['outboard']); O1 = (1 - t) * np.array(a['inboard']) + t * np.array(b['inboard']); N = (1 - t) * np.array(a['normal']) + t * np.array(b['normal'])
            Wv = O1 - O0; M = np.c_[Wv[1:], N[1:]]; s, h = np.linalg.solve(M, (q - O0)[1:]); d = s * np.linalg.norm(Wv); Wd = np.linalg.norm(Wv)
            worst['x'] = max(worst['x'], xs[0] - q[0], q[0] - xs[7]); worst['d'] = max(worst['d'], -d, d - Wd); worst['h'] = max(worst['h'], prm['envelope']['h'][0] - h, h - prm['envelope']['h'][1]); hmax = max(hmax, h); hmin = min(hmin, h)
res['envelope: new vertices inside the original footprint and height (X -1020..-180, band width, h -2..9)'] = bool(max(worst.values()) <= 1e-3); info['envelopeWorstExcessCm'] = {k_: round(v, 5) for k_, v in worst.items()}; info['heightRangeCm'] = [round(hmin, 3), round(hmax, 3)]
# 4 shells, 5 t-junctions, 7 degenerate
key = lambda p: tuple(np.round(p, 5)); shells_ok, tj, seats_ok, vol_ok = True, 0, True, True; mincross = 1e9; nrm_dev = 0.0; shell_info = collections.Counter()
by = collections.defaultdict(list)
for f in NEWF: by[pf_new[f]].append(f)
for p, fs in by.items():
    ec = collections.Counter(); verts = {}; vol = 0.0; k = int(p.split('_')[1])
    for f in fs:
        Pq = UE(new[f][0]); n = len(Pq); a = np.zeros(3)
        for i in range(n): ec[tuple(sorted((key(Pq[i]), key(Pq[(i + 1) % n]))))] += 1; verts[key(Pq[i])] = Pq[i]; a += np.cross(Pq[i], Pq[(i + 1) % n])
        gn = -a / np.linalg.norm(a)                                    # UE: stored loop is the mirrored raw loop -> the outward normal is minus the loop sum
        nrm_dev = max(nrm_dev, float(np.abs(UE(new[f][1]) - gn).max()))
        for i in range(1, n - 1): c = np.cross(Pq[i] - Pq[0], Pq[i + 1] - Pq[0]); mincross = min(mincross, float(c @ c)); vol += float(Pq[0] @ np.cross(Pq[i + 1], Pq[i])) / 6.0
    open_edges = [e for e, c in ec.items() if c != 2]
    if 'seat' in p:
        st = PM['sidesInfo']['port' if k == 1 else 'starboard']['stations']; okp = True
        for e in open_edges:
            for q in e:
                q = np.array(q); i = min(6, max(0, int(np.floor((q[0] + 1020) / 120.0 + 1e-9)))); t = (q[0] - st[i]['x']) / 120.0; O0 = (1 - t) * np.array(st[i]['outboard']) + t * np.array(st[i + 1]['outboard']); O1 = (1 - t) * np.array(st[i]['inboard']) + t * np.array(st[i + 1]['inboard']); N = (1 - t) * np.array(st[i]['normal']) + t * np.array(st[i + 1]['normal'])
                Wv = O1 - O0; s, h = np.linalg.solve(np.c_[Wv[1:], N[1:]], (q - O0)[1:]); d = min(s, 1 - s) * np.linalg.norm(Wv)
                okp &= bool(d < prm['rail']['width'] - 0.2 or h < prm['tray']['top'] - 0.2)
        seats_ok &= okp and len(open_edges) > 0; shell_info['openSeats'] += 1
    else:
        shells_ok &= not open_edges and all(c == 2 for c in ec.values()); vol_ok &= vol > 0; shell_info['closedShells'] += 1
    vs = np.array(list(verts.values()))
    for (a_, b_) in ec:
        A, B = np.array(a_), np.array(b_); ab = B - A; L2 = ab @ ab; tt = (vs - A) @ ab / L2; dist = np.linalg.norm(vs - (A + np.outer(tt, ab)), axis=1); tj += int(((tt > 1e-4) & (tt < 1 - 1e-4) & (dist < 1e-4)).sum())
res['shells: rails, end rails, tray, cross-members and blades closed 2-manifold with positive volume'] = bool(shells_ok and vol_ok); res['seats: open only inside the rail or the tray'] = bool(seats_ok)
res['t-junctions: none inside any new piece'] = tj == 0; res['degenerate: min |cross|^2 > 1e-8 cm4 and stored normals = geometric normals'] = bool(mincross > 1e-8 and nrm_dev < 1e-6)
info['shells'] = dict(shell_info); info['minCross2Cm4'] = mincross; info['normalDeviation'] = nrm_dev
# 6 coplanar overlaps for pairs involving a new face
def tris(fs, src):
    T, owner = [], []
    for f in fs:
        Pq = UE(src[f][0])
        for i in range(1, len(Pq) - 1): T.append([Pq[0], Pq[i], Pq[i + 1]]); owner.append(f)
    return np.array(T), np.array(owner)
TN, ON = tris(NEWF, new); TO, OO = tris(keep_new, new)
def planes(T): n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]; return n, (n * T[:, 0]).sum(1)
nN, oN = planes(TN); nO, oO = planes(TO)
def clip(poly, a, b):
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]; sp = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]); sq = (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        if sp >= 0: out.append(p)
        if (sp >= 0) != (sq >= 0): t = sp / (sp - sq); out.append(p + t * (q - p))
    return out
def area(poly): return 0.5 * abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) if len(poly) > 2 else 0.0
def overlap(A, n, Bt):
    u = A[1] - A[0]; u /= np.linalg.norm(u); w = np.cross(n, u); Pp = [np.array([(p - A[0]) @ u, (p - A[0]) @ w]) for p in A]; Q = [np.array([(p - A[0]) @ u, (p - A[0]) @ w]) for p in Bt]
    if (Pp[1][0] - Pp[0][0]) * (Pp[2][1] - Pp[0][1]) - (Pp[1][1] - Pp[0][1]) * (Pp[2][0] - Pp[0][0]) < 0: Pp = Pp[::-1]
    poly = Q[:]
    for i in range(3):
        poly = clip(poly, Pp[i], Pp[(i + 1) % 3])
        if not poly: return 0.0
    return area(poly) * 100.0                                        # mm2
worstc, pairs, where = 0.0, 0, None; bbN = (TN.min(1), TN.max(1)); bbO = (TO.min(1), TO.max(1)); bbmin = np.minimum(bbN[0].min(0), 0);
for i in range(len(TN)):
    for T2, n2, o2, bb, start, own2 in ((TN, nN, oN, bbN, i + 1, ON), (TO, nO, oO, bbO, 0, OO)):
        dots = n2 @ nN[i]; cand = np.where((np.abs(np.abs(dots) - 1) < 1e-6) & (np.abs(np.sign(dots) * o2 - oN[i]) < 1e-3) & (bb[0] <= bbN[1][i] + 1e-6).all(1) & (bb[1] >= bbN[0][i] - 1e-6).all(1))[0]
        for j in cand[cand >= start]:
            if T2 is TN and ON[i] == ON[j]: continue               # the two triangles of one quad
            pairs += 1; a = overlap(TN[i], nN[i], T2[j])
            if a > worstc: worstc = a; where = [pf_new[ON[i]], pf_new[own2[j]]]
res['coplanar: no overlap above 1 mm2 in any triangle pair that involves a new face'] = bool(worstc <= 1.0); info['coplanar'] = {'pairsTested': pairs, 'maxOverlapMm2': round(worstc, 4), 'where': where}
# 8 uv0 swatch sampling
BC = np.asarray(Image.open(os.path.join(SHIP, 'candidate-p20-exterior-finish', 'textures', 'T_C03_Exterior_BC.png')).convert('RGB')).astype(int); ORM = np.asarray(Image.open(os.path.join(SHIP, 'candidate-p20-exterior-finish', 'textures', 'T_C03_Exterior_ORM.png')).convert('RGB')).astype(int)
NRM = np.asarray(Image.open(os.path.join(SHIP, 'candidate-p7-exterior-material', 'textures', 'T_C03_Exterior_N.png')).convert('RGB')).astype(int); dev = 0
for f in NEWF:
    sw = PM['swatches']['metal' if pf_new[f].startswith('louvre') else 'dark']
    for uv in new[f][2]:
        c, r = min(2047, int(uv[0] * 2048)), min(2047, int((1 - uv[1]) * 2048)); dev = max(dev, int(np.abs(BC[r, c] - sw['bcSrgb']).max()), int(np.abs(ORM[r, c] - sw['orm']).max()), int(np.abs(NRM[r, c] - sw['normal']).max()))
res['uv0: every new corner samples its swatch (BC / ORM / normal within 3 levels)'] = dev <= 3; info['uv0MaxLevelDeviation'] = dev
# 9 neighbours: boxes of the new assemblies vs every kept non-skin piece
bx = {}
for f in keep_new:
    p = pf_new[f]
    if p.startswith('hull_shell'): continue
    q = UE(new[f][0]); lo, hi = bx.get(p, (q.min(0), q.max(0))); bx[p] = (np.minimum(lo, q.min(0)), np.maximum(hi, q.max(0)))
hit = []
for side in PM['sidesInfo']:
    k = 1 if side == 'port' else 0; pts = np.concatenate([UE(new[f][0]) for f in NEWF if int(pf_new[f].split('_')[1]) == k]); lo, hi = pts.min(0), pts.max(0)
    hit += [p for p, (a, b) in bx.items() if (a <= hi).all() and (b >= lo).all()]
res['neighbours: the new assemblies reach no piece other than the hull skin'] = not hit; info['neighbourBoxHits'] = hit
# 10 mirror
if len(PM['sidesInfo']) == 2:
    A = np.array(sorted(tuple(np.round(q, 3)) for f in NEWF if pf_new[f].split('_')[1] == '1' for q in UE(new[f][0]))); B = np.array(sorted(tuple(np.round(q * [1, -1, 1], 3)) for f in NEWF if pf_new[f].split('_')[1] == '0' for q in UE(new[f][0])))
    m = len(A) == len(B) and float(np.abs(A - B).max()) < 0.02; res['mirror: starboard assembly = port assembly mirrored in Y (within 0.02 cm)'] = bool(m); info['mirrorMaxDeviationCm'] = float(np.abs(A - B).max()) if len(A) == len(B) else None
tri = lambda fs, src: int(sum(len(src[f][0]) - 2 for f in fs)); info['triangles'] = {'source': tri(range(len(old)), old), 'result': tri(range(len(new)), new), 'new': tri(NEWF, new), 'bySidePiecesKind': {}}
for f in NEWF:
    p = pf_new[f]; kind = 'blade' if p.startswith('louvre') else p.split('_', 2)[2].rstrip('0123456789_oi') if 'seat' in p or 'cross' in p else p.split('_', 2)[2]; kk = ('port' if p.split('_')[1] == '1' else 'starboard') + ':' + ('seat' if 'seat' in p else 'cross' if 'cross' in p else kind)
    info['triangles']['bySidePiecesKind'][kk] = info['triangles']['bySidePiecesKind'].get(kk, 0) + len(new[f][0]) - 2
rep = {'checks': res, 'passed': sum(res.values()), 'total': len(res), 'info': info}; json.dump(rep, open(os.path.join(WORK, 'data', 'check-p30.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for k_, v in res.items(): print('PASS' if v else 'FAIL', k_)
print('P30_CHECK', rep['passed'], '/', rep['total'], json.dumps(info['triangles']), json.dumps(info['coplanar']), info['envelopeWorstExcessCm'], info['heightRangeCm'], info.get('mirrorMaxDeviationCm'), info['neighbourBoxHits'], info['uv0MaxLevelDeviation'], info['minCross2Cm4'])
