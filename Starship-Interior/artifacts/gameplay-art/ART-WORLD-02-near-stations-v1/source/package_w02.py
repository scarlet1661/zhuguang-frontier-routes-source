# ART-WORLD-02 (Claude, MAIN260): assemble staging-p0 from work/ and source/ - the MAIN260 data (station-layouts / parts-reuse /
# approach-shots) + pieces / clearance / identity / reuse sources, greybox OBJ, the editable .blend, the 8 default keyframes + 2 summary
# boards (previews/), the diagnostic renders (diagnostic/), sources, README. Freezing as in the other packagers: report modes on a synthetic copy,
# three mutated packages (a concept vertex, an IoU value, a collision value set on a piece) that must exit 1 on the expected check, the
# package check with its report outside, manifest / FILELIST / SHA256SUMS, retried rename, re-verification, frozen inputs unchanged.
# Usage: python package_w02.py <kit dir> <游戏 root> <scratch dir outside every package>
import sys, os, json, shutil, hashlib, glob, subprocess, platform, time
sys.dont_write_bytecode = True
KIT, ROOT, SCR = sys.argv[1:4]
S_ = os.path.join(KIT, 'staging-p0'); T = S_ + '.partial'; W = os.path.join(KIT, 'work'); SRC = os.path.join(KIT, 'source')
sys.path.insert(0, SRC)
import w02_spec as S
FROZEN = [S.R4, S.HAVEN_A, S.HAVEN_B, S.FLIGHT01]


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
    for rel in FROZEN:
        d = os.path.join(ROOT, rel); lines = [l for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()]
        out[rel] = {'SHA256SUMS': sha(os.path.join(d, 'SHA256SUMS.txt')), 'entries': len(lines), 'mismatches': sum(1 for l in lines if sha(os.path.join(d, l[66:])) != l[:64])}
    return out


