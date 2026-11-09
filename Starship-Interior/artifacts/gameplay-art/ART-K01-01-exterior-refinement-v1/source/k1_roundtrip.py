# ART-K01-01 (Claude, MAIN406): compare FBX exported by k1_build.py 'roundtrip' (unchanged source parts) with the source batch, value by value
# (float64 reading, k1_fbx): GlobalSettings axes / unit, Lcl transform, vertices, polygon corners, per-corner normals, UV layers by name, slots,
# per-polygon materials, tangent / binormal layers. Proves the export convention before any candidate is exported.
# Usage: python k1_roundtrip.py <游戏 root> <source dir> <roundtrip dir> <part ids,...>
import sys, os, json
import numpy as np
G, SRC, RT, IDS = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(',')
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData'); top = k1_fbx.parse_fbx(os.path.join(SD, 'FBX', 'batch_013.fbx'))
SRCM = k1_fbx.batch_models(None, wanted=set(IDS), top=top); GS = k1_fbx.global_settings(top)
KEYS = ('UpAxis', 'UpAxisSign', 'FrontAxis', 'FrontAxisSign', 'CoordAxis', 'CoordAxisSign', 'UnitScaleFactor')
out, ok = {}, True
for pid in IDS:
    t2 = k1_fbx.parse_fbx(os.path.join(RT, pid + '.fbx')); g2 = k1_fbx.global_settings(t2); m2 = k1_fbx.batch_models(None, top=t2)
    a, b = SRCM[pid], m2[pid]
    def lay(top_):
        objs = k1_fbx.find(top_, 'Objects')[0][2]; geo = k1_fbx.find(objs, 'Geometry')
        return sorted({n[0] for g in geo for n in g[2] if n[0].startswith('LayerElement')})
    r = {'global': all(GS[k] == g2[k] for k in KEYS), 'globalSource': {k: GS[k] for k in KEYS}, 'globalExport': {k: g2[k] for k in KEYS},
         'lclRotation': [b['lcl'].get('Lcl Rotation'), a['lcl'].get('Lcl Rotation')], 'lclTranslation': [b['lcl'].get('Lcl Translation'), a['lcl'].get('Lcl Translation')],
         'lclScaling': [b['lcl'].get('Lcl Scaling'), a['lcl'].get('Lcl Scaling')], 'lclSame': all(b['lcl'].get(k) == a['lcl'].get(k) for k in ('Lcl Translation', 'Lcl Scaling')),
         'vertsMaxDiff': float(np.abs(a['V'] - b['V']).max()) if a['V'].shape == b['V'].shape else 'shape %s vs %s' % (a['V'].shape, b['V'].shape),
         'cornersEqual': bool(np.array_equal(a['corners'], b['corners'])), 'normalsMaxDiff': float(np.abs(a['N'] - b['N']).max()) if a['N'].shape == b['N'].shape else 'shape',
         'uvNames': [sorted(a['UV']), sorted(b['UV'])], 'uvMaxDiff': {k: float(np.abs(a['UV'][k] - b['UV'][k]).max()) for k in a['UV'] if k in b['UV'] and a['UV'][k].shape == b['UV'][k].shape},
         'slots': [a['slots'], b['slots']], 'matEqual': bool(np.array_equal(a['mat'], b['mat'])), 'layers': [lay(top), lay(t2)]}
    r['pass'] = (r['global'] and r['lclSame'] and r['cornersEqual'] and r['matEqual'] and a['slots'] == b['slots'] and isinstance(r['vertsMaxDiff'], float) and r['vertsMaxDiff'] < 1e-6
                 and isinstance(r['normalsMaxDiff'], float) and r['normalsMaxDiff'] < 1e-5 and all(v < 1e-6 for v in r['uvMaxDiff'].values()) and len(r['uvMaxDiff']) == 2)
    ok &= r['pass']; out[pid] = r; print(pid, json.dumps(r, default=str))
json.dump(out, open(os.path.join(RT, 'roundtrip-check.json'), 'w'), indent=1, default=str)
print('K1_ROUNDTRIP', 'PASS' if ok else 'FAIL'); sys.exit(0 if ok else 1)
