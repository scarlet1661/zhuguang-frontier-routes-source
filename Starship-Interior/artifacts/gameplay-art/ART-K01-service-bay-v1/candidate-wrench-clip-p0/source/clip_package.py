# K-01 service bay right wrench clip candidate: stage in <name>.building, write SHA256SUMS, rename (freeze once).
# Usage: python clip_package.py <work dir> <README>
import sys, os, json, shutil, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
FAM = os.path.dirname(HERE); WORK, README = sys.argv[1], sys.argv[2]
D = os.path.join(FAM, 'candidate-wrench-clip-p0.building'); assert not os.path.exists(D) and not os.path.exists(D[:-9])
for s in ('fbx', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(D, s))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); cp = lambda a, b: shutil.copyfile(a, os.path.join(D, b))
def jd(o, rel): json.dump(o, open(os.path.join(D, rel), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
G = os.path.join(WORK, 'g1'); N = 'SM_K01_WrenchClip_R'
cp(os.path.join(G, 'fbx', N + '.fbx'), 'fbx/' + N + '.fbx'); cp(os.path.join(G, N + '.npz'), 'data/' + N + '.npz'); cp(os.path.join(G, 'geom-report.json'), 'reports/geom-report.json')
cp(os.path.join(WORK, 'check-clip.json'), 'reports/check-clip.json'); cp(os.path.join(WORK, 'pkg', 'render-diff.json'), 'reports/render-diff.json'); cp(os.path.join(WORK, 'r1', 'render-log.json'), 'reports/render-log.json')
for f in os.listdir(os.path.join(WORK, 'pkg', 'views')): cp(os.path.join(WORK, 'pkg', 'views', f), 'views/' + f)
for f in ('clip_geom.py', 'clip_fbx_bl.py', 'clip_check.py', 'clip_sheets.py', 'clip_package.py', 'clip_render.py', 'fbx_raw.py', 'views.json'): cp(os.path.join(HERE, f), 'source/' + f)
cp(README, 'README.md'); FS = sha(os.path.join(D, 'fbx', N + '.fbx')); GR = json.load(open(os.path.join(G, 'geom-report.json')))
jd({'schema': 'k01-wrench-clip-binding/1', 'scope': 'ONE component: part_00264 (Kestrel/CabinDetail/ServiceMesh_0291), the yellow block on the visible RIGHT wrench of the service bay wall board; the left twin part_00266 and every wrench part are unchanged',
    'component': {'part': 'part_00264', 'installedMesh': '/Game/Wayfarer/Meshes/batch_002_part_00264.batch_002_part_00264', 'privateMesh': {'fbx': 'fbx/%s.fbx' % N, 'sha256': FS, 'triangles': GR['triangles'], 'suggestedPath': '/Game/Wayfarer/InspectionK01Clip/Meshes/%s' % N},
                  'transform': 'keep the installed component transform of part_00264 (local origin = the source part origin %s; the source batch mesh is world-aligned)' % [round(v, 4) for v in GR['origin']],
                  'slots': [{'index': 0, 'slot': 'mat_0012', 'instance': '/Game/Wayfarer/Materials/Instances/MI_mat_0012'}, {'index': 1, 'slot': 'mat_0026', 'instance': '/Game/Wayfarer/Materials/Instances/MI_mat_0026'}],
                  'collision': 'as installed for part_00264 (visual swap only)'},
    'fbxConvention': 'file raw = (UE x, -UE y, UE z) cm (= batch raw_m x (100, -100, 100)); Import Normals, do not create materials, keep slot names',
    'method': 'part id -> private mesh row (as WayfarerCockpit600.h Parts())'}, 'data/binding.json')
jd({'level1': 'point part_00264 back to /Game/Wayfarer/Meshes/batch_002_part_00264 (installed, 224 tris)', 'level2': 'delete the isolated %s (used by nothing else)' % N, 'unchanged': 'MI_mat_0012 / MI_mat_0026, part_00266, wrench parts, wall board'}, 'data/rollback.json')
rows = []
for root, _, files in os.walk(D):
    for f in files: p = os.path.join(root, f); rows.append((os.path.relpath(p, D).replace('\\', '/'), sha(p)))
rows.sort(); open(os.path.join(D, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
os.rename(D, D[:-9]); print('CLIP_FROZEN', len(rows) + 1, sha(os.path.join(D[:-9], 'SHA256SUMS.txt')), FS)
