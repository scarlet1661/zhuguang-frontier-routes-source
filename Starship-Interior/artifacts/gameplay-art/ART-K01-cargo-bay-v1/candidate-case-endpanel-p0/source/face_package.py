# K-01 representative case +X end panel candidate: stage in <name>.building, write SHA256SUMS, rename (freeze once).
# Usage: python face_package.py <work dir> <README>
import sys, os, json, shutil, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
FAM = os.path.dirname(HERE); WORK, README = sys.argv[1], sys.argv[2]
D = os.path.join(FAM, 'candidate-case-endpanel-p0.building'); assert not os.path.exists(D) and not os.path.exists(D[:-9])
for s in ('fbx', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(D, s))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); cp = lambda a, b: shutil.copyfile(a, os.path.join(D, b))
def jd(o, rel): json.dump(o, open(os.path.join(D, rel), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
G = os.path.join(WORK, 'f1'); N = 'SM_CaseS1_EndPanel_Sample'
cp(os.path.join(G, 'fbx', N + '.fbx'), 'fbx/' + N + '.fbx'); cp(os.path.join(G, N + '.npz'), 'data/' + N + '.npz'); cp(os.path.join(G, 'geom-report.json'), 'reports/geom-report.json')
cp(os.path.join(WORK, 'check-face.json'), 'reports/check-face.json'); cp(os.path.join(WORK, 'fpkg', 'render-diff.json'), 'reports/render-diff.json'); cp(os.path.join(WORK, 'rf1', 'render-log.json'), 'reports/render-log.json')
for f in os.listdir(os.path.join(WORK, 'fpkg', 'views')): cp(os.path.join(WORK, 'fpkg', 'views', f), 'views/' + f)
for f in ('face_geom.py', 'face_fbx_bl.py', 'face_check.py', 'face_sheets.py', 'face_package.py', 'case_render.py', 'fbx_raw.py', 'views.json', 'idgroups.json'): cp(os.path.join(HERE, f), 'source/' + f)
cp(README, 'README.md'); FS = sha(os.path.join(D, 'fbx', N + '.fbx')); GR = json.load(open(os.path.join(G, 'geom-report.json')))
jd({'schema': 'k01-case-endpanel-binding/1', 'what': 'ONE supplies_S1_secured case: the +X end face pressed in as a shallow panel between two impact guards, label land kept at the label plane',
    'instance': {'prototype': 'supplies_S1_secured', 'which': 'bay index 3 (Model.Visible[3], P03, right of the aisle camera), case K = 3 = upper level, aisle column, front row, goods parts (工程配件); CPU scene tag B3_J3, case root UE (-553.75, -193.25, 101.5) cm',
                 'followRule': 'key the change to the CASE (a flag carried with it through Model.Visible / Carrier / Received, as the tensioner sample), not to the bay slot; Visual() rebuilds the case from the model'},
    'change': {'inVisual': 'for the flagged case, when adding the supplies_S1_secured prefix models: skip cpart_00463 and add ONE component with %s under the same Parent, identity relative transform (prototype-local vertices)' % N,
               'mesh': {'fbx': 'fbx/%s.fbx' % N, 'sha256': FS, 'triangles': GR['triangles'], 'suggestedPath': '/Game/Cargo/Private/%s (engineering choice)' % N},
               'fbxFrame': 'UnitScaleFactor 1 (cm), Blender static export (Lcl Rotation (0,0,180), absorbed on import); UE = file x (1, -1, 1); UE bounds x -25..25, y -27..27, z 0..50 = the installed shell',
               'import': 'Import Normals (smooth on the rounded walls, flat elsewhere), do not create materials, keep the slot name',
               'materialSlots': {'0 cmat_0002': '/Game/Wayfarer/Runtime/Cargo/Materials/MI_cmat_0002 (the installed shell material the replaced part uses)'},
               'component': 'as cpart_00463: Movable, NoCollision (case collision is unchanged), shadow flag of cpart_00463'},
    'keep': ['cpart_00464 / 00465 rim bands', 'cpart_00466-00469 plates', 'straps 470-475', 'P2 / P3 label quads and their mounts, dynamic text', 'case position, stacking, pallet, loading space', 'every other case (neighbour J2 is the same prototype, kept as the on-screen control)'],
    'rollback': 'remove the case flag (or the branch in Visual()); the case is rebuilt with cpart_00463'}, 'data/binding.json')
jd({'level1': 'remove the case flag for bay 3 K 3 (or the Visual() branch): the case is rebuilt from the prototype with cpart_00463', 'level2': 'delete the imported %s asset (used by nothing else)' % N, 'unchanged': 'MI_cmat_0002 and every other runtime cargo asset'}, 'data/rollback.json')
rows = []
for root, _, files in os.walk(D):
    for f in files: p = os.path.join(root, f); rows.append((os.path.relpath(p, D).replace('\\', '/'), sha(p)))
rows.sort(); open(os.path.join(D, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
os.rename(D, D[:-9]); print('FACE_FROZEN', len(rows) + 1, sha(os.path.join(D[:-9], 'SHA256SUMS.txt')), FS)
