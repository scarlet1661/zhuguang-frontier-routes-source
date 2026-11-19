# 北辰 neighbour hangar (Claude, 2026-11-18): CPU scene of the INSTALLED 北辰 exterior from the current World428 assembly (outer_hub rows), adapted from the
# MAIN561 x0_scene.py (ART-WORLD-10 source-main-p0): W04 pieces from ART-WORLD-04 staging-p0 FBX, row 006 = the installed window shell
# (ART-WORLD-05 candidate-window-p1), reused WORLD-02 units from their LOD2 FBX as placed in the W04 assembly, plus the pad and K-01-sized reference boxes.
# Site UE cm. Writes scene.npz + scene.json.   Usage: python a1_scene.py <out dir>
import sys, os, json, hashlib
import numpy as np
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
ASMP = os.path.join(LAB, 'Content', 'World428', 'Data', 'assembly.json'); ROWS = [r for r in jl(ASMP)['pieces'] if r['site'] == 'outer_hub']
W04 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0'); W4A = jl(os.path.join(W04, 'data', 'assembly.json'))['sites']['outer_hub']; REUSE = {r['id']: r for r in W4A['reuse']}
WIN = os.path.join(GA, 'ART-WORLD-05-station-interior-v1', 'candidate-window-p1', 'fbx', 'SM_W04_Hub_Terminal.fbx')
def read(path):
    d = K.read(path); o = [n for n in d['top'] if n.name == 'Objects'][0]; g = [x for x in o.kids if x.name == 'Geometry'][0]; mats = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in o.kids if x.name == 'Material']
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); P = K.value(g.one('PolygonVertexIndex').props[0]); ends = np.where(P < 0)[0]; starts = np.r_[0, ends[:-1] + 1]; c = np.where(P < 0, -P - 1, P); T, polyi = [], []
    for k, (s, e) in enumerate(zip(starts, ends)):
        for j in range(s + 1, e): T.append([c[s], c[j], c[j + 1]]); polyi.append(k)
    lm = g.one('LayerElementMaterial'); mi = np.asarray(K.value(lm.one('Materials').props[0])).astype(int)
    mi = np.zeros(len(starts), int) if K.value(lm.one('MappingInformationType').props[0]) == b'AllSame' else mi
    return V[np.array(T)][:, :, [1, 0, 2]], np.array([mats[mi[k]] for k in polyi])
def place(T, row): Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; return T @ Rm.T * row.get('scale', 1.0) + np.array(row['locationUeCm'])
B = {'tris': [], 'slot': [], 'inst': []}; cache = {}; files = {}; SKIP = []
for row in ROWS:
    name = row['asset'].rsplit('/', 1)[1]
    if name.startswith('SM_W02'): path = os.path.join(GAME, *REUSE[row['id']]['fbx'].split('/')); assert sha(path) == REUSE[row['id']]['fbxSha256']
    elif name == 'SM_W04_Hub_Terminal': path = WIN
    else: path = os.path.join(W04, 'fbx', name + '.fbx')
    if not os.path.exists(path): SKIP.append({'id': row['id'], 'asset': row['asset'], 'reason': 'no readable source FBX for this installed asset; omitted from the CPU scene'}); continue
    if path not in cache: cache[path] = read(path); files[os.path.relpath(path, GAME).replace(os.sep, '/')] = sha(path)
    T, S = cache[path]; S = np.array(['REUSE' if name.startswith('SM_W02') else s for s in S]); W = place(T, row); B['tris'].append(W); B['slot'] += S.tolist(); B['inst'] += [row['id']] * len(W)
def boxtris(lo, hi):
    V = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]); Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([[V[a], V[b], V[c]] for q in Q for a, b, c in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))])
for nm, lo, hi in (('REF_Pad', (-7000, -6000, -215), (7000, 6000, -165)), ('REF_Ship', (-900, -362, -165), (905, 362, 284))):
    T = boxtris(lo, hi); B['tris'].append(T); B['slot'] += [nm] * len(T); B['inst'] += [nm] * len(T)
np.savez_compressed(os.path.join(OUT, 'scene.npz'), b_tris=np.concatenate(B['tris']), b_slot=np.array(B['slot']), b_inst=np.array(B['inst']))
E = jl(os.path.join(W04, 'data', 'export.json'))
res = {'assembly': {'path': 'Starship-Unreal-Lab/Content/World428/Data/assembly.json', 'sha256': sha(ASMP)}, 'rows': len(ROWS), 'files': files, 'sunFromUe': E['render']['sunFromUe'],
       'sunSource': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-04-outer-belt-v1/staging-p0/data/export.json', 'sha256': sha(os.path.join(W04, 'data', 'export.json'))},
       'greyPreviewColours': W4A.get('greyPreviewColours', {}), 'skippedRows': SKIP, 'triangles': int(sum(len(t) for t in B['tris'])),
       'note': 'installed rows as greybox (W04 FBX + installed window shell + WORLD-02 LOD2 reuse); the MAIN561 finish skins are not loaded (grey preview colours in both states); REF_Ship = the W04 K-01-sized box'}
json.dump(res, open(os.path.join(OUT, 'scene.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('SCENE rows', len(ROWS), 'tris', res['triangles'], 'files', len(files))
