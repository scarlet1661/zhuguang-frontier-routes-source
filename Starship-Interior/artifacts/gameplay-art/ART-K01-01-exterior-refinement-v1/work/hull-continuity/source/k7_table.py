# ART-K01-01 hull continuity prep (Claude, MAIN417 / MAIN418): partition, block choice, material cost and joint / UV / tangent lists. numpy + PIL only,
# read only: input is the raw scan of k7_scan.py, the frozen packages and the MAIN418 budget; output is <out dir>/scope.json. Nothing else is written.
#  - PARTITION: every base triangle of Hull_Main (installed port-sample FBX) gets exactly one group: occupied (installed port region, pending starboard
#    598), protected (mat_0241, door / stairs 118, pending engineering 97), the starboard aft 1398 (visible / hidden in the two capture views), the
#    top blocks (outward normal z > 0.5, edge-connected), the stern block (outward normal x < -0.5 at the stern), underside, other.
#  - BLOCK CHOICE: pixels each group owns in the two engineering capture views (first hit per pixel at 1920x1080).
#  - MATERIAL COST (MAIN418): reuse of the installed MI_K01Port page (clean same-role rectangles found in the page) against a new 1K / 2K pair.
#  - BACKUP: joints top - sides and stern - cowls (3D border lengths, visible seam pixels, neighbour AO / roughness along the border), what existing UV
#    can be reused, and the tangents that go stale when UV0 changes.
# Usage: python k7_table.py <游戏 root> <source dir> <ART-K01-01 dir> <out dir>
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image
G, SRC, ART, OUT = sys.argv[1:5]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def rel(p): return os.path.relpath(p, G).replace(os.sep, '/')
def rjson(p):
    b = open(p, 'rb').read(); return json.loads(b.decode('utf-16') if b[:2] in (b'\xff\xfe', b'\xfe\xff') else b.decode('utf-8-sig'))
PR = json.load(open(os.path.join(SRC, 'k7_params.json'), encoding='utf-8')); HID = PR['part']; FL = np.array([1.0, -1.0, 1.0])
J = json.load(open(os.path.join(OUT, 'scan.json'), encoding='utf-8')); F = J['faces']; P = J['parts']; nT = len(F); VIEWS = list(J['views']); RW, RH = J['resolution']
assert sha(gp(PR['starboardScope']['path'])) == PR['starboardScope']['sha256'] and sha(gp(PR['starboardFore']['faceMap'])) == PR['starboardFore']['faceMapSha256']
assert sha(gp(PR['starboardFore']['fbx'])) == PR['starboardFore']['fbxSha256'] and sha(gp(PR['portFaces']['path'])) == PR['portFaces']['sha256']
SC = json.load(open(gp(PR['starboardScope']['path']), encoding='utf-8')); FM = json.load(open(gp(PR['starboardFore']['faceMap']), encoding='utf-8'))
CF = json.load(open(gp(PR['portFaces']['path']), encoding='utf-8'))['parts'][HID]
fore = set(SC['faceLists']['proposedFore']); aft = set(SC['faceLists']['proposedAft']); excl = {e['face'] for e in SC['mustExclude']}; pend = {e['face'] for e in SC['pendingEngineering']}
SF = np.array([r['sourceFace'] for r in F]); SLOT = [r['slot'] for r in F]; AR = np.array([r['areaCm2'] for r in F]); C = np.array([r['centreUeCm'] for r in F]); N = np.array([r['normalUe'] for r in F])
EXPO = np.array([r['exposure'] for r in F]); PX = {v: np.array([r['pixels'][v] for r in F]) for v in VIEWS}; PPX = {v: np.array([r['projectedPx'][v] for r in F]) for v in VIEWS}
TRI_OF = {int(sf): t for t, sf in enumerate(SF) if sf >= 0}
assert {row[0] for row in FM['faces']} == fore and all(TRI_OF[row[0]] == row[1] for row in FM['faces']), 'pending 598 face map differs from this scan'
assert all(s in TRI_OF for s in fore | aft | excl | pend) and not (fore & aft or fore & excl or fore & pend or aft & excl or aft & pend or excl & pend)
ROLE_OF = {'mat_0239': 'hullPaint', 'mat_0237': 'structure'}
# ---------------------------------------------------------------- base geometry: welded vertices, edges, corner data
BASEP = gp(PR['installedFbx'][HID]['path']); top = k1_fbx.parse_fbx(BASEP); geo = k1_fbx.find(k1_fbx.find(top, 'Objects')[0][2], 'Geometry')[0]
B = k1_fbx.batch_models(BASEP, wanted={HID}, top=top)[HID]; nc = len(B['corners']); assert len(B['starts']) == nT and B['slots'] == J['hull']['slots']
CI = B['starts'][:, None] + np.arange(3)[None, :]; PF = B['V'][B['corners'][CI]] * 100.0                      # file frame cm (x forward, -y starboard, z up), part local
T = PF * FL + np.array(J['hull']['origin'], float)                                                          # UE cm
UV0 = B['UV']['UVMap'][CI]; UV1 = B['UV']['SourceProjection'][CI]; CN = B['N'][CI]
TAN = k1_fbx._per_corner(geo, 'LayerElementTangent', 'Tangents', 'TangentsIndex', 3, nc)['UVMap'][CI]
wid = {}; VI = np.zeros((nT, 3), np.int64)
for f in range(nT):
    for c in range(3): VI[f, c] = wid.setdefault(tuple(np.round(T[f, c] / 1e-3).astype(np.int64)), len(wid))
WP = np.zeros((len(wid), 3))
for f in range(nT): WP[VI[f]] = T[f]
EDGE = {}
for f in range(nT):
    for c in range(3):
        a, b = int(VI[f, c]), int(VI[f, (c + 1) % 3]); EDGE.setdefault((min(a, b), max(a, b)), []).append((f, c))
def elen(k): return float(np.linalg.norm(WP[k[0]] - WP[k[1]]))
def comps(sel):
    sel = set(sel); nb = {f: [] for f in sel}; seen = set(); out = []
    for k, fs in EDGE.items():
        q = [f for f, c in fs if f in sel]
        for i in q:
            for j in q:
                if i != j: nb[i].append(j)
    for f in sorted(sel):
        if f in seen: continue
        st = [f]; seen.add(f); c = []
        while st:
            x = st.pop(); c.append(x)
            for y in nb[x]:
                if y not in seen: seen.add(y); st.append(y)
        out.append(sorted(c))
    return sorted(out, key=lambda c: -AR[c].sum())
# ---------------------------------------------------------------- partition (one group per base triangle)
GRP = [None] * nT
for t in range(nT):
    sf = int(SF[t])
    if SLOT[t] == 'mat_k01port': GRP[t] = 'occupiedPort'
    elif sf in fore: GRP[t] = 'occupiedStarboardFore'
    elif sf in excl: GRP[t] = 'protectedDoorStairs'
    elif sf in pend: GRP[t] = 'protectedPending'
    elif SLOT[t] == 'mat_0241': GRP[t] = 'protectedModule0241'
    elif sf in aft: GRP[t] = 'starboardAftVisible' if any(PX[v][t] > 0 for v in VIEWS) else 'starboardAftHidden'
