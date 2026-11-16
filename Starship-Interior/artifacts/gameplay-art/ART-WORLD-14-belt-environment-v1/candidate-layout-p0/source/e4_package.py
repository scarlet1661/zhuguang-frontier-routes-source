# ART-WORLD-14 candidate-layout-p0 (Claude, MAIN571 main): freeze the layout proposal once - layout.json (+ the instance budget / check record), the plan, the
# two delivered same-camera pairs (4 CPU frames), the composition-sketch numbers (incl. the OLD fixed arrival camera, sketch only), then w6_freeze.
# Installed meshes / textures / materials are referenced by path / SHA, never copied. Usage: python e4_package.py <work dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK = sys.argv[1]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
PKG = os.path.join(HERE, '..', 'candidate-layout-p0'); TOP = WF.guard_top(LAB, ['## MAIN571'])
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-belt-environment-main571.json'); CT = jl(CONP)
LAY = jl(os.path.join(WORK, 'layout.json')); assert LAY['contract']['sha256'] == sha(CONP)
for h in CT['sourcePackHashes']: assert sha(h['path']) == h['sha256'], h['path']
for a in LAY['assets'].values(): assert sha(os.path.join(GAME, *a['source'].split('/'))) == a['sourceSHA']
assert LAY['budget']['instances'] <= CT['main']['budget']['newInstancesMax'] and LAY['budget']['lod0Triangles'] <= CT['main']['budget']['visibleLOD0TrianglesMax']
assert all(v == 0 for v in LAY['checks']['blockedStationSightlines'].values())
files = {'layout.json': os.path.join(WORK, 'layout.json'), 'plan/E4_plan.png': os.path.join(WORK, 'E4_plan.png')}
DELIVER = ('incoming-positive-x', 'berth-north'); diff = {'rule': 'pixels whose largest channel step between before and after exceeds 6 / 12 (of 255); same camera, sun, exposure and installed MAIN570 site in both', 'views': {}}
for v in DELIVER:
    for s in ('before', 'after'): files['views/E4L_%s_%s.png' % (v, s)] = os.path.join(WORK, 'views', 'E4L_%s_%s.png' % (v, s))
    a = np.asarray(Image.open(os.path.join(WORK, 'views', 'E4L_%s_before.png' % v)).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(WORK, 'views', 'E4L_%s_after.png' % v)).convert('RGB')).astype(int); m = np.abs(a - b).max(2)
    diff['views'][v] = {'px>6': int((m > 6).sum()), 'px>12': int((m > 12).sum())}
assert len([k for k in files if k.startswith('views/')]) == 4
SK = jl(os.path.join(WORK, 'sketch', 'sketch-report.json'))
diff['compositionSketch'] = {'what': 'numpy z-buffer share of the frame covered by new rocks / by the installed site (author sketch, not a render; the arrival entry is the OLD fixed -X camera, never rendered here)', 'views': SK}
diff['cameras'] = {'incoming-positive-x': 'ordinary navigation side (+X automatic chord, 2 km out): source-derived composition camera, not a measured pilot camera', 'berth-north': 'normal berth view',
                   'arrival': 'OLD fixed -X material-comparison camera; reference only, not the ordinary flight direction; not rendered'}
json.dump(diff, open(os.path.join(WORK, 'view-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['reports/view-report.json'] = os.path.join(WORK, 'view-report.json')
files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json')
SRC = ['e4_layout.py', 'e4_sketch.py', 'e4_plan.py', 'e4_render.py', 'e4_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'e4_README_layout.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-WORLD-14-belt-environment-v1/candidate-layout-p0', 'task': 'MAIN571 main (Claude)', 'attempt': '1 of 2', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')),
       'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'sourceDirectory': 'ART-WORLD-14-belt-environment-v1/source-main-p0', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC},
       'budget': LAY['budget'], 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(os.path.abspath(PKG), files, man, os.path.join(HERE, 'e4_README_layout.md'))
print('FROZEN', os.path.abspath(PKG), 'SHA256SUMS', h, 'files', n)
