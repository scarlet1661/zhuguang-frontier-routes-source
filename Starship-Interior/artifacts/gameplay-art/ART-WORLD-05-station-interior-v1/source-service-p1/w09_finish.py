# ART-WORLD-05 candidate-service-p1 (Claude, MAIN432): read-only check and packaging (numpy / PIL, no Blender).
#   check    reads the FBX files of a folder (work dir or package) and the frozen neighbours; never writes into the folder it checks: the report is printed,
#            and saved only when a path outside that folder is given
#   package  builds <package>.building, checks it, renames; refuses to overwrite
# Usage: python w09_finish.py <游戏 root> check <folder with fbx/ frames/ data/> [report.json]
#        python w09_finish.py <游戏 root> package <work dir> <package dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image
G, MODE, ROOT0 = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
R = 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-05-station-interior-v1/'; P0 = R + 'staging-p0'; MAT = R + 'candidate-material-p1'; CONP = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-05-service-detail-main432.json'
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
sys.path.insert(0, gp(P0 + '/source'))
import fbx_raw, w05_fbx, w04_geom as GE
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
def jd(o, p): json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
def r3(a): return [round(float(x), 3) for x in np.asarray(a).ravel()]
CON = jl(gp(CONP)); ASM = jl(gp(P0 + '/data/assembly.json')); CM = {m['piece']: m for m in CON['meshes']}; VIEW_BEFORE = MAT + '/frames/W05P1_view_after.png'
def geo(path):
    top = fbx_raw.parse_fbx(path); objs = fbx_raw.find(top, 'Objects')[0][2]; g = fbx_raw.find(objs, 'Geometry')[0]; L = lambda kind: fbx_raw.find(g[2], kind); f = lambda n, k: fbx_raw.find(n[2], k)[0][1][0]; uvs = L('LayerElementUV'); uv = uvs[0]; nm = L('LayerElementNormal')[0]
    pi = np.array(f(g, 'PolygonVertexIndex')); vi = np.where(pi < 0, -pi - 1, pi); assert (pi.reshape(-1, 3)[:, 2] < 0).all(), 'not triangles'; N = np.array(f(nm, 'Normals')).reshape(-1, 3); ix = fbx_raw.find(nm[2], 'NormalsIndex'); N = N[np.array(ix[0][1][0])] if ix else N; N = N[vi] if f(nm, 'MappingInformationType') == b'ByVertice' else N
    gs = fbx_raw.props70(fbx_raw.find(top, 'GlobalSettings')[0]); V = np.array(f(g, 'Vertices')).reshape(-1, 3)
    return {'V': V, 'F': vi.reshape(-1, 3), 'T': V[vi].reshape(-1, 3, 3), 'UV': np.array(f(uv, 'UV')).reshape(-1, 2)[np.array(f(uv, 'UVIndex'))].reshape(-1, 3, 2), 'uvLayers': len(uvs), 'N': N.reshape(-1, 3, 3), 'mats': [m[1][1].split(b'\x00')[0].decode() for m in fbx_raw.find(objs, 'Material')],
            'matIdx': np.array(f(L('LayerElementMaterial')[0], 'Materials')), 'lcl': fbx_raw.props70(fbx_raw.find(objs, 'Model')[0]).get('Lcl Rotation'), 'usf': gs['UnitScaleFactor'], 'axes': [gs[k][0] for k in ('CoordAxis', 'CoordAxisSign', 'FrontAxis', 'FrontAxisSign', 'UpAxis', 'UpAxisSign')], 'tangents': len(L('LayerElementTangent'))}