free = [t for t in range(nT) if GRP[t] is None]
tops = comps([t for t in free if N[t, 2] > 0.5]); assert len(tops) == 2, len(tops)
tops.sort(key=lambda c: -C[c, 0].mean())
for t in tops[0]: GRP[t] = 'topFore'
for t in tops[1]: GRP[t] = 'topAft'
stern = comps([t for t in free if GRP[t] is None and N[t, 0] < -0.5]); assert C[stern[0], 0].max() < -1000 and all(C[c, 0].min() > 0 for c in stern[1:])
for t in stern[0]: GRP[t] = 'stern'
for t in range(nT):
    if GRP[t] is None: GRP[t] = 'underside' if N[t, 2] < -0.5 else 'otherSmall'
ORDER = ['topFore', 'topAft', 'stern', 'starboardAftVisible', 'starboardAftHidden', 'occupiedPort', 'occupiedStarboardFore', 'protectedModule0241', 'protectedDoorStairs',
         'protectedPending', 'underside', 'otherSmall']
IDX = {g: [t for t in range(nT) if GRP[t] == g] for g in ORDER}; assert sum(len(v) for v in IDX.values()) == nT
BLOCKS = ['topFore', 'topAft', 'stern', 'starboardAftVisible']
assert all(SLOT[t] in ROLE_OF for b in BLOCKS for t in IDX[b]) and all(SF[t] >= 0 for b in BLOCKS for t in IDX[b])
HULLPX = {v: J['viewStats'][v]['hullPixels'] for v in VIEWS}; assert all(int(PX[v].sum()) == HULLPX[v] for v in VIEWS)
def klass(pid):
    sp, nm = P[pid]['sourcePath'] or '', P[pid]['name']
    if any('Glass' in s for s in P[pid]['shaders']): return 'glass'
    if nm == 'Hull_DoorBrow' or sp.startswith(('Kestrel/Boarding', 'Kestrel/ShipBoarding/', 'Kestrel/AirlockCollar/')): return 'doorStairs'
    if sp.startswith('Kestrel/LandingMechanisms/'): return 'mechanism'
    if nm.startswith(('RCS_', 'Hull_GearPod')): return 'mountNoPrecedent'
    if sp.startswith(('Kestrel/ExteriorP2/', 'Kestrel/DrivesP4a/')): return 'exterior'
    return 'interior'
def r1(x): return round(float(x), 1)
def stats(ids):
    ids = list(ids); a = AR[ids].sum(); V = T[ids].reshape(-1, 3); out = {'faces': len(ids), 'areaM2': round(a / 1e4, 2)}
    if not ids: return out
    out['slots'] = {s: sum(1 for t in ids if SLOT[t] == s) for s in sorted({SLOT[t] for t in ids})}
    out['slotAreaM2'] = {s: round(sum(AR[t] for t in ids if SLOT[t] == s) / 1e4, 2) for s in out['slots']}
    out['vertexBoundsUeCm'] = [[r1(x) for x in V.min(0)], [r1(x) for x in V.max(0)]]
    out['exposure'] = {'areaShareAtLeast0.9': round(float(AR[ids][EXPO[ids] >= 0.9].sum() / a), 3), 'areaShareBelow0.5': round(float(AR[ids][EXPO[ids] < 0.5].sum() / a), 3),
                       'coveredFaces': int((EXPO[ids] == 0).sum()), 'coveredAreaM2': round(float(AR[ids][EXPO[ids] == 0].sum() / 1e4), 2)}
    out['views'] = {}
    for v in VIEWS:
        px = int(PX[v][ids].sum()); vis = [t for t in ids if PX[v][t] > 0]
        pc = [F[t]['pixelCentre'][v] for t in vis]; pc = [p for p in pc if p and 0 <= p[0] <= RW and 0 <= p[1] <= RH]
        out['views'][v] = {'pixels': px, 'shareOfHullPixels': round(px / HULLPX[v], 4), 'visibleFaces': len(vis), 'unoccludedPixels': int(round(PPX[v][ids].sum())),
                           'pixelBox': [round(min(p[0] for p in pc)), round(min(p[1] for p in pc)), round(max(p[0] for p in pc)), round(max(p[1] for p in pc))] if pc else None}
    out['twistCorners'] = int(sum(F[t]['twistCorners'] for t in ids))
    cont = {}
    for t in ids:
        for k, d in F[t]['contacts'].items(): e = cont.setdefault(k, [0, 9e9]); e[0] += 1; e[1] = min(e[1], d)
    out['contactsWithin2cm'] = [{'part': k, 'name': P[k]['name'], 'class': klass(k), 'faces': e[0], 'minCm': round(e[1], 2)} for k, e in sorted(cont.items(), key=lambda kv: (klass(kv[0]), -kv[1][0]))]
    out['contactClasses'] = sorted({klass(k) for k in cont}); out['facesTouchingAnyPart'] = sum(1 for t in ids if F[t]['contacts'])
    near = {}
    for t in ids:
        for k, d in F[t]['near'].items(): e = near.setdefault(k, [0, 9e9]); e[0] += 1; e[1] = min(e[1], d)
    out['nearWithin2to10cm'] = [{'part': k, 'name': P[k]['name'], 'class': klass(k), 'faces': e[0], 'minCm': round(e[1], 2)} for k, e in sorted(near.items(), key=lambda kv: (klass(kv[0]), -kv[1][0]))]
    return out
PART = {g: stats(IDX[g]) for g in ORDER}
# ---------------------------------------------------------------- 3D borders and visible seams of the blocks
def borders(ids):
    s = set(ids); out = {}
    for k, fs in EDGE.items():
        ins = [f for f, c in fs if f in s]
        if not ins: continue
        if len(fs) == 1: out['(open edge)'] = out.get('(open edge)', 0.0) + elen(k)
        for f, c in fs:
            if f not in s: out[GRP[f]] = out.get(GRP[f], 0.0) + elen(k)
    return {k: round(v) for k, v in sorted(out.items(), key=lambda kv: -kv[1])}
Z = np.load(os.path.join(OUT, 'idbuf.npz')); OWN = Z['own']; hk = int(Z['hull_part']); H0 = int(Z['hull_first']); PORD = J['partOrder']; GI = {g: i for i, g in enumerate(ORDER)}
GCODE = np.array([GI[g] for g in GRP], np.int32); LAB = {}
for v in VIEWS:
    buf = Z['id_' + v]; own = np.where(buf >= 0, OWN[np.maximum(buf, 0)], -1)
    LAB[v] = np.where(own == hk, GCODE[np.clip(buf - H0, 0, nT - 1)], np.where(own >= 0, len(ORDER) + own, -1)).astype(np.int32)
