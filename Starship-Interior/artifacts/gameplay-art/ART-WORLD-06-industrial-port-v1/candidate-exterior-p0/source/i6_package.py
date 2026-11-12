# ART-WORLD-06 candidate-exterior-p0 (Claude, MAIN495 item 1): packaging. Usage: python i6_package.py <work dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import i6_common as C, w6_freeze as F
W = sys.argv[1]; PKG = os.path.join(C.W6, 'candidate-exterior-p0'); TAG = 'attempt-1'
TOP = F.guard_top(C.LAB, ('## MAIN494', '## MAIN495'))       # read 2026-11-12: ArtRequests top is MAIN494 (Codex paused); MAIN495 is the user's message in chat
CK = C.jl(os.path.join(W, 'check-i6.json')); assert CK['passed'] == CK['total'] == 9 and CK['attempt'] == TAG
VAR = ['SM_W06_Industrial_' + p.split('_')[-1] for p in C.PIECES]; VIEWS = ['W06I_%s_%s_%s_CPU.png' % (c, s, TAG) for c in ('approach', 'berth') for s in ('before', 'after')]
files = {'fbx/%s.fbx' % v: os.path.join(W, 'fbx', v + '.fbx') for v in VAR}
files |= {'textures/' + t: os.path.join(W, 'textures', t) for t in ('T_W06_Industrial_BC.png', 'T_W06_Industrial_N.png', 'T_W06_Industrial_ORM.png')}
files |= {'data/' + f: os.path.join(W, f) for f in ('bindings.json', 'rollback.json', 'memory.json', 'uv-report.json', 'tex-report.json', 'fbx-report.json')}
files['data/render.json'] = os.path.join(W, 'render-final.json'); files['reports/check-exterior-p0.json'] = os.path.join(W, 'check-i6.json'); files['blend/W06_industrial_uv.blend'] = os.path.join(W, 'W06_industrial_uv.blend')
files |= {'views/' + v: os.path.join(W, 'views', v) for v in VIEWS}
SRCF = ['i6_common.py', 'i6_uv.py', 'i6_tex.py', 'i6_fbx.py', 'i6_render.py', 'i6_check.py', 'i6_package.py', 'w6_freeze.py', 'k6_fbxio.py', 'fbx_raw.py', 'README-exterior-p0.md']
files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
FR = C.jl(os.path.join(W, 'fbx-report.json')); ST = [c for c in CK['checks'] if c['check'].startswith('two CPU groups')][0]['detail']
man = {'package': 'ART-WORLD-06-industrial-port-v1/candidate-exterior-p0', 'task': 'MAIN495 item 1: industrial-port private variants of six hub modules (UV0 + private binding only)', 'dispatch': {'source': 'user message MAIN495 (chat)', 'artRequestsTop': TOP},
       'variants': {v['variant']: {'sha256': v['sha256'], 'source': v['source'], 'sourceSha256': v['sourceSha256'], 'changedProperties': [p.rsplit('/', 1)[1] for p in v['changedProperties']]} for v in FR.values()},
       'privateInstances': ['MI_W06_Industrial_Hull', 'MI_W06_Industrial_Frame'], 'parent': C.PARENT, 'textures': 3, 'textureSize': 2048, 'checks': '%d/%d' % (CK['passed'], CK['total']),
       'attempts': {'approach': 1, 'berth': 1, 'limitPerGroup': 2}, 'views': ST, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-exterior-p0.md')); print('I6_PACKAGE_OK', n, 'files SHA256SUMS', s)
