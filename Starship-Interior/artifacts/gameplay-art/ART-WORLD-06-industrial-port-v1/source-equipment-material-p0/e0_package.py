# ART-WORLD-06 candidate-equipment-material-p0 (Claude, MAIN503): node-by-node identity + packaging. Usage: python e0_package.py <work dir> <tag>
import sys, os, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import e0_common as C, k6_fbxio as K, w6_freeze as F
W, TAG = sys.argv[1], sys.argv[2]; PKG = os.path.join(C.W6, 'candidate-equipment-material-p0')
TOP = F.guard_top(C.LAB, ('## MAIN503',))      # read 2026-11-13: MAIN503 rack / cabinet LOD0-2 private UV0 material sample + read-only cross-LOD ownership (contract equipment-main503)
C.contract()
for p, s in ((C.IND, C.IND_SUMS), (C.CTR, C.CTR_SUMS)): assert C.sha(os.path.join(p, 'SHA256SUMS.txt')) == s, p + ' must stay frozen'
assert C.sha(os.path.join(C.PR, 'SHA256SUMS.txt')).startswith(C.PR_SUMS)
CK = C.jl(os.path.join(W, 'check-equipment.json')); assert CK['passed'] == CK['total'] == 5 and CK['tag'] == TAG
REP = C.jl(os.path.join(W, 'build-report.json')); REN = C.jl(os.path.join(W, 'render.json')); IDN = {'schema': 'w06-equipment-identity/1', 'rule': 'every node of each props-p0 LOD file compared with its variant; only the UV0 layer and its tangent / binormal layer may differ', 'pieces': {}}
h = lambda n: hashlib.sha256(repr(n.props).encode()).hexdigest()[:16]
for k, v in REP['pieces'].items():
    a = K.read(os.path.join(C.GAME, *v['source'].split('/'))); b = K.read(os.path.join(W, 'fbx', v['variant'] + '.fbx')); pa = dict(K.walk(a['top'])); pb = dict(K.walk(b['top'])); assert list(pa) == list(pb)
    nodes = [{'node': p, 'same': pa[p].props == pb[p].props} | ({} if pa[p].props == pb[p].props else {'sourceHash': h(pa[p]), 'variantHash': h(pb[p])}) for p in pa]
    IDN['pieces'][v['variant']] = {'row': v['row'], 'lod': v['lod'], 'source': v['source'], 'sourceSha256': v['sourceSha256'], 'sha256': v['sha256'], 'nodes': len(nodes), 'changed': [n['node'] for n in nodes if not n['same']], 'list': nodes}
    assert sorted(x.split('Geometry[0]/', 1)[1] for x in IDN['pieces'][v['variant']]['changed']) == sorted(C.WANT)
C.jd(IDN, os.path.join(W, 'identity.json'))
files = {'fbx/%s.fbx' % v['variant']: os.path.join(W, 'fbx', v['variant'] + '.fbx') for v in REP['pieces'].values()}; assert len(files) == 6
files |= {'data/' + f: os.path.join(W, f) for f in ('bindings.json', 'rollback.json', 'memory.json', 'identity.json', 'check-equipment.json', 'build-report.json', 'render.json', 'lod-ownership.json')}
files |= {v['file']: os.path.join(W, *v['file'].split('/')) for v in REN['views']}; assert len(REN['views']) == 4
SRCF = ['e0_common.py', 'e0_build.py', 'e0_render.py', 'e0_check.py', 'e0_package.py', 'k6_fbxio.py', 'fbx_raw.py', 'w6_freeze.py', 'README-equipment-material-p0.md']; files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
man = {'package': 'ART-WORLD-06-industrial-port-v1/candidate-equipment-material-p0', 'task': 'MAIN503 main: parts rack (p03) and power cabinet (p04) LOD0-2, private UV0 + tangent + slot binding on the frozen industrial atlas; backup: read-only cross-LOD material ownership',
       'contract': {'path': C.rel(C.CONTRACT), 'sha256': C.CONTRACT_SHA}, 'dispatch': TOP, 'attempt': '%s (1 of 2 used)' % TAG, 'checks': '%d/%d' % (CK['passed'], CK['total']),
       'sources': {v['variant']: {'path': v['source'], 'sha256': v['sourceSha256']} for v in REP['pieces'].values()}, 'outputs': {v['variant']: v['sha256'] for v in REP['pieces'].values()},
       'newTextures': 0, 'newInstances': 0, 'frozenInputs': {'props-p0': C.sha(os.path.join(C.PR, 'SHA256SUMS.txt')), 'candidate-exterior-p0': C.IND_SUMS, 'candidate-counter-material-p0': C.CTR_SUMS},
       'metricNote': 'the first written criterion (absolute luminance gap) failed; the passing contrast-ratio criterion was set after seeing the data (README)', 'cpuPairs': 2, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-equipment-material-p0.md')); print('E0_PACKAGE_OK', n, 'files SHA256SUMS', s)
