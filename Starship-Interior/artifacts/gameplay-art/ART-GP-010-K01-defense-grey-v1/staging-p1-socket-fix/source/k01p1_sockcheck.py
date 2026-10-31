# ART-GP-010-P1-A socket-fix checker (Claude): read only, CPU, numpy + the raw FBX reader; exit 1 on any failure, 2 when the report path is
# refused. Recomputes from the fixed SM_K01Def_barrels_LOD0.fbx, the frozen staging-p1-material and the recorded native measurement:
#   files; reuse of every other P1 file by path + SHA; mesh content identical to the frozen file (only the two socket rotations differ);
#   sockets at (180, -/+9.5, 0) with file Lcl Rotation (0, 0, +-180); the calibrated native model reproduces the measurement on the frozen
#   file and predicts +X / Z-up for the fixed one; the rebuild-equivalence record; negative self-tests and mutated packages; frozen packages;
#   flags and report modes.
# Report policy: a frozen package or --package prints to stdout only; --report must resolve outside the package and every frozen package.
# Usage: python k01p1_sockcheck.py <work or package dir> <游戏 root> [--package] [--report <file>]
import sys, os, json, hashlib, copy, glob
sys.dont_write_bytecode = True
KIT, ROOT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
PACKAGE = '--package' in sys.argv
REPORT = sys.argv[sys.argv.index('--report') + 1] if '--report' in sys.argv else None
FROZEN = os.path.isfile(os.path.join(KIT, 'SHA256SUMS.txt'))


def inside_dir(path, base):
    path, base = os.path.normcase(os.path.realpath(path)), os.path.normcase(os.path.realpath(base))
    return path == base or path.startswith(base.rstrip('\\/') + os.sep)


def frozen_ancestor(path):
    d = os.path.dirname(os.path.realpath(path))
    while True:
        if os.path.isfile(os.path.join(d, 'SHA256SUMS.txt')):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            return None
        d = nd


if REPORT and (inside_dir(REPORT, KIT) or frozen_ancestor(REPORT)):
    print('REPORT REFUSED: %s resolves inside %s' % (REPORT, KIT if inside_dir(REPORT, KIT) else frozen_ancestor(REPORT)))
    sys.exit(2)
SRC = os.path.join(KIT, 'source') if os.path.isdir(os.path.join(KIT, 'source')) else os.path.join(os.path.dirname(KIT), 'source-p1-socket-fix')
sys.path.insert(0, SRC)
import numpy as np
import k01d_design as D, k01p1_fbxcanon as C
GA = 'Starship-Interior/artifacts/gameplay-art/'
K01 = GA + 'ART-GP-010-K01-defense-grey-v1/'
P1 = K01 + 'staging-p1-material'; P1_SUMS = 'a2cc108c8a128e1f3e8da49b697afc2a68566614a1b8f6dbaa163e551df3a3da'
FIXED_REL = 'fbx/SM_K01Def_barrels_LOD0.fbx'
FROZEN_PKGS = [K01 + p for p in ('staging-p0', 'staging-p0-collision-fix', 'staging-p1-material')] + \
              [GA + p for p in ('ART-GP-007-interceptor-grey-v1/staging-p1', 'ART-FUT-TRANSIT-01-concept-r4/staging', 'ART-GP-006-ROBOT-engineer-v1/staging-p1',
                                'ART-UI-04-encounter-guidance-v1/staging-p1', 'ART-UI-04-encounter-guidance-v1/staging-p1-fix', 'ART-UI-04-encounter-guidance-v1/staging-p1-fix2')]
P1D = os.path.join(ROOT, P1); RES = []


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]), flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def J(*p):
    return json.load(open(os.path.join(*p), encoding='utf-8'))


NEW = os.path.join(KIT, FIXED_REL); OLD = os.path.join(P1D, FIXED_REL)
SF = J(KIT, 'data', 'socket-fix.json')

