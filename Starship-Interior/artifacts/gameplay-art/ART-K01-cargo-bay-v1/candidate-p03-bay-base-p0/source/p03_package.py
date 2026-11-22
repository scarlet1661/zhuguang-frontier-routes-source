# K-01 P03 bay base candidate: stage in <name>.building, write SHA256SUMS, rename (freeze once).
# Usage: python p03_package.py <work dir> <README>
import sys, os, json, shutil, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
FAM = os.path.dirname(HERE); WORK, README = sys.argv[1], sys.argv[2]
D = os.path.join(FAM, 'candidate-p03-bay-base-p0.building'); assert not os.path.exists(D) and not os.path.exists(D[:-9])
for s in ('fbx', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(D, s))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); cp = lambda a, b: shutil.copyfile(a, os.path.join(D, b))
def jd(o, rel): json.dump(o, open(os.path.join(D, rel), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
G = os.path.join(WORK, 'geom4')
for n in ('SM_K01_P03_SupportBed', 'SM_K01_P03_EndStop'): cp(os.path.join(G, 'fbx', n + '.fbx'), 'fbx/' + n + '.fbx'); cp(os.path.join(G, n + '.npz'), 'data/' + n + '.npz')
cp(os.path.join(G, 'geom-report.json'), 'reports/geom-report.json'); cp(os.path.join(WORK, 'check-p03.json'), 'reports/check-p03.json'); cp(os.path.join(WORK, 'pkg', 'render-diff.json'), 'reports/render-diff.json')
cp(os.path.join(WORK, 'r4', 'render-log.json'), 'reports/render-log.json'); cp(os.path.join(WORK, 'visible-pixels.json'), 'reports/visible-pixels.json'); cp(os.path.join(WORK, 'views.json'), 'data/views.json')
for f in os.listdir(os.path.join(WORK, 'pkg', 'views')): cp(os.path.join(WORK, 'pkg', 'views', f), 'views/' + f)
for f in ('p03_geom.py', 'p03_fbx_bl.py', 'p03_render.py', 'p03_check.py', 'p03_sheets.py', 'p03_package.py', 'fbx_raw.py', 'idgroups.json'): cp(os.path.join(HERE, f), 'source/' + f)
cp(README, 'README.md')
FB = {n: sha(os.path.join(D, 'fbx', n + '.fbx')) for n in ('SM_K01_P03_SupportBed', 'SM_K01_P03_EndStop')}
ISO = '/Game/Wayfarer/InspectionK01P03/Meshes/'; MI = '/Game/Wayfarer/Materials/Instances/MI_%s'
GR = json.load(open(os.path.join(G, 'geom-report.json'), encoding='utf-8'))
MANP = {p['id']: p for p in json.load(open(os.path.join(FAM, '..', '..', '..', '..', 'Starship-Unreal-Lab', 'SourceData', 'import-manifest.json'), encoding='utf-8'))['parts']}
jd({'schema': 'k01-p03-bay-base-binding/1', 'scope': 'K-01 cargo hold P03 = MissionFixtures/CargoBerths/Berth3 only; visual mesh swap of four fixed components; transforms, parents, colliders, cargo, labels and other bays unchanged',
    'fbxConvention': 'file raw = (UE x, -UE y, UE z) cm about the part origin (= batch parts raw_m x (100, -100, 100)); Import Normals, do not create materials, keep slot names',
    'meshes': {n: {'fbx': 'fbx/%s.fbx' % n, 'sha256': FB[n], 'triangles': GR[n]['triangles'], 'suggestedIsolatedPath': ISO + n, 'slots': [{'slot': s, 'instance': MI % s} for s in GR[n]['slotsUsed']]} for n in FB},
    'components': {pid: {'sourcePath': MANP[pid]['sourcePath'], 'parent': 'part_02839 MissionFixtures/CargoBerths/Berth3', 'installedMesh': '/Game/Wayfarer/Meshes/batch_014_%s.batch_014_%s' % (pid, pid), 'privateMesh': ISO + n, 'origin': v['origin'], 'sourceSlots': v['slots'], 'sourceTriangles': v['triangles']}
                   for n in FB for pid, v in GR[n]['sourceParts'].items()},
    'unchanged': ['part_02849 GuideRail', 'part_02852 WearStrip', 'part_02862 LatchLever', 'part_02863 AlignmentMark', 'part_02882 CapacityPlate + texts', 'colliders of SupportBed / LatchBody2', 'RuntimeCargo pallet / cases']}, 'data/binding.json')
jd({'level1': 'point the components part_02840 / 02843 / 02846 / 02858 back to /Game/Wayfarer/Meshes/batch_014_part_<id> (installed, 224 tris each)', 'level2': 'delete %sSM_K01_P03_SupportBed and SM_K01_P03_EndStop (used by nothing else)' % ISO,
    'unchanged': 'MI_mat_0252 / 0253 / 0254 / 0238, colliders, transforms'}, 'data/rollback.json')
jd({'attempts': [{'n': 1, 'what': 'bed head open 4 cm deep; seat only at the old LatchBody2 place', 'aisleOver24': 448, 'why next': 'the open head read as a dark hole; the seat sat behind the P03 plate'},
                 {'n': 2, 'adopted': True, 'what': 'hat section with out-turned flanges, head plate set back 0.6; seat run on to the guide rail aisle end; pad raised to the skid end and its top / aisle end left uncovered',
                  'steps': ['2a head plate set back 1.5 + seat extended (aisle >24 px 660): head still dark, pad hidden behind the frame', '2b out-turned flanges + raised pad (896)', '2c retainer top / aisle strips removed (892)'], 'aisleOver24': 892}],
    'verdict': 'native 720p at the MAIN727 aisle camera: not enough to point at the seating edge and the end seat without enlarging -> closed this round (acceptance clause); readable at x3 and in the eye-height corner view'}, 'data/attempts.json')
rows = []
for root, _, files in os.walk(D):
    for f in files: p = os.path.join(root, f); rows.append((os.path.relpath(p, D).replace('\\', '/'), sha(p)))
rows.sort(); open(os.path.join(D, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
os.rename(D, D[:-9]); print('P03_FROZEN', len(rows) + 1, sha(os.path.join(D[:-9], 'SHA256SUMS.txt')), FB)
