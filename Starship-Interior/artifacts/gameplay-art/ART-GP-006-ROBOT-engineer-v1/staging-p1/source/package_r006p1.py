# ART-GP-006-ROBOT P1 (Claude, MAIN236): assemble staging-p1 (three LOD FBX, diagnostic clip FBX, texture set, interface / evidence reports,
# six CPU boards, editable source) from work-p1/ and source-p1/. As for the earlier packages: (1) checker report modes on an independent synthetic
# package with SHA-256 of every file before and after; (2) the package check with its report written outside and copied in; (3) manifest.json,
# FILELIST.txt and SHA256SUMS.txt; then rename and re-verify. Frozen packages and the game sources are only read.
# Usage: python package_r006p1.py <kit dir> <游戏 root> <scratch dir outside every package>
import sys, os, json, shutil, hashlib, glob, subprocess, platform
import numpy, PIL
sys.dont_write_bytecode = True
KIT, ROOT, SCR = sys.argv[1:4]
S = os.path.join(KIT, 'staging-p1'); T = S + '.partial'; W = os.path.join(KIT, 'work-p1'); SRC = os.path.join(KIT, 'source-p1')
ART = os.path.join(ROOT, 'Starship-Interior', 'artifacts')
GA = 'gameplay-art/'
FROZEN = {'ROBOT-P0': GA + 'ART-GP-006-ROBOT-engineer-v1/staging-p0', 'ROBOT-P0-fold': GA + 'ART-GP-006-ROBOT-engineer-v1/staging-p0-fold',
          'FLIGHT-P1': GA + 'ART-FLIGHT-01-flight-visuals-v1/staging-p1', 'FLIGHT-P1-notes': GA + 'ART-FLIGHT-01-flight-visuals-v1/staging-p1-notes',
          'engineer r3': GA + 'ART-GP-006-NPC-engineer-v1/staging-p1-r3', 'GP007-P2': GA + 'ART-GP-007-interceptor-visual-v1/staging-p2',
          'GP008-P1': GA + 'ART-GP-008-combat-feedback-v1/staging-p1', 'DETAIL03-P4': GA + 'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/staging-p4',
          'UI-01-B3': GA + 'ART-UI-01-interface-rebuild-v1/staging-b3', 'UI-02-P2': GA + 'ART-UI-02-repair-crew-v1/staging-p2',
          'UI-03-P0': GA + 'ART-UI-03-flight-guidance-proposal/staging-p0', 'UI-03-P1': GA + 'ART-UI-03-flight-guidance-v1/staging-p1',
          'TRANSIT-01-r2': GA + 'ART-FUT-TRANSIT-01-concept-r2/staging'}
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
SNAP = [RT + f for f in ('WayfarerEngineerPawn.cpp', 'WayfarerMechanisms.cpp', 'WayfarerGameplay.cpp', 'WayfarerRepair.cpp', 'WayfarerCharacter.cpp')]
REQUEST = 'Starship-Unreal-Lab/Docs/ArtRequests.md'; CONTRACT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-006-ROBOT-fold-main236.json'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def tree(d):
    return {os.path.relpath(p, d).replace('\\', '/'): sha(p) for p in glob.glob(os.path.join(d, '**', '*'), recursive=True) if os.path.isfile(p)}


def frozen_state():
    out = {}
    for k, rel in FROZEN.items():
        d = os.path.join(ART, rel)
        lines = [l for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()]
        bad = [l for l in lines if sha(os.path.join(d, l[66:])) != l[:64]]
        out[k] = {'SHA256SUMS': sha(os.path.join(d, 'SHA256SUMS.txt')), 'entries': len(lines), 'mismatches': len(bad)}
    return out


def run_check(kit, *extra):
    r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(kit, 'source', 'r006p1_check.py'), kit, ROOT] + list(extra), capture_output=True, text=True,
                       encoding='utf-8', env=dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1'))
    return r.returncode, r.stdout + r.stderr


if os.path.exists(S):
    sys.exit('staging-p1 exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-p1.partial exists from an earlier failed run; inspect and remove it first')
