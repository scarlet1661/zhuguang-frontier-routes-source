# ART-K01-01 starboard fore hull (Claude, MAIN416): checks of the material-only candidate (numpy + PIL, no Blender). Writes data/checks.json,
# data/protection.json (the comparison with the base for everything that must not change) and data/oblique-coverage.json.
#   inputs      contract, base FBX, scope table and every reuse source by SHA; the selection is the contract list
#   records     the candidate FBX against the base, record by record (raw bytes): only the three edited arrays, the two counts, one material
#               record and one connection differ; Vertices, PolygonVertexIndex, Edges, Normals, both Tangent / Binormal layers and UV1 are the same bytes
#   decoded     6,979 triangles, five slots in order, the new slot on the selected triangles only, UV0 of every other corner unchanged
#   selection   every contract face is on the new slot at the source position; the door, pending and aft faces of the prep table are not
#   page        selected UV0 inside the page, no two triangles over one texel, every island owns >= 8 px, one texel scale
#   textures    two 1K RGB files; role values equal the installed port page; no metal, no fine noise; AO inside ORM.R only
#   second read Blender's FBX importer sees the same differences (data/blender-import.json)
# Usage: python k6_check.py <游戏 root> <source dir> <params json> <work dir> <render dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
G, SRC, PARAMS, OUT, REN = sys.argv[1:6]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx, k6_fbxio as fx
PR = json.load(open(PARAMS, encoding='utf-8')); PID = PR['part']; ART = 'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
checks = []
def chk(name, ok, detail=None): checks.append({'name': name, 'ok': bool(ok), 'detail': detail}); print(('ok    ' if ok else 'FAIL  ') + name, flush=True)
CON = jl(gp(PR['contract'])); BASEP = gp(PR['base']['fbx']); SCOPEP = gp(PR['scope']['path']); FBXP = os.path.join(OUT, 'fbx', PID + '.fbx'); SCOPE = jl(SCOPEP)
FM = jl(os.path.join(OUT, 'data', 'face-map.json')); TL = jl(os.path.join(OUT, 'data', 'textures-log.json')); ISL = jl(os.path.join(OUT, 'data', 'uv-islands.json')); LOOK = jl(os.path.join(SRC, 'k6_look.json'))
SEL = sorted(SCOPE['faceLists'][PR['scope']['selection']]); S = PR['atlas']['size']; NEW = PR['slots'].index(PR['newSlot'])
# ---------------------------------------------------------------- inputs
chk('base FBX is the contract file (%s)' % PR['base']['sha256'][:8], sha(BASEP) == CON['baseFbx']['sha256'] == PR['base']['sha256'], {'path': PR['base']['fbx'], 'sha256': sha(BASEP)})
chk('scope table is the contract file (%s)' % PR['scope']['sha256'][:8], sha(SCOPEP) == CON['sourceScope']['sha256'] == PR['scope']['sha256'], {'path': PR['scope']['path'], 'sha256': sha(SCOPEP)})
chk('selection = the 598 contract source faces (prep faceLists.proposedFore)', SEL == sorted(CON['sourceScope']['sourceFaceIds']) and len(SEL) == 598 and [f[0] for f in FM['faces']] == SEL, {'faces': len(SEL)})
REUSE = []
for r in CON['reuse']: p = gp(r['path']); REUSE.append({'path': r['path'], 'sha256': r['sha256'], 'verified': os.path.exists(p) and sha(p) == r['sha256'], 'what': r['what']})
chk('every reuse source of the contract is present with its SHA (%d files)' % len(REUSE), all(r['verified'] for r in REUSE), [r['path'] for r in REUSE if not r['verified']])
chk('look values are the frozen port values (k6_look.json = source-port/k2_look.json)', sha(os.path.join(SRC, 'k6_look.json')) == next(r['sha256'] for r in CON['reuse'] if r['path'].endswith('k2_look.json')))
# ---------------------------------------------------------------- records: candidate against base, raw bytes
bd = fx.read(BASEP); cd = fx.read(FBXP); bn = dict(fx.walk(bd['top'])); cn = dict(fx.walk(cd['top']))
def raw(n): return b''.join(n.props)
GEO = 'Objects[0]/Geometry[0]/'; EDIT = {GEO + 'LayerElementMaterial[0]/Materials[0]', GEO + 'LayerElementUV[0]/UV[0]', GEO + 'LayerElementUV[0]/UVIndex[0]', 'Definitions[0]/Count[0]', 'Definitions[0]/ObjectType[3]/Count[0]'}
differ = {p for p in bn if p in cn and raw(bn[p]) != raw(cn[p])}; onlyc = sorted(p for p in cn if p not in bn); onlyb = sorted(p for p in bn if p not in cn)
chk('record by record: only the material indices, the UV0 values and indices and the two object counts differ from the base', differ == EDIT and not onlyb, {'differ': sorted(differ), 'missing': onlyb})
newm = 'Objects[0]/Material[%d]' % NEW; oldm = 'Objects[0]/Material[%d]' % (NEW - 1); newc = 'Connections[0]/C[%d]' % (NEW + 2)
sub = [p for p in onlyc if p.startswith(newm)]; same_sub = all(raw(cn[p]) == raw(bn[oldm + p[len(newm):]]) for p in sub if p != newm)
chk('added records: one material (a copy of the mat_k01port record, own id and name) and its connection to the model, nothing else',
    set(onlyc) == set(sub) | {newc} and newm in sub and same_sub and cn[newm].props[2:] == bn[oldm].props[2:] and fx.value(cn[newm].props[1]) == PR['newSlot'].encode() + b'\x00\x01Material'
    and fx.value(cn[newc].props[1]) == fx.value(cn[newm].props[0]) and fx.value(cn[newc].props[2]) == fx.value(cn['Objects[0]/Model[0]'].props[0]), {'added': len(onlyc)})
