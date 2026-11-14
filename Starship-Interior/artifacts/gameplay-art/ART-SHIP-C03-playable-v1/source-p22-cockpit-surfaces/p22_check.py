# ART-SHIP-C03 candidate-p22-cockpit-surfaces (Claude): read-only checker of the FROZEN package against the contract sources. Writes its report
# OUTSIDE the package. It never edits anything and sets no engineering flag. Usage: python p22_check.py <package dir> <report path>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
PKG, REP = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); assert not REP.startswith(PKG + os.sep), 'report must be outside the package'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); SHIP = os.path.dirname(PKG); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..'))
CT = json.load(open(os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-surface-main516.json'), encoding='utf-8')); B = CT['baseline']; R = {}
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(os.path.join(PKG, *f.split('/'))) != h]; R['sha256sumsVerified'] = not bad
src = B['mesh']['path']; new = os.path.join(PKG, 'fbx', 'SM_C03_Interior.fbx'); R['sourceMeshSha'] = sha(src) == B['mesh']['sha256']
a, b = K.read(src), K.read(new); A, Bn = dict(K.walk(a['top'])), dict(K.walk(b['top'])); R['sameRecordTree'] = A.keys() == Bn.keys()
diff = sorted(p for p in A if A[p].props != Bn[p].props); R['changedRecords'] = diff
uvl = lambda d: [k for k in [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry').kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]
R['onlyUVMapArraysChanged'] = len(diff) == 2 and all(p.endswith(('/UV[0]', '/UVIndex[0]')) for p in diff) and all(A[p.rsplit('/', 1)[0]] is uvl(a) for p in diff)
P8 = {os.path.basename(t['path']): t for t in B['textures']}; ISL = None; CH = {}
for fn, t in P8.items():
    assert sha(t['path']) == t['sha256']; o = np.asarray(Image.open(t['path']).convert('RGB')); im = Image.open(os.path.join(PKG, 'textures', fn)); n = np.asarray(im.convert('RGB'))
    CH[fn] = {'mode': im.mode, 'size': list(im.size), 'changedTexels': int((o != n).any(2).sum())}; c = (o != n).any(2); ISL = c if ISL is None else (ISL | c)
mask = np.asarray(Image.open(os.path.join(PKG, 'data', 'changed-texels.png')).convert('L')) > 0; R['textures'] = CH; R['changedTexelsInsideDeclaredMask'] = bool((ISL & ~mask).sum() == 0) and int(ISL.sum()) == int(mask.sum())
oo = np.asarray(Image.open(P8['T_C03_Interior_ORM.png']['path']).convert('RGB')); nn = np.asarray(Image.open(os.path.join(PKG, 'textures', 'T_C03_Interior_ORM.png')).convert('RGB'))
R['aoChangesOnlyInMask'] = bool(((oo[..., 0] != nn[..., 0]) & ~mask).sum() == 0)
R['normalCopyIdenticalToP8'] = CH['T_C03_Interior_N.png']['changedTexels'] == 0
# sampling of every face that did not move is unchanged: its UV box holds no changed texel
def faces(d):
    g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); PVI = K.value(g.one('PolygonVertexIndex').props[0]); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    L = uvl(d); uv = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])]; return starts, ends, uv
s0, e0, uv0 = faces(a); s1, e1, uv1 = faces(b); moved = [f for f in range(len(e0)) if not np.array_equal(uv0[s0[f]:e0[f] + 1], uv1[s1[f]:e1[f] + 1])]
hit = 0
for f in range(len(e1)):
    if f in set(moved): continue
    uv = uv1[s1[f]:e1[f] + 1]; px = uv[:, 0] * 2048; py = (1 - uv[:, 1]) * 2048; x0, x1 = int(max(0, math.floor(px.min()) - 1)), int(min(2047, math.ceil(px.max()) + 1)); y0, y1 = int(max(0, math.floor(py.min()) - 1)), int(min(2047, math.ceil(py.max()) + 1))
    hit += int(ISL[y0:y1 + 1, x0:x1 + 1].sum())
R['movedFaces'] = len(moved); R['changedTexelsUnderUnmovedFaceUVBoxes'] = hit
CP = json.load(open(B['pieceRanges']['path'], encoding='utf-8'))['changedPieces']; allowed = set()
for p, v in CP.items(): allowed |= set(range(v['new']['faceStart'], v['new']['faceStart'] + v['new']['faceCount']))
R['movedFacesAllInAllowedPieces'] = set(moved) <= allowed
man = json.load(open(os.path.join(PKG, 'manifest.json'), encoding='utf-8')); R['authorFlags'] = {k: man.get(k) for k in ('installed', 'unrealVerified', 'gpuVerified')}
R['passed'] = all([R['sha256sumsVerified'], R['sourceMeshSha'], R['sameRecordTree'], R['onlyUVMapArraysChanged'], R['changedTexelsInsideDeclaredMask'], hit == 0, R['movedFacesAllInAllowedPieces'], not any(R['authorFlags'].values())])
R['package'] = PKG; R['packageSHA256SUMS'] = sha(os.path.join(PKG, 'SHA256SUMS.txt'))
json.dump(R, open(REP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('P22_CHECK', json.dumps({k: v for k, v in R.items() if k not in ('changedRecords',)}))
