# ART-WORLD-01-P1 (Claude, MAIN257): assemble staging-p1 from work-p1/ and source-p1/ - binding data (layers / materials / transition,
# Qinghe handoff + region, slice shots / composites, reuse manifest), the four new textures, frames, boards, the editable Blender scene,
# two near layers for the recomposition check, reports, sources, README. Freezing as in the other packagers: report modes on a synthetic copy,
# three mutated packages (ownership texel, representation weight, reused source) that must exit 1 on the expected check, the package
# check with its report outside, manifest / FILELIST / SHA256SUMS, retried rename, re-verification, frozen inputs unchanged.
# Usage: python package_w01s.py <kit dir> <游戏 root> <scratch dir outside every package>
import sys, os, json, shutil, hashlib, glob, subprocess, platform, time
sys.dont_write_bytecode = True
KIT, ROOT, SCR = sys.argv[1:4]
S = os.path.join(KIT, 'staging-p1'); T = S + '.partial'; W = os.path.join(KIT, 'work-p1'); SRC = os.path.join(KIT, 'source-p1')
sys.path.insert(0, SRC)
import w01_common as C
LAY = json.load(open(os.path.join(W, 'data', 'layers-p1.json'), encoding='utf-8'))
FROZEN = sorted({'/'.join(a['path'].split('/')[:a['path'].split('/').index('fbx')]) for l in LAY['layers'] for a in l['assets'] if '/fbx/' in a['path']} |
                {C.KIT + '/staging-p0', C.KIT + '/prep-p1', C.FLIGHT01})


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
    r = subprocess.run([sys.executable, '-B', '-X', 'utf8', os.path.join(kit, 'source', 'w01s_check.py'), kit, ROOT] + list(extra), capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


def sums(d):
    with open(os.path.join(d, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n') as fh:
        for rel, h in sorted(tree(d).items()):
            if rel != 'SHA256SUMS.txt':
                fh.write('%s  %s\n' % (h, rel))


if os.path.exists(S):
    sys.exit('staging-p1 exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-p1.partial exists from an earlier failed run; inspect and remove it first')
if os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(KIT))):
    sys.exit('scratch dir must be outside the kit')
before = frozen_state()
for d in ('data', 'textures', 'frames', 'previews', 'blend', 'near', 'reports/logs', 'source'):
    os.makedirs(os.path.join(T, d), exist_ok=True)
for f in ['layers-p1', 'materials-p1', 'transition-p1', 'qinghe-handoff', 'qinghe-region', 'slice-shots'] + ['slice-composites-' + m for m in ('shots', 'seq', 'probes', 'layers')]:
    shutil.copy2(os.path.join(W, 'data', f + '.json'), os.path.join(T, 'data', f + '.json'))
for sub, pat in (('textures', 'T_W01_qinghe_*.png'), ('frames', '*.png'), ('previews', 'W01S-*'), ('blend', 'W01S_qinghe_approach_scene.blend')):
    for p in glob.glob(os.path.join(W, sub, pat)):
        shutil.copy2(p, os.path.join(T, sub, os.path.basename(p)))
for f in ('near-build.json', 'near-shots.json', 'near-probes.json', 'near-seq.json', 'region-bake.json', 'terrain-frame-check.json'):   # explicit: no test leftovers
    shutil.copy2(os.path.join(W, 'reports', f), os.path.join(T, 'reports', f))
for f in ('near-build.log', 'near-shots.log', 'near-probes.log', 'near-seq.log', 'region-bake.log', 'terrain-frame.log', 'comp-seq-p0.log', 'comp-seq-p1.log', 'comp-seq-p2.log'):
    shutil.copy2(os.path.join(W, 'reports', 'logs', f), os.path.join(T, 'reports', 'logs', f))
for tag in ('HND-ext', 'PAD-cp'):
    for suf in ('.npy', '_depth.npy'):
        shutil.copy2(os.path.join(W, 'near', tag + suf), os.path.join(T, 'near', tag + suf))
shutil.copy2(os.path.join(SRC, 'README-p1.md'), os.path.join(T, 'README.md'))
for p in glob.glob(os.path.join(SRC, '*.py')):
    shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
# ---------------------------------------------------------------- reuse manifest (every frozen / external input this package reads)
reuse = {}


def addr(path, role):
    if path and os.path.isfile(os.path.join(ROOT, path)):
        reuse.setdefault(path, {'path': path, 'sha256': sha(os.path.join(ROOT, path)), 'roles': []})['roles'].append(role)


for l in LAY['layers']:
    for a in l['assets']:
        if not a.get('new'):
            addr(a['path'], l['id'])
for k, r in LAY['contracts'].items():
    addr(r.get('path') if k in ('main257', 'main258', 'policy') else r['path'] + '/SHA256SUMS.txt', 'contract / baseline ' + k)
QH = json.load(open(os.path.join(W, 'data', 'qinghe-handoff.json'), encoding='utf-8'))
for t in QH['sources']['terrain']:
    addr(t['file'], 'Qinghe handoff: terrain edge / band / far-fill heights')
for t in QH['sources']['pad']:
    addr(t['path'], 'metre scale: pad bounds')
for name in ('near-shots.json', 'near-probes.json'):
    for k, v in json.load(open(os.path.join(W, 'reports', name), encoding='utf-8'))['linked'].items():
        addr(v['path'], 'Blender near layer: ' + k)
for p in (C.FLIGHT01 + '/atmosphere.json', C.FLIGHT01 + '/markers.json', C.FLIGHT01 + '/textures/T_ATM_agri_world_limbRamp.png', C.FLIGHT01 + '/textures/T_ATM_mining_moon_limbRamp.png',
          C.FLIGHT01 + '/source/fbx_raw.py', C.KIT + '/staging-p0/data/system-layout.json', C.KIT + '/staging-p0/data/starfield-catalog.json', C.SNAPSHOT[0],
          'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/staging-p1-socket-fix/source/k01d_prep.py'):
    addr(p, 'read-only input')
json.dump({'schema': 'world01-reuse-manifest/1', 'note': 'every frozen / external file the P1 tools read, re-hashed at packaging; none is modified or re-exported',
           'files': sorted(reuse.values(), key=lambda r: r['path'])}, open(os.path.join(T, 'data', 'reuse-manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
CM = {m: json.load(open(os.path.join(W, 'data', 'slice-composites-%s.json' % m), encoding='utf-8'))['frames'] for m in ('shots', 'seq', 'probes')}


def manifest(check=None, files=None):
    return {'id': 'ART-WORLD-01-P1', 'author': 'Claude', 'date': '2026-10-31', 'kind': 'first-system renderable layers + haven -> agri_surface approach slice (CPU concept, binding data)',
            'request': 'user 2026-10-31; ArtRequests MAIN257 / MAIN258; contracts ' + LAY['contracts']['main257']['path'] + ' + ' + LAY['contracts']['main258']['path'],
            'contracts': LAY['contracts'], 'layers': [l['id'] for l in LAY['layers']], 'newTextures': ['textures/' + os.path.basename(p) for p in sorted(glob.glob(os.path.join(T, 'textures', '*.png')))],
            'frames': {'shots': len(CM['shots']), 'sequence': len(CM['seq']), 'probes': 2 * len(CM['probes'])}, 'reusedFiles': len(reuse),
            'verificationScope': {'cpu': 'numpy compositor + Blender Cycles CPU near layers, raw FBX / PNG / json checks', 'nativeImport': 'none', 'gpu': 'none'},
            'cpuOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False,
            'tools': {'python': platform.python_version(), 'blender': '5.2.2 LTS (background, CPU, via run_bl.ps1)'}, 'frozenInputsChecked': before, 'checks': check, 'files': files}


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
syn = os.path.join(SCR, 'w01s-synthetic-package')
if os.path.exists(syn):
    shutil.rmtree(syn)
shutil.copytree(T, syn)
json.dump({'modes': {}}, open(os.path.join(syn, 'reports', 'check-modes.json'), 'w', encoding='utf-8'))
sums(syn)
modes = {}
t0 = tree(syn); code, log = run_check(syn, '--fast'); t1 = tree(syn)
modes['default'] = {'exit': code, 'unchanged': t0 == t1, 'stdoutOnly': 'stdout only' in log, 'ok': t0 == t1 and 'stdout only' in log and code in (0, 1)}
outside = os.path.join(SCR, 'w01s-synthetic-report.json')
if os.path.exists(outside):
    os.remove(outside)
code, log = run_check(syn, '--fast', '--report', outside); t2 = tree(syn)
modes['reportOutside'] = {'exit': code, 'unchanged': t1 == t2, 'written': os.path.isfile(outside), 'ok': t1 == t2 and os.path.isfile(outside) and code in (0, 1)}
inside_p = os.path.join(syn, 'reports', 'evil.json')
code, log = run_check(syn, '--report', inside_p); t3 = tree(syn)
modes['reportInsideRefused'] = {'exit': code, 'unchanged': t2 == t3, 'written': os.path.exists(inside_p), 'ok': code == 2 and t2 == t3 and not os.path.exists(inside_p)}
link = os.path.join(SCR, 'w01s-link-into-package')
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


def mut_owner(d):
    from PIL import Image
    import numpy as np
    p = os.path.join(d, 'textures', 'T_W01_qinghe_ownership.png'); a = np.asarray(Image.open(p)).copy(); a[1024, 1024] = 0; Image.fromarray(a, 'L').save(p)


def mut_weight(d):
    p = os.path.join(d, 'data', 'layers-p1.json'); m = json.load(open(p, encoding='utf-8'))
    w = m['representation']['ports']['relay']['cockpitFOV76']['warm_giant']['weights']; w['resolvedBody'] = round(w['resolvedBody'] + 0.25, 6)
    json.dump(m, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def mut_source(d):
    with open(os.path.join(d, 'source', 'w01_far.py'), 'a', encoding='utf-8') as fh:
        fh.write('\n# tampered\n')


neg = {}
for name, fn, expect in (('ownershipTexelTampered', mut_owner, 'qingheHandoff'), ('representationWeightTampered', mut_weight, 'representationPolicy'),
                         ('reusedSourceTampered', mut_source, 'p0SourceReusedVerbatim')):
    d = os.path.join(SCR, 'w01s-negative-' + name)
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(T, d); fn(d)
    json.dump({'modes': {}}, open(os.path.join(d, 'reports', 'check-modes.json'), 'w', encoding='utf-8')); sums(d)
    code, log = run_check(d, '--fast')
    neg[name] = {'exit': code, 'expectedFailure': expect, 'failedChecks': sorted({l.split()[2] for l in log.splitlines() if l.startswith('CHECK FAIL')})}
    shutil.rmtree(d)
json.dump({'note': 'w01s_check.py report modes on an independent synthetic frozen copy (--fast skips the slow re-run, which then counts as a failure); '
                   'negativeExits: mutated synthetic packages that must exit 1 with the expected check failing',
           'files': len(t0), 'modes': modes, 'negativeExits': neg}, open(os.path.join(T, 'reports', 'check-modes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
if not all(v['ok'] for v in modes.values()) or not all(v['exit'] == 1 and v['expectedFailure'] in v['failedChecks'] for v in neg.values()):
    print(json.dumps({'modes': modes, 'neg': neg}, ensure_ascii=False, indent=1)); sys.exit('checker modes / negative exits failed; %s left for inspection' % T)
rep = os.path.join(SCR, 'w01s-package-check.json')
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
        os.rename(T, S); break
    except PermissionError:
        time.sleep(3)
else:
    sys.exit('rename failed 6 times; partial left for inspection')
lines = open(os.path.join(S, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()
bad = [l for l in lines if sha(os.path.join(S, l[66:])) != l[:64]]
listed2 = set(l[66:] for l in lines) | {'SHA256SUMS.txt'}
present = set(os.path.relpath(p, S).replace('\\', '/') for p in glob.glob(os.path.join(S, '**', '*'), recursive=True) if os.path.isfile(p))
after = frozen_state()
print('PACKAGE_W01S', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed2)[:5],
      'SHA256SUMS', sha(os.path.join(S, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'modes', {k: v['ok'] for k, v in modes.items()},
      'negativeExits', {k: v['exit'] for k, v in neg.items()}, 'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed2 or after != before or any(v['mismatches'] for v in after.values()) else 0)
