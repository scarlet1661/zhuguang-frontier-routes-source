# ART-K01-01 shading repair (Claude, user request 2026-11-10): build the candidate FBX set. Normals only; no Blender, no re-export.
# Steps: 1 k12_fans.py on the five installed parts (coplanar corners at one vertex share one normal);
#        2 k12_roof.py on the Hull_Main from step 1 (rear roof block: triangulation-independent smooth normals);
#        3 assemble fbx/ (Hull_Main from step 2, the four others from step 1) and write one base -> candidate corner table per part;
#        4 fbx-on-r2/: the same Hull_Main normal layer placed on the pending R2 candidate FBX (its normal layer equals the installed base byte for byte),
#          so that this repair does not depend on whether R2 is adopted.
# Usage: python k12_build.py <游戏 root> <out dir under the 游戏 root>
import sys, os, json, hashlib, subprocess, shutil, math, time
import numpy as np
G, OUT = sys.argv[1:3]; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx, k6_fbxio as fx
T0 = time.time(); PR = json.load(open(os.path.join(SRC, 'k12_params.json'), encoding='utf-8')); HULL = PR['roof']['part']
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jd(o, p): json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
def run(script, *args):
    r = subprocess.run([sys.executable, os.path.join(SRC, script)] + list(args), capture_output=True, text=True, encoding='utf-8', errors='replace'); assert r.returncode == 0, (script, r.stdout[-600:], r.stderr[-1500:]); return r.stdout
