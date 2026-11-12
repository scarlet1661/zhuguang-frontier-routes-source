# ART-WORLD-06 props-p0 (Claude, MAIN495 item 2): packaging. Usage: python p2_package.py <work dir>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as F
W = sys.argv[1]; W6 = os.path.dirname(HERE); PKG = os.path.join(W6, 'props-p0'); GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(W6)))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
TOP = F.guard_top(LAB, ('## MAIN494', '## MAIN495'))       # ArtRequests top read 2026-11-12 = MAIN494 (Codex paused); MAIN495 is the user's chat message
jl = lambda p: json.load(open(p, encoding='utf-8')); CK = jl(os.path.join(W, 'data', 'check-props.json')); REP = jl(os.path.join(W, 'data', 'build-report.json')); assert CK['passed'] == CK['total'] == 7
NAMES = list(REP['props']); MATS = {'MI_W04_GreyStructure': '/Game/World428/Materials/MI_W04_GreyStructure', 'MI_W04_GreyDark': '/Game/World428/Materials/MI_W04_GreyDark', 'MI_mat_0003': '/Game/Wayfarer/Materials/Instances/MI_mat_0003'}
mi_file = lambda g: os.path.join(LAB, 'Content', *g.split('/')[2:]) + '.uasset'
PROPS = {'schema': 'w06-props/1', 'frame': REP['frame'], 'units': 'cm', 'origin': 'ground centre of LOD0 (bottom z 0, x / y centred); LOD1 / LOD2 share it', 'front': 'UE +X',
         'slots': [{'index': i, 'slot': s, 'material': g, 'sha256': F.sha(mi_file(g))} for i, (s, g) in enumerate(MATS.items())], 'newTextures': 0, 'collision': None, 'placed': False,
         'props': {n: {'limitCm': REP['props'][n]['limitCm'], 'lods': {l: {'file': 'fbx/%s_LOD%s.fbx' % (n, l), 'sha256': CK['measured']['%s_LOD%s' % (n, l)]['sha256'], 'triangles': CK['measured']['%s_LOD%s' % (n, l)]['triangles'], 'boundsUeCm': CK['measured']['%s_LOD%s' % (n, l)]['boundsUeCm']} for l in '012'},
                       'witness': REP['witness'][n]} for n in NAMES},
         'reuseSearch': [{'asset': 'ART-FUT-DETAIL-03 SM_D03_ServiceMesh_0254/0267_Cabinet', 'used': False, 'why': '180 x 100 x 200 cm (over 120 x 80 x 180); MI_D03_* not installed'}, {'asset': 'WORLD-02 SM_W02_Relay_RadiatorFan', 'used': False, 'why': 'station-scale unit (~134 m)'},
                         {'asset': 'GP-011 SM_KitLocker2 (Locker331)', 'used': False, 'why': '48 x 38 x 116 cm repair-kit locker, other use'}, {'asset': 'freight-art DETAIL_SpareShelfSupport', 'used': False, 'why': 'a 50 x 60 x 40 cm bracket, not a rack'}],
         'totals': CK['totals']}
json.dump(PROPS, open(os.path.join(W, 'data', 'props.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
files = {'fbx/%s_LOD%s.fbx' % (n, l): os.path.join(W, 'fbx', '%s_LOD%s.fbx' % (n, l)) for n in NAMES for l in '012'}
files |= {'data/build-report.json': os.path.join(W, 'data', 'build-report.json'), 'data/props.json': os.path.join(W, 'data', 'props.json'), 'reports/check-props.json': os.path.join(W, 'data', 'check-props.json'), 'blend/W06_props_p0.blend': os.path.join(W, 'blend', 'W06_props_p0.blend')}
files |= {'views/' + v: os.path.join(W, 'views', v) for v in ('props-overview-front_CPU.png', 'props-overview-rear-right_CPU.png')}
SRCF = ['p2_build.py', 'p2_check.py', 'p2_package.py', 'fbx_raw.py', 'w6_freeze.py', 'README-props-p0.md']; files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
man = {'package': 'ART-WORLD-06-industrial-port-v1/props-p0', 'task': 'MAIN495 item 2: three reusable industrial props (heat exchanger, power cabinet, parts rack), LOD0-2', 'dispatch': {'source': 'user message MAIN495 (chat)', 'artRequestsTop': TOP},
       'props': {n: {l: PROPS['props'][n]['lods'][l]['sha256'] for l in '012'} for n in NAMES}, 'totals': CK['totals'], 'checks': '%d/%d' % (CK['passed'], CK['total']), 'views': 'two CPU composite overviews, stand-in colours', 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-props-p0.md')); print('P2_PACKAGE_OK', n, 'files SHA256SUMS', s)
