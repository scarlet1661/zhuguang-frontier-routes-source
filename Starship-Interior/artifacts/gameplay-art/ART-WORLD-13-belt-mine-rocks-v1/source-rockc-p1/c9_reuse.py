# ART-WORLD-13 candidate-rockc-p1 (Claude, MAIN579) backup: read-only reuse map of the MAIN568 rock meshes / materials (RockMain, RockB, RockC, Boulder) across the ten
# belt_mine rows and the 61 MAIN571 environment instances. Facts are read from the three contract sources only (environment571.json, the MAIN568 binding.json, the
# ConfigureMineRock568 source text); the approach-frame columns are a CPU projection of each placement's bounds box with the contract camera (not visibility proof).
# No new resource, no render, no judgement of other rocks' look.
# Usage: python c9_reuse.py <out json>
import sys, os, json, hashlib, math, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); OUT = sys.argv[1]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-13-rockc-material-main579.json'); CT = jl(CONP); BK = CT['backup']
for s in BK['sources']: assert sha(s['path']) == s['sha256'], s['path']
ENVP, BINDP, CPPP = (s['path'] for s in BK['sources']); ENV = jl(ENVP); BIND = jl(BINDP); CPP = open(CPPP, encoding='utf-8').read()
fn = CPP[CPP.index('bool AWayfarerWorld::ConfigureMineRock568()'):]; fn = fn[:fn.index('\n}\n') + 3]
NUMS = [int(x) for x in re.search(r'for\(int Number:\{([0-9,]+)\}\)', fn).group(1).split(',')]; VISDIR = re.search(r'TEXT\("(/Game/World428/Finish568/Meshes/)"\)', fn).group(1)
VJ = jl(CT['views']['path']); v = [x for x in VJ['views'] if x['height'] == 720 and x.get('requiredCapture')][0]
eye, fw, rt, up = (np.array(v[k]) for k in ('siteEyeCm', 'siteForward', 'siteRight', 'siteUp')); FOC = 640.0 / math.tan(math.radians(v['horizontalFov'] / 2))
def frame(bounds):                                                                       # projected box of the 8 bounds corners at 1280 x 720
    lo, hi = np.array(bounds[0]), np.array(bounds[1]); cs = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) - eye
    d = cs @ fw
    if d.min() <= 1.0: return {'inFrame': False, 'note': 'behind / through the camera plane'}
    x = 640 + (cs @ rt) / d * FOC; y = 360 - (cs @ up) / d * FOC; box = [round(float(x.min())), round(float(y.min())), round(float(x.max())), round(float(y.max()))]
    vis = box[2] > 0 and box[0] < 1280 and box[3] > 0 and box[1] < 720
    return {'inFrame': bool(vis), 'boundsBoxPx': box, 'distanceM': round(float(np.linalg.norm((lo + hi) / 2 - eye)) / 100, 0), 'boxWidthPx': box[2] - box[0]}
chk = frame(CT['main']['assembly']['boundsUeCm']); want = v['rockCProjectedVertexBounds']       # the bounds-box projection must contain engineering's vertex projection of belt_mine/005
assert chk['boundsBoxPx'][0] <= want[0][0] + 1 and chk['boundsBoxPx'][2] >= want[1][0] - 1 and chk['boundsBoxPx'][1] <= want[0][1] + 1 and chk['boundsBoxPx'][3] >= want[1][1] - 1, (chk, want)
MI = BIND['materialInstances']; mi_of = {p: k for k, m in MI.items() for p in m['pieces']}
meshes = {}
for row in BIND['rows']:
    m = meshes.setdefault(row['piece'], {'sourceFbx': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1/candidate-rocks-p0/' + row['candidate']['fbx'], 'sha256': row['candidate']['sha256']},
                                         'visibleAsset': row['candidate']['suggestedAsset'], 'queryAsset': row['assembly']['asset'], 'material': MI[mi_of[row['piece']]]['path'], 'materialParent': MI[mi_of[row['piece']]]['parent'],
                                         'slotName': row['slots'][0]['slot'], 'beltMineRows': [], 'environmentInstances': []})
    num = int(row['instance'].split('/')[1]); assert num in NUMS and row['candidate']['suggestedAsset'] == VISDIR + row['piece']
    m['beltMineRows'].append({'id': row['instance'], 'scale': row['assembly']['scale'], 'visibleLayer': 'ConfigureMineRock568 private component tagged %s/finish568 (NoCollision); the original query component stays' % row['instance'], 'approach720': frame(row['assembly']['boundsUeCm'])})
for it in ENV['instances']:
    m = meshes['SM_W04_Mine_' + it['mesh']]; assert it['asset'] == m['visibleAsset'] and it['material'] == m['material'] and it['sourceSHA'] == m['sourceFbx']['sha256'], it['id']
    m['environmentInstances'].append({'id': it['id'], 'layer': it['layer'], 'scale': it['scale'], 'approach720': frame(it['boundsUeCm'])})
for name, m in meshes.items():
    sc = [i['scale'] for i in m['environmentInstances']]; fr = [i for i in m['environmentInstances'] if i['approach720']['inFrame']]
    m['counts'] = {'beltMineRows': len(m['beltMineRows']), 'environmentInstances': len(m['environmentInstances']), 'environmentScaleMinMax': [min(sc), max(sc)] if sc else None,
                   'environmentInApproachFrame720': len(fr), 'environmentInFrameWiderThan40px': sorted(i['id'] for i in fr if i['approach720']['boxWidthPx'] >= 40)}