if any(os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(os.path.join(ART, rel)))) for rel in FROZEN.values()) or \
        os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(KIT))):
    sys.exit('scratch dir must be outside the kit and every frozen package')
before = frozen_state()
META = json.load(open(os.path.join(W, 'meta.json'), encoding='utf-8')); TS = json.load(open(os.path.join(W, 'texture-stats.json'), encoding='utf-8'))
shutil.copytree(os.path.join(W, 'fbx'), os.path.join(T, 'fbx')); shutil.copytree(os.path.join(W, 'textures'), os.path.join(T, 'textures'))
shutil.copytree(os.path.join(W, 'previews'), os.path.join(T, 'previews'))
os.makedirs(os.path.join(T, 'reports', 'logs')); os.makedirs(os.path.join(T, 'source'))
for f in ('envelope.json', 'capsule.json', 'joints.json', 'rig.json', 'rig-signed.json', 'motion-check.json', 'motion.json', 'materials.json'):
    shutil.copy2(os.path.join(W, 'reports', f), os.path.join(T, 'reports', f))
shutil.copy2(os.path.join(W, 'texture-stats.json'), os.path.join(T, 'reports', 'texture-stats.json'))
dump = lambda obj, rel: json.dump(obj, open(os.path.join(T, rel), 'w', encoding='utf-8'), ensure_ascii=False, indent=None if rel.endswith('samples.json') else 1)
dump({'size': META['textureSize'], 'paddingPx': META['paddingPx'], 'texelPerCm': META['texelPerCm'], 'islands': META['islands'], 'palette': TS['palette'],
      'convention': 'rect = (x0, y0, w, h, turned) in px with Y up (Blender UV v up); island-local (s, t) in cm: s right, t up seen from outside'}, 'reports/uv.json')
dump({k: META[k] for k in ('lods', 'parts', 'states', 'A', 'fold', 'zones', 'materials', 'paints', 'fps', 'speedRefCmS')}, 'reports/parts.json')
dump(META['motion'], 'reports/motion-samples.json')
cal = numpy.load(os.path.join(W, 'normal-calibration.npz'))
bl, gd = cal['blender_opengl'], cal['generator_directx']
dump({'note': 'Blender tangent-space normal bake (OpenGL) of a 3 cm dome on a 10 cm plane next to p1_tex.height_to_normal_dx of the same height field; '
              'R must correlate positively and G negatively (DirectX green)', 'size': int(bl.shape[0]),
      'corrR': round(float(numpy.corrcoef(bl[..., 0].ravel(), gd[..., 0].ravel())[0, 1]), 5), 'corrG': round(float(numpy.corrcoef(bl[..., 1].ravel(), gd[..., 1].ravel())[0, 1]), 5),
      'blender_opengl': numpy.round(bl.astype(float), 5).tolist(), 'generator_directx': numpy.round(gd.astype(float), 5).tolist()}, 'reports/normal-calibration.json')
shutil.copy2(os.path.join(W, 'Robot_P1_source.blend'), os.path.join(T, 'source', 'Robot_P1_source.blend'))
for p in glob.glob(os.path.join(SRC, '*')):
    if p.endswith(('.py', '.json')):
        shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
shutil.copy2(os.path.join(SRC, 'README.md'), os.path.join(T, 'README.md'))
ENV = json.load(open(os.path.join(T, 'reports', 'envelope.json'), encoding='utf-8'))


