# ART-WORLD-06 relay restoration candidate-p0 (Claude, MAIN435): read-only check and packaging (numpy / PIL, no Blender).
#   check    reads the FBX of a folder (work dir or package) and the frozen site; never writes into the folder it checks: the report is printed, and saved
#            only when a path outside that folder is given
#   package  builds <package>.building, checks it, renames; refuses to overwrite
# Usage: python w10_finish.py <游戏 root> check <folder with fbx/ frames/ data/> [report.json]
#        python w10_finish.py <游戏 root> package <work dir> <package dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image
G, MODE, ROOT0 = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; GA = 'Starship-Interior/artifacts/gameplay-art/'
W04 = GA + 'ART-WORLD-04-outer-belt-v1/staging-p0'; W04M = GA + 'ART-WORLD-04-outer-belt-v1/candidate-material-p1'; LIB = GA + 'ART-WORLD-05-station-interior-v1/staging-p0/source'; KIT = GA + 'ART-WORLD-05-station-interior-v1/candidate-service-p1'; CONP = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-06-relay-restoration-main435.json'
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
sys.path.insert(0, gp(LIB))
import fbx_raw, w05_fbx, w04_geom as GE
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
def jd(o, p): json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
def r3(a): return [round(float(x), 3) for x in np.asarray(a).ravel()]
CON = jl(gp(CONP)); ASM = jl(gp(W04 + '/data/assembly.json'))['sites']['silent_relay']; INST = CON['instance']; M = CON['main']; NAME = M['mesh']; SRCF = W04 + '/' + INST['fbx']
def geo(path):
    top = fbx_raw.parse_fbx(path); objs = fbx_raw.find(top, 'Objects')[0][2]; g = fbx_raw.find(objs, 'Geometry')[0]; L = lambda kind: fbx_raw.find(g[2], kind); f = lambda n, k: fbx_raw.find(n[2], k)[0][1][0]; uvs = L('LayerElementUV'); uv = uvs[0]; nm = L('LayerElementNormal')[0]
    pi = np.array(f(g, 'PolygonVertexIndex')); vi = np.where(pi < 0, -pi - 1, pi); assert (pi.reshape(-1, 3)[:, 2] < 0).all(), 'not triangles'; N = np.array(f(nm, 'Normals')).reshape(-1, 3); ix = fbx_raw.find(nm[2], 'NormalsIndex'); N = N[np.array(ix[0][1][0])] if ix else N; N = N[vi] if f(nm, 'MappingInformationType') == b'ByVertice' else N
    gs = fbx_raw.props70(fbx_raw.find(top, 'GlobalSettings')[0]); V = np.array(f(g, 'Vertices')).reshape(-1, 3)
    return {'V': V, 'F': vi.reshape(-1, 3), 'T': V[vi].reshape(-1, 3, 3), 'UV': np.array(f(uv, 'UV')).reshape(-1, 2)[np.array(f(uv, 'UVIndex'))].reshape(-1, 3, 2), 'uvLayers': len(uvs), 'N': N.reshape(-1, 3, 3), 'mats': [m[1][1].split(b'\x00')[0].decode() for m in fbx_raw.find(objs, 'Material')],
            'matIdx': np.array(f(L('LayerElementMaterial')[0], 'Materials')), 'lcl': fbx_raw.props70(fbx_raw.find(objs, 'Model')[0]).get('Lcl Rotation'), 'usf': gs['UnitScaleFactor'], 'axes': [gs[k][0] for k in ('CoordAxis', 'CoordAxisSign', 'FrontAxis', 'FrontAxisSign', 'UpAxis', 'UpAxisSign')], 'tangents': len(L('LayerElementTangent'))}
def witnesses(b):
    L = b['V'][:, [1, 0, 2]]; out = []
    for ax, nm in ((0, '+x'), (1, '+y'), (2, '+z')): j = int(np.argmax(L[:, ax])); out.append({'extremeOfPieceLocalUe': nm, 'rawFbxCm': r3(b['V'][j]), 'pieceLocalUeCm': r3(L[j]), 'siteUeCmAtTheInstance': r3(w05_fbx.place(L[j][None, None, :], INST)[0, 0])})
    return out