def key(T): return {tuple(sorted(tuple(np.round(v, 4)) for v in t)) for t in T}
def run(ROOT):
    CHK = []
    def chk(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail}); print('  %s %s | %s' % ('ok  ' if ok else 'FAIL', name, json.dumps(detail, ensure_ascii=False)[:320]), flush=True)
    src = CON['source']; ident = {'stagingP0': sha(gp(P0 + '/SHA256SUMS.txt')), 'assembly': sha(gp(P0 + '/data/assembly.json')), 'materialCandidate': sha(gp(MAT + '/SHA256SUMS.txt')), 'bindings': sha(gp(MAT + '/data/bindings.json')), 'baseFbx': {k: sha(gp(m['source'])) for k, m in CM.items()}}
    chk('references: frozen interior, its assembly, the material candidate and its bindings, the four base FBX, all by the SHA of the contract', ident['stagingP0'] == src['sha256sums'] and ident['assembly'] == src['assemblySHA256'] and ident['materialCandidate'] == src['materialSHA256SUMS'] and ident['bindings'] == src['bindingsSHA256'] and all(ident['baseFbx'][k] == m['sha256'] for k, m in CM.items()),
        dict(ident, contract=sha(gp(CONP)), materialStatus='author candidate, not installed, not accepted'))
    fb = sorted(os.listdir(os.path.join(ROOT, 'fbx'))); NEW = {}; res = {}; okp = fb == sorted(k + '.fbx' for k in CM)
    for f in fb:
        k = f[:-4]; m = CM[k]; a, b = geo(gp(m['source'])), geo(os.path.join(ROOT, 'fbx', f)); NEW[k] = b; L = b['T'][:, :, [1, 0, 2]]; got = np.array([L.reshape(-1, 3).min(0), L.reshape(-1, 3).max(0)]); bounds = np.array(m['boundsPieceLocalUeCm'], float)
        r = {'triangles': int(len(b['F'])), 'trianglesMax': m['trianglesMax'], 'trianglesBefore': int(len(a['F'])), 'slots': b['mats'], 'slotsAsContract': b['mats'] == m['slots'] == a['mats'], 'everySlotUsed': sorted(set(b['matIdx'].tolist())) == list(range(len(b['mats']))),
             'node': a['lcl'] == b['lcl'] and a['usf'] == b['usf'] and a['axes'] == b['axes'], 'boundsPieceLocalUeCm': [r3(got[0]), r3(got[1])], 'boundsMaxDiffCm': round(float(np.abs(got - bounds).max()), 5), 'degenerateForUnreal': int(len(GE.ue_drops(L)))}
        res[k] = r; okp &= r['triangles'] <= m['trianglesMax'] and r['slotsAsContract'] and r['everySlotUsed'] and r['node'] and r['boundsMaxDiffCm'] <= 0.01 and r['degenerateForUnreal'] == 0
    tot = sum(v['triangles'] for v in res.values())
    chk('scale, pivot frame, slots and envelope: the four pieces keep unit, axes, node, slot names and order, and the exact local bounds; triangles within each budget; nothing Unreal would drop', okp and tot <= CON['budgets']['uniqueMeshTrianglesMax'], dict(res, total=tot, totalMax=CON['budgets']['uniqueMeshTrianglesMax']))
    nr = {}; okn = True
    for k, b in NEW.items():
        T = b['T']; fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fn /= np.linalg.norm(fn, axis=1)[:, None]; ang = np.degrees(np.arccos(np.clip((b['N'] * fn[:, None, :]).sum(2), -1, 1))); ln = np.linalg.norm(b['N'], axis=2)
        e = np.concatenate([b['F'][:, [0, 1]], b['F'][:, [1, 2]], b['F'][:, [2, 0]]]); und = np.sort(e, 1); u, cnt = np.unique(und, axis=0, return_counts=True); d, dc = np.unique(e, axis=0, return_counts=True); vol = float(np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6)
        nr[k] = {'cornerNormalToFaceNormalMaxDeg': round(float(ang.max()), 4), 'normalLengthRange': [round(float(ln.min()), 5), round(float(ln.max()), 5)], 'edgesNotSharedByExactlyTwoTriangles': int((cnt != 2).sum()), 'edgesUsedTwiceInTheSameDirection': int((dc != 1).sum()), 'signedVolumeCm3': round(vol, 1)}
        okn &= ang.max() < 0.5 and abs(ln - 1).max() < 1e-3 and (cnt == 2).all() and (dc == 1).all() and vol > 0
    chk('normals and visible faces: every part is closed and wound outwards (each edge shared by two triangles in opposite directions, positive volume); corner normals are the face normals (flat faces, sharp cut edges)', okn, nr)
    ur = {}; oku = True
    for k, b in NEW.items():
        T, UV = b['T'], b['UV']; a3 = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; e1, e2 = UV[:, 1] - UV[:, 0], UV[:, 2] - UV[:, 0]; a2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2; cm = np.sqrt(a3 / np.maximum(a2, 1e-30))
        ur[k] = {'uvLayers': b['uvLayers'], 'tangentLayers': b['tangents'], 'cmPerUvUnitRange': [round(float(cm.min()), 3), round(float(cm.max()), 3)], 'uvRange': [r3(UV.reshape(-1, 2).min(0)), r3(UV.reshape(-1, 2).max(0))]}
        oku &= b['uvLayers'] == 1 and b['tangents'] >= 1 and np.isfinite(UV).all() and abs(cm.min() - 400) < 2.9 and abs(cm.max() - 400) < 166
    chk('UV0 and tangents: one UV layer, tangents written, 400 cm per UV unit on axis-aligned faces (the cut faces are projected along their main axis: up to 527 cm per unit on the small corner cuts)', oku, ur)
    C = NEW['SM_W05_Counter']['T'][:, :, [1, 0, 2]]; n = -np.cross(C[:, 1] - C[:, 0], C[:, 2] - C[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]
    def plane(axis, value, sign):
        s = (np.abs(C[:, :, axis] - value).max(1) < 1e-4) & (n[:, axis] * sign > 0.999); P = C[s].reshape(-1, 3); return {'triangles': int(s.sum()), 'min': r3(P.min(0)) if s.any() else None, 'max': r3(P.max(0)) if s.any() else None}
    front, top = plane(1, -47.0, -1), plane(2, 105.0, 1); tri, owner = [], []
    for e in ASM['instances']:
        L = NEW[e['piece']]['T'][:, :, [1, 0, 2]] if e['piece'] in NEW else w05_fbx.read(gp(P0 + '/' + e['fbx']))['localUe']; T = w05_fbx.place(L, e); tri.append(T); owner += ['%s@%s' % (e['piece'], e['id'][-3:])] * len(T)
    T = np.concatenate(tri); own = np.array(owner, object); site = lambda nm: [T[own == o] for o in sorted(set(owner)) if o.startswith(nm)]; AP = {'minUeCm': [1022.0, 10300.0, -62.0], 'maxUeCm': [1050.0, 10700.0, 83.0]}
    hits = int(GE.tri_box_hits(site('SM_W05_SupplyBooth')[0], np.array(AP['minUeCm']) + 0.01, np.array(AP['maxUeCm']) - 0.01).sum()); a, b = geo(gp(CM['SM_W05_SupplyBooth']['source'])), NEW['SM_W05_SupplyBooth']; ka = {}
    for t, uv in zip(a['T'], a['UV']): ka[tuple(sorted(tuple(np.round(v, 4)) for v in t))] = sorted(tuple(np.round(x, 5)) for x in uv)
    same = sum(1 for t, uv in zip(b['T'], b['UV']) if ka.get(tuple(sorted(tuple(np.round(v, 4)) for v in t))) == sorted(tuple(np.round(x, 5)) for x in uv))
    keep = {'counterCustomerFace': dict(front, plane='local y -47'), 'counterTop': dict(top, plane='local z 105', note='the wear nosings carry the 105 cm height on both long edges; the slab between them is 0.6 cm lower (104.4)'),
            'supplyOpeningClearBox': dict(AP, boothTrianglesInside=hits, what='the opening above the frozen sill trim and under the head trim, from the hall wall 28 cm into the booth'), 'boothFrozenWallAndRoofTrianglesKeptWithTheirUv': same, 'boothFrozenTriangles': int(len(a['T'])),
            'boothTable': 'table top site Z -63.4 (1.4 cm under the top of the frozen sill trim), from X 1038 to the storage doors at X 1110.5, wall to wall: no standing area is left in the booth'}
    chk('kept faces: counter height 105 cm and customer-side face at local y -47 over the full 620 cm; supply opening free; the three booth walls and the roof (collision proposal) are the frozen triangles with their UV0', front['triangles'] > 0 and front['min'][0] == -310 and front['max'][0] == 310 and top['triangles'] > 0 and top['min'][0] == -310 and top['max'][0] == 310 and hits == 0 and same == 48, keep)
    cop = GE.coplanar_pairs(T / 100.0, owner=owner); z = lambda nm, i=0: site(nm)[i].reshape(-1, 3)
    joints = {'assemblyTriangles': int(len(T)), 'coplanarOverlapsOver1mm2': len(cop), 'list': [str(h) for h in cop[:10]], 'counterIntoFloorCm': round(float(-165 - z('SM_W05_Counter')[:, 2].min()), 3), 'benchIntoFloorCm': round(float(-165 - z('SM_W05_Bench')[:, 2].min()), 3), 'backboardIntoCounterWallCm': round(float(z('SM_W05_CounterBackboard')[:, 1].max() - 11200), 3),
              'gapBetweenTheTwoCounterModulesCm': round(float(z('SM_W05_Counter', 1)[:, 0].min() - z('SM_W05_Counter')[:, 0].max()), 3), 'boothFootInFloorCm': round(float(-165 - z('SM_W05_SupplyBooth')[:, 2].min()), 3)}
    chk('joints with the unchanged neighbours: the four pieces placed by the frozen assembly among the 13 frozen pieces; no two overlapping faces share a plane; the sinks into floor and wall are those of staging-p0', len(cop) == 0 and joints['counterIntoFloorCm'] == 3 and joints['benchIntoFloorCm'] == 3 and joints['backboardIntoCounterWallCm'] == 4 and joints['gapBetweenTheTwoCounterModulesCm'] == 12 and joints['boothFootInFloorCm'] == 9, joints)
    EX = jl(os.path.join(ROOT, 'data', 'export.json')); fr = EX['frames']; files = [f[t] for f in fr for t in ('before', 'after') if t in f]
    chk('frames: three views at 1280 x 720, five frames rendered; the view-corner "before" is the frozen candidate-material-p1 frame named by SHA', len(fr) == 3 <= CON['budgets']['previewPairsMax'] and len(files) == 5 and all(Image.open(os.path.join(ROOT, f.replace('/', os.sep))).size == (1280, 720) for f in files) and os.path.exists(gp(VIEW_BEFORE)),
        {'views': [f['view'] for f in fr], 'rendered': files, 'viewBefore': {'path': VIEW_BEFORE, 'sha256': sha(gp(VIEW_BEFORE))}})
    sl = os.path.join(ROOT, 'SHA256SUMS.txt')
    if os.path.exists(sl):
        rows = [l.rstrip('\n').split('  ', 1) for l in open(sl, encoding='utf-8') if l.strip()]; bad = [p for h, p in rows if sha(os.path.join(ROOT, p.replace('/', os.sep))) != h]; allf = sorted(os.path.relpath(os.path.join(d, f), ROOT).replace(os.sep, '/') for d, _, fs in os.walk(ROOT) for f in fs)
        chk('package: every file is in SHA256SUMS.txt and matches it', not bad and set(allf) - {p for h, p in rows} == {'SHA256SUMS.txt'} and {p for h, p in rows} <= set(allf), {'files': len(rows), 'mismatch': bad})
    return CHK, res, ident, keep, joints
NOT = ['Unreal import, tangent basis and compression', 'the look under the game lights and with the installed materials', 'walking, collision and reach at the counter and the supply window', 'glass, services, saves']
if MODE == 'check':
    CHK = run(ROOT0)[0]; p = sum(c['passed'] for c in CHK); rep = {'task': 'ART-WORLD-05 candidate-service-p1 (MAIN432)', 'passed': p, 'total': len(CHK), 'checks': CHK, 'method': 'read-only, numpy / PIL; raw FBX read; nothing is written into the checked folder', 'notChecked': NOT}
    if len(sys.argv) > 4: assert not os.path.abspath(sys.argv[4]).lower().startswith(os.path.abspath(ROOT0).lower() + os.sep), 'the report must be written outside the checked folder'; jd(rep, sys.argv[4])
    print('W09_CHECK %d/%d' % (p, len(CHK))); sys.exit(0 if p == len(CHK) else 1)
WORK, PKG = ROOT0, sys.argv[4]; assert os.path.normcase(os.path.abspath(PKG)) == os.path.normcase(os.path.abspath(gp(CON['output']))) and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
req = open(gp('Starship-Unreal-Lab/Docs/ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]; assert 'MAIN432' in top,'the top MAIN section changed: read it again\n' + top[:300]
for d in ('fbx', 'frames', 'data', 'source'): os.makedirs(os.path.join(BLD, d))
EX = jl(os.path.join(WORK, 'data', 'export.json')); BU = jl(os.path.join(WORK, 'data', 'build.json'))
for k in CM: shutil.copyfile(os.path.join(WORK, 'fbx', k + '.fbx'), os.path.join(BLD, 'fbx', k + '.fbx'))
for f in EX['frames']:
    for t in ('before', 'after'):
        if t in f: shutil.copyfile(os.path.join(WORK, f[t].replace('/', os.sep)), os.path.join(BLD, f[t].replace('/', os.sep)))
for f in ('build.json', 'export.json'): shutil.copyfile(os.path.join(WORK, 'data', f), os.path.join(BLD, 'data', f))
for f in ('w09_kit.py', 'w09_parts.py', 'w09_build.py', 'w09_blend.py', 'w09_finish.py'): shutil.copyfile(os.path.join(SRC, f), os.path.join(BLD, 'source', f))
BIND = [b for m in CON['meshes'] for b in m['bindings']]; allb = jl(gp(MAT + '/data/bindings.json')); blob = json.dumps(allb, ensure_ascii=False); assert all(b['instance'] in blob for b in BIND)
jd({'schema': 'w05-service-p1-bindings/1', 'note': 'no new binding, slot, instance or texture. The four pieces keep the per-slot instances of candidate-material-p1, which is an author candidate: not installed, not accepted by engineering.',
    'bindingsFile': {'path': MAT + '/data/bindings.json', 'sha256': sha(gp(MAT + '/data/bindings.json'))}, 'materialPackage': {'path': MAT + '/SHA256SUMS.txt', 'sha256': sha(gp(MAT + '/SHA256SUMS.txt'))}, 'bindings': BIND}, os.path.join(BLD, 'data', 'bindings-ref.json'))
jd({'schema': 'w05-service-p1-replacement-map/1', 'rule': 'replace the four FBX of the same name; everything else of the interior stays as it is and is named here by path (from the 游戏 root) and SHA256. To go back, use the base file of each row.',
    'replace': [{'piece': k, 'role': m['role'], 'instances': [i['id'] for i in m['instances']], 'base': {'path': m['source'], 'sha256': m['sha256'], 'triangles': next(p['triangles'] for p in ASM['pieces'] if p['piece'] == k)},
                 'candidate': {'path': CON['output'] + '/fbx/' + k + '.fbx', 'sha256': sha(os.path.join(BLD, 'fbx', k + '.fbx')), 'triangles': BU['pieces'][k]['triangles']}, 'slots': m['slots'], 'boundsPieceLocalUeCm': m['boundsPieceLocalUeCm']} for k, m in CM.items()],
    'unchanged': {'assembly': {'path': P0 + '/data/assembly.json', 'sha256': sha(gp(P0 + '/data/assembly.json'))}, 'collisionProposal': {'path': P0 + '/data/collision-proposal.json', 'sha256': sha(gp(P0 + '/data/collision-proposal.json'))}, 'markers': {'path': P0 + '/data/markers.json', 'sha256': sha(gp(P0 + '/data/markers.json'))},
                  'pieces': [{'piece': p['piece'], 'path': (MAT if os.path.exists(gp(MAT + '/fbx/' + p['piece'] + '.fbx')) else P0) + '/fbx/' + p['piece'] + '.fbx', 'sha256': sha(gp((MAT if os.path.exists(gp(MAT + '/fbx/' + p['piece'] + '.fbx')) else P0) + '/fbx/' + p['piece'] + '.fbx'))} for p in ASM['pieces'] if p['piece'] not in CM],
                  'texturesSignsAndInstances': {'path': MAT + '/SHA256SUMS.txt', 'sha256': sha(gp(MAT + '/SHA256SUMS.txt')), 'status': 'author candidate, not installed'}},
    'viewBeforeFrame': {'path': VIEW_BEFORE, 'sha256': sha(gp(VIEW_BEFORE))}}, os.path.join(BLD, 'data', 'replacement-map.json'))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(SRC, 'README-service-p1.md'), encoding='utf-8').read().replace('\r\n', '\n'))
CHK, res, ident, keep, joints = run(BLD); p = sum(c['passed'] for c in CHK); assert p == len(CHK), 'check failed'
jd({'task': 'ART-WORLD-05 candidate-service-p1 (MAIN432)', 'passed': p, 'total': len(CHK), 'checks': CHK, 'method': 'read-only, numpy / PIL; raw FBX read; written once by the packaging step before the SHA list', 'notChecked': NOT}, os.path.join(BLD, 'data', 'check.json'))
jd({'package': 'ART-WORLD-05-station-interior-v1/candidate-service-p1', 'task': 'MAIN432 service area structure: counter, counter backboard, supply booth; backup bench', 'contract': {'path': CONP, 'sha256': sha(gp(CONP))}, 'base': {'path': P0 + '/SHA256SUMS.txt', 'sha256': ident['stagingP0']},
    'materialDependency': {'path': MAT + '/SHA256SUMS.txt', 'sha256': ident['materialCandidate'], 'status': 'author candidate, not installed, not accepted'}, 'fbx': {k + '.fbx': {'sha256': sha(os.path.join(BLD, 'fbx', k + '.fbx')), 'triangles': res[k]['triangles'], 'trianglesMax': res[k]['trianglesMax'], 'base': CM[k]['sha256']} for k in CM},
    'newTextures': 0, 'newMaterialSlots': 0, 'newMaterialInstances': 0, 'geometryLods': 1, 'attempts': {'used': 1, 'allowed': 2}, 'checks': '%d/%d' % (p, len(CHK)), 'source': {f: sha(os.path.join(BLD, 'source', f)) for f in sorted(os.listdir(os.path.join(BLD, 'source')))},
    'cpuOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(files + ['FILELIST.txt', 'SHA256SUMS.txt']) + '\n'); files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
CHK2 = run(BLD)[0]; assert all(c['passed'] for c in CHK2) and len(CHK2) == len(CHK) + 1; os.rename(BLD, PKG); print('W09_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
