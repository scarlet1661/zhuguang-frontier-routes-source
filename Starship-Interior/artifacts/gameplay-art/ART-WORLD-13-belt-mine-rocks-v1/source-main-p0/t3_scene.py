# ART-WORLD-13 candidate-rocks-p0 (Claude, MAIN568 main): CPU preview scene of the砾环 site AS INSTALLED NOW (MAIN566/567): the MAIN563 worksite rows with their
# released MAIN563 meshes + T_W11 page, the released cut face (MAIN563 backup: T_W04_Rock x its tint), every other row as the WORLD-04 grey preview, the pad / ship
# reference boxes. "before" = the ten MAIN568 rock rows as installed (flat MI_W04_GreyRock); "after" = the same rows with the new UV0 and T_W13_BeltRock.
# Inputs are rebuilt from the frozen MAIN563 sources (their FBX rebuild byte-identical to the released packages - checked by sha here):
#   m1 scene dir  = ART-WORLD-11 source-main-p0: python m1_build.py <m1>; python m1_scene.py <m1> <m1>/scene
#   c1 work dir   = ART-WORLD-11 source-backup-p0: python c1_build.py <c1>
# Usage: python t3_scene.py <m1 dir> <c1 dir> <t3 build dir> <out>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
M1, C1, T3, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-13-belt-mine-rocks-main568.json')); W11 = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1')
rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
for f in ('SM_W04_Mine_Conveyor', 'SM_W04_Mine_Crusher', 'SM_W04_Mine_Derrick', 'SM_W04_Mine_LoaderGantry', 'SM_W04_Mine_OreBin'):
    assert sha(os.path.join(M1, 'fbx', f + '.fbx')) == [l.split()[0] for l in open(os.path.join(W11, 'candidate-main-p0', 'SHA256SUMS.txt')) if l.split()[1] == 'fbx/%s.fbx' % f][0], f
assert sha(os.path.join(C1, 'fbx', 'SM_W04_Mine_CutFace.fbx')) == [l.split()[0] for l in open(os.path.join(W11, 'candidate-cutface-p0', 'SHA256SUMS.txt')) if l.split()[1] == 'fbx/SM_W04_Mine_CutFace.fbx'][0]
ASM = [r for r in CT['runtimeSources'] if r['path'].endswith('assembly.json')][0]; assert sha(ASM['path']) == ASM['sha256']; ROWS = {r['id']: r for r in jl(ASM['path'])['pieces']}
SJ = jl(os.path.join(M1, 'scene', 'scene.json')); assert SJ['assembly']['sha256'] == ASM['sha256'], 'the MAIN563 preview scene must come from the same installed table'
Z = np.load(os.path.join(M1, 'scene', 'scene.npz'), allow_pickle=True); C = np.load(os.path.join(C1, 'candidate-render.npz'), allow_pickle=True); T = np.load(os.path.join(T3, 'candidate-render.npz'), allow_pickle=True)
def place(tris, row): Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; return tris @ Rm.T * row.get('scale', 1.0) + np.array(row['locationUeCm'])
MAIN = {q['assembly']['id']: q for q in CT['scope']['instances'] if q['group'] == 'main'}; W11ROWS = set(Z['a_inst'].tolist()); CUT = 'belt_mine/004'
for iid, q in MAIN.items():
    r = ROWS[iid]; a = q['assembly']; assert r['asset'] == a['asset'] and np.allclose(r['locationUeCm'], a['locationUeCm']) and np.allclose([r['xAxisUe'], r['yAxisUe'], r['zAxisUe']], [a['xAxisUe'], a['yAxisUe'], a['zAxisUe']]) and abs(r.get('scale', 1) - a['scale']) < 1e-9, iid
bi = Z['b_inst']; keep = ~np.isin(bi, list(W11ROWS) + [CUT] + list(MAIN)); bef = np.isin(bi, list(MAIN))
ct = [place(C['tris'], ROWS[CUT])]
at, an, au, am, ai = [], [], [], [], []
for iid, q in sorted(MAIN.items()):
    sel = T['piece'] == q['mesh']; row = ROWS[iid]; Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; W = place(T['tris'][sel], row)
    assert np.abs(W - Z['b_tris'][bi == iid]).max() < 1e-3, iid                                                  # the very triangles of the installed row, same order
    at.append(W); an.append(T['nrm'][sel] @ Rm.T); au.append(T['uv'][sel]); am += ['MI_W13_RockLoose' if q['mesh'] == 'SM_W04_Mine_Boulder' else 'MI_W13_RockMass'] * int(sel.sum()); ai += [iid] * int(sel.sum())
# before and after share positions AND the authored (smooth) corner normals, so only the surface differs
np.savez_compressed(os.path.join(OUT, 'scene.npz'), fix_tris=Z['b_tris'][keep], fix_slot=Z['b_slot'][keep], w11_tris=Z['a_tris'], w11_slot=Z['a_slot'], w11_uv=Z['a_uv'], cut_tris=np.concatenate(ct), cut_uv=C['uv'],
                    rock_tris=np.concatenate(at), rock_nrm=np.concatenate(an), aft_uv=np.concatenate(au), aft_mi=np.array(am), rock_inst=np.array(ai))
cams = {v['id']: {'eyeUeCm': v['eyeUeCm'], 'targetUeCm': v['targetUeCm'], 'fovH': v['fovH'], 'role': v['role']} for v in CT['references']['views']}
res = {'installedTable': {'path': rel(ASM['path']), 'sha256': ASM['sha256']}, 'sunFromUe': SJ['sunFromUe'], 'cameras': cams, 'rows': {'fixed': len(set(bi[keep].tolist())), 'w11Released': sorted(W11ROWS), 'cutFace': CUT, 'main568': sorted(MAIN)},
       'triangles': {'fixed': int(keep.sum()), 'w11': int(len(Z['a_tris'])), 'cut': int(len(C['tris'])), 'before': int(bef.sum()), 'after': int(len(ai))},
       'inputs': {'m1Scene': {'npz': sha(os.path.join(M1, 'scene', 'scene.npz'))}, 'c1': sha(os.path.join(C1, 'candidate-render.npz')), 't3': sha(os.path.join(T3, 'candidate-render.npz'))}}
assert res['triangles']['before'] == res['triangles']['after'], 'zero geometry: the ten rows keep their triangle count'
json.dump(res, open(os.path.join(OUT, 'scene.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('SCENE', res['rows']['fixed'], res['triangles'])
