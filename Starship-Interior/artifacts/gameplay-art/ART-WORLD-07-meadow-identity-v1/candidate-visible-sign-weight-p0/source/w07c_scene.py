# ART-WORLD-07 candidate-current-surfaces-p0 (Claude, MAIN531): load the CURRENT meadow source geometry (SourceData/RuntimeWorld batch FBX) for every
# part of the MAIN531 pool (current-parts.json) into UE world cm, and prove the scene conversion against two independent truths:
#   * import-manifest.json boundsMin / boundsMax (world UE cm) for every part;
#   * the MAIN262 native record componentsAtBerth boundsUEcm (the meadow berth frame) - which must equal world minus the port origin.
# Conversion tested: world = origin + axes . (R . raw) with R = identity (raw already oriented) vs R = the sourceMatrix rotation; the one that
# reproduces the manifest bounds is kept (per part). Shared hangar parts that are not in the pool but belong to world/meadow are loaded too, from the
# manifest (kind visual, sourcePath OrbitalWorld/meadow/...). Usage: python w07c_scene.py <out npz> <out json>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUTN, OUTJ = sys.argv[1], sys.argv[2]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-07-visible-surfaces-main531.json'); CON_SHA = 'ac1cf7c7ccd4d6ea4c81e2ac171c706c3313b1c042c716ce62493c044832c3a4'; assert sha(CON) == CON_SHA
CT = jl(CON)
CODE_DRIFT = {}                                                                                      # MAIN543 copy: runtime .cpp inputs are not scene geometry; record drift, do not block
for s in CT['inputs']:
    cur = sha(os.path.join(GAME, *s['path'].split('/')))
    if s['path'].endswith(('.cpp', '.h', '.inl')): CODE_DRIFT[s['path']] = {'contract': s['sha256'], 'now': cur} if cur != s['sha256'] else 'same'
    else: assert cur == s['sha256'], s['path']
POOL = jl(os.path.join(GAME, *CT['main']['allowedPool']['path'].split('/'))); MAN = jl(os.path.join(LAB, 'SourceData', 'RuntimeWorld', 'import-manifest.json')); AX = np.array(MAN['axes'])
MP = {p['id']: p for p in MAN['parts']}
meadow = [p for p in MAN['parts'] if p.get('kind') == 'visual' and p['sourcePath'].startswith('OrbitalWorld/meadow/') and p.get('fbx')]
ids = sorted({p['id'] for p in POOL['parts']} | {p['id'] for p in meadow})
def fbx_of(pid): return MP[pid]['fbx'] if isinstance(MP[pid]['fbx'], str) else MP[pid]['fbx']['path'] if isinstance(MP[pid]['fbx'], dict) else None
byfbx = {}
for pid in ids:
    f = fbx_of(pid)
    if f: byfbx.setdefault(f, []).append(pid)
GEOM = {}
for f, pids in byfbx.items():
    path = f if os.path.isabs(f) else os.path.join(LAB, 'SourceData', 'RuntimeWorld', *f.replace('\\', '/').split('/')) if not f.startswith('Starship') else os.path.join(GAME, *f.split('/'))
    if not os.path.exists(path): path = os.path.join(LAB, 'SourceData', 'RuntimeWorld', 'FBX', os.path.basename(f))
    doc = K.read(path); objs = [n for n in doc['top'] if n.name == 'Objects'][0]; con = [n for n in doc['top'] if n.name == 'Connections'][0]
    nm = lambda n: K.value(n.props[1]).split(b'\x00')[0].decode('utf-8', 'replace')
    models = {K.value(m.props[0]): nm(m) for m in objs.kids if m.name == 'Model'}; geos = {K.value(g.props[0]): g for g in objs.kids if g.name == 'Geometry'}
    want = set(pids)
    for c in con.kids:
        a, b = K.value(c.props[1]), K.value(c.props[2])
        if a in geos and b in models and models[b] in want:
            g = geos[a]; V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); e = np.where(PVI < 0)[0]; s0 = np.r_[0, e[:-1] + 1]
            T = np.array([[cor[s], cor[s + k], cor[s + k + 1]] for s, en in zip(s0, e) for k in range(1, en - s)])
            GEOM[models[b]] = (V, T, os.path.relpath(path, GAME).replace(os.sep, '/'))
rep, tris, owner = {}, [], []
for pid in ids:
    if pid not in GEOM: rep[pid] = {'error': 'no geometry in FBX'}; continue
    V, T, src = GEOM[pid]; m = MP[pid]; o = np.array(m['origin']); W0 = o + V @ AX.T
    err0 = max(np.abs(W0.min(0) - m['boundsMin']).max(), np.abs(W0.max(0) - m['boundsMax']).max())
    sp = [p for p in POOL['parts'] if p['id'] == pid]; err1 = None
    if sp:
        M = np.array(sp[0]['sourceMatrix']).reshape(4, 4)[:3, :3]; W1 = o + (V @ M.T) @ AX.T; err1 = max(np.abs(W1.min(0) - m['boundsMin']).max(), np.abs(W1.max(0) - m['boundsMax']).max())
    W = W0 if err1 is None or err0 <= err1 else W1
    rep[pid] = {'name': m['name'], 'sourcePath': m['sourcePath'], 'fbx': src, 'triangles': int(len(T)), 'boundsErrCmRawOriented': round(float(err0), 3), 'boundsErrCmWithSourceRotation': None if err1 is None else round(float(err1), 3), 'inPool': bool(sp)}
    tris.append(W[T]); owner += [pid] * len(T)
TR = np.concatenate(tris); OWN = np.array(owner)
NATP = os.path.join(GAME, *jl(os.path.join(GA, 'ART-WORLD-02-near-stations-v1', 'staging-p1', 'data', 'keyframes.json'))['sources']['default']['path'].split('/')); NAT = jl(NATP)
st = [s for s in NAT['stations'] if s['id'] == 'meadow'][0]; PORT = None; berthErr = []
for c in st['componentsAtBerth']:
    if c['id'] in MP and c['id'] in rep and 'error' not in rep[c['id']]:
        m = MP[c['id']]; d = np.array(m['boundsMin']) - np.array(c['boundsUEcm']['min']); berthErr.append(d)
D = np.array(berthErr); PORT = np.median(D, 0)
res = {'contract': CON_SHA, 'conversion': 'world UE cm = manifest origin + axes . raw (axes = import-manifest axes = diag(100, -100, 100)); the FBX node only carries the exporter Lcl Rotation (0, 0, 180)',
       'parts': len(rep), 'triangles': int(len(TR)), 'maxBoundsErrCm': round(max(v['boundsErrCmRawOriented'] for v in rep.values() if 'error' not in v), 3),
       'rawAlreadyOriented': all(v['boundsErrCmRawOriented'] <= (v['boundsErrCmWithSourceRotation'] if v['boundsErrCmWithSourceRotation'] is not None else 1e9) + 1e-6 for v in rep.values() if 'error' not in v),
       'portOriginWorldCm': PORT.round(3).tolist(), 'berthFrameCheck': {'components': int(len(D)), 'maxDeviationFromMedianCm': round(float(np.abs(D - PORT).max()), 3)},
       'missing': [k for k, v in rep.items() if 'error' in v], 'runtimeCodeDrift(not geometry)': CODE_DRIFT, 'perPart': rep}
np.savez_compressed(OUTN, tris=TR, owner=OWN, port=PORT)
json.dump(res, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('SCENE', {k: res[k] for k in ('parts', 'triangles', 'maxBoundsErrCm', 'rawAlreadyOriented', 'portOriginWorldCm', 'berthFrameCheck', 'missing')})
