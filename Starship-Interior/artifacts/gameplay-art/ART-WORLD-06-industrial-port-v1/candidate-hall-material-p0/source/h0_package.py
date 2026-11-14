# ART-WORLD-06 candidate-hall-material-p0 (Claude, MAIN498): node-by-node identity + packaging. Usage: python h0_package.py <work dir> <tag>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import h0_common as C, k6_fbxio as K, w6_freeze as F
W, TAG = sys.argv[1], sys.argv[2]; PKG = os.path.join(C.W6, 'candidate-hall-material-p0')
TOP = F.guard_top(C.LAB, ('## MAIN498',))      # read 2026-11-13: MAIN498 hall floor / wall sample + read-only signage check (contract hall-main498)
CON = C.jl(C.CONTRACT); assert C.sha(C.CONTRACT) == C.CONTRACT_SHA, 'contract changed: read it again'
for p, s in ((C.IND, C.IND_SUMS), (C.CTR, C.CTR_SUMS)): assert C.sha(os.path.join(p, 'SHA256SUMS.txt')) == s, p + ' must stay frozen'
CK = C.jl(os.path.join(W, 'check-hall.json')); assert CK['passed'] == CK['total'] == 6 and CK['tag'] == TAG; SG = C.jl(os.path.join(W, 'signage-check.json')); assert SG['verdict'] == '无需修改'
REP = C.jl(os.path.join(W, 'build-report.json')); IDN = {'schema': 'w06-hall-identity/1', 'rule': 'every node of the source FBX tree compared with the variant (property values); only the four UV0 / tangent arrays may differ', 'pieces': {}}
for name, v in REP['pieces'].items():
    a = K.read(C.SRC[name][0]); b = K.read(os.path.join(W, 'fbx', v['variant'] + '.fbx')); pa = dict(K.walk(a['top'])); pb = dict(K.walk(b['top'])); assert list(pa) == list(pb)
    h = lambda n: hashlib.sha256(repr(n.props).encode()).hexdigest()[:16]
    nodes = [{'node': p, 'same': pa[p].props == pb[p].props} | ({} if pa[p].props == pb[p].props else {'sourceHash': h(pa[p]), 'variantHash': h(pb[p])}) for p in pa]
    IDN['pieces'][v['variant']] = {'source': v['source'], 'sourceSha256': v['sourceSha256'], 'sha256': v['sha256'], 'nodes': len(nodes), 'changed': [n['node'] for n in nodes if not n['same']], 'list': nodes}
    assert sorted(x.rsplit('/', 1)[1] for x in IDN['pieces'][v['variant']]['changed']) == ['Binormals[0]', 'Tangents[0]', 'UVIndex[0]', 'UV[0]']
C.jd(IDN, os.path.join(W, 'identity.json'))
files = {'fbx/%s.fbx' % v['variant']: os.path.join(W, 'fbx', v['variant'] + '.fbx') for v in REP['pieces'].values()}
files |= {'textures/' + f: os.path.join(W, 'textures', f) for f in ('T_W06I_Hall_BC.png', 'T_W06I_Hall_ORM.png', 'textures.json')}
files |= {'data/' + f: os.path.join(W, f) for f in ('bindings.json', 'rollback.json', 'memory.json', 'identity.json', 'check-hall.json', 'build-report.json', 'render.json', 'signage-check.json')}
files |= {'views/W06H_%s_%s_%s_CPU.png' % (c, m, TAG): os.path.join(W, 'views', 'W06H_%s_%s_%s_CPU.png' % (c, m, TAG)) for c in ('entry', 'counter') for m in ('before', 'after')}
SRCF = ['h0_common.py', 'h0_tex.py', 'h0_build.py', 'h0_render.py', 'h0_check.py', 'h0_signs.py', 'h0_package.py', 'k6_fbxio.py', 'fbx_raw.py', 'w6_freeze.py', 'README-hall-material-p0.md']; files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
man = {'package': 'ART-WORLD-06-industrial-port-v1/candidate-hall-material-p0', 'task': 'MAIN498 main: industrial hall floor (interior/001) and hall walls (interior/006) private material sample, UV0 + tangent only; backup: read-only signage check (interior/021, /022, closed supply window) -> 无需修改',
       'contract': {'path': C.rel(C.CONTRACT), 'sha256': C.CONTRACT_SHA}, 'dispatch': TOP, 'attempt': '%s (1 of 2 used)' % TAG, 'checks': '%d/%d' % (CK['passed'], CK['total']),
       'sources': {v['variant']: {'path': v['source'], 'sha256': v['sourceSha256']} for v in REP['pieces'].values()}, 'outputs': {v['variant']: v['sha256'] for v in REP['pieces'].values()},
       'textures': {k: v['sha256'] for k, v in C.jl(os.path.join(W, 'textures', 'textures.json')).items() if k.startswith('T_')}, 'newTextureSets': 1, 'newInstances': 2, 'reusedInstances': ['MI_W06_Industrial_Frame'],
       'frozenInputs': {'candidate-exterior-p0': C.IND_SUMS, 'candidate-counter-material-p0': C.CTR_SUMS}, 'cpuPairs': 2, 'signage': SG['verdict'], 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-hall-material-p0.md')); print('H0_PACKAGE_OK', n, 'files SHA256SUMS', s)
