# ART-WORLD-03 P1 terrain r2 (Claude): targeted fix E277-01 (MAIN277). Reads the 24 run-09 FBX (read-only) and writes a new set:
# SM_W03_Near_NE_LOD0 / LOD1 with their zero tangents repaired (w03p1_fbx_tangents.repair), the other 22 copied byte for byte.
# Fail-stop checks, report outside every frozen package (real path):
#   roundTrip       the FBX rewriter reproduces each of the 24 source files byte for byte when nothing is patched
#   copies          the 22 untouched files are byte-identical to run-09
#   targets         source corner 17059 (NE LOD0) and 13621 (NE LOD1) were zero and are now repaired; no other corner changed
#   sameGeometry    in the 2 repaired files every Geometry array except Tangents / Binormals is identical (positions, polygon indices,
#                   normals + index, UVs + index, materials) and the P0 reader (fbx_raw.model_mesh) returns the same mesh
#   basis           all 24: zero tangents 0, finite, tangent length 0.9999 - 1.0001, |normal . tangent| <= 1e-4, binormal = +-(n x t)
# Usage: python w03p1_e277_fix.py --src <run-09 fbx dir> --p0 <staging-p0> --out <new dir> --report <json>
import sys, os, json, hashlib, shutil, argparse
import numpy as np
HERE = os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import w03p1_fbx_tangents as FT
ap = argparse.ArgumentParser()
for a in ('src', 'p0', 'out', 'report'):
    ap.add_argument('--' + a, required=True)
A = ap.parse_args(); SRC, OUT, P0 = (os.path.realpath(x) for x in (A.src, A.out, A.p0)); REP = os.path.join(os.path.realpath(os.path.dirname(os.path.abspath(A.report))), os.path.basename(A.report))
M = os.path.dirname(P0); FROZEN = [P0, os.path.join(M, 'prep-p1'), os.path.join(M, 'staging-p1-material-sample'), SRC]
for d in FROZEN:
    for p in (OUT, REP):
        if os.path.normcase(os.path.commonpath([os.path.realpath(d), p])) == os.path.normcase(os.path.realpath(d)):
            raise SystemExit('%s must be outside %s' % (p, d))
if os.path.exists(OUT) and os.listdir(OUT):
    raise SystemExit('output dir exists and is not empty')
sys.path.insert(0, os.path.join(P0, 'source'))
import fbx_raw as FR
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); R = []
TARGETS = {'SM_W03_Near_NE_LOD0.fbx': 17059, 'SM_W03_Near_NE_LOD1.fbx': 13621}


def chk(name, ok, detail):
    R.append({'check': name, 'ok': bool(ok), 'detail': detail}); print('%-13s %s %s' % (name, 'OK  ' if ok else 'FAIL', json.dumps(detail, ensure_ascii=False, default=str)[:300]), flush=True)
    if not ok:
        json.dump({'ok': False, 'checks': R}, open(REP, 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=str); raise SystemExit('stopped at ' + name)


files = sorted(f for f in os.listdir(SRC) if f.endswith('.fbx')); chk('inputs', len(files) == 24 and all(t in files for t in TARGETS), {'files': len(files)})
src_sha = {f: sha(os.path.join(SRC, f)) for f in files}
rt = [f for f in files if FT.serialize(FT.parse(open(os.path.join(SRC, f), 'rb').read())) != open(os.path.join(SRC, f), 'rb').read()]
chk('roundTrip', not rt, {'files': len(files), 'notIdentical': rt})
before = {f: FT.stats(FT.basis(FT.parse(open(os.path.join(SRC, f), 'rb').read()))) for f in files}
os.makedirs(OUT, exist_ok=True); fixes = {}
for f in files:
    if f in TARGETS:
        fixes[f] = FT.repair(os.path.join(SRC, f), os.path.join(OUT, f))
    else:
        shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, f))
cp = [f for f in files if f not in TARGETS and sha(os.path.join(OUT, f)) != src_sha[f]]
chk('copies', not cp, {'byteIdentical': 22 - len(cp), 'differ': cp})
tg = {f: {'zeroBefore': before[f]['zeroCorners'], 'repaired': [x['corner'] for x in fixes[f]]} for f in TARGETS}
chk('targets', all(v['zeroBefore'] == [TARGETS[f]] and v['repaired'] == [TARGETS[f]] for f, v in tg.items()) and all(not before[f]['zeroCorners'] for f in files if f not in TARGETS), tg)
sg = {}
for f in TARGETS:
    a, b = os.path.join(SRC, f), os.path.join(OUT, f); name = f[:-9]; ma, mb = FR.model_mesh(a, name), FR.model_mesh(b, name)
    same = ma['vertices'] == mb['vertices'] and ma['polygons'] == mb['polygons'] and ma['normals'] == mb['normals'] and ma['uvs'] == mb['uvs'] and ma['materials'] == mb['materials']
    ga, gb = FT.basis(FT.parse(open(a, 'rb').read())), FT.basis(FT.parse(open(b, 'rb').read())); ch = np.nonzero((ga['T'] != gb['T']).any(1) | (ga['B'] != gb['B']).any(1))[0].tolist()
    sg[f] = {'geometryArraysDiffer': FT.same_except_tangents(a, b), 'p0ReaderSame': same, 'cornersWithChangedBasis': ch}
chk('sameGeometry', all(not v['geometryArraysDiffer'] and v['p0ReaderSame'] and v['cornersWithChangedBasis'] == [TARGETS[f]] for f, v in sg.items()), sg)
after = {f: FT.stats(FT.basis(FT.parse(open(os.path.join(OUT, f), 'rb').read()))) for f in files}
bad = {f: s for f, s in after.items() if s['zeroTangents'] or s['zeroBinormals'] or s['nonFinite'] or s['tangentLengthRange'][0] < 0.9999 or s['tangentLengthRange'][1] > 1.0001
       or s['normalTangentAbsDotMax'] > 1e-4 or s['binormalVsNxTMaxErr'] > 1e-4}
chk('basis', not bad, {'files': len(after), 'failing': {f: {k: v for k, v in s.items() if k != 'zeroCorners'} for f, s in bad.items()},
                       'worstNormalTangentAbsDot': max(s['normalTangentAbsDotMax'] for s in after.values()), 'tangentLengthRange': [min(s['tangentLengthRange'][0] for s in after.values()), max(s['tangentLengthRange'][1] for s in after.values())]})
json.dump({'ok': True, 'fix': 'E277-01', 'source': 'run-09 FBX (read-only)', 'repairs': fixes, 'checks': R, 'sha256': {f: {'source': src_sha[f], 'out': sha(os.path.join(OUT, f))} for f in files},
           'basisAfter': {f: {k: v for k, v in s.items() if k != 'zeroCorners'} for f, s in after.items()}}, open(REP, 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=str)
print('W03P1_E277_FIX OK', flush=True)