MANN = {p['id']: p['name'] for p in json.load(open(gp('Starship-Unreal-Lab/SourceData/import-manifest.json'), encoding='utf-8'))['parts']}
def lname(code): return '(background)' if code < 0 else (ORDER[code] if code < len(ORDER) else MANN[PORD[code - len(ORDER)]])
def seams(g):
    out = {}
    for v in VIEWS:
        L = LAB[v]; b = GI[g]; acc = {}
        for A_, B_ in ((L[:, :-1], L[:, 1:]), (L[:-1, :], L[1:, :])):
            for X, Y in ((A_, B_), (B_, A_)):
                o = Y[(X == b) & (Y != b)]; u, c = np.unique(o, return_counts=True)
                for k, n in zip(u.tolist(), c.tolist()): acc[k] = acc.get(k, 0) + n
        out[v] = [{'neighbour': lname(k), 'pixels': n} for k, n in sorted(acc.items(), key=lambda kv: -kv[1])[:10]]
    return out
# ---------------------------------------------------------------- facets: creases inside a block (material cannot change these)
def angle(a, b): return math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b) / max(float(np.linalg.norm(a) * np.linalg.norm(b)), 1e-18)))))
def facets(ids):
    s = set(ids); bins = ('1to15deg', '15to40deg', 'over40deg'); out = {'flatUnder1deg': 0.0, **{'smooth' + b: 0.0 for b in bins}, **{'hard' + b: 0.0 for b in bins}}; nh = ns = 0; mx = 0.0
    for k, fs in EDGE.items():
        if len(fs) != 2 or fs[0][0] not in s or fs[1][0] not in s: continue
        (fa, ca), (fb, cb) = fs; th = angle(N[fa], N[fb]); split = 0.0
        for w in k:
            na = CN[fa][list(VI[fa]).index(w)]; nb = CN[fb][list(VI[fb]).index(w)]; split = max(split, angle(na, nb))
        L = elen(k); b = bins[0] if th < 15 else (bins[1] if th < 40 else bins[2])
        if th < 1.0: out['flatUnder1deg'] += L
        elif split < 0.5: ns += 1; out['smooth' + b] += L; mx = max(mx, th)
        else: nh += 1; out['hard' + b] += L
    return {'edgeLengthCm': {k: round(v) for k, v in out.items()}, 'smoothEdges': ns, 'hardEdges': nh, 'largestSmoothFoldDeg': r1(mx),
            'note': 'fold = angle between the two face planes. smooth = both faces share one corner normal at the shared vertices (the fold is shaded as a gradient across the flat faces); '
                    'hard = different corner normals (a crease line). Both are geometry / normal facts: a material cannot change them and the normals are not edited here'}
def open_edges(ids):
    s = set(ids); ks = [k for k, fs in EDGE.items() if len(fs) == 1 and fs[0][0] in s]
    if not ks: return None
    V = np.array([WP[w] for k in ks for w in k]); return {'edges': len(ks), 'lengthCm': round(sum(elen(k) for k in ks)), 'boundsUeCm': [[r1(x) for x in V.min(0)], [r1(x) for x in V.max(0)]]}
# ---------------------------------------------------------------- existing UV0 / tangents
def tan_uv(Pc, UVc):
    e1 = Pc[:, 1] - Pc[:, 0]; e2 = Pc[:, 2] - Pc[:, 0]; d1 = UVc[:, 1] - UVc[:, 0]; d2 = UVc[:, 2] - UVc[:, 0]; det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    return (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / np.where(np.abs(det) < 1e-18, np.nan, det)[:, None], det
def ang_rows(a, b):
    a = a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-18); b = b / np.maximum(np.linalg.norm(b, axis=-1, keepdims=True), 1e-18)
    return np.degrees(np.arccos(np.clip((a * b).sum(-1), -1, 1)))
def stale(ids, tface):                                                                                   # stored corner tangent against a per-face tangent, in the corner normal plane
    ids = list(ids); st = TAN[ids]; nn = CN[ids]; tf = np.repeat(tface[:, None, :], 3, 1); tf = tf - nn * (tf * nn).sum(-1, keepdims=True); a = ang_rows(st, tf); a = a[np.isfinite(a)]
    return {'corners': int(a.size), 'p50Deg': r1(np.percentile(a, 50)), 'p95Deg': r1(np.percentile(a, 95)), 'maxDeg': r1(a.max()), 'shareOver30Deg': round(float((a > 30).mean()), 3), 'shareUnder5Deg': round(float((a < 5).mean()), 3)}
T0f, DET0 = tan_uv(PF, UV0)
def uvfacts(ids, udir):
    ids = list(ids); uv = UV0[ids]; ext = uv.max(1) - uv.min(1); wa = AR[ids]; sc = np.sqrt(np.abs(DET0[ids]) / 2 / np.maximum(wa, 1e-9))
    plan = np.repeat(np.array(udir, float)[None, :], len(ids), 0)
    return {'uv0Range': [[round(float(uv[..., 0].min()), 3), round(float(uv[..., 1].min()), 3)], [round(float(uv[..., 0].max()), 3), round(float(uv[..., 1].max()), 3)]],
            'facesSpanningWholeSquareInUorV': int(((ext[:, 0] > 0.99) | (ext[:, 1] > 0.99)).sum()), 'facesSpanningHalfOrMore': int(((ext[:, 0] >= 0.5) | (ext[:, 1] >= 0.5)).sum()),
            'uvUnitsPerCm': {'p5': round(float(np.percentile(sc, 5)), 4), 'p50': round(float(np.percentile(sc, 50)), 4), 'p95': round(float(np.percentile(sc, 95)), 4)},
            'storedTangentVsCurrentUv0': stale(ids, T0f[ids]),
            'storedTangentVsPlannedProjection': dict(stale(ids, plan), plannedUFileFrame=list(udir))}
# the pending 598: stored tangents (base bytes) against the tangent of the new UV0 in the frozen candidate
CAND = k1_fbx.batch_models(gp(PR['starboardFore']['fbx']), wanted={HID})[HID]; CUV = CAND['UV']['UVMap'][CI]; assert np.array_equal(CAND['corners'], B['corners'])
Tc, DETc = tan_uv(PF, CUV); f598 = IDX['occupiedStarboardFore']
STALE598 = dict(stale(f598, Tc[f598]), faces=len(f598), what='candidate-starboard-hull-p0 (pending, not installed): tangents are the base bytes, UV0 is the new atlas')
# ---------------------------------------------------------------- texture pages: clean same-role rectangles (reusable UV regions)
def largest_rect(mask):
    Hh, Ww = mask.shape; h = np.zeros(Ww, np.int64); best = (0, 0, 0, 0, 0)
    for y in range(Hh):
        h = np.where(mask[y], h + 1, 0); st = []; hl = h.tolist() + [0]
        for x in range(Ww + 1):
            s = x
            while st and st[-1][1] >= hl[x]:
                s, hh = st.pop(); a = hh * (x - s)
                if a > best[0]: best = (a, s, y - hh + 1, x - s, hh)
            if hl[x] > 0 and (not st or st[-1][1] < hl[x]): st.append((s, hl[x]))
    return best