tot_env = len(ENV['instances']); by_mi = {}
for name, m in meshes.items(): k = m['material'].rsplit('/', 1)[1]; b = by_mi.setdefault(k, {'meshes': [], 'beltMineRows': 0, 'environmentInstances': 0}); b['meshes'].append(name); b['beltMineRows'] += m['counts']['beltMineRows']; b['environmentInstances'] += m['counts']['environmentInstances']
assert tot_env == 61 and sum(m['counts']['beltMineRows'] for m in meshes.values()) == 10 and sorted(i['id'] for i in meshes['SM_W04_Mine_RockC']['environmentInstances']) == sorted(BK['knownOtherRockCInstances'])
rc = meshes['SM_W04_Mine_RockC']
out = {'schema': 'c9-reuse-scope/1', 'task': 'MAIN579 backup (read-only)', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'sources': [{'path': rel(s['path']), 'sha256': s['sha256']} for s in BK['sources']],
       'runtime': {'function': 'AWayfarerWorld::ConfigureMineRock568', 'rows': ['belt_mine/%03d' % n for n in NUMS], 'visibleMeshRule': VISDIR + '<name of the original query mesh>', 'note': 'rows 008 / 009 are the two decks (MAIN568 backup item), not rocks; the visible component copies the original transform, shadow flag and forced LOD, NoCollision'},
       'sharedTexturePage': {'textures': MI['MI_W13_RockMass']['textures'], 'usedBy': sorted(by_mi), 'placements': {'beltMineRows': 10, 'environmentInstances': tot_env}, 'note': 'one 2048 page, each mesh in its own region; the mother rock no longer uses it since MAIN578 (natural slot = its own private instance)'},
       'materials': by_mi, 'meshes': meshes,
       'approachCamera': {'state': v['state'], 'size': [1280, 720], 'rule': 'bounds-box projection only (8 corners); occlusion and the true silhouette are not evaluated', 'selfCheck': {'belt_mine/005 boundsBoxPx': chk['boundsBoxPx'], 'engineeringVertexBounds': want}},
       'replacementScopes': [
           {'change': 'this package: one private mesh + one private instance for belt_mine/005 only', 'affects': {'beltMineRows': 1, 'environmentInstances': 0}, 'sharedAssetsTouched': 0},
           {'change': 'overwrite /Game/World428/Finish568/Meshes/SM_W04_Mine_RockC with the new UV0', 'affects': {'beltMineRows': 1, 'environmentInstances': rc['counts']['environmentInstances']},
            'consequence': 'the 14 environment RockC keep MI_W13_RockMass, whose T_W13 page no longer matches the new UV0 (wrong texels); they would need the new instance too, and their scales %.2f-%.2f multiply the metric UV (3 m detail period -> %.1f-%.1f m, macro features scaled alike) because the parent has no per-instance scale input' % (rc['counts']['environmentScaleMinMax'][0], rc['counts']['environmentScaleMinMax'][1], 3 * rc['counts']['environmentScaleMinMax'][0], 3 * rc['counts']['environmentScaleMinMax'][1])},
           {'change': 'repoint or edit MI_W13_RockMass', 'affects': by_mi['MI_W13_RockMass'], 'consequence': 'RockMain, RockB and RockC share it; their UV0 are T_W13 page regions, not metric atlases, so the two-scale parent cannot be dropped in without new UV0 per mesh'},
           {'change': 'repoint or edit MI_W13_RockLoose', 'affects': by_mi['MI_W13_RockLoose'], 'consequence': 'the Boulder mesh only; same UV0 remark'},
           {'change': 'replace the T_W13_BeltRock page itself', 'affects': {'beltMineRows': 10, 'environmentInstances': tot_env}, 'consequence': 'every MAIN568 / MAIN571 rock at once; no isolation'}],
       'smallestIsolatedFollowUp': {'unit': 'one belt_mine row at scale 1.0 handled exactly like this package: a UV-only private mesh for that row id, one <= 1024 macro map, one instance of M_W14_RockTwoScale, selected inside ConfigureMineRock568 for that id only',
                                    'candidatesAtScale1': [r['id'] for name in ('SM_W04_Mine_RockB', 'SM_W04_Mine_RockMain') for r in meshes[name]['beltMineRows'] if r['scale'] == 1.0],
                                    'notIsolatedWithoutMore': 'the seven Boulder rows (one mesh, scales %s) and all 61 environment instances (scales %.2f-%.2f): one metric UV0 per mesh serves one scale; other scales need either one instance per scale (DetailTiling / SecondTiling x scale; the macro map still scales with the rock) or a per-instance scale input in the parent graph, which is outside the current boundary' % (sorted({r['scale'] for r in meshes['SM_W04_Mine_Boulder']['beltMineRows']}), min(i['scale'] for i in ENV['instances']), max(i['scale'] for i in ENV['instances'])),
                                    'budgetPerUnit': 'one FBX (UV0 + tangents only), one 1024 BC7 macro (about 1.33 MiB with mips), one material instance; zero triangles',
                                    'statement': 'this lists reuse and boundaries only; no claim is made here about how the other rocks look'},
       'flags': {'newResources': False, 'rendered': False, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
os.makedirs(os.path.dirname(OUT), exist_ok=True); json.dump(out, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('C9_REUSE', {k: (m['counts']['beltMineRows'], m['counts']['environmentInstances'], m['counts']['environmentScaleMinMax'], m['counts']['environmentInApproachFrame720'], m['counts']['environmentInFrameWiderThan40px']) for k, m in meshes.items()}); print(by_mi); print('self', chk, want)
