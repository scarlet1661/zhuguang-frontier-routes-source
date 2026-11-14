# ART-WORLD-06 candidate-guidance-p0 (Claude, MAIN500): node-by-node identity + packaging. Usage: python g0_package.py <work dir> <tag>
import sys, os, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import g0_common as C, k6_fbxio as K, w6_freeze as F
W, TAG = sys.argv[1], sys.argv[2]; PKG = os.path.join(C.W6, 'candidate-guidance-p0')
TOP = F.guard_top(C.LAB, ('## MAIN501', '## MAIN500'))   # read 2026-11-13: MAIN500 task; MAIN501 (top at freeze) keeps the scope ("Claude仍执行MAIN500…无范围变化") and recalibrates the industrial lights (README)
assert C.sha(C.CONTRACT) == C.CONTRACT_SHA, 'contract changed: read it again'
for p, s in ((C.IND, C.IND_SUMS), (C.CTR, C.CTR_SUMS), (C.HALL, C.HALL_SUMS)): assert C.sha(os.path.join(p, 'SHA256SUMS.txt')) == s, p + ' must stay frozen'
CK = C.jl(os.path.join(W, 'check-guidance.json')); assert CK['passed'] == CK['total'] == 6 and CK['tag'] == TAG; RT = C.jl(os.path.join(W, 'route-check.json')); assert not RT['issues']
REP = C.jl(os.path.join(W, 'build-report.json')); REN = C.jl(os.path.join(W, 'render.json')); IDN = {'schema': 'w06-guidance-identity/1', 'rule': 'every node of the source FBX tree compared with the variant; only the four UV0 / tangent arrays may differ', 'pieces': {}}
a = K.read(C.SRC); pa = dict(K.walk(a['top'])); h = lambda n: hashlib.sha256(repr(n.props).encode()).hexdigest()[:16]
for sid, v in REP['pieces'].items():
    b = K.read(os.path.join(W, 'fbx', v['variant'] + '.fbx')); pb = dict(K.walk(b['top'])); assert list(pa) == list(pb)
    nodes = [{'node': p, 'same': pa[p].props == pb[p].props} | ({} if pa[p].props == pb[p].props else {'sourceHash': h(pa[p]), 'variantHash': h(pb[p])}) for p in pa]
    IDN['pieces'][v['variant']] = {'row': sid, 'source': v['source'], 'sourceSha256': v['sourceSha256'], 'sha256': v['sha256'], 'nodes': len(nodes), 'changed': [n['node'] for n in nodes if not n['same']], 'list': nodes}
    assert sorted(x.rsplit('/', 1)[1] for x in IDN['pieces'][v['variant']]['changed']) == ['Binormals[0]', 'Tangents[0]', 'UVIndex[0]', 'UV[0]']
C.jd(IDN, os.path.join(W, 'identity.json'))
files = {'fbx/%s.fbx' % v['variant']: os.path.join(W, 'fbx', v['variant'] + '.fbx') for v in REP['pieces'].values()}
files |= {'textures/' + f: os.path.join(W, 'textures', f) for f in ('T_W06I_Signs_BC.png', 'W06I_signs.svg', 'textures.json')}
files |= {'data/' + f: os.path.join(W, f) for f in ('bindings.json', 'rollback.json', 'memory.json', 'identity.json', 'check-guidance.json', 'build-report.json', 'render.json', 'route-check.json')}
files |= {v['file']: os.path.join(W, *v['file'].split('/')) for v in REN['views']}; assert len(REN['views']) == 8
SRCF = ['g0_common.py', 'g0_tex.py', 'g0_build.py', 'g0_render.py', 'g0_check.py', 'g0_route.py', 'g0_package.py', 'k6_fbxio.py', 'fbx_raw.py', 'w6_freeze.py', 'README-guidance-p0.md']; files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
man = {'package': 'ART-WORLD-06-industrial-port-v1/candidate-guidance-p0', 'task': 'MAIN500 main: industrial-port private sign variants for interior/021 (泊位, faces the hall) and /022 (交易, faces the entrance), UV0 + tangent + private material only; backup: read-only airlock doors / return-to-berth route check -> no issue, no resource',
       'contract': {'path': C.rel(C.CONTRACT), 'sha256': C.CONTRACT_SHA}, 'dispatch': TOP, 'attempt': '%s (1 of 2 used)' % TAG, 'checks': '%d/%d' % (CK['passed'], CK['total']),
       'source': {'path': C.rel(C.SRC), 'sha256': C.SRC_SHA}, 'outputs': {v['variant']: v['sha256'] for v in REP['pieces'].values()}, 'texture': C.jl(os.path.join(W, 'textures', 'textures.json'))['T_W06I_Signs_BC']['sha256'],
       'worldAtlasReuse': 'not possible: the WORLD-05 candidate-material-p1 T_W05_SignAtlas rows are 回船 / 服务 / 补给 (no 泊位 / 交易), it is not installed, and it selects rows by a per-instance V offset that M_C03_Exterior has no parameter for',
       'frozenInputs': {'candidate-exterior-p0': C.IND_SUMS, 'candidate-counter-material-p0': C.CTR_SUMS, 'candidate-hall-material-p0': C.HALL_SUMS}, 'cpuPairs': '2 pairs x (720p + 1080p)', 'route': RT['verdict'],
       'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-guidance-p0.md')); print('G0_PACKAGE_OK', n, 'files SHA256SUMS', s)
