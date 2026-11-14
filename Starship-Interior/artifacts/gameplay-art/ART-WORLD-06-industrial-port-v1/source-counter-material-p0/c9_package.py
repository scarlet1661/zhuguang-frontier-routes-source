# ART-WORLD-06 candidate-counter-material-p0 (Claude, MAIN497 main): packaging. Usage: python c9_package.py <work dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import c9_common as C, w6_freeze as F
W = sys.argv[1]; TAG = 'attempt-1'; PKG = os.path.join(C.W6, 'candidate-counter-material-p0')
TOP = F.guard_top(C.LAB, ('## MAIN496', '## MAIN497'))     # read 2026-11-13: ArtRequests top still MAIN496; MAIN497 is the user's chat message (no contract file yet)
FROZEN = {'candidate-exterior-p0': C.IND_SUMS, 'interior-proposal-p0': '3ed4b9d6dbf0117535985b573a45175375eb021979c9f374e097bfd28ebf9c8b', 'candidate-window-p1': 'fd60d6d5f2eccfe4776511c43fa056443587bc6d08334a8c85d14ed14686f370'}
for k, v in FROZEN.items(): assert C.sha(os.path.join(C.W6, k, 'SHA256SUMS.txt')) == v, k + ' must stay frozen'
CK = C.jl(os.path.join(W, 'check-counter.json')); assert CK['passed'] == CK['total'] == 4 and CK['tag'] == TAG; REP = C.jl(os.path.join(W, 'build-report.json'))
files = {'fbx/%s.fbx' % v: os.path.join(W, 'fbx', v + '.fbx') for v in C.VARIANT.values()}
files |= {'data/' + f: os.path.join(W, f) for f in ('bindings.json', 'rollback.json', 'memory.json', 'build-report.json', 'render.json')}; files['reports/check-counter.json'] = os.path.join(W, 'check-counter.json')
files |= {'views/' + v: os.path.join(W, 'views', v) for v in ('W06C_counter_before_%s_CPU.png' % TAG, 'W06C_counter_after_%s_CPU.png' % TAG)}
SRCF = ['c9_common.py', 'c9_build.py', 'c9_render.py', 'c9_check.py', 'c9_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'README-counter-material-p0.md']; files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
man = {'package': 'ART-WORLD-06-industrial-port-v1/candidate-counter-material-p0', 'task': 'MAIN497 main: industrial trade counter + backboard private material candidate (UV0 + tangent frame only, frozen atlas reused)', 'dispatch': {'source': 'user message MAIN497 (chat)', 'artRequestsTop': TOP},
       'pieces': {v['variant']: {'sha256': v['sha256'], 'source': v['source'], 'sourceSha256': v['sourceSha256']} for v in REP['pieces'].values()}, 'newTextures': 0, 'newInstances': 0, 'checks': '%d/%d' % (CK['passed'], CK['total']),
       'attempts': {'used': 1, 'limit': 2}, 'frozenChecked': FROZEN, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-counter-material-p0.md')); print('C9_PACKAGE_OK', n, 'files SHA256SUMS', s)
