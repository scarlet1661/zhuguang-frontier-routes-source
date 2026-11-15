# ART-WORLD-12 candidate-main-p0 (Claude, MAIN565): CPU preview scene of the installed 寂静中继 in site UE cm (adapted from ART-WORLD-11 m1_scene.py). Rows = the installed
# World428 table (contract-locked fd592dfd) for silent_relay: W04 pieces from ART-WORLD-04 staging-p0 FBX, reused units from their WORLD-02 LOD2 FBX, plus the flat pad /
# ship boxes. Row 004 has two visual states: OFF = the torn panel (installed), ON = the Online restored array (ART-WORLD-06 candidate-p0 = Relay435 asset). The "after"
# sets swap the 6 scope rows (and the ON visual) for the candidate meshes. Writes scene.npz + scene.json. Usage: python r2_scene.py <work> <out>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-12-silent-relay-surfaces-main565.json')); ASMP = CT['currentAssembly']['path']; assert sha(ASMP) == CT['currentAssembly']['sha256']
ROWS = [r for r in jl(ASMP)['pieces'] if r['site'] == 'silent_relay']; W04 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0'); REUSE = {r['id']: r for r in jl(os.path.join(W04, 'data', 'assembly.json'))['sites']['silent_relay']['reuse']}
RESTP = [q for q in CT['scope']['parts'] if q['id'] == 'silent_relay/004/restored'][0]
def read(path):
    d = K.read(path); o = [n for n in d['top'] if n.name == 'Objects'][0]; g = [x for x in o.kids if x.name == 'Geometry'][0]; mats = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in o.kids if x.name == 'Material']
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); P = K.value(g.one('PolygonVertexIndex').props[0]); ends = np.where(P < 0)[0]; starts = np.r_[0, ends[:-1] + 1]; c = np.where(P < 0, -P - 1, P); T, polyi = [], []
    for k, (s, e) in enumerate(zip(starts, ends)):
        for j in range(s + 1, e): T.append([c[s], c[j], c[j + 1]]); polyi.append(k)
    lm = g.one('LayerElementMaterial'); mi = np.asarray(K.value(lm.one('Materials').props[0])).astype(int)
    mi = np.zeros(len(starts), int) if K.value(lm.one('MappingInformationType').props[0]) == b'AllSame' else mi
    return V[np.array(T)][:, :, [1, 0, 2]], np.array([mats[mi[k]] for k in polyi])
def place(T, row): Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; return T @ Rm.T * row.get('scale', 1.0) + np.array(row['locationUeCm'])
C = np.load(os.path.join(WORK, 'candidate-render.npz'), allow_pickle=True); SCOPE = set(CT['scope']['main']); cache = {}; files = {}
S = {k: [] for k in ('b_tris', 'b_slot', 'b_inst', 'a_tris', 'a_slot', 'a_inst', 'a_uv')}
def add(pref, T, slots, inst, uv=None):
    S[pref + 'tris'].append(T); S[pref + 'slot'] += list(slots); S[pref + 'inst'] += [inst] * len(T)
    if uv is not None: S['a_uv'].append(uv)
def cand(name):
    sel = C['piece'] == name; return C['tris'][sel], C['slot'][sel], C['uv'][sel]
for row in ROWS:
    name = row['asset'].rsplit('/', 1)[1]
    path = os.path.join(GAME, *REUSE[row['id']]['fbx'].split('/')) if name.startswith('SM_W02') else os.path.join(W04, 'fbx', name + '.fbx')
    if path not in cache: cache[path] = read(path); files[os.path.relpath(path, GAME).replace(os.sep, '/')] = sha(path)
    T, Sl = cache[path]; Sl = np.array(['REUSE' if name.startswith('SM_W02') else s for s in Sl]); W = place(T, row)
    if row['id'] == 'silent_relay/004': add('b_', W, Sl, '004:OFF')
    else: add('b_', W, Sl, row['id'])
    if row['id'] in SCOPE:
        T2, S2, U2 = cand(name); add('a_', place(T2, row), ['W12:' + s for s in S2], '004:OFF' if row['id'] == 'silent_relay/004' else row['id'], U2)
    if row['id'] == 'silent_relay/004':
        Tr, Sr = read(RESTP['source']['path']); assert sha(RESTP['source']['path']) == RESTP['source']['sha256']; add('b_', place(Tr, row), Sr, '004:ON')
        T3, S3, U3 = cand('SM_W06_Relay_ArrayRestored'); add('a_', place(T3, row), ['W12:' + s for s in S3], '004:ON', U3)
def boxtris(lo, hi):
    V = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]); Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([[V[a], V[b], V[c]] for q in Q for a, b, c in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))])
for nm, lo, hi in (('REF_Pad', (-7000, -6000, -215), (7000, 6000, -165)), ('REF_Ship', (-900, -362, -165), (905, 362, 284))):
    T = boxtris(lo, hi); add('b_', T, [nm] * len(T), nm)
np.savez_compressed(os.path.join(OUT, 'scene.npz'), **{k: (np.concatenate(v) if k in ('b_tris', 'a_tris', 'a_uv') else np.array(v)) for k, v in S.items()})
E = jl(CT['references']['originalViewSource']['path'])
cams = {v['view']: {'eyeUeCm': v['eyeUeCm'], 'targetUeCm': v['targetUeCm'], 'fovH': v['fovH'], 'what': v['what']} for v in CT['references']['originalSiteViews']}
cams['berth-up'] = {'eyeUeCm': [-2000, 1500, 300], 'targetUeCm': [-1500, 11300, 8600], 'fovH': 62, 'what': 'author berth view: from the pad looking up past the cradle and the spine to the three arrays (as the MAIN435 berth framing)'}
json.dump({'assembly': {'path': os.path.relpath(ASMP, GAME).replace(os.sep, '/'), 'sha256': sha(ASMP)}, 'rows': len(ROWS), 'files': files, 'cameras': cams, 'sunFromUe': E['render']['sunFromUe'],
           'note': 'reused units, debris, deck, pad / ship boxes flat grey in both; row 004 ON = Online restored visual'}, open(os.path.join(OUT, 'scene.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('SCENE', len(ROWS), sum(len(t) for t in S['b_tris']), sum(len(t) for t in S['a_tris']))
