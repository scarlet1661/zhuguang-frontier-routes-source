# ART-WORLD-06 candidate-counter-material-p0 (Claude, MAIN497): UV0 of the trade counter and its backboard on the frozen MAIN495 industrial atlas.
# The atlas is reused read-only (no new texture): each face class samples one flat, uniform patch of the atlas (BaseColor, roughness and a flat
# normal all constant over a 15 x 15 texel window, so mips stay clean), chosen for the industrial-port palette:
#   counter top (both wear rails, top panel, chamfers: faces at / above 96 cm)  -> edge-trim steel  (darker grey, roughness 0.5): the hard-wearing top
#   counter body panels (GreyWall slot)                                         -> ochre identity paint of the terminal / tower bands
#   counter base / frames / posts / beams (GreyDark below 96 cm)               -> dark structural steel
#   backboard frame (GreyDark) / five inset panels (GreyAccent)               -> dark structural steel / warm-grey terminal cladding
# Slots stay; materials = the MAIN495 private instances (structure-family slots -> MI_W06_Industrial_Hull, dark-family -> MI_W06_Industrial_Frame).
# Only UV0 (UV, UVIndex) and its tangent frame (Tangents, Binormals) change in the raw FBX; every other node is byte-compared.
# Usage: python c9_build.py <work dir> <attempt tag>
import sys, os, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import c9_common as C, k6_fbxio as K
W, TAG = sys.argv[1], sys.argv[2]; os.makedirs(os.path.join(W, 'fbx'), exist_ok=True); RES = 2048
assert C.sha(os.path.join(C.IND, 'SHA256SUMS.txt')) == C.IND_SUMS and C.sha(os.path.join(C.SVC, 'SHA256SUMS.txt')) == C.SVC_SUMS
TARGET = {'attempt-1': {'top': (0.25, 0.25, 0.24), 'ochre': (0.70, 0.50, 0.15), 'dark': (0.16, 0.165, 0.17), 'plate': (0.50, 0.49, 0.45)}}[TAG]
BC = np.asarray(Image.open(C.TEX['BC']).convert('RGB')).astype(int); NM = np.asarray(Image.open(C.TEX['N']).convert('RGB')).astype(int); ORM = np.asarray(Image.open(C.TEX['ORM']).convert('RGB')).astype(int)
PATCH = {}
for cls, tgt in TARGET.items():
  t = np.round(np.array(tgt) * 255); best = None
  for R in (7, 5, 4):                                                               # largest uniform window first (narrow bands only fit 9 x 9)
    if best: break
    for y in range(R + 8, RES - R - 8, 6):
        row = BC[y]; cand = np.nonzero(np.abs(row - t).max(1) <= 6)[0]
        for x in cand[(cand > R + 8) & (cand < RES - R - 8)][::3]:
            w = (slice(y - R, y + R + 1), slice(x - R, x + R + 1)); b = BC[w]; o = ORM[w]; n = NM[w]
            if np.ptp(b, axis=(0, 1)).max() > 2 or np.ptp(o, axis=(0, 1)).max() > 2 or np.abs(n - [128, 128, 255]).max() > 3: continue
            score = float(np.abs(b.mean((0, 1)) - t).sum())
            if best is None or score < best[0]: best = (score, x, y, b.mean((0, 1)).round(1).tolist(), o.mean((0, 1)).round(1).tolist(), R)
  assert best, cls + ': no uniform patch in the frozen atlas'
  PATCH[cls] = {'texel': [int(best[1]), int(best[2])], 'uv': [(best[1] + 0.5) / RES, 1 - (best[2] + 0.5) / RES], 'bcSrgb255': best[3], 'orm255': best[4], 'targetSrgb': tgt, 'window': 2 * best[5] + 1, 'spanTexels': best[5] - 3.5}