# 1 files: one FBX (the fixed barrels LOD0), no blend, the record, reuse list, sources
need = [FIXED_REL, 'data/socket-fix.json', 'reports/rebuild-equivalence.json']
if FROZEN or PACKAGE:
    need += ['README.md', 'reuse.json', 'manifest.json', 'reports/check-modes.json'] + ['source/' + f for f in (
        'k01p1_socketfix.py', 'k01p1_fbxcanon.py', 'k01p1_socketfix_data.py', 'k01p1_rebuild_equiv.py', 'k01p1_sockcheck.py', 'k01p1_build.py', 'k01p1_check.py',
        'k01d_design.py', 'k01d_fbx.py', 'package_socketfix.py')]
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
extra = [os.path.relpath(f, KIT).replace('\\', '/') for f in glob.glob(os.path.join(KIT, '**', '*'), recursive=True)
         if f.lower().endswith(('.fbx', '.blend', '.uasset')) and os.path.relpath(f, KIT).replace('\\', '/') != FIXED_REL]
check('filesOnlySocketFix', not mis and not extra, missing=mis, unexpectedAssets=extra)

# 2 reuse: every other P1 file by path + SHA, the frozen P1 itself intact
bad = [] if sha(os.path.join(P1D, 'SHA256SUMS.txt')) == P1_SUMS else ['staging-p1-material SHA256SUMS']
if FROZEN or PACKAGE:
    ru = J(KIT, 'reuse.json')
    listed = {l[66:]: l[:64] for l in open(os.path.join(P1D, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if l.strip()}
    want = {f for f in listed if f not in (FIXED_REL, 'manifest.json', 'FILELIST.txt')}
    got = {f['path'][len(P1) + 1:]: f['sha256'] for f in ru['files']}
    bad += [] if set(got) == want else ['reuse list != P1 files minus the fixed FBX']
    bad += [f for f, h in got.items() if listed.get(f) != h or sha(os.path.join(P1D, f)) != h]
    bad += [] if ru['superseded'] == [{'path': P1 + '/' + FIXED_REL, 'sha256': listed[FIXED_REL]}] and ru['sha256sums'] == P1_SUMS else ['superseded entry']
bad += [] if SF['files']['frozen']['sha256'] == sha(OLD) and SF['files']['fixed']['sha256'] == sha(NEW) else ['socket-fix.json hashes']
check('reuseByPathAndSha', not bad, problems=bad[:6])


# 3 only the two socket rotations differ from the frozen file (mesh, normals, UVs, materials, node transforms, global settings identical)
def content_problems(old_canon, new_canon):
    d = C.diff(old_canon, new_canon)
    allowed = {'/objects/Model:SOCKET_muzzle_l/kids[1]/kids[len]', '/objects/Model:SOCKET_muzzle_r/kids[1]/kids[len]'}
    pr = [x for x in d if x not in allowed]
    for n in ('SOCKET_muzzle_l', 'SOCKET_muzzle_r'):                       # inside the socket property block only Lcl Rotation may be new
        a = {p['props'][0] for p in old_canon['objects']['Model:' + n]['kids'][1]['kids']}
        b = {p['props'][0] for p in new_canon['objects']['Model:' + n]['kids'][1]['kids']}
        if b - a != {'Lcl Rotation'} or a - b:
            pr.append('%s properties %s' % (n, sorted(b ^ a)))
    return pr


CO, CN = C.canon(OLD), C.canon(NEW)
p3 = content_problems(CO, CN)
check('onlySocketRotationChanged', not p3, problems=p3[:6])


# 4 sockets: position, file rotation, parent; predicted native +X / Z-up at the target position
def socket_problems(socks, meshrot):
    pr = []
    if sorted(socks) != ['SOCKET_muzzle_l', 'SOCKET_muzzle_r']:
        return ['sockets %s' % sorted(socks)]
    if meshrot is None or not np.allclose(meshrot[:2], 0, atol=1e-6) or abs(meshrot[2] - 180.0) > 1e-4:
        pr.append('mesh node rotation changed %s' % meshrot)
    for n, v in socks.items():
        p = D.muzzles()[n[len('SOCKET_'):]]; r = v['r'] or [0.0, 0.0, 0.0]
        if v['t'] is None or not np.allclose(v['t'], p, atol=1e-4) or not v['parentIsMesh'] or (v['s'] is not None and not np.allclose(v['s'], 1, atol=1e-9)):
            pr.append('%s placement %s' % (n, v))
        if not np.allclose(r[:2], 0, atol=1e-6) or abs(abs(r[2]) - 180.0) > 1e-4:
            pr.append('%s file rotation %s' % (n, r))
        nat = C.native_socket(meshrot, v['t'], v['r']); tgt = SF['target'][n]
        if not np.allclose(nat['positionCm'], tgt['positionCm'], atol=1e-4) or not np.allclose(nat['direction'], [1, 0, 0], atol=1e-6) or \
                not np.allclose(nat['up'], [0, 0, 1], atol=1e-6) or tgt['unrealName'] != n[len('SOCKET_'):]:
            pr.append('%s predicted native %s' % (n, nat))
    return pr


SN, MR = C.sockets(NEW)
p4 = socket_problems(SN, MR)
p4 += [] if SF['target'] == {'SOCKET_muzzle_l': {'unrealName': 'muzzle_l', 'positionCm': [180.0, -9.5, 0.0], 'direction': [1.0, 0.0, 0.0], 'up': [0.0, 0.0, 1.0]},
                             'SOCKET_muzzle_r': {'unrealName': 'muzzle_r', 'positionCm': [180.0, 9.5, 0.0], 'direction': [1.0, 0.0, 0.0], 'up': [0.0, 0.0, 1.0]}} else ['target']
check('socketsFaceLocalPlusX', not p4, problems=p4, fileSockets=SN)

# 5 the native model reproduces the recorded measurement on the frozen file
SO, MO = C.sockets(OLD); p5 = []
for n, m in SF['nativeFinding']['sockets'].items():
    nat = C.native_socket(MO, SO[n]['t'], SO[n]['r'])
    if not np.allclose(nat['positionCm'], m['positionCm'], atol=1e-4) or not np.allclose(nat['direction'], m['direction'], atol=1e-6):
        p5.append({'socket': n, 'model': nat, 'measured': m})
ev = os.path.join(ROOT, SF['nativeFinding']['evidence']['path'])
evNow = sha(ev) == SF['nativeFinding']['evidence']['sha256'] if os.path.isfile(ev) else None
check('modelReproducesNativeMeasurement', not p5 and np.allclose(SF['nativeFinding']['sockets']['SOCKET_muzzle_l']['direction'], [-1, 0, 0], atol=1e-6),
      problems=p5, evidenceUnchanged=evNow)

# 5b full parent chain: the predicted native sockets carried through site -> base -> yaw -> arm -> carrier -> barrels reproduce the frozen P1
#    oracle (data/interfaces-p1.json) within 0.01 cm and 0.01 deg (MAIN250 E250-01 limits)
ORC = J(P1D, 'data', 'interfaces-p1.json')['oracle']['cases']; SITES = J(ROOT, K01 + 'staging-p0', 'data', 'sites.json')


def chain_problems(socks, meshrot):
    pr = []; worst = [0.0, 0.0]
    for case in ORC:
        j = {'yaw': case['joints']['yawDeg'], 'arm': case['joints']['armDeg'], 'pitch': case['joints']['carrierPitchDeg']}
        Rb, tb = D.world(j)['barrels']; o = np.array(SITES[case['site']]['originUeCm'])
        for name, want in case['muzzles'].items():
            v = socks.get('SOCKET_' + name)
            if v is None:
                pr.append('%s missing' % name); continue
            nat = C.native_socket(meshrot, v['t'], v['r'])
            pos = o + C.MIRROR @ (Rb @ (C.MIRROR @ np.array(nat['positionCm'])) + tb); dr = C.MIRROR @ Rb @ C.MIRROR @ np.array(nat['direction'])
            a, b = dr / np.linalg.norm(dr), np.array(want['directionUE']) / np.linalg.norm(want['directionUE'])   # atan2: arccos loses ~0.04 deg near 1
            dp = float(np.abs(pos - want['positionCm']).max()); da = float(np.degrees(np.arctan2(np.linalg.norm(np.cross(a, b)), a @ b)))
            worst = [max(worst[0], dp), max(worst[1], da)]
            if dp > 0.01 or da > 0.01:
                pr.append('%s S %s aim %s %s: %.4f cm %.4f deg' % (case['site'], case['stowS'], case['heldAim'], name, dp, da))
    return pr, worst


p5b, w5b = chain_problems(SN, MR)
check('parentChainOracle', not p5b and len(ORC) >= 10, problems=p5b[:6], cases=len(ORC), worstPositionCm=round(w5b[0], 6), worstAngleDeg=round(w5b[1], 6),
      scope='CPU prediction; native full-hierarchy result pending (Codex)')

# 6 the updated build script reproduces the delivery (record), and the record points at these files
RE = J(KIT, 'reports', 'rebuild-equivalence.json')
p6 = [] if RE['allIdentical'] and len(RE['files']) == 18 and RE['fixedSha256'] == sha(NEW) and RE['frozenP1Sums'] == P1_SUMS else ['rebuild-equivalence']
p6 += [n for n, r in RE['files'].items() if r['comparedWith'] == 'frozen P1' and r['referenceSha256'] != sha(os.path.join(P1D, 'fbx', n))]
check('rebuildEquivalence', not p6, problems=p6)

# 7 negative self-tests (in process) + mutated packages (package / frozen mode)
NEG = {}
NEG['frozenFileFacesMinusX'] = bool(socket_problems(SO, MO))
s2 = copy.deepcopy(SN); s2['SOCKET_muzzle_l']['r'] = [0.0, 0.0, 90.0]; NEG['quarterTurn'] = bool(socket_problems(s2, MR))
s3 = copy.deepcopy(SN); s3['SOCKET_muzzle_r']['t'] = [180.0, -9.5, 0.5]; NEG['socketMoved'] = bool(socket_problems(s3, MR))
NEG['meshTurnedToCompensate'] = bool(socket_problems(SO, [0.0, 0.0, 0.0]))
NEG['frozenFileFailsParentChain'] = bool(chain_problems(SO, MO)[0])
c2 = copy.deepcopy(CN); g = [k for k in c2['objects'] if k.startswith('Geometry:')][0]
vk = [k for k in c2['objects'][g]['kids'] if k['name'] == 'Vertices'][0]; vk['props'][0][0] += 0.01; NEG['vertexMoved'] = bool(content_problems(CO, c2))
c3 = copy.deepcopy(CN); m3 = c3['objects']['Model:SM_K01Def_barrels_LOD0']['kids'][1]['kids']
for p in m3:
    if p['props'][0] == 'Lcl Rotation':                                  # props: name, type, label, flags, x, y, z
        p['props'][6] = 0.0
NEG['meshNodeRotationChanged'] = bool(content_problems(CO, c3))
mx = J(KIT, 'reports', 'check-modes.json').get('negativeExits', {}) if (FROZEN or PACKAGE) else {}
NEG['mutatedPackagesExitNonZero'] = (not (FROZEN or PACKAGE)) or (len(mx) >= 2 and all(v.get('exit') == 1 for v in mx.values()))
check('negativeSelfTests', all(NEG.values()), caught=NEG, mutatedPackages=mx)

# 8 frozen packages untouched
fz = []
for p in FROZEN_PKGS:
    d = os.path.join(ROOT, p); lines = [l for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()]
    b = [l[66:] for l in lines if sha(os.path.join(d, l[66:].strip().lstrip('*'))) != l[:64]]
    if b:
        fz.append([p, b[:3]])
check('frozenPackagesUntouched', not fz, problems=fz)

# 9 flags and checker modes
fl = []; cmf = []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = J(KIT, 'manifest.json')
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed', 'finalGameplayDimensions') if m.get(k) is not False] + [k for k in ('prototypeOnly', 'cpuOnly') if m.get(k) is not True]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cmf = [k for k, v in J(KIT, 'reports', 'check-modes.json')['modes'].items() if not v['ok']]
check('flagsAndModes', not fl and not cmf, flags=fl, checkerModesFailed=cmf)

out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'frozen' if FROZEN else 'package' if PACKAGE else 'work',
       'scope': 'CPU only (raw FBX reader + a native socket model calibrated on the Codex Turret250 measurement); no native re-import, no GPU', 'checks': RES}
if REPORT:
    os.makedirs(os.path.dirname(os.path.abspath(REPORT)), exist_ok=True)
    json.dump(out, open(REPORT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str); print('report written outside the package:', REPORT)
elif FROZEN or PACKAGE:
    print('frozen / package mode: stdout only (use --report <file outside the package>)')
else:
    os.makedirs(os.path.join(KIT, 'reports'), exist_ok=True)
    json.dump(out, open(os.path.join(KIT, 'reports', 'check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print('%d/%d checks passed' % (out['passed'], out['total']))
sys.exit(0 if out['pass'] else 1)