def run_check(kit, *extra):
    r = subprocess.run([sys.executable, '-B', '-X', 'utf8', os.path.join(kit, 'source', 'w02_check.py'), kit, ROOT] + list(extra), capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


def sums(d):
    with open(os.path.join(d, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n') as fh:
        for rel, h in sorted(tree(d).items()):
            if rel != 'SHA256SUMS.txt':
                fh.write('%s  %s\n' % (h, rel))


if os.path.exists(S_):
    sys.exit('staging-p0 exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-p0.partial exists from an earlier failed run; inspect and remove it first')
if os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(KIT))):
    sys.exit('scratch dir must be outside the kit')
before = frozen_state()
for d in ('data', 'obj', 'previews', 'diagnostic', 'blend', 'reports/logs', 'source'):
    os.makedirs(os.path.join(T, d), exist_ok=True)
for f in ('station-layouts.json', 'parts-reuse.json', 'approach-shots.json', 'pieces.json', 'clearance.json', 'identity.json'):
    shutil.copy2(os.path.join(W, 'data', f), os.path.join(T, 'data', f))
for sub, pat in (('obj', 'W02_*_greybox.obj'), ('previews', '*.png'), ('diagnostic', '*.png'), ('blend', 'ART-WORLD-02_near_stations_greybox.blend')):
    for p in glob.glob(os.path.join(W, sub, pat)):
        shutil.copy2(p, os.path.join(T, sub, os.path.basename(p)))
for f in ('blend-build.log', 'blend-render.log'):
    shutil.copy2(os.path.join(W, 'logs', f), os.path.join(T, 'reports', 'logs', f))
shutil.copy2(os.path.join(SRC, 'README-p0.md'), os.path.join(T, 'README.md'))
for p in glob.glob(os.path.join(SRC, '*.py')):
    shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
reuse = []
for rel, role in ([(S.R4 + '/data/%s_%s' % (st, n), 'r4 concept (sizes kept)') for st in S.STATIONS for n in ('mesh.obj', 'collision-map.json')] +
                  [(S.R4 + '/data/proxies_%s.json' % st, 'r4 concept collision proposals (concept parts only)') for st in S.STATIONS] +
                  [(S.SE168 + '/contract.json', 'reserves, hull, gate, frames (revision 2)'), (S.SE168 + '/production-handoff.json', 'production order, delivery rules'),
                   (S.CURRENT_WORLD, 'current-state shared hangar reference, linked read-only in the .blend'),
                   (S.HAVEN_A + '/source/ART-GP-006A_haven_near.blend', 'haven reference (identity comparison), kit references'),
                   (S.HAVEN_B + '/source/ART-GP-006B_haven_ring.blend', 'haven reference (identity comparison)'),
                   (S.FLIGHT01 + '/fbx/SM_MK_NavBuoy_LOD0.fbx', 'MAIN235 approach buoys in the scene'), (S.MAIN235, 'buoy slots'),
                   (S.MAIN260[0], 'the P0 production contract'), (S.SNAPSHOT[0], 'MAIN253 location frames (unchanged)'),
                   (S.R4 + '/work/stations/station_meadow.blend', 'MAIN260 input reference (concept station)'), (S.R4 + '/work/stations/station_relay.blend', 'MAIN260 input reference (concept station)'),
                   ('Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-01-system-layers-main257.json', 'sun direction per station'),
                   (S.GA + 'ART-GP-010-K01-defense-grey-v1/staging-p1-socket-fix/source/k01d_prep.py', 'K-01 reference hull source (GP010 current import)')]):
    reuse.append({'path': rel, 'sha256': sha(os.path.join(ROOT, rel)), 'role': role})
json.dump({'schema': 'w02-reuse-sources/1', 'note': 'every frozen / external file the scheme reads; none is modified or re-exported', 'files': reuse},
          open(os.path.join(T, 'data', 'reuse-sources.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
P = json.load(open(os.path.join(T, 'data', 'pieces.json'), encoding='utf-8'))


def manifest(check=None, files=None):
    return {'id': 'ART-WORLD-02-near-stations-P0', 'author': 'Claude', 'date': '2026-10-31', 'kind': 'meadow / relay near-module P0 scheme: editable greybox, pieces / reuse, baseline vs proposed, reserves, approach shot pairs - not production FBX',
            'request': 'user 2026-10-31; ArtRequests MAIN260; contract %s (sha256 %s)' % S.MAIN260,
            'pieces': {st: [p['piece'] for p in P['stations'][st]] for st in S.STATIONS}, 'pending': [x['item'] for x in P['pending']], 'reusedFiles': len(reuse),
            'keyframes': sorted(os.path.basename(p) for p in glob.glob(os.path.join(T, 'previews', '*_cp.png')) + glob.glob(os.path.join(T, 'previews', '*_ext.png'))),
            'verificationScope': {'cpu': 'OBJ / PNG / json recomputation, Blender Cycles CPU greybox renders', 'nativeImport': 'none', 'gpu': 'none'},
            'prototypeOnly': True, 'cpuOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False,
            'tools': {'python': platform.python_version(), 'blender': '5.2.2 LTS (background, CPU, via run_bl.ps1)'}, 'frozenInputsChecked': before, 'checks': check, 'files': files}


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
syn = os.path.join(SCR, 'w02-synthetic-package')
if os.path.exists(syn):
    shutil.rmtree(syn)
shutil.copytree(T, syn); json.dump({'modes': {}}, open(os.path.join(syn, 'reports', 'check-modes.json'), 'w', encoding='utf-8')); sums(syn)
modes = {}
t0 = tree(syn); code, log = run_check(syn); t1 = tree(syn)
modes['default'] = {'exit': code, 'unchanged': t0 == t1, 'stdoutOnly': 'stdout only' in log, 'ok': t0 == t1 and 'stdout only' in log and code in (0, 1)}
outside = os.path.join(SCR, 'w02-synthetic-report.json')
if os.path.exists(outside):
    os.remove(outside)
code, log = run_check(syn, '--report', outside); t2 = tree(syn)
modes['reportOutside'] = {'exit': code, 'unchanged': t1 == t2, 'written': os.path.isfile(outside), 'ok': t1 == t2 and os.path.isfile(outside) and code in (0, 1)}
inside_p = os.path.join(syn, 'reports', 'evil.json')
code, log = run_check(syn, '--report', inside_p); t3 = tree(syn)
modes['reportInsideRefused'] = {'exit': code, 'unchanged': t2 == t3, 'written': os.path.exists(inside_p), 'ok': code == 2 and t2 == t3 and not os.path.exists(inside_p)}
link = os.path.join(SCR, 'w02-link-into-package')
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
shutil.rmtree(syn)
if os.path.exists(outside):
    os.remove(outside)


def mut_vertex(d):
    p = os.path.join(d, 'obj', 'W02_meadow_greybox.obj'); L = open(p, encoding='utf-8').read().splitlines(True)
    i = next(k for k, l in enumerate(L) if l.startswith('v ')); x = [float(t) for t in L[i].split()[1:]]; L[i] = 'v %.5f %.5f %.5f\n' % (x[0] + 0.5, x[1], x[2])
    open(p, 'w', encoding='utf-8', newline='\n').write(''.join(L))


def mut_iou(d):
    p = os.path.join(d, 'data', 'identity.json'); m = json.load(open(p, encoding='utf-8')); m['views']['gate300']['iou']['meadow_relay'] = 0.05
    json.dump(m, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def mut_collision(d):
    p = os.path.join(d, 'data', 'pieces.json'); m = json.load(open(p, encoding='utf-8')); m['stations']['relay'][0]['collisionBoxes'] = 12
    json.dump(m, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


neg = {}
for name, fn, expect in (('conceptVertexTampered', mut_vertex, 'conceptSizesUnchanged'), ('iouValueTampered', mut_iou, 'identityReproduced'),
                         ('collisionValueSet', mut_collision, 'pendingNotSet')):
    d = os.path.join(SCR, 'w02-negative-' + name)
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(T, d); fn(d); json.dump({'modes': {}}, open(os.path.join(d, 'reports', 'check-modes.json'), 'w', encoding='utf-8')); sums(d)
    code, log = run_check(d)
    neg[name] = {'exit': code, 'expectedFailure': expect, 'failedChecks': sorted({l.split()[2] for l in log.splitlines() if l.startswith('CHECK FAIL')})}
    shutil.rmtree(d)
json.dump({'note': 'w02_check.py report modes on an independent synthetic frozen copy; negativeExits: mutated synthetic packages that must exit 1 with the expected check failing',
           'files': len(t0), 'modes': modes, 'negativeExits': neg}, open(os.path.join(T, 'reports', 'check-modes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
if not all(v['ok'] for v in modes.values()) or not all(v['exit'] == 1 and v['expectedFailure'] in v['failedChecks'] for v in neg.values()):
    print(json.dumps({'modes': modes, 'neg': neg}, ensure_ascii=False, indent=1)); sys.exit('checker modes / negative exits failed; %s left for inspection' % T)
rep = os.path.join(SCR, 'w02-package-check.json')
code, log = run_check(T, '--package', '--report', rep)
open(os.path.join(T, 'reports', 'logs', 'check-package.log'), 'w', encoding='utf-8').write(log)
if code:
    print(log[-4000:]); sys.exit('package check failed (exit %d); %s left for inspection' % (code, T))
shutil.copy2(rep, os.path.join(T, 'reports', 'check.json')); os.remove(rep)
CK = json.load(open(os.path.join(T, 'reports', 'check.json'), encoding='utf-8'))
for d in glob.glob(os.path.join(T, '**', '__pycache__'), recursive=True):
    shutil.rmtree(d)
FILES = sorted(os.path.relpath(p, T).replace('\\', '/') for p in glob.glob(os.path.join(T, '**', '*'), recursive=True) if os.path.isfile(p))
FILES = [f for f in FILES if f not in ('manifest.json', 'FILELIST.txt', 'SHA256SUMS.txt')]
json.dump(manifest({'passed': '%d/%d' % (CK['passed'], CK['total']), 'criteria': {c['check']: c['ok'] for c in CK['checks']}, 'checkerModes': {k: v['ok'] for k, v in modes.items()},
                    'negativeExits': neg}, [{'path': f, 'bytes': os.path.getsize(os.path.join(T, f)), 'sha256': sha(os.path.join(T, f))} for f in FILES]),
          open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
ALL = FILES + ['manifest.json']
with open(os.path.join(T, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n') as fh:
    for f in ALL:
        fh.write('%s\t%d\n' % (f, os.path.getsize(os.path.join(T, f))))
with open(os.path.join(T, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n') as fh:
    for f in ALL + ['FILELIST.txt']:
        fh.write('%s  %s\n' % (sha(os.path.join(T, f)), f))
for attempt in range(6):
    try:
        os.rename(T, S_); break
    except PermissionError:
        time.sleep(3)
else:
    sys.exit('rename failed 6 times; partial left for inspection')
lines = open(os.path.join(S_, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()
bad = [l for l in lines if sha(os.path.join(S_, l[66:])) != l[:64]]
listed2 = set(l[66:] for l in lines) | {'SHA256SUMS.txt'}
present = set(os.path.relpath(p, S_).replace('\\', '/') for p in glob.glob(os.path.join(S_, '**', '*'), recursive=True) if os.path.isfile(p))
after = frozen_state()
print('PACKAGE_W02', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed2)[:5],
      'SHA256SUMS', sha(os.path.join(S_, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'modes', {k: v['ok'] for k, v in modes.items()},
      'negativeExits', {k: v['exit'] for k, v in neg.items()}, 'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed2 or after != before or any(v['mismatches'] for v in after.values()) else 0)