def run(ROOT):
    CHK = []
    def chk(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail}); print('  %s %s | %s' % ('ok  ' if ok else 'FAIL', name, json.dumps(detail, ensure_ascii=False)[:320]), flush=True)
    refs = [{'path': r['path'], 'sha256': sha(gp(r['path'])), 'asContract': sha(gp(r['path'])) == r['sha256']} for r in CON['sourceReferences'] if os.path.exists(gp(r['path']))]; missing = [r['path'] for r in CON['sourceReferences'] if not os.path.exists(gp(r['path']))]
    chk('references: every source the contract names is present and has the SHA of the contract', not missing and all(r['asContract'] for r in refs), {'contract': sha(gp(CONP)), 'references': refs, 'missing': missing, 'materialStatus': 'ART-WORLD-04 candidate-material-p1: author candidate, not installed'})
    fb = sorted(os.listdir(os.path.join(ROOT, 'fbx'))); a, b = geo(gp(SRCF)), geo(os.path.join(ROOT, 'fbx', NAME + '.fbx')); L = b['T'][:, :, [1, 0, 2]]; got = np.array([L.reshape(-1, 3).min(0), L.reshape(-1, 3).max(0)])
    r = {'files': fb, 'triangles': int(len(b['F'])), 'trianglesMax': M['maxTriangles'], 'trianglesOfTheTornPanel': int(len(a['F'])), 'slots': b['mats'], 'slotsAsSource': b['mats'] == a['mats'] == M['slots'], 'everySlotUsed': sorted(set(b['matIdx'].tolist())) == [0, 1], 'node': a['lcl'] == b['lcl'] and a['usf'] == b['usf'] and a['axes'] == b['axes'],
         'boundsPieceLocalUeCm': [r3(got[0]), r3(got[1])], 'boundsMaxDiffCm': round(float(np.abs(got - np.array(M['boundsPieceLocalUeCm'], float)).max()), 5), 'degenerateForUnreal': int(len(GE.ue_drops(L))), 'axisWitnesses': witnesses(b)}
    chk('one FBX, one level: unit, axes and node of the source piece, its two slots in order, the exact local bounds, at most 600 triangles, nothing Unreal would drop', fb == [NAME + '.fbx'] and r['triangles'] <= M['maxTriangles'] and r['slotsAsSource'] and r['everySlotUsed'] and r['node'] and r['boundsMaxDiffCm'] <= M['boundsToleranceCm'] and r['degenerateForUnreal'] == 0, r)
    T = b['T']; fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fn /= np.linalg.norm(fn, axis=1)[:, None]; ang = np.degrees(np.arccos(np.clip((b['N'] * fn[:, None, :]).sum(2), -1, 1))); ln = np.linalg.norm(b['N'], axis=2)
    e = np.concatenate([b['F'][:, [0, 1]], b['F'][:, [1, 2]], b['F'][:, [2, 0]]]); u, cnt = np.unique(np.sort(e, 1), axis=0, return_counts=True); d, dc = np.unique(e, axis=0, return_counts=True); vol = float(np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6)
    chk('winding and normals: every part is closed and wound outwards (each edge shared by two triangles in opposite directions, positive volume); corner normals are the face normals', ang.max() < 0.5 and abs(ln - 1).max() < 1e-3 and (cnt == 2).all() and (dc == 1).all() and vol > 0,
        {'cornerNormalToFaceNormalMaxDeg': round(float(ang.max()), 4), 'edgesNotSharedByExactlyTwoTriangles': int((cnt != 2).sum()), 'edgesUsedTwiceInTheSameDirection': int((dc != 1).sum()), 'signedVolumeCm3': round(vol, 1)})
    ax = np.abs(fn).argmax(1); want = np.where((ax == 0)[:, None, None], T[:, :, [1, 2]], np.where((ax == 1)[:, None, None], T[:, :, [0, 2]], T[:, :, [0, 1]])) / 400.0; uerr = float(np.abs(b['UV'] - want).max())
    key = lambda t: tuple(sorted(tuple(np.round(v, 4)) for v in t)); ka = {key(t): sorted(tuple(np.round(x, 5)) for x in uv) for t, uv in zip(a['T'], a['UV'])}; kept = [k for t, uv, mi in zip(b['T'], b['UV'], b['matIdx']) for k in [key(t)] if mi == 1 and ka.get(k) == sorted(tuple(np.round(x, 5)) for x in uv)]           # dark slot only: the two frame bars
    kb = np.array([p for k in kept for p in k]).reshape(-1, 3)[:, [1, 0, 2]] if kept else np.zeros((0, 3))
    chk('UV0 and the kept frame: one UV layer, tangents written, UV0 is the 4 m box projection of the source piece; the bottom and the left frame bar of the torn panel are in the new piece as the same triangles with the same UV0', b['uvLayers'] == 1 and b['tangents'] >= 1 and uerr < 1e-5 and len(kept) == 24,
        {'uvLayers': b['uvLayers'], 'tangentLayers': b['tangents'], 'uv0MaxErrorAgainstTheRule': uerr, 'sourceTrianglesKeptWithTheirUv': len(kept), 'theirBoundsPieceLocalUeCm': [r3(kb.min(0)), r3(kb.max(0))] if len(kb) else None})
    site_new = w05_fbx.place(L, INST); tri, owner = [], []
    for e in ASM['instances']:
        Tw = site_new if e['id'] == INST['id'] else w05_fbx.place(w05_fbx.read(gp(W04 + '/' + e['fbx']))['localUe'], e); tri.append(Tw); owner += [e['id'] + ' ' + (NAME if e['id'] == INST['id'] else e['piece'])] * len(Tw)
    Ts = np.concatenate(tri); own = np.array(owner, object); cop = GE.coplanar_pairs(Ts / 100.0, owner=owner); lo, hi = np.array(INST['locationUeCm']) + [-300, -45, 1200], np.array(INST['locationUeCm']) + [1600, 45, 3040]; others = ~np.array([o.startswith(INST['id'] + ' ') for o in owner])
    hit = sorted(set(own[others][GE.tri_box_hits(Ts[others], lo, hi)].tolist())) + [e['id'] + ' ' + e['unit'] for e in ASM['reuse'] if (np.array(e['boundsUeCm'][0]) <= hi).all() and (np.array(e['boundsUeCm'][1]) >= lo).all()]
    KEEP = {'approach': [[-50000, -4500, -500], [50000, 4500, 3500]], 'pad': [[-7000, -6000, -185], [7000, 6000, 3500]]}; route = {k: int(GE.tri_box_hits(site_new, v[0], v[1]).sum()) for k, v in KEEP.items()}; sb = [r3(site_new.reshape(-1, 3).min(0)), r3(site_new.reshape(-1, 3).max(0))]
    chk('site: placed by the frozen instance silent_relay/004 the piece has the site bounds of the torn panel; nothing else of the site reaches into the filled region; no overlapping coplanar faces; approach and pad keep-clear boxes untouched', not cop and not hit and not any(route.values()) and float(np.abs(np.array(sb) - np.array(INST['boundsUeCm'])).max()) <= 0.01,
        {'siteBoundsUeCm': sb, 'filledRegionUeCm': [r3(lo), r3(hi)], 'otherPartsInTheFilledRegion': hit, 'coplanarOverlapsOver1mm2': len(cop), 'keepClearHits': route, 'reusedUnits': 'tested by their bounding boxes (conservative)', 'unchangedTornPanels': [e['id'] for e in ASM['instances'] if e['piece'] == INST['piece'] and e['id'] != INST['id']]})
    EX = jl(os.path.join(ROOT, 'data', 'export.json')); BU = jl(os.path.join(ROOT, 'data', 'build.json')); files = [f[t] for f in EX['frames'] for t in ('before', 'after')] + ['frames/W06P0_silhouettes.png']
    chk('frames: two before / after pairs at 1280 x 720 and the silhouette sheet of the backup item', len(EX['frames']) == 2 <= CON['resourceBudget']['maxCpuComparisonPairs'] and all(Image.open(os.path.join(ROOT, f.replace('/', os.sep))).size == (1280, 720) for f in files[:4]) and os.path.exists(os.path.join(ROOT, files[4].replace('/', os.sep))) and len(BU['silhouettes']['rows']) == 3,
        {'views': [f['view'] for f in EX['frames']], 'files': files, 'silhouettePixels': [{'distanceM': s['distanceM'], 'damaged': s['damaged']['pixels'], 'restored': s['restored']['pixels'], 'boxPxRestored': s['restored']['boxPx']} for s in BU['silhouettes']['rows']]})
    sl = os.path.join(ROOT, 'SHA256SUMS.txt')
    if os.path.exists(sl):
        rows = [l.rstrip('\n').split('  ', 1) for l in open(sl, encoding='utf-8') if l.strip()]; bad = [p for h, p in rows if sha(os.path.join(ROOT, p.replace('/', os.sep))) != h]; allf = {os.path.relpath(os.path.join(dd, f), ROOT).replace(os.sep, '/') for dd, _, fs in os.walk(ROOT) for f in fs}
        chk('package: every file is in SHA256SUMS.txt and matches it', not bad and allf - {p for h, p in rows} == {'SHA256SUMS.txt'} and {p for h, p in rows} <= allf, {'files': len(rows), 'mismatch': bad})
    return CHK, r, b
