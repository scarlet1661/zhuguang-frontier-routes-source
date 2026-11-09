# ART-K01-01 port section r1 (Claude, MAIN409 / MAIN410): checks on the repaired part_02487 against the frozen p0 FBX and the read-only source.
#  - FBX convention / origin / slots equal p0; positions, polygon order, material indices and both UV layers equal p0 (bit for bit);
#  - every restored corner (fix-scope.json) equals the source explicit normal of its identical source triangle (<= 0.01 deg) and lies on a
#    face inside the repair zone; every other corner equals p0 (<= 0.01 deg): nothing outside the E409-01 corner changed;
#  - normals unit; corners against their face not above the source count (the source twist keeps its own, MAIN410);
#  - UE-dropped faces not above p0.
# Usage: python k3_check.py <游戏 root> <source dir> <p0 package dir> <r1 build dir>
import sys, os, json
import numpy as np
G, SRC, P0, R1 = sys.argv[1:5]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
FS = json.load(open(os.path.join(R1, 'data', 'fix-scope.json'), encoding='utf-8')); pid = FS['part']
SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData'); MAN = {p['id']: p for p in json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8'))['parts']}
o = np.asarray(MAN[pid]['origin'], float); MIR = np.array([1.0, -1.0, 1.0])
pa, pb = os.path.join(P0, 'fbx', pid + '.fbx'), os.path.join(R1, 'fbx', pid + '.fbx')
ta, tb = k1_fbx.parse_fbx(pa), k1_fbx.parse_fbx(pb); A = k1_fbx.batch_models(pa, wanted={pid}, top=ta)[pid]; B = k1_fbx.batch_models(pb, wanted={pid}, top=tb)[pid]
S = k1_fbx.batch_models(os.path.join(SD, 'FBX', 'batch_013.fbx'), wanted={pid})[pid]
checks = []
def chk(name, ok, detail=None): checks.append({'name': name, 'ok': bool(ok), 'detail': detail})
def ang(u, v): return float(np.degrees(np.arccos(np.clip((u / np.linalg.norm(u)) @ (v / np.linalg.norm(v)), -1, 1))))
ga, gb = k1_fbx.global_settings(ta), k1_fbx.global_settings(tb)
chk('FBX convention equals p0 (unit, axes, Lcl rotation / translation, tangents)', all(ga.get(k) == gb.get(k) for k in ('UnitScaleFactor', 'UpAxis', 'UpAxisSign', 'FrontAxis', 'FrontAxisSign', 'CoordAxis', 'CoordAxisSign'))
    and A['lcl'].get('Lcl Rotation') == B['lcl'].get('Lcl Rotation') and A['lcl'].get('Lcl Translation') == B['lcl'].get('Lcl Translation') and b'LayerElementTangent' in open(pb, 'rb').read())
chk('slots equal p0 %s' % B['slots'], A['slots'] == B['slots'])
same_topo = A['V'].shape == B['V'].shape and np.array_equal(A['corners'], B['corners']) and np.array_equal(A['starts'], B['starts']) and np.array_equal(A['mat'], B['mat'])
dv = float(np.abs(A['V'] - B['V']).max()) if A['V'].shape == B['V'].shape else np.inf
du = max(float(np.abs(A['UV'][k] - B['UV'][k]).max()) for k in A['UV']) if same_topo else np.inf
chk('positions, polygons, material indices and both UV layers equal p0 (max |dV| %.1e m, max |dUV| %.1e)' % (dv, du), same_topo and dv == 0.0 and du == 0.0)
key = lambda p: tuple(np.round(p, 7)); SRCT = {}
for sf, (s, n) in enumerate(zip(S['starts'], S['sizes'])):
    vs = [key(S['V'][S['corners'][s + k]]) for k in range(n)]; SRCT[tuple(sorted(vs))] = (sf, {vs[k]: S['N'][s + k] for k in range(n)})
lo, hi = np.asarray(FS['zoneMinUeCm'], float), np.asarray(FS['zoneMaxUeCm'], float)
restored = {(c['candidateFace'], c['corner']) for c in FS['cornersRestored']}; bad_src, bad_zone, worst = 0, 0, 0.0
for f, k in sorted(restored):
    s = B['starts'][f]; P = B['V'][B['corners'][s:s + 3]]; cu = P.mean(0) * 100 * MIR + o
    bad_zone += int(not (np.all(cu >= lo) and np.all(cu <= hi)))
    hit = SRCT.get(tuple(sorted(key(p) for p in P)))
    if hit is None: bad_src += 1; continue
    d = ang(B['N'][s + k], hit[1][key(P[k])]); worst = max(worst, d); bad_src += int(d > 0.01)
chk('%d restored corners equal the source explicit normals of identical source triangles (max %.4f deg), all inside the zone' % (len(restored), worst),
    bad_src == 0 and bad_zone == 0, {'notSource': bad_src, 'outsideZone': bad_zone})
face_of = np.repeat(np.arange(len(B['starts'])), B['sizes']); corner_of = np.arange(len(B['N'])) - np.repeat(B['starts'], B['sizes'])
others = [i for i in range(len(B['N'])) if (int(face_of[i]), int(corner_of[i])) not in restored]
dmax = max(ang(A['N'][i], B['N'][i]) for i in others)
chk('every other corner equals p0 (max %.4f deg over %d corners): soft edges elsewhere kept' % (dmax, len(others)), dmax <= 0.01)
def against(M):
    T = M['V'][M['corners'][k1_fbx.triangles(M)]]; fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-15)
    return int(((M['N'].reshape(-1, 3, 3) * fn[:, None, :]).sum(2) < 0).sum())
ab, ap, as_ = against(B), against(A), against(S)
chk('normals unit; corners against their face not above the source (r1 %d, p0 %d, source %d; the source twist keeps its own)' % (ab, ap, as_),
    bool(np.all(np.abs(np.linalg.norm(B['N'], axis=1) - 1) < 1e-3)) and ab <= as_)
def drops(M):
    T = (M['V'] * 100.0)[M['corners'][k1_fbx.triangles(M)]].astype(np.float32); c = np.cross(T[:, 1] - T[:, 2], T[:, 0] - T[:, 2]).astype(np.float64); return int(((c ** 2).sum(1) < 1e-8).sum())
chk('UE-dropped faces not above p0 (%d vs %d)' % (drops(B), drops(A)), drops(B) <= drops(A))
R = {'part': pid, 'checks': checks, 'passed': all(c['ok'] for c in checks), 'triangles': int((B['sizes'] - 2).sum()), 'cornersRestored': len(restored),
     'facesChanged': len({f for f, k in restored}), 'cornersAgainstFace': {'r1': ab, 'p0': ap, 'source': as_}}
json.dump(R, open(os.path.join(R1, 'data', 'checks.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for c in checks: print('PASS' if c['ok'] else 'FAIL', c['name'], '' if c['ok'] else c['detail'])
print('K3_CHECK_DONE passed', R['passed'])
