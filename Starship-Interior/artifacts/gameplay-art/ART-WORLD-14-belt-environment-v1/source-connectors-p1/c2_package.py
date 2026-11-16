# ART-WORLD-14 candidate-connectors-p1 (Claude, MAIN572): freeze once - the four connector FBX, assembly.json (8 rows, slot -> installed MI_W11_MineFrame,
# joints, rollback = remove these rows only), the build / Blender / visibility reports, the two delivered CPU pairs, and the independent backup record for the
# installed boulder 015 (backup-015/). Installed material / textures are referenced by path / SHA, never copied. Usage: python c2_package.py <work dir> <boulder dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK, BW = sys.argv[1], sys.argv[2]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
PKG = CT_OUT = None
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-belt-connections-main572.json'); CT = jl(CONP); PKG = CT['authorOutput']; assert os.path.normcase(os.path.abspath(os.path.join(HERE, '..', 'candidate-connectors-p1'))) == os.path.normcase(PKG)
TOP = WF.guard_top(LAB, ['## MAIN572'])
REP = jl(os.path.join(WORK, 'build-report.json')); CHK = jl(os.path.join(WORK, 'check-blender.json')); SK = jl(os.path.join(WORK, 'sketch', 'sketch-report.json')); BR = jl(os.path.join(BW, 'boulder015.json'))
assert REP['contract']['sha256'] == sha(CONP) and CHK['allPass'] and REP['coplanarOverlapsOver1mm2'] == 0
for k, v in REP['meshes'].items(): assert sha(os.path.join(WORK, *v['fbx'].split('/'))) == v['sha256'], k
DEST = '/Game/World428/Finish572/'; MAT = CT['material']
rows = []
for it in REP['instances']:
    rows.append({**it, 'suggestedAsset': DEST + 'Meshes/' + it['mesh'], 'fbx': REP['meshes'][it['mesh']]['fbx'], 'fbxSha256': REP['meshes'][it['mesh']]['sha256'],
                 'slots': [{'index': 0, 'slot': 'MI_W04_GreyDark', 'material': MAT['asset'], 'materialSource': {'path': rel(MAT['source']['path']), 'sha256': MAT['source']['sha256']}, 'fallback': MAT['fallback']}],
                 'joints': [j for j in REP['joints'] if it['id'] in (j['a'], j['b'])], 'collision': 'none authored; engineering sets the query policy of new objects'})
assembly = {'schema': 'c2-assembly/1', 'task': 'MAIN572 main', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'frame': 'site-local UE cm; location + (lx xAxis + ly yAxis + lz zAxis) over piece-local UE vertices (raw.y, raw.x, raw.z); engine adds its imported +90 yaw once (as for every installed W04 row)',
            'rows': rows, 'materialNote': 'one slot MI_W04_GreyDark -> the installed MI_W11_MineFrame (T_W11 page D / M strips + dark swatch, UV0 in metres along each member, 16 m period); no texture copied',
            'rollback': 'remove these 8 rows (and the 4 meshes); nothing installed is moved, edited or deleted', 'endSeating': 'every joint seats 4.6-5 cm (<= 10 cm), listed per row'}
json.dump(assembly, open(os.path.join(WORK, 'assembly.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'assembly.json': os.path.join(WORK, 'assembly.json')}
for k, v in REP['meshes'].items(): files[v['fbx']] = os.path.join(WORK, *v['fbx'].split('/'))
view = {'rule': 'pixels whose largest channel step between before and after exceeds 6 / 12 (of 255); same camera, sun, exposure and installed MAIN570 site in both', 'views': {}}
for v in ('arrival', 'berth-north'):
    for s in ('before', 'after'): files['views/C2K_%s_%s.png' % (v, s)] = os.path.join(WORK, 'views', 'C2K_%s_%s.png' % (v, s))
    a = np.asarray(Image.open(os.path.join(WORK, 'views', 'C2K_%s_before.png' % v)).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(WORK, 'views', 'C2K_%s_after.png' % v)).convert('RGB')).astype(int); m = np.abs(a - b).max(2)
    view['views'][v] = {'px>6': int((m > 6).sum()), 'px>12': int((m > 12).sum())}
view['cameras'] = {'arrival': 'the existing fixed -X camera (MAIN566 reference; not the ordinary +X navigation side)', 'berth-north': 'existing normal berth view'}
view['visibilitySketch'] = SK; view['finding'] = 'S1a reads as a truss under the pad gap in the arrival view; S1b, the hangers, N1 and N2 are not seen in any existing normal camera (berth-north unchanged: N1 / N2 sit behind the gantry, cut face and rocks)'
json.dump(view, open(os.path.join(WORK, 'view-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['reports/view-report.json'] = os.path.join(WORK, 'view-report.json')
for f in ('build-report.json', 'check-blender.json'): files['reports/' + f] = os.path.join(WORK, f)
files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json')
files['backup-015/boulder015.json'] = os.path.join(BW, 'boulder015.json'); files['backup-015/boulder015.md'] = os.path.join(HERE, 'c2_boulder015.md')
SRC = ['c2_build.py', 'c2_sketch.py', 'c2_render.py', 'c2_check_bl.py', 'c2_boulder.py', 'c2_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'c2_README_connectors.md', 'c2_boulder015.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-WORLD-14-belt-environment-v1/candidate-connectors-p1', 'task': 'MAIN572 main + backup record (Claude)', 'attempt': '1 of 2', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')),
       'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'sourceDirectory': 'ART-WORLD-14-belt-environment-v1/source-connectors-p1', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC}, 'budget': REP['budget'],
       'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(PKG, files, man, os.path.join(HERE, 'c2_README_connectors.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n)