NOT = ['Unreal import, tangent basis and compression', 'the look under the game sun (MAIN431) and with installed materials', 'the runtime switch between the damaged and the online state (engineering, not implemented)', 'collision, routes, saves, rewards']
if MODE == 'check':
    CHK = run(ROOT0)[0]; p = sum(c['passed'] for c in CHK); rep = {'task': 'ART-WORLD-06 relay restoration candidate-p0 (MAIN435)', 'passed': p, 'total': len(CHK), 'checks': CHK, 'method': 'read-only, numpy / PIL; raw FBX read; nothing is written into the checked folder', 'notChecked': NOT}
    if len(sys.argv) > 4: assert not os.path.abspath(sys.argv[4]).lower().startswith(os.path.abspath(ROOT0).lower() + os.sep), 'the report must be written outside the checked folder'; jd(rep, sys.argv[4])
    print('W10_CHECK %d/%d' % (p, len(CHK))); sys.exit(0 if p == len(CHK) else 1)
WORK, PKG = ROOT0, sys.argv[4]; assert os.path.normcase(os.path.abspath(PKG)) == os.path.normcase(os.path.abspath(gp(CON['output']))) and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
req = open(gp('Starship-Unreal-Lab/Docs/ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]; assert 'MAIN435' in top or 'relay-restoration' in top or 'WORLD-06' in top or 'WORLD06' in top, 'the top MAIN section changed: read it again\n' + top[:400]
for d in ('fbx', 'frames', 'data', 'source'): os.makedirs(os.path.join(BLD, d))
EX = jl(os.path.join(WORK, 'data', 'export.json')); shutil.copyfile(os.path.join(WORK, 'fbx', NAME + '.fbx'), os.path.join(BLD, 'fbx', NAME + '.fbx'))
for f in [fr[t] for fr in EX['frames'] for t in ('before', 'after')] + ['frames/W06P0_silhouettes.png']: shutil.copyfile(os.path.join(WORK, f.replace('/', os.sep)), os.path.join(BLD, f.replace('/', os.sep)))
for f in ('build.json', 'export.json'): shutil.copyfile(os.path.join(WORK, 'data', f), os.path.join(BLD, 'data', f))
for f in ('w10_build.py', 'w10_blend.py', 'w10_finish.py'): shutil.copyfile(os.path.join(SRC, f), os.path.join(BLD, 'source', f))
NS = sha(os.path.join(BLD, 'fbx', NAME + '.fbx')); OS_ = sha(gp(SRCF)); b = geo(os.path.join(BLD, 'fbx', NAME + '.fbx')); BIND = [x for x in jl(gp(W04M + '/data/bindings.json'))['bindings'] if x.get('piece') == INST['piece'] and x.get('site') == 'silent_relay']; assert len(BIND) == 2
jd({'schema': 'w06-p0-assembly-delta/1', 'site': 'silent_relay', 'baseAssembly': {'path': W04 + '/data/assembly.json', 'sha256': sha(gp(W04 + '/data/assembly.json'))}, 'rule': 'one instance changes its mesh in the online state; location, axes and scale stay; nothing else of the site changes',
    'states': {'damaged': 'the frozen assembly as it is: silent_relay/004 shows ' + INST['piece'], 'online': 'silent_relay/004 shows ' + NAME + '; set by engineering after the durable restoration (runtime not implemented, not part of this package)'},
    'instance': {'id': INST['id'], 'locationUeCm': INST['locationUeCm'], 'xAxisUe': INST['xAxisUe'], 'yAxisUe': INST['yAxisUe'], 'zAxisUe': INST['zAxisUe'], 'scale': INST['scale'], 'boundsUeCm': INST['boundsUeCm'],
                 'damaged': {'piece': INST['piece'], 'fbx': SRCF, 'sha256': OS_}, 'online': {'piece': NAME, 'fbx': CON['output'] + '/fbx/' + NAME + '.fbx', 'sha256': NS}},
    'axisWitnessesOfTheNewPiece': witnesses(b), 'fbxConvention': 'as ART-WORLD-04: raw FBX vertices are native centimetres relative to the piece pivot in the author frame (x right, y forward, z up); piece-local UE cm = (raw.y, raw.x, raw.z); site UE cm = location + axes applied to the piece-local point',
    'unchangedInstancesOfTheSourcePiece': [{'id': e['id'], 'piece': e['piece'], 'fbx': W04 + '/' + e['fbx'], 'sha256': OS_} for e in ASM['instances'] if e['piece'] == INST['piece'] and e['id'] != INST['id']], 'collision': 'none authored; the engineering query box of the torn panel still fits (same bounds)'}, os.path.join(BLD, 'data', 'assembly-delta.json'))
jd({'schema': 'w06-p0-replacement-map/1', 'steps': ['import fbx/' + NAME + '.fbx as a new static mesh (the shared ' + INST['piece'] + ' asset is not replaced)', 'bind its two slots as below', 'in the online state show it at silent_relay/004 instead of the torn panel; keep 005 and 006 on the torn panel'],
    'source': {'piece': INST['piece'], 'path': SRCF, 'sha256': OS_, 'triangles': int(jl(os.path.join(WORK, 'data', 'build.json'))['trianglesOfTheTornPanel'])}, 'candidate': {'piece': NAME, 'path': CON['output'] + '/fbx/' + NAME + '.fbx', 'sha256': NS, 'triangles': int(len(b['F']))},
    'rollback': {'what': 'show the source piece at silent_relay/004 again; no other asset or file is involved', 'path': SRCF, 'sha256': OS_}, 'slots': [{'slot': x['slot'], 'instance': x['instance']} for x in BIND],
    'bindingsFrom': {'path': W04M + '/data/bindings.json', 'sha256': sha(gp(W04M + '/data/bindings.json')), 'status': 'author candidate, not installed; with the installed grey materials the same two slot names apply'}, 'newTextures': 0, 'newSlots': 0, 'newInstances': 0, 'lights': 0, 'collision': 0}, os.path.join(BLD, 'data', 'replacement-map.json'))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(SRC, 'README-p0.md'), encoding='utf-8').read().replace('\r\n', '\n'))
