# ART-SHIP-C03 candidate-p29-cargo-door-aft-edge (Claude): stage the candidate in <name>.building, write SHA256SUMS, rename (freeze once).
# Usage: python p29_package.py <work dir> <README path>
import sys, os, json, shutil, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); WORK, README = sys.argv[1], sys.argv[2]
D = os.path.join(SHIP, 'candidate-p29-cargo-door-aft-edge.building'); assert not os.path.exists(D) and not os.path.exists(D[:-9])
for s in ('fbx', 'data', 'reports', 'views', 'source', 'blend'): os.makedirs(os.path.join(D, s))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
cp = lambda a, b: shutil.copyfile(a, os.path.join(D, b))
def jd(o, rel): json.dump(o, open(os.path.join(D, rel), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
rel = lambda p: os.path.relpath(p, GAME).replace('\\', '/') if os.path.isabs(p) and p.lower().startswith(GAME.lower()) else os.path.basename(p)
FBX = os.path.join(WORK, 'fbx', 'SM_C03_CargoDoor_Aft.fbx'); cp(FBX, 'fbx/SM_C03_CargoDoor_Aft.fbx'); FSHA = sha(FBX)
B = jl(os.path.join(WORK, 'build-report.json')); B['source']['path'] = rel(B['source']['path']); B['fbx'] = 'fbx/SM_C03_CargoDoor_Aft.fbx'; jd(B, 'reports/build-report.json')
assert B['sha256'] == FSHA
RR = jl(os.path.join(WORK, 'render-report-final.json')); RR['renders'] = [[p, a, s, 'views/C03P29_cpu_%s_%s.png' % (p, s)] for p, a, s, _ in RR['renders']]; jd(RR, 'reports/render-report-final.json')
for f in ('check-p29.json', 'diff-report.json'): cp(os.path.join(WORK, f), 'reports/' + f)
for f in ('views.json', 'camera-fit.json'): cp(os.path.join(WORK, f), 'data/' + f)
cp(os.path.join(WORK, 'variant.json'), 'data/params.json')
for f in ('p29_build.py', 'p29_cam.py', 'p29_render.py', 'p29_diff.py', 'p29_check.py', 'p29_package.py', 'k6_fbxio.py'): cp(os.path.join(HERE, f), 'source/' + f)
cp(os.path.join(WORK, 'blend', 'C03_p29_render_scene.blend'), 'blend/C03_p29_render_scene.blend'); cp(README, 'README.md')
VW = os.path.join(WORK, 'views')
for pose in ('capture', 't1', 'closed'):
    for s in ('before', 'after'): cp(os.path.join(VW, 'C03P29_%s_%s.png' % (pose, s)), 'views/C03P29_cpu_%s_%s.png' % (pose, s))
for f in ('C03P29_open_crop_x4.png', 'C03P29_closed_check_x4.png'): cp(os.path.join(VW, f), 'views/' + f)
FT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22)
A = Image.open(os.path.join(VW, 'C03P29_capture_before.png')).convert('RGB'); Bm = Image.open(os.path.join(VW, 'C03P29_capture_after.png')).convert('RGB')
P = Image.new('RGB', (A.width * 2 + 16, A.height + 44), (24, 24, 24)); P.paste(A, (0, 44)); P.paste(Bm, (A.width + 16, 44)); dr = ImageDraw.Draw(P)
dr.text((12, 9), 'CPU 预览 · 改前：现装 Inspection514 后货门（cargo37 原机位，门开 67°）', font=FT, fill=(230, 230, 230))
dr.text((A.width + 28, 9), 'CPU 预览 · 改后：P29 门边折返 + 铰接耳座（同机位 / 同灯 / 同曝光）', font=FT, fill=(255, 200, 90)); P.save(os.path.join(D, 'views', 'C03P29_capture_pair.png'))
INST = '/Game/Wayfarer/Inspection514/Exterior/Meshes/SM_C03_CargoDoor_Aft.SM_C03_CargoDoor_Aft'; ISO = '/Game/Wayfarer/Inspection729/C03CargoDoorAft/Meshes/SM_C03_CargoDoor_Aft'
jd({'schema': 'c03-p29-bindings/1', 'scope': 'SM_C03_CargoDoor_Aft only; fore door, hull, lift, mechanisms, collision, shared materials, lights and exposure unchanged',
    'mesh': {'SM_C03_CargoDoor_Aft': {'fbx': 'fbx/SM_C03_CargoDoor_Aft.fbx', 'sha256': FSHA, 'triangles': B['triangles'][1], 'suggestedIsolatedPath': ISO,
                                      'slots': [{'index': 0, 'slot': 'mat_0028', 'instance': '/Game/Wayfarer/Inspection514/Exterior/Materials/MI_C03_exterior514_mat_0028', 'note': 'the installed instance (P20 BC / ORM, P7 normal); no new material or texture'}],
                                      'uv': 'UV0 = installed exterior atlas (outer skin keeps its source affine map; new channel faces sample the same door paint); UV1 = lightmap by the source projection rule'}},
    'importSettings': 'as P7: Import Normals (MikkTSpace tangents from UV0), do not create materials, keep slot names, combine meshes; no collision from the mesh',
    'replace': {'file': 'Starship-Unreal-Lab/Content/Vessels/C03/bindings.json', 'change': 'scene.meshes entry id SM_C03_CargoDoor_Aft: path %s -> %s.SM_C03_CargoDoor_Aft' % (INST, ISO),
                'unchanged': 'scene.mechanisms cargo_door_aft (pivot, axis, partTransforms, bounds), scene.convex cargo_door_aft_* (the new visual is inside the old slab), parents, markers, lights'}}, 'data/bindings.json')
jd({'level1': 'Content/Vessels/C03/bindings.json scene.meshes SM_C03_CargoDoor_Aft path back to %s (installed P7 FBX 84b09925...)' % INST,
    'level2': 'delete the isolated %s (used by nothing else)' % ISO, 'unchanged': 'MI_C03_exterior514_mat_0028, T_C03_Exterior514_*, the fore door, hull, lift, mechanisms, collision'}, 'data/rollback.json')
jd({'attempts': [{'n': 1, 'params': {'LIP': 1.5, 'RET': 1.5, 'GROOVE': 4.0}, 'doorPixelsOver24': {'capture67': 73, 't1': 100}, 'why next': 'the edge faces project to ~2 px at the capture camera; the groove took only 1.3 px of them'},
                 {'n': 2, 'adopted': True, 'params': jl(os.path.join(WORK, 'variant.json')), 'doorPixelsOver24': {k: v['doorWindow']['over24'] for k, v in jl(os.path.join(WORK, 'diff-report.json')).items()},
                  'also': 'faces emitted per grid rectangle (no merging) - no T-junctions; neighbours by cell layout (attempt 1 dropped the hinge edge face as internal)'}],
    'verdict': 'native 720p: a 1-2 px darker edge line; corner boxes and lug slots only when enlarged -> deliver the comparison and close (acceptance clause)'}, 'data/attempts.json')
rows = []
for root, _, files in os.walk(D):
    for f in files:
        p = os.path.join(root, f); r = os.path.relpath(p, D).replace('\\', '/'); rows.append((r, sha(p)))
rows.sort(); open(os.path.join(D, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
os.rename(D, D[:-9]); print('P29_FROZEN', len(rows) + 1, sha(os.path.join(D[:-9], 'SHA256SUMS.txt')), FSHA)
