# ART-GP-012 (Claude, MAIN398): freeze the staging-p0 candidate from the work dir. Refuses unless every gate holds: ArtRequests top
# section is the one read before freezing, contract sources match their SHA, raw FBX check PASS, Blender build checks clean (closed
# pairs 0, hinge sweep no contact to 130 deg, removal 0, budgets / envelope / limits), previews are full renders (not quick).
# Writes README (from work/README.md), source/ (scripts + editable .blend), fbx/ (12), textures/, data/, reports/, previews/, then
# manifest.json, FILELIST.txt and SHA256SUMS.txt (LF, UTF-8, every file except SHA256SUMS.txt).
# Usage: python st_package.py <source dir> <work dir> <out staging dir> <ArtRequests.md> <expected top '## ' header prefix> <contract json>
import sys, os, json, shutil, hashlib, re
SRC, WORK, OUT, ARQ, TOPH, CONTRACT = sys.argv[1:7]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
def jd(o, p): json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
top = [l for l in open(ARQ, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith(TOPH), ('ArtRequests top changed - re-read before freezing', top)
assert not os.path.exists(OUT), ('staging dir exists; frozen packages are not rewritten', OUT)
C = jl(CONTRACT); src_check = []
for s in C['sources']:
    got = sha(s['path']) if os.path.exists(s['path']) else None; src_check.append({'path': s['path'], 'sha256': s['sha256'], 'matches': got == s['sha256']})
assert all(s['matches'] for s in src_check), src_check
B = jl(os.path.join(WORK, 'data', 'build.json')); FC = jl(os.path.join(WORK, 'reports', 'fbx-check.json')); PV = jl(os.path.join(WORK, 'previews', 'previews.json'))
A = jl(os.path.join(WORK, 'data', 'assembly.json')); S = jl(os.path.join(SRC, 'st_spec.json'))
assert FC['pass'] and not FC['fail'], FC['fail']
LIM = S['limits']; BUD = S['budgets']; gates = []
for L in ('LOD0', 'LOD1', 'LOD2'):
    lv, ck = B['lods'][L], B['checks'][L]
    gates += [('%s budget' % L, lv['totalTriangles'] <= BUD[L]), ('%s envelope' % L, all(a <= b for a, b in zip(lv['closedEnvelopeCm'], LIM['case_closed']))),
              ('%s diagnostic size' % L, all(a <= b for a, b in zip(lv['parts']['diagnostic']['sizeCm'], LIM['diagnostic']))),
              ('%s tool size' % L, all(a <= b for a, b in zip(lv['parts']['insulated_tool']['sizeCm'], LIM['insulated_tool']))),
              ('%s closed pairs' % L, all(v['triangleOverlaps'] == 0 for v in ck['closedPairs'].values())), ('%s hinge sweep' % L, ck['hingeSweep']['firstContact'] is None),
              ('%s removal' % L, all(v['maxTriangleOverlaps'] == 0 for v in ck['removal'].values())),
              ('%s stored inside' % L, all(v['insideInnerWalls'] and v['belowBaseRimCm'] > 0 and v['floorClearanceCm'] > 0 for v in ck['storedTools'].values())),
              ('%s pockets' % L, all(m >= 0.3 - 1e-6 for t in ('diagnostic', 'insulated_tool') for m in B['pockets'][L][t]['minMarginToToolCm'].values()))]
gates.append(('safe range >= 95', A['parts']['case_lid']['hinge']['safeOpenDeg'][1] >= 95))
gates.append(('previews full renders', not any(c['quick'] for b in PV['boards'].values() for c in b['cells'].values())))
bad = [g for g, ok in gates if not ok]; assert not bad, bad
os.makedirs(OUT)
def put(src, rel):
    d = os.path.join(OUT, rel); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copyfile(src, d)
put(os.path.join(WORK, 'README.md'), 'README.md')
for f in ('st_spec.json', 'st_tex.py', 'st_build.py', 'st_check.py', 'st_render.py', 'st_board.py', 'st_package.py'): put(os.path.join(SRC, f), 'source/' + f)
put(os.path.join(WORK, 'source', 'ServiceTools.blend'), 'source/ServiceTools.blend')
for p in A['parts'].values():
    for rel in p['fbx']: put(os.path.join(WORK, rel), rel)
tj = jl(os.path.join(WORK, 'textures', 'textures.json'))
for f in list(tj['files'].values()) + ['textures.json']: put(os.path.join(WORK, 'textures', f), 'textures/' + f)
for f in ('assembly.json', 'material-bindings.json', 'display-surface.json'): put(os.path.join(WORK, 'data', f), 'data/' + f)
for f in PV['boards']: put(os.path.join(WORK, 'previews', f), 'previews/' + f)
put(os.path.join(WORK, 'previews', 'previews.json'), 'previews/previews.json')
put(os.path.join(WORK, 'reports', 'fbx-check.json'), 'reports/geometry-fbx-check.json')
put(os.path.join(WORK, 'data', 'build.json'), 'reports/build.json')
os.makedirs(os.path.join(OUT, 'reports'), exist_ok=True)
jd({'limitsCm': LIM, 'budgets': BUD, 'slots': S['slots'], 'textureSize': tj['size'],
    'lods': {L: {'totalTriangles': v['totalTriangles'], 'budget': BUD[L], 'closedEnvelopeCm': v['closedEnvelopeCm'],
                 'parts': {p: {k: q[k] for k in ('triangles', 'slotTriangles', 'sizeCm', 'boundsLocal')} for p, q in v['parts'].items()}} for L, v in B['lods'].items()},
    'gates': {g: ok for g, ok in gates}}, os.path.join(OUT, 'reports', 'dimensions-budgets.json'))
jd({'axis': A['parts']['case_lid']['hinge'], 'perLod': {L: {'hingeSweep': c['hingeSweep'], 'closedPairs': c['closedPairs'], 'closedPairsNote': c['closedPairsNote'],
                                                             'removal': c['removal'], 'storedTools': c['storedTools']} for L, c in B['checks'].items()},
    'pockets': B['pockets'], 'removalPath': A['removalPath']}, os.path.join(OUT, 'reports', 'hinge-storage.json'))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
man = {'id': 'ART-GP-012', 'candidate': 'staging-p0', 'name': '随船维修工具套件第一批（工具盒 / 手持诊断仪 / 绝缘钳）', 'contract': {'path': CONTRACT, 'sha256': sha(CONTRACT)},
       'artRequestsTopAtFreeze': top, 'flags': C['sharedRules']['packageFlags'], 'sources': src_check,
       'gp011KitUsedInPreview': {'path': [s['path'] for s in C['sources'] if s['path'].endswith('SM_RepairKit.fbx')][0], 'readOnly': True},
       'counts': {'fbx': sum(1 for f in files if f.endswith('.fbx')), 'textures': len(tj['files']), 'previews': len(PV['boards'])},
       'triangles': {L: v['totalTriangles'] for L, v in B['lods'].items()}, 'closedEnvelopeCm': B['lods']['LOD0']['closedEnvelopeCm'], 'gatesPassed': len(gates),
       'renderer': PV['renderer'], 'files': [{'path': f, 'bytes': os.path.getsize(os.path.join(OUT, f)), 'sha256': sha(os.path.join(OUT, f))} for f in files]}
jd(man, os.path.join(OUT, 'manifest.json')); files.append('manifest.json')
open(os.path.join(OUT, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(OUT, f))) for f in sorted(files)))
files.append('FILELIST.txt')
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in sorted(files)))
print('ST_PACKAGE', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