CHK, r, _ = run(BLD); p = sum(c['passed'] for c in CHK); assert p == len(CHK), 'check failed'
jd({'task': 'ART-WORLD-06 relay restoration candidate-p0 (MAIN435)', 'passed': p, 'total': len(CHK), 'checks': CHK, 'method': 'read-only, numpy / PIL; raw FBX read; written once by the packaging step before the SHA list', 'notChecked': NOT}, os.path.join(BLD, 'data', 'check.json'))
jd({'package': 'ART-WORLD-06-relay-restoration-v1/candidate-p0', 'task': 'MAIN435 restored state of the array panel at silent_relay/004; backup: approach silhouettes and replacement / rollback list', 'contract': {'path': CONP, 'sha256': sha(gp(CONP))}, 'fbx': {NAME + '.fbx': {'sha256': NS, 'triangles': r['triangles'], 'trianglesMax': M['maxTriangles']}},
    'source': {'path': SRCF, 'sha256': OS_}, 'materialDependency': {'path': W04M + '/SHA256SUMS.txt', 'sha256': sha(gp(W04M + '/SHA256SUMS.txt')), 'status': 'author candidate, not installed'}, 'kitReference': {'path': KIT + '/SHA256SUMS.txt', 'sha256': sha(gp(KIT + '/SHA256SUMS.txt')), 'what': 'w09_kit.py is imported from this frozen package'},
    'newTextures': 0, 'newMaterialSlots': 0, 'lights': 0, 'collision': 0, 'geometryLods': 1, 'attempts': {'used': 1, 'allowed': 2}, 'checks': '%d/%d' % (p, len(CHK)), 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in sorted(os.listdir(os.path.join(BLD, 'source')))},
    'cpuOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(files + ['FILELIST.txt', 'SHA256SUMS.txt']) + '\n'); files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
CHK2 = run(BLD)[0]; assert all(c['passed'] for c in CHK2) and len(CHK2) == len(CHK) + 1; os.rename(BLD, PKG); print('W10_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
