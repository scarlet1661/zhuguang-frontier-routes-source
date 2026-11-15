# ART-WORLD-09 candidate-main-p0 (Claude, MAIN559): CPU preview scene of the installed 北辰 interior in site UE cm. Every one of the 24 rows of the installed
# Content/Station434/Data/assembly.json (SHA locked by the contract) is placed from its staging-p0 FBX (raw (UE.y, UE.x, UE.z) piece-local cm; site = location
# + xAxis*l.x + yAxis*l.y + zAxis*l.z). The "after" set = this candidate's 9 meshes (o9_build candidate-render.npz) on their rows + the two MAIN430 floor FBX
# with their own UV0. The frozen WORLD-04 shell is NOT loaded (the view window shows the dark world). Writes scene.npz + scene.json.
# Usage: python o9_scene.py <candidate work dir> <out dir>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-09-outer-hub-interior-main559.json'))
ASP = os.path.join(LAB, 'Content', 'Station434', 'Data', 'assembly.json'); assert sha(ASP) == [h['sha256'] for h in CT['protection']['sourceHashes'] if h['path'].endswith(os.path.join('Station434', 'Data', 'assembly.json'))][0]
AS = jl(ASP); W05 = os.path.join(GA, 'ART-WORLD-05-station-interior-v1'); P1 = os.path.join(W05, 'candidate-material-p1', 'fbx')
def read(path):
    d = K.read(path); o = [n for n in d['top'] if n.name == 'Objects'][0]; g = [x for x in o.kids if x.name == 'Geometry'][0]; mats = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in o.kids if x.name == 'Material']
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); P = K.value(g.one('PolygonVertexIndex').props[0]); assert (P[2::3] < 0).all(); c = np.where(P < 0, -P - 1, P)
    lm = g.one('LayerElementMaterial'); mi = np.asarray(K.value(lm.one('Materials').props[0])); mi = np.zeros(len(c) // 3, int) if K.value(lm.one('MappingInformationType').props[0]) == b'AllSame' else mi
    L = g.find('LayerElementUV'); uv = K.value(L[0].one('UV').props[0]).reshape(-1, 2)[K.value(L[0].one('UVIndex').props[0])].reshape(-1, 3, 2)
    return V[c].reshape(-1, 3, 3)[:, :, [1, 0, 2]], np.array([mats[i] for i in mi]), uv               # piece-local UE
def place(T, row): Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; return T @ Rm.T + np.array(row['locationUeCm'])
C = np.load(os.path.join(WORK, 'candidate-render.npz'), allow_pickle=True); CAND = set(C['piece'].tolist())
B, A = {'tris': [], 'slot': [], 'inst': []}, {'tris': [], 'slot': [], 'inst': [], 'uv': []}; cache = {}
for row in AS['pieces']:
    piece = row['asset'].rsplit('/', 1)[1]
    if piece not in cache: cache[piece] = read(os.path.join(W05, 'staging-p0', 'fbx', piece + '.fbx'))
    T, S, _ = cache[piece]; W = place(T, row); B['tris'].append(W); B['slot'] += S.tolist(); B['inst'] += [row['id']] * len(W)
    if piece in CAND:
        sel = C['piece'] == piece; T2, S2, U2 = C['tris'][sel], C['slot'][sel], C['uv'][sel]; mode = 'candidate'
    elif 'Floor_' in piece:
        T2, S2, U2 = read(os.path.join(P1, piece + '.fbx')); S2 = np.array(['FLOOR430'] * len(T2)); mode = 'floor430'
    else:
        T2, S2, U2 = T, S, np.zeros((len(T), 3, 2)); mode = 'unchanged'
    A['tris'].append(place(T2, row)); A['slot'] += [('W09:' if mode == 'candidate' else '') + s for s in S2.tolist()]; A['inst'] += [row['id']] * len(T2); A['uv'].append(U2)
np.savez_compressed(os.path.join(OUT, 'scene.npz'), b_tris=np.concatenate(B['tris']), b_slot=np.array(B['slot']), b_inst=np.array(B['inst']), a_tris=np.concatenate(A['tris']), a_slot=np.array(A['slot']), a_inst=np.array(A['inst']), a_uv=np.concatenate(A['uv']))
cams = {c['id']: {'eyeUeCm': c['eyeUeCm'], 'targetUeCm': c['targetUeCm'], 'fovH': c['horizontalFov']} for c in CT['acceptance']['cameras']}
res = {'assembly': {'path': os.path.relpath(ASP, GAME).replace(os.sep, '/'), 'sha256': sha(ASP)}, 'rows': len(AS['pieces']), 'beforeTriangles': int(sum(len(t) for t in B['tris'])), 'afterTriangles': int(sum(len(t) for t in A['tris'])),
       'cameras': cams, 'lights': CT['protection']['lighting'], 'note': 'shell not loaded; signs, door leaves, sills, guides, bench and pane identical in both states (flat P0 greys)'}
json.dump(res, open(os.path.join(OUT, 'scene.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('SCENE', res['rows'], res['beforeTriangles'], res['afterTriangles'])
