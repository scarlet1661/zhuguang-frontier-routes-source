# ART-WORLD-10 candidate-main-p0 (Claude, MAIN561): CPU preview scene of the installed 北辰 exterior in site UE cm. Rows = the installed World428 table
# (contract-locked fd592dfd) for outer_hub (28 W04 piece rows + 7 reused WORLD-02 units), with row 006 using the INSTALLED window shell (candidate-window-p1
# 2c314b36), every W04 piece from ART-WORLD-04 staging-p0 FBX, reused units from their WORLD-02 LOD2 FBX (as placed in the W04 assembly). Plus two flat
# reference boxes as in the WORLD-04 previews (pad, docked ship). The "after" set swaps the 8 scope rows for the candidate meshes. Writes scene.npz + scene.json.
# Usage: python x0_scene.py <candidate work dir> <out dir>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-10-outer-hub-exterior-main561.json')); ASMP = CT['currentAssembly']['path']; assert sha(ASMP) == CT['currentAssembly']['sha256']
ROWS = [r for r in jl(ASMP)['pieces'] if r['site'] == 'outer_hub']; W04 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0'); W4A = jl(os.path.join(W04, 'data', 'assembly.json'))['sites']['outer_hub']
REUSE = {r['id']: r for r in W4A['reuse']}; WIN = os.path.join(GA, 'ART-WORLD-05-station-interior-v1', 'candidate-window-p1', 'fbx', 'SM_W04_Hub_Terminal.fbx')
def read(path):
    d = K.read(path); o = [n for n in d['top'] if n.name == 'Objects'][0]; g = [x for x in o.kids if x.name == 'Geometry'][0]; mats = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in o.kids if x.name == 'Material']
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); P = K.value(g.one('PolygonVertexIndex').props[0]); ends = np.where(P < 0)[0]; starts = np.r_[0, ends[:-1] + 1]; c = np.where(P < 0, -P - 1, P); T, polyi = [], []
    for k, (s, e) in enumerate(zip(starts, ends)):
        for j in range(s + 1, e): T.append([c[s], c[j], c[j + 1]]); polyi.append(k)
    lm = g.one('LayerElementMaterial'); mi = np.asarray(K.value(lm.one('Materials').props[0])).astype(int)
    mi = np.zeros(len(starts), int) if K.value(lm.one('MappingInformationType').props[0]) == b'AllSame' else mi
    return V[np.array(T)][:, :, [1, 0, 2]], np.array([mats[mi[k]] for k in polyi])
def place(T, row): Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; return T @ Rm.T * row.get('scale', 1.0) + np.array(row['locationUeCm'])
C = np.load(os.path.join(WORK, 'candidate-render.npz'), allow_pickle=True); CAND = set(C['piece'].tolist()); SCOPE = set(CT['scope']['main'])
B, A = {'tris': [], 'slot': [], 'inst': []}, {'tris': [], 'slot': [], 'inst': [], 'uv': []}; cache = {}; files = {}
for row in ROWS:
    name = row['asset'].rsplit('/', 1)[1]
    if name.startswith('SM_W02'): path = os.path.join(GAME, *REUSE[row['id']]['fbx'].split('/')); assert sha(path) == REUSE[row['id']]['fbxSha256']
    elif name == 'SM_W04_Hub_Terminal': path = WIN
    else: path = os.path.join(W04, 'fbx', name + '.fbx')
    if path not in cache: cache[path] = read(path); files[os.path.relpath(path, GAME).replace(os.sep, '/')] = sha(path)
    T, S = cache[path]; S = np.array(['REUSE' if name.startswith('SM_W02') else s for s in S]); W = place(T, row); B['tris'].append(W); B['slot'] += S.tolist(); B['inst'] += [row['id']] * len(W)
    if row['id'] in SCOPE:
        assert name in CAND, name; sel = C['piece'] == name; T2, S2, U2 = C['tris'][sel], C['slot'][sel], C['uv'][sel]
        A['tris'].append(place(T2, row)); A['slot'] += ['W10:' + s if s != 'MI_W04_GreyGlass' else s for s in S2.tolist()]; A['inst'] += [row['id']] * len(T2); A['uv'].append(U2)
def boxtris(lo, hi):
    V = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]); Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([[V[a], V[b], V[c]] for q in Q for a, b, c in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))])
for nm, lo, hi in (('REF_Pad', (-7000, -6000, -215), (7000, 6000, -165)), ('REF_Ship', (-900, -362, -165), (905, 362, 284))):
    T = boxtris(lo, hi); B['tris'].append(T); B['slot'] += [nm] * len(T); B['inst'] += [nm] * len(T)
np.savez_compressed(os.path.join(OUT, 'scene.npz'), b_tris=np.concatenate(B['tris']), b_slot=np.array(B['slot']), b_inst=np.array(B['inst']), a_tris=np.concatenate(A['tris']), a_slot=np.array(A['slot']), a_inst=np.array(A['inst']), a_uv=np.concatenate(A['uv']))
E = jl(CT['referenceViews']['source']['path']); assert sha(CT['referenceViews']['source']['path']) == CT['referenceViews']['source']['sha256']
cams = {v['view']: {'eyeUeCm': v['eyeUeCm'], 'targetUeCm': v['targetUeCm'], 'fovH': v['fovH'], 'what': v['what']} for v in CT['referenceViews']['views']}
cams['berth-north'] = {'eyeUeCm': [-3200, 1800, 450], 'targetUeCm': [300, 10600, 1100], 'fovH': 62, 'what': 'author berth detail view: standing on the pad beside the ship, looking at the connector, terminal, tower and spine (replaces nothing until chosen)'}
cams['berth-south'] = {'eyeUeCm': [-3600, -1200, 450], 'targetUeCm': [-2600, -6450, 350], 'fovH': 62, 'what': 'author berth detail view: from the pad edge towards the supply arm'}
res = {'assembly': {'path': os.path.relpath(ASMP, GAME).replace(os.sep, '/'), 'sha256': sha(ASMP)}, 'rows': len(ROWS), 'files': files, 'cameras': cams, 'sunFromUe': E['render']['sunFromUe'],
       'beforeTriangles': int(sum(len(t) for t in B['tris'])), 'note': 'reused WORLD-02 units, pad and ship box are flat grey in both states; glass / lamp faces keep a flat glass grey in both'}
json.dump(res, open(os.path.join(OUT, 'scene.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('SCENE', res['rows'], res['beforeTriangles'], int(sum(len(t) for t in A['tris'])))
