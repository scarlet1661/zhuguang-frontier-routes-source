# ART-WORLD-06 candidate-window-p1 (Claude, MAIN496): bindings / rollback tables and packaging. Usage: python w8_package.py <work dir>
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w8_common as C, w6_freeze as F
W = sys.argv[1]; PKG = os.path.join(C.W6, 'candidate-window-p1')
TOP = F.guard_top(C.LAB, ('## MAIN496',))       # read 2026-11-13: MAIN496 (Codex) dispatches the industrial window shell to Claude, contract ART-WORLD-06-window-main496.json
CONP = os.path.join(C.LAB, 'Docs', 'ArtContracts', 'ART-WORLD-06-window-main496.json'); CON = C.jl(CONP); assert CON['main']['output'] == 'ART-WORLD-06-industrial-port-v1/candidate-window-p1' and CON['main']['geometrySha256'] == C.NEW_SHA
FROZEN = {'candidate-exterior-p0': C.IND_SUMS, 'props-p0': '0d005c07f5ebfe17b6666d1e70c83991b6afa29d277af5dc4a300ad5a645121e', 'interior-proposal-p0': '3ed4b9d6dbf0117535985b573a45175375eb021979c9f374e097bfd28ebf9c8b'}
for k, v in FROZEN.items(): assert C.sha(os.path.join(C.W6, k, 'SHA256SUMS.txt')) == v, k + ' must stay frozen'
CK = C.jl(os.path.join(W, 'check-window.json')); assert CK['passed'] == CK['total'] == 7; FR = C.jl(os.path.join(W, 'fbx-report.json')); IB = C.jl(os.path.join(C.IND, 'data', 'bindings.json'))
NAME = FR['name']; ST434 = os.path.join(C.LAB, 'Content', 'Station434', 'Meshes', 'SM_W04_Hub_Terminal.uasset')
BIND = {'schema': 'w06-window-bindings/1', 'mesh': {'fbx': 'fbx/%s.fbx' % NAME, 'sha256': FR['sha256'], 'source': C.rel(C.NEW), 'sourceSha256': C.NEW_SHA, 'expectedAsset': '/Game/Industrial495/Placed/' + NAME, 'use': 'industrial_exchange/006 only (transform unchanged)', 'import': 'as the Station434 shell (same geometry; complex collision as simple)'},
        'slots': [{'index': 0, 'slot': 'MI_W04_GreyStructure', 'material': 'MI_W06_Industrial_Hull (MAIN495 private)'}, {'index': 1, 'slot': 'MI_W04_GreyDark', 'material': 'MI_W06_Industrial_Frame (MAIN495 private)'}, {'index': 2, 'slot': 'MI_W04_GreyGlass', 'material': '/Game/World428/Materials/MI_W04_GreyGlass (shared, unchanged)'}],
        'instances': IB['instances'], 'textures': IB['textures'], 'newTextures': 0, 'outerHub': 'outer_hub/006 keeps the installed Station434 shell'}
ROLL = {'schema': 'w06-window-rollback/1', 'row': 'industrial_exchange/006', 'options': [{'to': '/Game/Industrial495/Placed/SM_W06_Industrial_Terminal (MAIN495 window-less variant)', 'sha256': IB['meshes']['SM_W06_Industrial_Terminal']['sha256']},
        {'to': '/Game/World428/Placed/SM_W04_Hub_Terminal (installed grey)', 'uassetSha256': C.sha(os.path.join(C.LAB, 'Content', 'World428', 'Placed', 'SM_W04_Hub_Terminal.uasset'))}], 'station434ShellUntouched': C.sha(ST434)}
C.jd(BIND, os.path.join(W, 'bindings.json')); C.jd(ROLL, os.path.join(W, 'rollback.json'))
files = {'fbx/%s.fbx' % NAME: os.path.join(W, 'fbx', NAME + '.fbx'), 'reports/check-window.json': os.path.join(W, 'check-window.json')}
files |= {'data/' + f: os.path.join(W, f) for f in ('bindings.json', 'rollback.json', 'map-report.json', 'adaptation.json', 'fbx-report.json')}; files['data/render.json'] = os.path.join(W, 'render.json')
files |= {'views/' + v: os.path.join(W, 'views', v) for v in ('W06W_exterior_pad_CPU.png', 'W06W_interior_bench_CPU.png')}
SRCF = ['w8_common.py', 'w8_map.py', 'w8_fbx.py', 'w8_check.py', 'w8_render.py', 'w8_package.py', 'k6_fbxio.py', 'fbx_raw.py', 'w6_freeze.py', 'README-window-p1.md']; files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
RAYS = [c for c in CK['checks'] if c['check'].startswith('six observation')][0]['detail']['open']
man = {'package': 'ART-WORLD-06-industrial-port-v1/candidate-window-p1', 'task': 'MAIN496 main + backup: industrial appearance on the installed open-window terminal shell (UV0 + tangent frame only); interior lighting / trade entry table', 'contract': {'path': C.rel(CONP), 'sha256': C.sha(CONP)},
       'dispatch': TOP, 'mesh': {NAME: FR['sha256']}, 'source': {'geometry': C.NEW_SHA, 'appearance': C.IND_SUMS}, 'checks': '%d/%d' % (CK['passed'], CK['total']), 'observationRaysClear': '%d/6' % sum(r['clear'] for r in RAYS), 'attempts': {'used': 2, 'limit': 2},
       'frozenChecked': FROZEN, 'newTextures': 0, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-window-p1.md')); print('W8_PACKAGE_OK', n, 'files SHA256SUMS', s)
