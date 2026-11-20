# ART-K01-04 analysis-left-wall-fill-shadow-p0 (Claude): whole-ship opaque extraction for the fill shadow fit (read-only, plain Python).
# Every non-transparent visual part of SourceData/import-manifest.json, raw FBX frame metres (raw = UE (x, -y, z) / 100) like k4_extract.py;
# installed replacements: DETAIL-02 staging-p1..p3 LOD0 and the MAIN608 liners (candidate-liner-p0 part_00122 / 00127 / 02241 / 02243 LOD0).
# Usage: python k5_extract.py <out ship.npz>   (needs fbx_raw.py from ART-FUT-DETAIL-02 staging-p3/source)
import os, sys, json
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; OUT = sys.argv[1]
LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); SD = os.path.join(LAB, 'SourceData'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
D02 = os.path.join(GA, 'ART-FUT-DETAIL-02-cockpit-equipment-v1'); sys.path.insert(0, os.path.join(D02, 'staging-p3', 'source'))
import fbx_raw
_parse = fbx_raw.parse_fbx; _parsed = {}
def _cached(path):
    if path not in _parsed: _parsed[path] = _parse(path)
    return _parsed[path]
fbx_raw.parse_fbx = _cached
def J(p): return json.load(open(p, encoding='utf-8'))
MAN = J(os.path.join(SD, 'import-manifest.json')); PARTS = {p['id']: p for p in MAN['parts']}; MATS = {m['id']: m for m in MAN['materials']}
def raw_world(path, model, origin):
    m = fbx_raw.model_mesh(path, model); V = np.array(m['vertices'], float) + np.array([origin[0], -origin[1], origin[2]]) / 100.0
    T = []
    for q in m['polygons']:
        for k in range(1, len(q) - 1): T.append([q[0], q[k], q[k + 1]])
    return V, np.array(T, int)
repl = {}
for g in ('staging-p1', 'staging-p2', 'staging-p3'):
    for m in J(os.path.join(D02, g, 'manifest.json'))['mapping']:
        if m['lod'] == 0: repl[m['partId']] = (os.path.join(D02, g, *m['fbx'].split('/')), os.path.splitext(os.path.basename(m['fbx']))[0], 'DETAIL-02 ' + g)
LIN = os.path.join(GA, 'ART-K01-04-cockpit-structure-v1', 'candidate-liner-p0', 'fbx')
for q in ('part_00122', 'part_00127', 'part_02241', 'part_02243'): repl[q] = (os.path.join(LIN, q + '_LOD0.fbx'), q, 'MAIN608 liner')
out = {}; meta = []; skipped = 0
for q, p in PARTS.items():
    if 'boundsMin' not in p: continue
    if any(MATS.get(s, {}).get('transparent') for s in p['slots'][:1]): skipped += 1; continue
    if q in repl: f, model, what = repl[q]
    else: f, model, what = os.path.join(SD, 'FBX', p['fbx']), q, 'source'
    try: V, T = raw_world(f, model, p['origin'] if what == 'source' or what.startswith('DETAIL') else [0, 0, 0])
    except Exception as e: print('FAIL', q, what, e); continue
    k = len(meta); out['v%d' % k] = V; out['t%d' % k] = T.astype(np.int32)
    meta.append({'id': q, 'name': p['name'], 'slot': p['slots'][0], 'from': what, 'tris': len(T), 'shadow': bool(p.get('shadow', True)), 'twoSided': bool(MATS.get(p['slots'][0], {}).get('twoSided')), 'bmin': p['boundsMin'], 'bmax': p['boundsMax']})
out['meta'] = np.array(json.dumps(meta)); np.savez_compressed(OUT, **out)
print('parts', len(meta), 'tris', sum(m['tris'] for m in meta), 'transparent skipped', skipped, 'replaced', sum(m['from'] != 'source' for m in meta), 'noShadow', sum(not m['shadow'] for m in meta))
print('transparent', [ (m['id'], m['name']) for m in MAN['materials'] if m.get('transparent')])