KEPT = {}
for p, n in bn.items():
    if p.startswith(GEO) and n.props and chr(n.props[0][0]) in 'fdlib' and p not in EDIT: KEPT[p[len(GEO):]] = {'values': int(len(fx.value(n.props[0]))), 'sha256': hashlib.sha256(raw(n)).hexdigest(), 'sameBytes': raw(cn[p]) == raw(n)}
need = ['Vertices[0]', 'PolygonVertexIndex[0]', 'Edges[0]', 'LayerElementNormal[0]/Normals[0]', 'LayerElementNormal[0]/NormalsIndex[0]', 'LayerElementBinormal[0]/Binormals[0]', 'LayerElementTangent[0]/Tangents[0]',
        'LayerElementBinormal[1]/Binormals[0]', 'LayerElementTangent[1]/Tangents[0]', 'LayerElementUV[1]/UV[0]', 'LayerElementUV[1]/UVIndex[0]']
chk('vertices, polygons, edges, normals, both tangent / binormal layers and UV1 keep the base bytes (%d arrays)' % len(KEPT), all(k in KEPT for k in need) and all(v['sameBytes'] for v in KEPT.values()), KEPT)
chk('model record, global settings and header are the base bytes', all(raw(bn[p]) == raw(cn[p]) for p in bn if not p.startswith(GEO) and p not in EDIT) and bd['footId'] == cd['footId'])
# ---------------------------------------------------------------- decoded
base = k1_fbx.batch_models(BASEP)[PID]; cand = k1_fbx.batch_models(FBXP)[PID]; src = k1_fbx.batch_models(gp(PR['source']['fbx']), wanted={PID})[PID]
TRI = np.array([f[1] for f in FM['faces']]); selm = np.zeros(len(base['starts']), bool); selm[TRI] = True; CI = cand['starts'][:, None] + np.arange(3)[None, :]; csel = np.zeros(len(cand['corners']), bool); csel[CI[selm].ravel()] = True
chk('%d triangles (contract %d), slots %s' % (len(cand['starts']), CON['triangles'], ' / '.join(cand['slots'])), len(cand['starts']) == CON['triangles'] == len(base['starts']) and cand['slots'] == CON['slots'] and (cand['sizes'] == 3).all())
chk('positions, corner order, corner normals, outline box and local transform equal the base', np.array_equal(cand['V'], base['V']) and np.array_equal(cand['corners'], base['corners']) and np.array_equal(cand['starts'], base['starts'])
    and np.array_equal(cand['N'], base['N']) and cand['lcl'] == base['lcl'], {'boundsM': [base['V'].min(0).round(6).tolist(), base['V'].max(0).round(6).tolist()], 'modelProperties': sorted(base['lcl']),
     'lclTranslation': base['lcl'].get('Lcl Translation', 'not written in either file = 0, 0, 0')})
