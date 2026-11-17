# ART-K01-04 (Claude, MAIN604): read-only extraction of the cockpit context for the grey same-view comparison. Plain Python, no Blender.
# Writes one .npz with every opaque visual part of the import manifest that reaches into the cockpit region, in the RAW FBX frame moved to
# world (metres; world UE cm = raw x (100, -100, 100)), with the file's corner normals. The parts that the current game replaces at runtime
# (MAIN600 display shells, MAIN602 controls, MAIN603 console shell) are taken from the installed candidate LOD0 files instead of the source.
# Usage: python k4_extract.py <game root> <out npz>
import os, sys, json, glob
import numpy as np
sys.dont_write_bytecode = True
GAME, OUT = sys.argv[1:3]; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); SD = os.path.join(LAB, 'SourceData'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
D02 = os.path.join(GA, 'ART-FUT-DETAIL-02-cockpit-equipment-v1'); sys.path.insert(0, os.path.join(D02, 'staging-p3', 'source'))
import fbx_raw
_parse = fbx_raw.parse_fbx; _parsed = {}
def _cached(path):
    if path not in _parsed: _parsed[path] = _parse(path)
    return _parsed[path]
fbx_raw.parse_fbx = _cached
def J(p): return json.load(open(p, encoding='utf-8'))
MAN = J(os.path.join(SD, 'import-manifest.json')); PARTS = {p['id']: p for p in MAN['parts']}; MATS = MAN['materials'] if isinstance(MAN['materials'], dict) else {m['id']: m for m in MAN['materials']}
LO = np.array([430.0, -345.0, -25.0]); HI = np.array([1010.0, 345.0, 320.0])
def raw_world(path, model, origin):
    m = fbx_raw.model_mesh(path, model); V = np.array(m['vertices'], float) + np.array([origin[0], -origin[1], origin[2]]) / 100.0
    T = []; N = []; nl = m['normals'][next(iter(m['normals']))] if m['normals'] else None; c = 0
    for q in m['polygons']:
        for k in range(1, len(q) - 1):
            T.append([q[0], q[k], q[k + 1]])
            if nl is not None: N.append([nl[c], nl[c + k], nl[c + k + 1]])
        c += len(q)
    return V, np.array(T, int), (np.array(N, float) if nl is not None else None)
repl = {}
for g in ('staging-p1', 'staging-p2', 'staging-p3'):
    for m in J(os.path.join(D02, g, 'manifest.json'))['mapping']:
        if m['lod'] == 0: repl[m['partId']] = (os.path.join(D02, g, *m['fbx'].split('/')), os.path.splitext(os.path.basename(m['fbx']))[0], 'installed %s' % g)
out = {}; meta = []; skipped = {'transparent': 0, 'outside': 0}
for q, p in PARTS.items():
    if 'boundsMin' not in p: continue
    if (np.array(p['boundsMax']) < LO).any() or (np.array(p['boundsMin']) > HI).any(): skipped['outside'] += 1; continue
    mat = MATS.get(p['slots'][0], {})
    if mat.get('transparent'): skipped['transparent'] += 1; continue
    if q in repl: f, model, what = repl[q]
    else: f, model, what = os.path.join(SD, 'FBX', p['fbx']), q, 'source'
    V, T, N = raw_world(f, model, p['origin']); k = len(meta)
    out['v%d' % k] = V.astype(np.float64); out['t%d' % k] = T.astype(np.int32)
    if N is not None: out['n%d' % k] = N.astype(np.float32)
    meta.append({'id': q, 'name': p['name'], 'sourcePath': p['sourcePath'], 'slot': p['slots'][0], 'from': what, 'tris': len(T), 'color': [mat.get('color', {}).get(c, 0.5) for c in 'rgb'], 'twoSided': bool(mat.get('twoSided'))})
out['meta'] = np.array(json.dumps(meta)); np.savez_compressed(OUT, **out)
print('parts', len(meta), 'tris', sum(m['tris'] for m in meta), 'skipped', skipped, '| installed candidates used', sum(m['from'] != 'source' for m in meta), '| parsed fbx', len(_parsed))
print('lights in manifest', len(MAN.get('lights', [])), json.dumps(MAN['lights'][:2], ensure_ascii=False)[:700] if MAN.get('lights') else '')
cab = [L for L in MAN.get('lights', []) if all(k in L for k in ('position',)) and LO[0] <= L['position'][0] <= HI[0] and LO[1] <= L['position'][1] <= HI[1] and LO[2] <= L['position'][2] <= HI[2]]
print('lights inside the region', len(cab), json.dumps(cab[:6], ensure_ascii=False)[:1500])