LOOK = json.load(open(os.path.join(ART, 'source-port', 'k2_look.json'), encoding='utf-8'))['roles']
def srgb8(lin): return [int(round(255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055))) for c in lin]
RV = {r: {'bc': srgb8(LOOK[r]['albedo']), 'rough': int(round(LOOK[r]['rough'] * 255))} for r in ('hullPaint', 'structure')}
BUD = rjson(gp('Starship-Unreal-Lab/Automation/Evidence/Exterior418/material-budget.json')); MIB = 1048576.0
PAGES = {'port': {'instance': '/Game/Exterior408/Materials/MI_K01Port', 'slotOnHull': 'mat_k01port', 'installed': True, 'bc': 'candidate-port-section-p0/textures/T_K01Port_BC.png', 'orm': 'candidate-port-section-p0/textures/T_K01Port_ORM.png',
                  'assets': ['/Game/Exterior408/Textures/T_BaseColor', '/Game/Exterior408/Textures/T_ORM']},
         'shoulder': {'instance': '/Game/Exterior412/Materials/MI_K01StarboardShoulder', 'slotOnHull': None, 'installed': True, 'bc': 'candidate-starboard-section-p0/textures/T_K01Starboard_BC.png',
                      'orm': 'candidate-starboard-section-p0/textures/T_K01Starboard_ORM.png', 'assets': ['/Game/Exterior412/Textures/T_K01Starboard_BC', '/Game/Exterior412/Textures/T_K01Starboard_ORM']},
         'fore': {'instance': '/Game/Exterior417/Materials/MI_K01StarboardHullFore', 'slotOnHull': 'mat_k01starboardhull (MAIN417, pending)', 'installed': False, 'bc': 'candidate-starboard-hull-p0/textures/T_K01StarboardHullFore_BC.png',
                  'orm': 'candidate-starboard-hull-p0/textures/T_K01StarboardHullFore_ORM.png', 'assets': ['/Game/Exterior417/Textures/T_K01StarboardHullFore_BC', '/Game/Exterior417/Textures/T_K01StarboardHullFore_ORM']}}