def manifest(check=None, files=None):
    return {
        'id': 'ART-GP-006-ROBOT-P1', 'author': 'Claude', 'date': __import__('datetime').date.today().isoformat(),
        'request': 'ArtRequests MAIN236/237 (+ MAIN238: continue P1, runtime adapter only) + ART-GP-006-ROBOT-fold-main236.json productionP1 + user message 2026-10-30',
        'requestRef': {'path': REQUEST, 'sha256': sha(os.path.join(ROOT, REQUEST))}, 'contract': {'path': CONTRACT, 'sha256': sha(os.path.join(ROOT, CONTRACT))},
        'basePackages': {'staging-p0': 'a1ebf5f0b28471ede465f0b65a5443545daabe08061745cdae21674cfad00130',
                         'staging-p0-fold': 'a6933958ca69b810fdc9a2dd34736885a6a80db8aff2a108c21be6e6745cb74b', 'frozen': True},
        'corrections': {'E236-01': 'reports/rig.json axisUEPseudoVector (0, +1, 0) for wheel_fl / fr / bl / br, sensor_tilt, arm_upper / fore / tool; generator '
                                   '(r006p1_export.py pseudo_ue), evidence (r006p1_measure.py, rig-signed.json pseudoVectorPredictionErrCm), checker '
                                   'e236PseudoVectorAxes + negative test e236MinusY'},
        'lods': META['lods'], 'textureSet': {k: v['path'] for k, v in json.load(open(os.path.join(T, 'reports', 'materials.json'), encoding='utf-8'))['textures'].items()},
        'textureSize': META['textureSize'], 'materialSlots': ['M_RobotA_Shell', 'M_RobotA_Dark'], 'bones': 21, 'newBones': 0,
        'envelopes': {o: ENV['objects'][o]['states'] for o in ENV['objects']},
        'motion': {'fold': 'F 0..1 at 0.5 / s, MAIN236 mapping', 'wheels': 'angle = accumulated actual displacement / 12.1951 cm', 'rootMotion': False,
                   'clips': sorted(META['motion'])},
        'candidateOnly': True, 'replacesEngineer': False, 'unrealVerified': False, 'gpuVerified': False, 'installed': False, 'cpuOnly': True,
        'excluded': ['fingers', 'hand_r socket', 'repair contact animation', 'charging', 'cabinet / storage', 'collision / path / door / threshold / save changes',
                     'raising the robot to hide clipping'],
        'status': 'P1 production candidate for Codex acceptance; boards are Blender Cycles CPU renders and CPU measurements, not Unreal or GPU images; '
                  'the arm work pose is a mechanism candidate, not enabled by default',
        'sourceSnapshot': {p: sha(os.path.join(ROOT, p)) for p in SNAP if os.path.isfile(os.path.join(ROOT, p))},
        'reused': json.load(open(os.path.join(SRC, 'r006p1_reuse.json'), encoding='utf-8'))['files'], 'frozenPackagesChecked': before,
        'tools': {'python': platform.python_version(), 'numpy': numpy.__version__, 'pillow': PIL.__version__,
                  'blender': '5.2.2 LTS (background, factory settings, Cycles CPU)', 'unreal': None},
        'checks': check, 'files': files}


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
syn = os.path.join(SCR, 'r006p1-synthetic-package')
if os.path.exists(syn):
    shutil.rmtree(syn)