ST = os.path.join(OUT, 'stage')
for d in ('fbx', 'fbx-on-r2', 'data', 'stage'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
# 1
jd({'task': PR['task'], 'parts': PR['parts'], 'rule': PR['fanRule']}, os.path.join(ST, 'fans-params.json')); run('k12_fans.py', G, os.path.join(ST, 'fans-params.json'), os.path.join(ST, 'fans'))
# 2
h1 = os.path.join(ST, 'fans', 'fbx', HULL + '.fbx'); rel = os.path.relpath(h1, G).replace(os.sep, '/'); assert not rel.startswith('..'), 'the out dir must be under the 游戏 root'
jd({'task': PR['task'], 'part': HULL, 'base': {'fbx': rel, 'sha256': sha(h1)}, 'scope': PR['roof']['scope'], 'region': PR['roof']['region'], 'rule': PR['roof']['rule']}, os.path.join(ST, 'roof-params.json'))
run('k12_roof.py', G, os.path.join(ST, 'roof-params.json'), os.path.join(ST, 'roof'))
# 3
def ang(a, b): return np.degrees(np.arccos(np.clip((a * b).sum(-1), -1, 1)))
FL = json.load(open(os.path.join(ST, 'fans', 'data', 'fans-log.json'), encoding='utf-8')); RL = json.load(open(os.path.join(ST, 'roof', 'data', 'normals-log.json'), encoding='utf-8')); LOG = {}
for pid, spec in PR['parts'].items():
    src = os.path.join(ST, 'roof' if pid == HULL else 'fans', 'fbx', pid + '.fbx'); dst = os.path.join(OUT, 'fbx', pid + '.fbx'); shutil.copyfile(src, dst)
    B = k1_fbx.batch_models(gp(spec['fbx']))[pid]; C = k1_fbx.batch_models(dst)[pid]; F = k1_fbx.batch_models(os.path.join(ST, 'fans', 'fbx', pid + '.fbx'))[pid]
    assert np.array_equal(B['V'], C['V']) and np.array_equal(B['corners'], C['corners']) and np.array_equal(B['mat'], C['mat']) and B['slots'] == C['slots'] and all(np.array_equal(B['UV'][k], C['UV'][k]) for k in B['UV'])
    bn, cn, fn = B['N'].astype(np.float64), C['N'].astype(np.float64), F['N'].astype(np.float64); ch = np.nonzero(np.abs(bn - cn).max(1) > 0)[0]; fan = np.abs(bn - fn).max(1) > 0; roof = np.abs(fn - cn).max(1) > 0
    mv = ang(bn[ch], cn[ch]) if len(ch) else np.zeros(1); st = B['starts']; tri_of = np.searchsorted(st, ch, side='right') - 1
    jd({'rule': 'corner = [triangle, corner 0..2]; old / new = unit normals in the file frame (x forward, -y starboard, z up); step = fan (k12_fans), roof (k12_roof) or both', 'part': pid, 'base': spec,
        'candidate': {'path': 'fbx/%s.fbx' % pid, 'sha256': sha(dst)}, 'columns': ['triangle', 'corner', 'oldX', 'oldY', 'oldZ', 'newX', 'newY', 'newZ', 'moveDeg', 'step'],
        'corners': [[int(t), int(i - st[t])] + [round(float(x), 6) for x in bn[i]] + [round(float(x), 6) for x in cn[i]] + [round(float(ang(bn[i], cn[i])), 2), 'both' if fan[i] and roof[i] else 'fan' if fan[i] else 'roof'] for t, i in zip(tri_of, ch)]},
       os.path.join(OUT, 'data', 'normal-delta-%s.json' % pid))
    LOG[pid] = {'name': FL['parts'][pid]['name'], 'base': spec, 'candidate': {'path': 'fbx/%s.fbx' % pid, 'sha256': sha(dst), 'bytes': os.path.getsize(dst)}, 'triangles': int(len(st)), 'corners': int(len(bn)),
                'changedCorners': int(len(ch)), 'changedByFanStep': int(fan.sum()), 'changedByRoofStep': int(roof.sum()), 'trianglesWithAChangedCorner': int(len(set(tri_of.tolist()))),
                'moveDeg': {'median': round(float(np.median(mv)), 2), 'p90': round(float(np.percentile(mv, 90)), 2), 'max': round(float(mv.max()), 2)}, 'fanStep': {k: FL['parts'][pid][k] for k in ('counts', 'source', 'before', 'after', 'keptWideExamples')}}
LOG[HULL]['roofStep'] = {k: RL[k] for k in ('region', 'rule', 'counts', 'normalMoveDeg', 'before', 'after')}
# 4
R2 = gp(PR['onR2']['fbx']); assert sha(R2) == PR['onR2']['sha256']; d0 = fx.read(gp(PR['parts'][HULL]['fbx'])); d1 = fx.read(os.path.join(OUT, 'fbx', HULL + '.fbx')); d2 = fx.read(R2)
def nl(doc): return next(n for n in doc['top'] if n.name == 'Objects').one('Geometry').one('LayerElementNormal')
assert nl(d0).one('Normals').props == nl(d2).one('Normals').props and nl(d0).one('NormalsIndex').props == nl(d2).one('NormalsIndex').props, 'the R2 normal layer is not the installed one'
nl(d2).one('Normals').props[0] = nl(d1).one('Normals').props[0]; nl(d2).one('NormalsIndex').props[0] = nl(d1).one('NormalsIndex').props[0]
r2o = os.path.join(OUT, 'fbx-on-r2', HULL + '.fbx'); open(r2o, 'wb').write(fx.write_bytes(d2)); A = k1_fbx.batch_models(R2)[HULL]; Z = k1_fbx.batch_models(r2o)[HULL]; C = k1_fbx.batch_models(os.path.join(OUT, 'fbx', HULL + '.fbx'))[HULL]
assert np.array_equal(Z['N'], C['N']) and np.array_equal(Z['V'], A['V']) and np.array_equal(Z['corners'], A['corners']) and np.array_equal(Z['mat'], A['mat']) and Z['slots'] == A['slots'] and all(np.array_equal(Z['UV'][k], A['UV'][k]) for k in A['UV'])
jd({'task': PR['task'], 'installedState': PR['installedState'], 'fanRule': PR['fanRule'], 'parts': LOG, 'onR2': {'base': PR['onR2'], 'candidate': {'path': 'fbx-on-r2/%s.fbx' % HULL, 'sha256': sha(r2o), 'bytes': os.path.getsize(r2o)},
    'what': 'the pending R2 candidate FBX with the normal layer of fbx/%s.fbx; every other record keeps the R2 bytes' % HULL}, 'seconds': round(time.time() - T0, 1)}, os.path.join(OUT, 'data', 'build-log.json'))
shutil.copyfile(os.path.join(ST, 'fans', 'data', 'fans-log.json'), os.path.join(OUT, 'data', 'fans-log.json')); shutil.copyfile(os.path.join(ST, 'roof', 'data', 'normals-log.json'), os.path.join(OUT, 'data', 'roof-log.json'))
print('K12_BUILD_OK', json.dumps({p: [v['candidate']['sha256'][:12], v['changedCorners'], v['changedByFanStep'], v['changedByRoofStep'], v['moveDeg']] for p, v in LOG.items()}), 'onR2', sha(r2o)[:12], round(time.time() - T0, 1))