BCTOL, AOMIN, RTOL, INSET = 2, 240, 10, 8; IMG = {}
BUDTEX = {t['asset']: t for t in BUD['textures']}
for name, pg in PAGES.items():
    bp, op = os.path.join(ART, pg['bc'].replace('/', os.sep)), os.path.join(ART, pg['orm'].replace('/', os.sep))
    for a_, p_ in zip(pg['assets'], (bp, op)): assert BUDTEX[a_]['sourceSha256'] == sha(p_) and BUDTEX[a_]['installed'] == pg['installed'], ('MAIN418 budget names another file', a_)
    bc = np.asarray(Image.open(bp).convert('RGB')).astype(np.int16); orm = np.asarray(Image.open(op).convert('RGB')).astype(np.int16); S = bc.shape[0]; IMG[name] = (bc, orm)
    pg.update({'size': S, 'bcSha256': sha(bp), 'ormSha256': sha(op), 'bcPath': rel(bp), 'ormPath': rel(op), 'roles': {}})
    for role, rv in RV.items():
        mb = (np.abs(bc - np.array(rv['bc'], np.int16)).max(-1) <= BCTOL) & (orm[..., 2] == 0); m = mb & (orm[..., 0] >= AOMIN) & (np.abs(orm[..., 1] - rv['rough']) <= RTOL)
        a, x, y, w, h = largest_rect(m)
        if a == 0: pg['roles'][role] = {'roleTexels': int(mb.sum()), 'cleanTexels': 0, 'rect': None}; continue
        r = orm[y:y + h, x:x + w]; c = bc[y:y + h, x:x + w].reshape(-1, 3); iw, ih = w - 2 * INSET, h - 2 * INSET; drift = {}
        for lv in (4, 5, 6):                                                                                 # what a coarser mip returns at the rectangle centre (box average of the aligned block)
            q = 1 << lv; bx, by = (x + w // 2) // q * q, (y + h // 2) // q * q; mb_ = bc[by:by + q, bx:bx + q].reshape(-1, 3).mean(0); mo_ = orm[by:by + q, bx:bx + q].reshape(-1, 3).mean(0)
            drift['mip%d' % lv] = {'blockPx': q, 'baseColourMaxDiff': round(float(np.abs(mb_ - c.mean(0)).max()), 1), 'aoDiff': round(float(mo_[0] - r[..., 0].mean()), 1), 'roughDiff': round(float(mo_[1] - r[..., 1].mean()), 1)}
        pg['roles'][role] = {'roleTexels': int(mb.sum()), 'cleanTexels': int(m.sum()), 'rect': {'xPx': x, 'yPx': y, 'wPx': w, 'hPx': h},
                             'rectUv': {'u': [round(x / S, 5), round((x + w) / S, 5)], 'v': [round(1 - (y + h) / S, 5), round(1 - y / S, 5)]},
                             'insetPx': INSET, 'usablePx': [iw, ih], 'usableUv': {'u': [round((x + INSET) / S, 5), round((x + w - INSET) / S, 5)], 'v': [round(1 - (y + h - INSET) / S, 5), round(1 - (y + INSET) / S, 5)]},
                             'safeToMip': int(math.log2(INSET)), 'coarserMipAtCentre': drift, 'bcMin': c.min(0).tolist(), 'bcMax': c.max(0).tolist(), 'ao': [int(r[..., 0].min()), int(r[..., 0].max())], 'rough': [int(r[..., 1].min()), int(r[..., 1].max())], 'metal': 0}
# ---------------------------------------------------------------- blocks
UDIR = {'topFore': (1.0, 0.0, 0.0), 'topAft': (1.0, 0.0, 0.0), 'stern': (0.0, -1.0, 0.0), 'starboardAftVisible': (1.0, 0.0, 0.0)}
PROJ = {'topFore': (0, 1), 'topAft': (0, 1), 'stern': (1, 2), 'starboardAftVisible': (0, 2)}
def fit(ids, rect):                                                                                       # one planar island of the whole role set scaled into the usable rectangle
    if not ids or rect is None: return None
    V = T[list(ids)].reshape(-1, 3); a, b = PROJ_AX; L = sorted([float(np.ptp(V[:, a])), float(np.ptp(V[:, b]))], reverse=True); u = sorted(rect['usablePx'], reverse=True)
    return {'islandCm': [r1(L[0]), r1(L[1])], 'pxPerCm': round(min(u[0] / L[0], u[1] / L[1]), 4)}
def density(ids):
    out = {}
    for v in VIEWS:
        eye = np.array(J['views'][v]['eye'], float); fp = (RW / 2) / math.tan(math.radians(J['views'][v]['fovH']) / 2); d = np.linalg.norm(C[list(ids)] - eye, axis=1)
        vis = [t for t in ids if PX[v][t] > 0]; a2 = np.array([PPX[v][t] / AR[t] for t in vis if AR[t] > 1.0]) if vis else np.array([0.0])
        out[v] = {'facingLimitPxPerCm': round(float(fp / d.min()), 3), 'ownedPixelsPerCm2': round(float(PX[v][list(ids)].sum() / AR[list(ids)].sum()), 4), 'maxFacePx2PerCm2': round(float(a2.max()), 3)}
    return out
def neighbour_values(g, other, page, uvs):                                                               # AO / roughness the neighbour's page holds along the shared border
    s = set(IDX[g]); bc, orm = IMG[page]; S = bc.shape[0]; ao, ro, L = [], [], 0.0
    for k, fs in EDGE.items():
        if len(fs) != 2: continue
        (fa, ca), (fb, cb) = fs
        for (fi, ci), (fo, co) in (((fa, ca), (fb, cb)), ((fb, cb), (fa, ca))):
            if fi in s and GRP[fo] == other:
                L += elen(k)
                for cc in (co, (co + 1) % 3):
                    u, v = uvs[fo, cc]; x = min(S - 1, max(0, int(u * S))); y = min(S - 1, max(0, int((1 - v) * S))); ao.append(int(orm[y, x, 0])); ro.append(int(orm[y, x, 1]))
    if not ao: return None
    return {'borderCm': round(L), 'samples': len(ao), 'ao': {'min': min(ao), 'p50': int(np.percentile(ao, 50)), 'max': max(ao)}, 'rough': {'min': min(ro), 'p50': int(np.percentile(ro, 50)), 'max': max(ro)}, 'page': page}
BL = {}
for g in BLOCKS:
    ids = IDX[g]; PROJ_AX = PROJ[g]; rows = [[int(SF[t]), t, SLOT[t], ROLE_OF[SLOT[t]]] for t in ids]; byrole = {r: [t for t in ids if ROLE_OF[SLOT[t]] == r] for r in ('hullPaint', 'structure')}
    e = dict(PART[g]); e.update({'roles': {r: {'faces': len(v), 'areaM2': round(float(AR[v].sum() / 1e4), 2)} for r, v in byrole.items() if v},
              'borders3dCm': borders(ids), 'openEdges': open_edges(ids), 'visibleSeamPixels': seams(g), 'facets': facets(ids), 'existingUv': uvfacts(ids, UDIR[g]), 'screenDensity1080': density(ids),
              'reuseFitInstalledPortPage': {r: fit(v, PAGES['port']['roles'][r]['rect'] and PAGES['port']['roles'][r]) for r, v in byrole.items() if v},
              'neighbourPageValuesAlongBorder': {k: v for k, v in (('occupiedPort', neighbour_values(g, 'occupiedPort', 'port', UV0)), ('occupiedStarboardFore', neighbour_values(g, 'occupiedStarboardFore', 'fore', CUV))) if v},
              'columns': ['sourceFace', 'baseTriangle', 'slotNow', 'role'], 'faces_': rows})
    BL[g] = e
# ---------------------------------------------------------------- checks
prot = {g: {int(SF[t]) for t in IDX[g]} for g in ('occupiedStarboardFore', 'protectedModule0241', 'protectedDoorStairs', 'protectedPending')}; prot['occupiedPort'] = set(CF['changeableSourceFaces'])
prop = {g: {int(SF[t]) for t in IDX[g]} for g in BLOCKS}
CHECKS = [{'check': 'every source face outside the installed port region has exactly one base triangle (positions, normals, UV0, UV1, slot within float32 rounding)', 'pass': J['mapCheck']['mappedOneToOne'] == J['mapCheck']['sourceFaces'] - len(CF['changeableSourceFaces']) and J['mapCheck']['unmatchedEqualsPortRegion'], 'detail': J['mapCheck']},
          {'check': 'partition is exhaustive: every base triangle has one group', 'pass': sum(len(v) for v in IDX.values()) == nT, 'detail': {g: len(IDX[g]) for g in ORDER}},
          {'check': 'every proposed face is traceable to a source face', 'pass': all(SF[t] >= 0 for g in BLOCKS for t in IDX[g]), 'detail': {g: len(IDX[g]) for g in BLOCKS}},
          {'check': 'protected / occupied sets do not overlap any proposed block (source face ids)', 'pass': all(not (prop[b] & prot[p]) for b in BLOCKS for p in prot), 'detail': {b + ' x ' + p: len(prop[b] & prot[p]) for b in BLOCKS for p in prot}},
          {'check': 'no proposed face on mat_0241, on the installed port slot, or among the pending 598 / door 118 / pending 97', 'pass': all(SLOT[t] in ROLE_OF and int(SF[t]) not in fore | excl | pend for g in BLOCKS for t in IDX[g]), 'detail': None},
          {'check': 'proposed blocks touch no glass, interior, door / stairs, mechanism or mount part within 2 cm (top and stern blocks)', 'pass': all(set(BL[g]['contactClasses']) <= {'exterior'} for g in ('topFore', 'topAft', 'stern')), 'detail': {g: BL[g]['contactClasses'] for g in BLOCKS}},
          {'check': 'no twist corner in the proposed blocks (no source normal points against its face)', 'pass': all(BL[g]['twistCorners'] == 0 for g in BLOCKS), 'detail': {g: BL[g]['twistCorners'] for g in BLOCKS}},
          {'check': 'pixel counts add up to the hull pixels of each view', 'pass': all(sum(PART[g]['views'][v]['pixels'] for g in ORDER if PART[g]['faces']) == HULLPX[v] for v in VIEWS), 'detail': HULLPX},
          {'check': 'pending 598 face map (frozen candidate) equals this scan mapping', 'pass': True, 'detail': len(FM['faces'])},
          {'check': 'the frozen candidate FBX keeps the base polygon order (triangle ids are valid for both)', 'pass': bool(np.array_equal(CAND['corners'], B['corners'])), 'detail': None}]
assert all(c['pass'] for c in CHECKS), [c['check'] for c in CHECKS if not c['pass']]
# ---------------------------------------------------------------- material options (MAIN418)
inst, pendb, inc = BUD['installedMAIN416'], BUD['pendingMAIN417'], BUD['incrementalPairCosts']
def mib(x): return round(x / MIB, 2)
sel = BL['topFore']; portrect = PAGES['port']['roles']
def page_density(area_m2, size, fill): return round(math.sqrt(fill * size * size / (area_m2 * 1e4)), 2)
OPT = {'baseline': {'installedMAIN416': {'slotSections': inst['slotSections'], 'uniqueTextures': inst['uniqueTextures'], 'fullMipMiB': {'BC1': mib(inst['fullMipBC1Bytes']), 'BC3orBC7': mib(inst['fullMipBC3orBC7Bytes'])}},
                    'pendingMAIN417': {'slotSections': pendb['slotSections'], 'uniqueTextures': pendb['uniqueTextures'], 'fullMipMiB': {'BC1': mib(pendb['fullMipBC1Bytes']), 'BC3orBC7': mib(pendb['fullMipBC3orBC7Bytes'])},
                                       'note': 'not installed; not a baseline until its captures pass'}},
       'options': [
        {'id': 'R1', 'name': 'reuse the installed MI_K01Port through the existing hull slot mat_k01port', 'recommended': True, 'newSlots': 0, 'newTextures': 0, 'addedFullMipMiB': {'BC1': 0.0, 'BC3orBC7': 0.0},
         'instance': PAGES['port']['instance'], 'textures': [{'asset': a, 'path': p, 'sha256': s} for a, p, s in zip(PAGES['port']['assets'], (PAGES['port']['bcPath'], PAGES['port']['ormPath']), (PAGES['port']['bcSha256'], PAGES['port']['ormSha256']))],
         'how': 'the block faces take the slot index of mat_k01port and a new UV0: one planar island per role, uniform scale, placed inside the usable part of the clean same-role rectangle of the installed page',
         'uvRegion': {r: portrect[r] for r in ('hullPaint', 'structure')}, 'fitSelectedBlock': sel['reuseFitInstalledPortPage'],
         'gives': 'colour and roughness continuity with the installed port hull (same BC, roughness, no metal); AO constant %d..%d of 255' % tuple(portrect['hullPaint']['ao']),
         'limits': ['no new structure, no normal map and no local baked AO: contact shadow at the spine rail / radiator / module edges is left to the engine lighting', 'a constant-colour swatch: no room for any later painted detail on these faces',
                    'the island must stay inside the usable rectangle (%d px inset, computed safe to mip %d); not validated natively under anisotropic filtering' % (INSET, int(math.log2(INSET)))]},
        {'id': 'N1', 'name': 'one new private pair BaseColor + ORM at 1K and one new slot', 'recommended': False, 'newSlots': 1, 'newTextures': 2, 'addedFullMipMiB': {'BC1': mib(inc['1024']['fullMipBC1Bytes']), 'BC3orBC7': mib(inc['1024']['fullMipBC3orBC7Bytes'])},
         'how': 'as MAIN416: appended slot, new UV0 atlas, baked AO in ORM.R, parent M_K01_Surface, role values of k2_look',
         'pageDensityPxPerCm': {'selectedBlockAt60PercentFill': page_density(sel['areaM2'], 1024, 0.6), 'allThreeBlocksAt60PercentFill': page_density(sum(BL[g]['areaM2'] for g in ('topFore', 'topAft', 'stern')), 1024, 0.6),
                                'installedPortPage': 1.06, 'pendingForePage': FM.get('scalePxPerCm', 1.49)},
         'gives': 'baked AO (contact shadow) and its own broad variation', 'limits': ['one more slot section on the hull', 'two more textures']},
        {'id': 'N2', 'name': 'the same at 2K', 'recommended': False, 'newSlots': 1, 'newTextures': 2, 'addedFullMipMiB': {'BC1': mib(inc['2048']['fullMipBC1Bytes']), 'BC3orBC7': mib(inc['2048']['fullMipBC3orBC7Bytes'])},
         'pageDensityPxPerCm': {'selectedBlockAt60PercentFill': page_density(sel['areaM2'], 2048, 0.6)},
         'why1KIsEnough': 'screen density of the block in the two capture views stays below the 1K page density (see blocks.*.screenDensity1080): a 2K page is sampled below its resolution at normal distance'},
        {'id': 'R2', 'name': 'reuse the pending MI_K01StarboardHullFore (MAIN417) through its slot', 'recommended': False, 'newSlots': 0, 'newTextures': 0, 'addedFullMipMiB': {'BC1': 0.0, 'BC3orBC7': 0.0},
         'uvRegion': {r: PAGES['fore']['roles'][r] for r in ('hullPaint', 'structure')}, 'condition': 'only after MAIN417 is installed; the page and slot are not a baseline today'}],
       'notReusable': {'MI_K01StarboardShoulder': 'its page holds no hullPaint texel (roles structure / coat only) and it is not bound on the hull: using it there needs a slot and gives no paint',
                       'existingUv0': 'every face of the blocks carries a per-face 0..1 UV0 (see blocks.*.existingUv): no existing UV0 can address a page region'},
       'rolePageValues': {r: {'look': RV[r], **{pg: ({'bc': [PAGES[pg]['roles'][r]['bcMin'], PAGES[pg]['roles'][r]['bcMax']], 'rough': PAGES[pg]['roles'][r]['rough'], 'ao': PAGES[pg]['roles'][r]['ao']} if PAGES[pg]['roles'][r].get('rect') else None) for pg in PAGES}} for r in RV},
       'searchRule': 'largest axis-aligned rectangle with BaseColor within %d/255 of the role value, AO >= %d, roughness within %d/255 of the role value, metallic 0' % (BCTOL, AOMIN, RTOL),
       'searchThresholds': {'baseColourTol': BCTOL, 'aoMin': AOMIN, 'roughTol': RTOL, 'insetPx': INSET}}
def mip_distance(px_per_cm, view, level):                                                                 # distance (m) at which a facing surface reaches this mip at 1080p
    fp = (RW / 2) / math.tan(math.radians(J['views'][view]['fovH']) / 2); return round((2 ** (level - 0.5)) * fp / px_per_cm / 100.0)
OPT['options'][0]['mipDistanceM'] = {'rule': 'mip L starts where one screen pixel covers 2^(L-0.5) texels; facing surface, 1080p, engOblique lens; without anisotropic filtering a surface seen at 80 deg from its normal reaches it 5.8 times closer',
                                     'selectedBlockMip4Facing': mip_distance(sel['reuseFitInstalledPortPage']['hullPaint']['pxPerCm'], 'engOblique', 4),
                                     'selectedBlockMip4Grazing80deg': round(mip_distance(sel['reuseFitInstalledPortPage']['hullPaint']['pxPerCm'], 'engOblique', 4) * math.cos(math.radians(80))),
                                     'shipLengthPxAtThatGrazingDistance': round(2310.8 * ((RW / 2) / math.tan(math.radians(J['views']['engOblique']['fovH']) / 2)) / (mip_distance(sel['reuseFitInstalledPortPage']['hullPaint']['pxPerCm'], 'engOblique', 4) * math.cos(math.radians(80)) * 100.0))}
# ---------------------------------------------------------------- output
def ent(path, what): p = gp(path); return {'path': path, 'sha256': sha(p) if os.path.isfile(p) else None, 'what': what}
ORIG = rjson(gp(PR['originals']['list']))
for v in VIEWS: assert sha(gp(PR['originals'][v]['path'])) == PR['originals'][v]['sha256'] and any(i['sha256'] == PR['originals'][v]['sha256'] for i in ORIG['images'])
SRCIDX = [ent(PR['source']['fbx'], 'source part_02484 (Hull_Main): sourceFace = zero-based polygon index of this file, %d faces' % J['mapCheck']['sourceFaces']),
          ent(PR['installedFbx'][HID]['path'], 'geometry base (installed since MAIN411): baseTriangle = zero-based polygon index of this file, %d triangles' % nT),
          ent(PR['starboardFore']['fbx'], 'pending MAIN417 candidate: the same polygon order, so the same baseTriangle ids'),
          ent(PR['starboardScope']['path'], 'prep-starboard-hull: proposedFore 598, proposedAft 1398, mustExclude 118, pendingEngineering 97 (source face ids reused here)'),
          ent(PR['starboardFore']['faceMap'], 'the pending 598 (source face -> base triangle)'), ent(PR['portFaces']['path'], 'the installed port region: 2,100 source faces rebuilt as %d base triangles on mat_k01port' % len(IDX['occupiedPort'])),
          ent('Starship-Unreal-Lab/SourceData/import-manifest.json', 'part origins and slots'), ent(PR['originals']['list'], 'MAIN416 originals list'),
          ent(PR['originals']['engOblique']['path'], 'MAIN416 original, 1080p, starboard oblique (range mark drawn on a copy of this image)'), ent(PR['originals']['engRear']['path'], 'MAIN416 original, 1080p, starboard rear (pixel counts only)'),
          ent('Starship-Unreal-Lab/Automation/Evidence/Exterior417/compare-prepared/b83302432d861b4c3b978693ab3bdb0cbab652af3373d1aea17e0a7b200a28b9/comparison.json', 'the two capture cameras'),
          ent('Starship-Unreal-Lab/Automation/Evidence/Exterior418/material-budget.json', 'MAIN418 budget: slot sections, textures, full-mip sizes'),
          ent('Starship-Unreal-Lab/Docs/ArtContracts/ART-K01-01-material-budget-main418.md', 'MAIN418 contract text'),
          ent('Starship-Unreal-Lab/Tools/Exterior417/assets.py', 'engineering import: FBXNIM_IMPORT_NORMALS_AND_TANGENTS (file tangents are imported as they are)')]
R = {'task': 'MAIN417 / MAIN418 prep-hull-continuity: top / stern material continuity of Hull_Main, read only (no mesh, texture, Unreal, save or frozen package written)',
     'frame': 'UE cm, ship local: x forward, y starboard, z up', 'part': HID, 'sourceIndex': SRCIDX,
     'views': {v: dict(J['views'][v], original=PR['originals'][v], resolution=[RW, RH], hullPixels=HULLPX[v], shipPixels=J['viewStats'][v]['shipPixels']) for v in VIEWS},
     'mapping': {'rule': 'a source face and a base triangle are the same face when their three positions agree; corner order, normals, UV0, UV1 and slot must then agree within float32 rounding',
                 'check': J['mapCheck'], 'sourceFaceOfBaseTriangle': SF.tolist(), 'note': 'index = base triangle id; -1 = one of the %d rebuilt port triangles (no single source face)' % len(IDX['occupiedPort'])},
     'partitionRules': {'occupiedPort': 'slot mat_k01port (installed MAIN411)', 'occupiedStarboardFore': 'prep-starboard-hull proposedFore = the pending MAIN417 candidate', 'protectedDoorStairs': 'prep-starboard-hull mustExclude',
                        'protectedPending': 'prep-starboard-hull pendingEngineering', 'protectedModule0241': 'slot mat_0241', 'starboardAftVisible / starboardAftHidden': 'prep-starboard-hull proposedAft, split by owning at least one pixel in either capture view',
                        'topFore / topAft': 'remaining faces with outward normal z > 0.5, the two edge-connected sets (fore / aft of the mat_0241 band)', 'stern': 'remaining faces with outward normal x < -0.5, the edge-connected set at the stern plane',
                        'underside': 'remaining faces with outward normal z < -0.5', 'otherSmall': 'the rest (small bow / keel faces, none visible)'},
     'partition': PART, 'partitionOrder': ORDER,
     'selection': {'block': 'topFore', 'why': 'largest remaining continuous surface in the normal views: %d of %d hull pixels in the oblique capture view (%.1f %%) and %d in the rear view; it borders the installed port paint over %d cm and the pending starboard fore paint over %d cm'
                   % (sel['views']['engOblique']['pixels'], HULLPX['engOblique'], 100 * sel['views']['engOblique']['shareOfHullPixels'], sel['views']['engRear']['pixels'], sel['borders3dCm'].get('occupiedPort', 0), sel['borders3dCm'].get('occupiedStarboardFore', 0)),
                   'formalFaceList': 'blockFaces.topFore only (%d faces): source faces %d..%d and base triangles %d..%d, both contiguous' % (len(IDX['topFore']), SF[IDX['topFore']].min(), SF[IDX['topFore']].max(), min(IDX['topFore']), max(IDX['topFore'])),
                   'contiguousIds': bool(SF[IDX['topFore']].max() - SF[IDX['topFore']].min() + 1 == len(IDX['topFore']) == max(IDX['topFore']) - min(IDX['topFore']) + 1),
                   'whyNotSmaller': 'one continuous roof surface bounded by the mat_0241 band, the installed port region, the pending starboard fore region, the door-top faces and the cockpit seam; cutting it would leave a new colour border in the middle of a flat surface',
                   'backupPreparedOnly': 'topAft: borders and UV reuse are prepared in this package, nothing is proposed for production yet',
                   'notAWhitelist': 'topAft, stern and starboardAftVisible are partition information. Their lists are not a production whitelist; each needs its own approval',
                   'approval': 'no face range is approved by this package: engineering approves the range before any mesh or texture is made'},
     'base': {'used': dict(PR['installedFbx'][HID], installed=True), 'pendingCandidate': {'path': PR['starboardFore']['fbx'], 'sha256': PR['starboardFore']['fbxSha256'], 'installed': False},
              'statement': 'every triangle id and number here refers to the installed port-sample base. The 598 starboard fore faces are still pending (MAIN417 captures). If a later candidate is built on top of the MAIN417 candidate FBX, '
                           'that file\'s UV0 and fifth slot must be kept as they are: never write this base back over it. The base SHA is locked by engineering when the production stage is released'},
     'nextStageDraft': {'status': 'engineering draft (MAIN418); released only after this prep is accepted - nothing is modelled now', 'scope': 'topFore, %d faces only' % len(IDX['topFore']), 'change': 'UV0 and material index of those faces only',
                        'material': '/Game/Exterior408/Materials/MI_K01Port through the existing slot mat_k01port', 'newSlots': 0, 'newTextures': 0, 'attempts': 1,
                        'kept': 'geometry, outline, explicit normals and tangents, UV1, door / stairs, interior, collision, the shared parent material and the lights',
                        'stop': 'if the same-camera whole-ship frames show no gain, stop this approach: no 2K, grime, panel lines or wider range to force an improvement',
                        'notInThisStage': ['topAft (%d faces): joint / UV preparation only' % len(IDX['topAft']), 'stern (%d faces)' % len(IDX['stern']), 'the starboard aft faces', 'mat_0241']},
     'backup': {'block': 'topAft', 'status': 'preparation only, reusing the numbers of this table: no second image, no mesh, no texture',
                'uvLanding': {'page': PAGES['port']['bcPath'], 'role': 'hullPaint', 'usableRegion': PAGES['port']['roles']['hullPaint']['usableUv'], 'usablePx': PAGES['port']['roles']['hullPaint']['usablePx'],
                              'fit': BL['topAft']['reuseFitInstalledPortPage']['hullPaint'],
                              'overlapWithSelectedIsland': 'the usable region holds one value set, so the topAft island may lie on the topFore island; side by side is possible too (each island then gets half the region). Engineering chooses'},
                'protectedBorders3dCm': BL['topAft']['borders3dCm'], 'cowlJoint': {'sampledContacts': [c for c in BL['topAft']['contactsWithin2cm']], 'near2to10cm': BL['topAft']['nearWithin2to10cm'],
                              'visibleSeamPixelsRear': [e for e in BL['topAft']['visibleSeamPixels']['engRear'] if 'Cowl' in e['neighbour'] or 'Radiator' in e['neighbour'] or 'Shoulder' in e['neighbour']],
                              'cowlMaterial': 'both cowls use MI_K01Port (roles coat / structure) on their own parts; topAft is hullPaint, a different role by design, as on the port side'},
                'neighbourPageValuesAlongBorder': BL['topAft']['neighbourPageValuesAlongBorder'], 'exposure': BL['topAft']['exposure']},
     'definitions': {'contactsWithin2cm / near': 'SAMPLED distances: the nearest distance from the three vertices and the centre of each face to any other part (<= 2 cm = contact, 2-10 cm = near). Not a full minimum clearance and not a mechanism sweep',
                     'exposure': 'GEOMETRIC exposure: the share of 32 hemisphere rays from the face centre that leave the ship without a hit. It says how open the face is; it is not the hangar lighting and not a material response',
                     'pixels': 'first-hit pixels of a CPU intersection with the two capture cameras at 1920x1080 on the installed geometry: visible coverage for choosing the block, not a measure of how much the material will improve',
                     'screenDensity1080 / mip distances': 'computed from the camera and the page pixels; not a native test under anisotropic filtering'},
     'limitations': ['Contacts are 4-point samples per face, not continuous clearance.', 'Geometric exposure does not verify lighting.',
                     'R1 supplies colour / roughness continuity only: no new structure, no normal map, no local baked AO.',
                     'The 8 px inset and the coarser-mip values are computed on the page pixels; this is not a native anisotropic mip validation.',
                     'The 598 starboard fore faces (MAIN417) are pending, not installed.', 'The range image is a mark on the MAIN416 1080p original: not a new Shipping capture and not a 720p proof.',
                     'CPU analysis only: unrealVerified, gpuVerified and installed are false; this package holds no installable asset.'],
     'blocks': {g: {k: v for k, v in BL[g].items() if k != 'faces_'} for g in BLOCKS}, 'blockFaces': {g: BL[g]['faces_'] for g in BLOCKS},
     'protectedSets': {'occupiedPort': {'sourceFaces': sorted(CF['changeableSourceFaces']), 'baseTriangles': IDX['occupiedPort']}, **{g: {'sourceFaces': sorted(int(SF[t]) for t in IDX[g]), 'baseTriangles': IDX[g]} for g in ('occupiedStarboardFore', 'protectedModule0241', 'protectedDoorStairs', 'protectedPending')},
                       'notProposed': {g: {'sourceFaces': sorted(int(SF[t]) for t in IDX[g])} for g in ('starboardAftHidden', 'underside', 'otherSmall')}},
     'materialOptions': OPT, 'pages': PAGES,
     'tangents': {'importMethod': 'engineering imports normals and tangents from the FBX (Tools/Exterior417/assets.py: FBXNIM_IMPORT_NORMALS_AND_TANGENTS)', 'layers': 'two tangent + binormal layers per corner (UVMap, SourceProjection), stored directly',
                  'parentMaterial': 'M_K01_Surface has no normal input: BaseColor / ORM sampling does not read tangents; stale tangents matter only if a normal map or anisotropy is added later',
                  'pendingStarboardFore': STALE598, 'blocks': {g: BL[g]['existingUv']['storedTangentVsPlannedProjection'] for g in BLOCKS},
                  'rule': 'any face whose UV0 is replaced keeps base tangents that describe the old per-face UV0; recompute tangents for those faces before a normal map is ever connected'},
     'checks': CHECKS}
import re
txt = json.dumps(R, ensure_ascii=False, indent=1)
flat = re.sub(r'\[\s+([^\[\]{}]*?)\s+\]', lambda m: '[' + re.sub(r'\s*\n\s*', ' ', m.group(1)) + ']', txt)       # lists of plain values on one line
assert json.loads(flat) == json.loads(txt)
os.makedirs(OUT, exist_ok=True); open(os.path.join(OUT, 'scope.json'), 'w', encoding='utf-8', newline='\n').write(flat + '\n')
print('%-22s %6s %8s %9s %7s %9s %7s' % ('group', 'faces', 'area m2', 'px obl', '%', 'px rear', '%'))
for g in ORDER:
    s = PART[g]
    if s['faces']: print('%-22s %6d %8.2f %9d %6.1f%% %9d %6.1f%%' % (g, s['faces'], s['areaM2'], s['views']['engOblique']['pixels'], 100 * s['views']['engOblique']['shareOfHullPixels'], s['views']['engRear']['pixels'], 100 * s['views']['engRear']['shareOfHullPixels']))
for g in BLOCKS:
    b = BL[g]; print('==', g, json.dumps({k: b[k] for k in ('roles', 'borders3dCm', 'exposure', 'screenDensity1080', 'reuseFitInstalledPortPage', 'neighbourPageValuesAlongBorder')}, ensure_ascii=False))
    print('   facets', json.dumps({k: v for k, v in b['facets'].items() if k != 'note'}), '| open', json.dumps(b['openEdges']))
    print('   seams', json.dumps(b['visibleSeamPixels'], ensure_ascii=False)); print('   contacts', [(c['name'], c['class'], c['faces']) for c in b['contactsWithin2cm']])
print('pages', json.dumps({n: {r: (v['rect'], v.get('usablePx'), v.get('ao'), v.get('rough')) for r, v in pg['roles'].items()} for n, pg in PAGES.items()}))
print('stale598', json.dumps(STALE598)); print('checks', len(CHECKS), 'passed'); print('K7_TABLE_OK', os.path.getsize(os.path.join(OUT, 'scope.json')))