shutil.copytree(T, syn)
json.dump({'modes': {}}, open(os.path.join(syn, 'reports', 'check-modes.json'), 'w', encoding='utf-8'))
with open(os.path.join(syn, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n') as fh:
    for rel, h in sorted(tree(syn).items()):
        fh.write('%s  %s\n' % (h, rel))
modes = {}
t0 = tree(syn); code, log = run_check(syn); t1 = tree(syn)
modes['default'] = {'exit': code, 'unchanged': t0 == t1, 'stdoutOnly': 'stdout only' in log, 'ok': t0 == t1 and 'stdout only' in log and code in (0, 1)}
outside = os.path.join(SCR, 'r006p1-synthetic-report.json')
if os.path.exists(outside):
    os.remove(outside)
code, log = run_check(syn, '--report', outside); t2 = tree(syn)
modes['reportOutside'] = {'exit': code, 'unchanged': t1 == t2, 'written': os.path.isfile(outside), 'ok': t1 == t2 and os.path.isfile(outside) and code in (0, 1)}
inside_p = os.path.join(syn, 'reports', 'evil.json')
code, log = run_check(syn, '--report', inside_p); t3 = tree(syn)
modes['reportInsideRefused'] = {'exit': code, 'unchanged': t2 == t3, 'written': os.path.exists(inside_p), 'ok': code == 2 and t2 == t3 and not os.path.exists(inside_p)}
link = os.path.join(SCR, 'r006p1-link-into-package')
try:
    import _winapi
    if os.path.exists(link):
        os.rmdir(link)
    _winapi.CreateJunction(os.path.join(syn, 'reports'), link)
    code, log = run_check(syn, '--report', os.path.join(link, 'evil2.json')); t4 = tree(syn)
    modes['reportViaLinkRefused'] = {'exit': code, 'unchanged': t3 == t4, 'written': os.path.exists(os.path.join(syn, 'reports', 'evil2.json')),
                                     'ok': code == 2 and t3 == t4 and not os.path.exists(os.path.join(syn, 'reports', 'evil2.json'))}
    os.rmdir(link)
except Exception as ex:
    modes['reportViaLinkRefused'] = {'ok': False, 'error': repr(ex)}
json.dump({'note': 'r006p1_check.py report modes on an independent synthetic frozen package (a copy of this package before freezing, with its own SHA256SUMS.txt); '
                   'every file hashed before and after each call. The real frozen packages were not used.',
           'syntheticSha256Sums': sha(os.path.join(syn, 'SHA256SUMS.txt')), 'files': len(t0), 'modes': modes},
          open(os.path.join(T, 'reports', 'check-modes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
shutil.rmtree(syn)
if os.path.exists(outside):
    os.remove(outside)
if not all(v['ok'] for v in modes.values()):
    print(json.dumps(modes, ensure_ascii=False, indent=1))
    sys.exit('checker report modes failed; %s left for inspection, not frozen' % T)
rep = os.path.join(SCR, 'r006p1-package-check.json')
code, log = run_check(T, '--package', '--report', rep)
open(os.path.join(T, 'reports', 'logs', 'check-package.log'), 'w', encoding='utf-8').write(log)
if code:
    print(log[-5000:])
    sys.exit('package check failed (exit %d); %s left for inspection, not frozen' % (code, T))
shutil.copy2(rep, os.path.join(T, 'reports', 'check.json')); os.remove(rep)
CK = json.load(open(os.path.join(T, 'reports', 'check.json'), encoding='utf-8'))
for d in glob.glob(os.path.join(T, '**', '__pycache__'), recursive=True):
    shutil.rmtree(d)
FILES = sorted(os.path.relpath(p, T).replace('\\', '/') for p in glob.glob(os.path.join(T, '**', '*'), recursive=True) if os.path.isfile(p))
FILES = [f for f in FILES if f not in ('manifest.json', 'FILELIST.txt', 'SHA256SUMS.txt')]
json.dump(manifest({'passed': '%d/%d' % (CK['passed'], CK['total']), 'criteria': {c['check']: c['ok'] for c in CK['checks']}, 'checkerModes': {k: v['ok'] for k, v in modes.items()}},
                   [{'path': f, 'bytes': os.path.getsize(os.path.join(T, f)), 'sha256': sha(os.path.join(T, f))} for f in FILES]),
          open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
ALL = FILES + ['manifest.json']
with open(os.path.join(T, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n') as fh:
    for f in ALL:
        fh.write('%s\t%d\n' % (f, os.path.getsize(os.path.join(T, f))))
with open(os.path.join(T, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n') as fh:
    for f in ALL + ['FILELIST.txt']:
        fh.write('%s  %s\n' % (sha(os.path.join(T, f)), f))
os.rename(T, S)
lines = open(os.path.join(S, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()
bad = [l for l in lines if sha(os.path.join(S, l[66:])) != l[:64]]
listed = set(l[66:] for l in lines) | {'SHA256SUMS.txt'}
present = set(os.path.relpath(p, S).replace('\\', '/') for p in glob.glob(os.path.join(S, '**', '*'), recursive=True) if os.path.isfile(p))
after = frozen_state()
print('PACKAGE_R006_P1', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed)[:5],
      'SHA256SUMS', sha(os.path.join(S, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'modes', {k: v['ok'] for k, v in modes.items()},
      'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed or after != before or any(v['mismatches'] for v in after.values()) else 0)