chk('material index changes on the %d selected triangles only, all to slot %d (%s)' % (len(TRI), NEW, PR['newSlot']),
    np.array_equal(np.nonzero(cand['mat'] != base['mat'])[0], np.sort(TRI)) and (cand['mat'][TRI] == NEW).all() and set(base['mat'][TRI].tolist()) <= {0, 1},
    {'slotCounts': {'base': np.bincount(base['mat'], minlength=NEW + 1).tolist(), 'candidate': np.bincount(cand['mat'], minlength=NEW + 1).tolist()}})
chk('UV0 of every unselected corner and UV1 of every corner equal the base (%d corners untouched)' % int((~csel).sum()),
    np.array_equal(cand['UV']['UVMap'][~csel], base['UV']['UVMap'][~csel]) and np.array_equal(cand['UV']['SourceProjection'], base['UV']['SourceProjection']) and len(cand['UV']) == 2 == len(base['UV']))
uvb = fx.value(bn[GEO + 'LayerElementUV[0]/UV[0]'].props[0]); uvc = fx.value(cn[GEO + 'LayerElementUV[0]/UV[0]'].props[0]); ib = fx.value(bn[GEO + 'LayerElementUV[0]/UVIndex[0]'].props[0]); ic = fx.value(cn[GEO + 'LayerElementUV[0]/UVIndex[0]'].props[0])
chk('UV0 table: the base entries stay in place, new entries are appended, only selected corners point at them', np.array_equal(uvc[:len(uvb)], uvb) and np.array_equal(np.nonzero(ib != ic)[0], np.nonzero(csel)[0]) and (ic[csel] >= len(uvb) // 2).all()
    and (ic[~csel] < len(uvb) // 2).all(), {'baseEntries': len(uvb) // 2, 'added': (len(uvc) - len(uvb)) // 2, 'selectedCorners': int(csel.sum())})
# ---------------------------------------------------------------- selection against the source and the prep table
def tri_pos(mm, ids=None): c = mm['starts'][:, None] + np.arange(3)[None, :]; return mm['V'][mm['corners'][c if ids is None else c[ids]]]
exact = np.array_equal(tri_pos(src, np.array(SEL)), tri_pos(cand, TRI)); roles_ok = all(PR['roles'][f[2]] == f[3] and cand['slots'][base['mat'][f[1]]] == f[2] for f in FM['faces'])
chk('every selected source face sits on its candidate triangle at the same positions; its role follows the installed slot rule (mat_0239 hullPaint, mat_0237 structure)', exact and roles_ok and len(set(TRI.tolist())) == 598,
    {'roles': {r: sum(1 for f in FM['faces'] if f[3] == r) for r in sorted(set(f[3] for f in FM['faces']))}})
KB = {}
for i, t in enumerate(tri_pos(cand)): KB.setdefault(tuple(sorted(tuple(np.round(v / 1e-5).astype(np.int64)) for v in t)), []).append(i)
def where(ids):
    out = []
    for t in tri_pos(src, np.array(ids)):
        c = KB.get(tuple(sorted(tuple(np.round(v / 1e-5).astype(np.int64)) for v in t)), []); assert len(c) == 1, len(c); out.append(c[0])
    return np.array(out)
PROT = {'mustExclude (door / stairs contact)': [e['face'] for e in SCOPE['mustExclude']], 'pendingEngineering (mounts, door span)': [e['face'] for e in SCOPE['pendingEngineering']],
        'proposedAft (aft of the door)': SCOPE['faceLists']['proposedAft']}
PR_ = {}
for k, ids in PROT.items(): w = where(ids); PR_[k] = {'sourceFaces': len(ids), 'onNewSlot': int((cand['mat'][w] == NEW).sum()), 'sameSlotAsBase': bool(np.array_equal(cand['mat'][w], base['mat'][w])), 'overlapWithSelection': len(set(ids) & set(SEL))}
chk('prep table: the 118 door / stairs faces, the 97 pending faces and the 1,398 aft faces are not selected and keep their slot',
    all(v['onNewSlot'] == 0 and v['sameSlotAsBase'] and v['overlapWithSelection'] == 0 for v in PR_.values()) and [v['sourceFaces'] for v in PR_.values()] == [118, 97, 1398], PR_)
sc = src['starts'][np.array(SEL)][:, None] + np.arange(3)[None, :]; sp = src['V'][src['corners'][sc]]; fnm = np.cross(sp[:, 1] - sp[:, 0], sp[:, 2] - sp[:, 0])
tw = (np.einsum('fcj,fj->fc', src['N'][sc], fnm) < 0) & (np.linalg.norm(fnm, axis=1)[:, None] > 1e-12)
chk('source twist corners inside the selection keep their explicit normals (%d corners on %d faces; all corner normals are the base ones)' % (int(tw.sum()), int(tw.any(1).sum())),
    np.array_equal(cand['N'], base['N']) and int(tw.sum()) == SCOPE['boundaries']['twistCornersInRule'], {'twistCorners': int(tw.sum()), 'prepTable': SCOPE['boundaries']['twistCornersInRule']})
# ---------------------------------------------------------------- the page
uvs = cand['UV']['UVMap'][CI[TRI]]; px = uvs[..., 0] * S - 0.5; py = (1.0 - uvs[..., 1]) * S - 0.5; B_ = PR['atlas']['borderPx']
chk('selected UV0 lies inside the page, at least %d px from its edge' % B_, uvs.min() * S >= B_ - 1e-3 and uvs.max() * S <= S - B_ + 1e-3, {'minPx': round(float(uvs.min() * S), 2), 'maxPx': round(float(uvs.max() * S), 2)})
def islands(u):
    par = list(range(len(u))); own = {}
    def root(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for t in range(len(u)):
        for k in range(3):
            e = tuple(sorted((tuple(np.round(u[t, k], 6)), tuple(np.round(u[t, (k + 1) % 3], 6)))))
            if e in own: par[root(t)] = root(own[e])
            else: own[e] = t
    return np.array([root(t) for t in range(len(u))])
isl = islands(uvs); M = np.full((S, S), -1, np.int64); CNT = np.zeros((S, S), np.int32); got = np.zeros(len(uvs), bool)
for t in range(len(uvs)):
    x0, x1 = max(int(np.floor(px[t].min())), 0), min(int(np.ceil(px[t].max())), S - 1); y0, y1 = max(int(np.floor(py[t].min())), 0), min(int(np.ceil(py[t].max())), S - 1)
    X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); X = X.ravel(); Y = Y.ravel(); (ax, ay), (bx, by), (cx, cy) = zip(px[t], py[t]); dd = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(dd) < 1e-12: continue
    l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / dd; l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / dd; l3 = 1 - l1 - l2
    m = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6); M[Y[m], X[m]] = isl[t]; got[t] = m.any(); st = (l1 > 1e-3) & (l2 > 1e-3) & (l3 > 1e-3); CNT[Y[st], X[st]] += 1
for t in np.nonzero(~got)[0]:                                                              # sub-texel slivers: the texel under the centroid (as the composer)
    x = int(np.clip(np.rint(px[t].mean()), 0, S - 1)); y = int(np.clip(np.rint(py[t].mean()), 0, S - 1))
    if M[y, x] < 0: M[y, x] = isl[t]
chk('no texel lies inside two triangles (no UV0 overlap on the page)', int(CNT.max()) <= 1, {'maxTrianglesOverATexel': int(CNT.max())})
def padding(M, cap=24):
    """grow every island one texel ring at a time (8-neighbour, all islands together); an island's padding = the last ring it grew alone"""
    lab = M.copy(); meet = {}; H, W_ = lab.shape
    for ring in range(1, cap + 1):
        new = lab.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0: continue
                s_ = np.full_like(lab, -1); s_[max(-dy, 0):H + min(-dy, 0), max(-dx, 0):W_ + min(-dx, 0)] = lab[max(dy, 0):H + min(dy, 0), max(dx, 0):W_ + min(dx, 0)]
                clash = (s_ >= 0) & (new >= 0) & (s_ != new)
                if clash.any():
                    for a, b in set(zip(s_[clash].tolist(), new[clash].tolist())):
                        for x in (a, b): meet.setdefault(x, ring - 1)
                take = (new < 0) & (s_ >= 0); new[take] = s_[take]
        lab = new
    return {i: meet.get(i, cap) for i in np.unique(M[M >= 0]).tolist()}
pads = padding(M); ys, xs = np.nonzero(M >= 0); edge = int(min(xs.min(), ys.min(), S - 1 - xs.max(), S - 1 - ys.max())); nisl = len(set(isl.tolist()))
UVP = {'page': S, 'islands': nisl, 'charts': len(ISL['charts']), 'minPaddingPx': int(min(pads.values())), 'islandsBelowMin': sum(1 for p in pads.values() if p < PR['atlas']['minPaddingPx']), 'minDistanceToPageEdgePx': edge,
       'pageCoverage': round(float((M >= 0).mean()), 4), 'rule': 'padding of an island = rings of texels it can grow (8-neighbour) before it touches another island; 24 = nothing met within 24 px'}
chk('own %d px page: every UV0 island owns >= %d px of padding (min %d px over %d islands, %d px to the page edge)' % (S, PR['atlas']['minPaddingPx'], UVP['minPaddingPx'], nisl, edge),
    UVP['islandsBelowMin'] == 0 and edge >= PR['atlas']['minPaddingPx'] and nisl == len(ISL['charts']) and S <= CON['textures']['maxSize'], UVP)
P3 = tri_pos(cand, TRI) * 100.0; a3 = np.linalg.norm(np.cross(P3[:, 1] - P3[:, 0], P3[:, 2] - P3[:, 0]), axis=1) / 2
a2 = np.abs((px[:, 1] - px[:, 0]) * (py[:, 2] - py[:, 0]) - (py[:, 1] - py[:, 0]) * (px[:, 2] - px[:, 0])) / 2; big = a3 > 1.0; dens = a2[big] / a3[big]
DEN = {'px2PerCm2': {'areaWeightedMean': round(float(a2[big].sum() / a3[big].sum()), 3), 'min': round(float(dens.min()), 3), 'max': round(float(dens.max()), 3)}, 'scalePxPerCm': ISL['scalePxPerCm'],
       'portPagePx2PerCm2': SCOPE['texelDensity']['portHullRegion']['texelsPerCm2'], 'selectedAreaM2': round(float(a3.sum() / 1e4), 2)}
chk('one texel scale for every chart (%.2f px per cm; per triangle %.2f - %.2f px2 per cm2, the port page has %.2f)' % (ISL['scalePxPerCm'], DEN['px2PerCm2']['min'], DEN['px2PerCm2']['max'], DEN['portPagePx2PerCm2']),
    dens.min() >= 0.70 * ISL['scalePxPerCm'] ** 2 and dens.max() <= 1.001 * ISL['scalePxPerCm'] ** 2, DEN)
# ---------------------------------------------------------------- textures
TD = os.path.join(OUT, 'textures'); names = sorted(os.listdir(TD)); bcp = os.path.join(TD, PR['material']['bc']); ormp = os.path.join(TD, PR['material']['orm'])
BC = Image.open(bcp); ORM = Image.open(ormp)
chk('two textures only, %d x %d 8 bit RGB: %s (sRGB), %s (linear, R = AO, G = roughness, B = metallic); no normal map' % (S, S, PR['material']['bc'], PR['material']['orm']),
    names == sorted([PR['material']['bc'], PR['material']['orm']]) and BC.size == ORM.size == (S, S) and BC.mode == ORM.mode == 'RGB' and S in (CON['textures']['preferredSize'], CON['textures']['maxSize']))
B8 = np.asarray(BC).astype(np.int16); O8 = np.asarray(ORM).astype(np.int16); ISM = M >= 0
pm = k1_fbx.batch_models(BASEP)[PID]; proles = jl(gp(ART + 'candidate-port-section-p0/data/roles.json'))[PID]
PB = np.asarray(Image.open(gp(ART + 'candidate-port-section-p0/textures/T_K01Port_BC.png')).convert('RGB')).astype(np.int16); PO = np.asarray(Image.open(gp(ART + 'candidate-port-section-p0/textures/T_K01Port_ORM.png')).convert('RGB')).astype(np.int16)
pc = pm['UV']['UVMap'][pm['starts'][:, None] + np.arange(3)[None, :]].mean(1); SP = PB.shape[0]; VS = {}
for role in ('hullPaint', 'structure'):
    k = np.array([r == role for r in proles]); x = np.clip((pc[k, 0] * SP).astype(int), 0, SP - 1); y = np.clip(((1 - pc[k, 1]) * SP).astype(int), 0, SP - 1); t = TL['perRole'][role]
    port = {'bcMedianSrgb8': [int(np.median(PB[y, x, c])) for c in range(3)], 'roughMedian8': int(np.median(PO[y, x, 1])), 'metalMedian8': int(np.median(PO[y, x, 2])), 'sampledTriangles': int(k.sum())}
    VS[role] = {'starboardFore': {q: t[q] for q in ('bcMedianSrgb8', 'roughMedian8', 'metalMedian8')}, 'portPage': port,
                'maxDiff8bit': int(max([abs(a - b) for a, b in zip(t['bcMedianSrgb8'], port['bcMedianSrgb8'])] + [abs(t['roughMedian8'] - port['roughMedian8']), abs(t['metalMedian8'] - port['metalMedian8'])]))}
chk('role values continue the installed port hull page (hullPaint and structure medians within 2 of 255)', all(v['maxDiff8bit'] <= 2 for v in VS.values()) and set(TL['perRole']) == {'hullPaint', 'structure'}, VS)
spread = max(b - a for st in TL['perRole'].values() for a, b in st['bcP5P95Srgb8'])
chk('no metal and no fine noise on the islands (metallic 0; base colour 5-95 %% spread at most %d of 255 per role)' % spread, int(O8[..., 2][ISM].max()) == 0 and spread <= 6, {'bcSpread8bit': spread, 'roughP5P95': {k: v['roughP5P95_8'] for k, v in TL['perRole'].items()}})
chk('AO only in ORM.R, floor %d of 255 (never multiplied into the base colour)' % round(LOOK['aoFloor'] * 255), int(O8[..., 0][ISM].min()) >= int(LOOK['aoFloor'] * 255) and TL['emptyAfterFill'] == 0,
    {'aoMedian8': {k: v['aoMedian8'] for k, v in TL['perRole'].items()}, 'aoP5_8': {k: v['aoP5_8'] for k, v in TL['perRole'].items()}})
# ---------------------------------------------------------------- second reader, CPU frames
BI = jl(os.path.join(OUT, 'data', 'blender-import.json'))
chk("second reader (Blender's FBX importer): same mesh, one more slot, the selection on it, UV0 changed on the selected loops only", BI['passed'] and BI['candidate']['polygons'] == CON['triangles'] and BI['materialIndex']['polygonsChanged'] == 598,
    {'importer': BI['importer'], 'materialIndex': BI['materialIndex'], 'uv0': BI['uv0']})
COV = {'changedMeans': 'max channel difference between the 1080 before / after CPU frames above 12 of 255, inside the mask of the selected faces', 'views': {}}
for v in ('engOblique', 'engRear'):
    Bf = np.asarray(Image.open(os.path.join(REN, 'before_%s.png' % v)).convert('RGB')).astype(np.int16); Af = np.asarray(Image.open(os.path.join(REN, 'after_%s.png' % v)).convert('RGB')).astype(np.int16)
    Mk = np.asarray(Image.open(os.path.join(REN, 'mask_%s.png' % v)).convert('RGB')).astype(np.int16); m = (Mk[..., 0] > 200) & (Mk[..., 1] < 60) & (Mk[..., 2] < 60); d = np.abs(Af - Bf).max(axis=2); yy, xx = np.nonzero(m)
    lum = Bf.mean(axis=2); light = m & (lum > 110); dark = m & (lum <= 110)
    COV['views'][v] = {'frame': [1920, 1080], 'selectedPixels': int(m.sum()), 'pixelBox': [int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())], 'prepTablePixelBox': SCOPE['summary']['fore']['views'][v]['pixelBox1920'],
                       'changedOver12Share': round(float((m & (d > 12)).sum() / m.sum()), 4), 'meanAbsChange8bit': round(float(d[m].mean()), 2),
                       'meanRgbBefore': [round(float(x), 1) for x in Bf[m].mean(0)], 'meanRgbAfter': [round(float(x), 1) for x in Af[m].mean(0)],
                       'lightPlatePixels': {'pixels': int(light.sum()), 'meanRgbBefore': [round(float(x), 1) for x in Bf[light].mean(0)], 'meanRgbAfter': [round(float(x), 1) for x in Af[light].mean(0)]},
                       'darkBandPixels': {'pixels': int(dark.sum()), 'meanRgbBefore': [round(float(x), 1) for x in Bf[dark].mean(0)], 'meanRgbAfter': [round(float(x), 1) for x in Af[dark].mean(0)]},
                       'outsideChangedOver12': int((~m & (d > 12)).sum())}
ob = COV['views']['engOblique']; pb = ob['prepTablePixelBox']
chk('CPU frames: the selected faces are where the prep table put them (engineering oblique camera, box within 12 px) and nothing outside them changes by more than shadows',
    max(abs(a - b) for a, b in zip(ob['pixelBox'], pb)) <= 12 and all(v['outsideChangedOver12'] <= 200 for v in COV['views'].values()), {k: {q: v[q] for q in ('selectedPixels', 'pixelBox', 'prepTablePixelBox', 'outsideChangedOver12')} for k, v in COV['views'].items()})
json.dump(COV, open(os.path.join(OUT, 'data', 'oblique-coverage.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'rule': 'the candidate FBX against its base (%s, SHA %s): what is the same and what was edited' % (PR['base']['fbx'], PR['base']['sha256']),
           'editedRecords': sorted(differ), 'addedRecords': onlyc, 'arraysWithBaseBytes': KEPT, 'slotCounts': {'slots': cand['slots'], 'base': np.bincount(base['mat'], minlength=NEW + 1).tolist(), 'candidate': np.bincount(cand['mat'], minlength=NEW + 1).tolist()},
           'corners': {'all': int(len(cand['corners'])), 'selected': int(csel.sum()), 'untouched': int((~csel).sum())}, 'prepTableProtected': PR_, 'twistCornersInSelection': int(tw.sum()),
           'tangents': 'both tangent / binormal layers are the base bytes (MAIN416: tangents unchanged); on the selected faces the UVMap layer therefore still describes the base UV0. M_K01_Surface has no normal input, so nothing reads it; a later normal map would need tangents recomputed for these faces at import.',
           'secondReader': 'data/blender-import.json'}, open(os.path.join(OUT, 'data', 'protection.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
passed = all(c['ok'] for c in checks)
json.dump({'passed': passed, 'part': PID, 'triangles': int(len(cand['starts'])), 'fbxSha256': sha(FBXP), 'uvPadding': UVP, 'texelDensity': DEN, 'textureVsPortPage': VS, 'reuse': REUSE, 'checks': checks},
          open(os.path.join(OUT, 'data', 'checks.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('K6_CHECK_DONE passed', passed, 'checks', len(checks), 'failed', [c['name'] for c in checks if not c['ok']])