# a whole piece maps inside the patch: +-(window radius - 3.5) texels round its centre (3.5 / 1.5 / 0.5 for 15 / 11 / 9 windows)
REP = {'tag': TAG, 'patches': PATCH, 'pieces': {}}
for name in C.SRC:
    m = C.load(name); c = m['P'].mean(1)[:, [1, 0, 2]]; nf = len(m['P']); cls = []
    for f in range(nf):
        s = m['slots'][m['slot'][f]]
        if name == 'SM_W05_Counter': cls.append('top' if c[f, 2] >= 96 else ('ochre' if s == 'MI_W05_GreyWall' else 'dark'))
        else: cls.append('plate' if s == 'MI_W05_GreyAccent' else 'dark')
    UE = m['P'][:, :, [1, 0, 2]]; lo, hi = m['UE'].min(0), m['UE'].max(0); ext = float((hi - lo).max()); uv = np.zeros((nf, 3, 2))
    for f in range(nf):
        n = np.cross(UE[f, 1] - UE[f, 0], UE[f, 2] - UE[f, 0]); ax = int(np.argmax(np.abs(n))); a, b = [k for k in range(3) if k != ax]
        q = (UE[f][:, [a, b]] - lo[[a, b]]) / ext * 2 - 1                         # box projection of the piece, normalised to -1..1
        uv[f] = np.array(PATCH[cls[f]]['uv']) + q * PATCH[cls[f]]['spanTexels'] / RES
    uv = uv.reshape(-1, 2); Tn, Bn = C.tangent_frame(m['V'], m['corner'], uv, m['NC'])
    doc = m['doc']; assert K.write_bytes(doc) == doc['bytes']; new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g = [n for n in new['top'] if n.name == 'Objects'][0].one('Geometry')
    L = g.one('LayerElementUV'); vals, inv = np.unique(uv, axis=0, return_inverse=True); L.one('UV').props[0] = K.array(chr(L.one('UV').props[0][0]), vals.reshape(-1)); L.one('UVIndex').props[0] = K.array(chr(L.one('UVIndex').props[0][0]), inv.reshape(-1))
    tg = g.one('LayerElementTangent').one('Tangents'); bn = g.one('LayerElementBinormal').one('Binormals'); tg.props[0] = K.array(chr(tg.props[0][0]), Tn.reshape(-1)); bn.props[0] = K.array(chr(bn.props[0][0]), Bn.reshape(-1))
    out = K.write_bytes(new); dst = os.path.join(W, 'fbx', C.VARIANT[name] + '.fbx'); open(dst, 'wb').write(out)
    a_ = K.read(dst); pa = dict(K.walk(doc['top'])); pb = dict(K.walk(a_['top'])); assert list(pa) == list(pb)
    diff = sorted(p for p in pa if pa[p].props != pb[p].props); want = sorted(p for p in pa if p.startswith('Objects[0]/Geometry[0]/') and p.rsplit('/', 1)[1] in ('UV[0]', 'UVIndex[0]', 'Tangents[0]', 'Binormals[0]')); assert diff == want and len(want) == 4, (diff, want)
    texel = np.stack([uv[:, 0] * RES, (1 - uv[:, 1]) * RES], 1); off = np.abs(texel - [[PATCH[k]['texel'][0] + .5, PATCH[k]['texel'][1] + .5] for k in np.repeat(cls, 3)]).max()
    REP['pieces'][name] = {'variant': C.VARIANT[name], 'source': C.rel(m['path']), 'sourceSha256': C.sha(m['path']), 'sha256': hashlib.sha256(out).hexdigest(), 'changedProperties': want, 'unchangedNodes': len(pa) - 4, 'triangles': nf,
                           'slots': m['slots'], 'facesByClass': {k: cls.count(k) for k in sorted(set(cls))}, 'maxTexelOffsetFromPatchCentre': round(float(off), 3)}
C.jd(REP, os.path.join(W, 'build-report.json'))
for k, v in PATCH.items(): print('PATCH', k, v['texel'], v['bcSrgb255'], v['orm255'])
for k, v in REP['pieces'].items(): print('C9_FBX', k, '->', v['variant'], v['sha256'][:16], v['facesByClass'], 'max offset', v['maxTexelOffsetFromPatchCentre'], 'texels')
