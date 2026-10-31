# ART-WORLD-02 P1 prep (Claude): assemble prep-p1 from work-p1/ and source-p1/ - the P1 plan (json / md), the structure board, sources
# (the P0 sources byte-identical + the prep tools), README. No new art. Freezing as in the other packagers: report modes on a synthetic
# copy, three mutated packages (an edge distance, a build-order entry, a reused source) that must exit 1 on the expected check, the package
# check with its report outside, manifest / FILELIST / SHA256SUMS, retried rename, re-verification, frozen inputs unchanged.
# Usage: python package_w02p1.py <kit dir> <游戏 root> <scratch dir outside every package>
import sys, os, json, shutil, hashlib, glob, subprocess, platform, time
sys.dont_write_bytecode = True
KIT, ROOT, SCR = sys.argv[1:4]
S_ = os.path.join(KIT, 'prep-p1'); T = S_ + '.partial'; W = os.path.join(KIT, 'work-p1'); SRC = os.path.join(KIT, 'source-p1')
sys.path.insert(0, SRC)
import w02_spec as S
FROZEN = [S.GA + 'ART-WORLD-02-near-stations-v1/staging-p0', S.GA + 'ART-WORLD-01-system-foundation-v1/prep-p1', S.R4, S.HAVEN_A, S.HAVEN_B, S.FLIGHT01]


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
    r = subprocess.run([sys.executable, '-B', '-X', 'utf8', os.path.join(kit, 'source', 'w02p1_check.py'), kit, ROOT] + list(extra), capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


def sums(d):
    with open(os.path.join(d, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n') as fh:
        for rel, h in sorted(tree(d).items()):
            if rel != 'SHA256SUMS.txt':
                fh.write('%s  %s\n' % (h, rel))


if os.path.exists(S_):
    sys.exit('prep-p1 exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('prep-p1.partial exists from an earlier failed run; inspect and remove it first')
if os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(KIT))):
    sys.exit('scratch dir must be outside the kit')
before = frozen_state()
for d in ('data', 'boards', 'reports/logs', 'source'):
    os.makedirs(os.path.join(T, d), exist_ok=True)
for f in ('p1-plan.json', 'p1-plan.md'):
    shutil.copy2(os.path.join(W, 'data', f), os.path.join(T, 'data', f))
for f in ('W02P1-structure.png', 'W02P1-mounts.png'):
    shutil.copy2(os.path.join(W, 'boards', f), os.path.join(T, 'boards', f))
shutil.copy2(os.path.join(SRC, 'README-prep-p1.md'), os.path.join(T, 'README.md'))
for p in glob.glob(os.path.join(SRC, '*.py')):
    shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
PL = json.load(open(os.path.join(T, 'data', 'p1-plan.json'), encoding='utf-8'))


def manifest(check=None, files=None):
    return {'id': 'ART-WORLD-02-P1-prep', 'author': 'Claude', 'date': '2026-10-31', 'kind': 'P1 preparation: reuse relations, production dependencies, interfaces owed by engineering (no new art)',
            'request': 'user 2026-10-31 (while Codex reviews ART-WORLD-02 P0); ArtRequests MAIN260 / MAIN261 / MAIN262; contracts ' + S.MAIN260[0] + ', ' + PL['inputs']['main262']['path'],
            'inputs': PL['inputs'], 'structuralGaps': {st: [(e['a'], e['b'], e['distance_m']) for e in PL['stations'][st]['structuralGaps']] for st in S.STATIONS},
            'floatingComponents': {st: PL['stations'][st]['floatingComponents'] for st in S.STATIONS}, 'interfaces': [i['id'] + ' ' + i['title'] for i in PL['interfaces']],
            'verificationScope': {'cpu': 'exact triangle distances on the frozen P0 greybox, frozen indexes', 'nativeImport': 'none', 'gpu': 'none'},
            'prepOnly': True, 'cpuOnly': True, 'newArt': False, 'unrealVerified': False, 'gpuVerified': False, 'installed': False,
            'tools': {'python': platform.python_version()}, 'frozenInputsChecked': before, 'checks': check, 'files': files}


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
syn = os.path.join(SCR, 'w02p1-synthetic-package')
if os.path.exists(syn):
    shutil.rmtree(syn)
shutil.copytree(T, syn); json.dump({'modes': {}}, open(os.path.join(syn, 'reports', 'check-modes.json'), 'w', encoding='utf-8')); sums(syn)
modes = {}
t0 = tree(syn); code, log = run_check(syn); t1 = tree(syn)
modes['default'] = {'exit': code, 'unchanged': t0 == t1, 'stdoutOnly': 'stdout only' in log, 'ok': t0 == t1 and 'stdout only' in log and code in (0, 1)}
outside = os.path.join(SCR, 'w02p1-synthetic-report.json')
if os.path.exists(outside):
    os.remove(outside)
code, log = run_check(syn, '--report', outside); t2 = tree(syn)
modes['reportOutside'] = {'exit': code, 'unchanged': t1 == t2, 'written': os.path.isfile(outside), 'ok': t1 == t2 and os.path.isfile(outside) and code in (0, 1)}
inside_p = os.path.join(syn, 'reports', 'evil.json')
code, log = run_check(syn, '--report', inside_p); t3 = tree(syn)
modes['reportInsideRefused'] = {'exit': code, 'unchanged': t2 == t3, 'written': os.path.exists(inside_p), 'ok': code == 2 and t2 == t3 and not os.path.exists(inside_p)}
link = os.path.join(SCR, 'w02p1-link-into-package')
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


def mut_edge(d):
    p = os.path.join(d, 'data', 'p1-plan.json'); m = json.load(open(p, encoding='utf-8')); m['stations']['relay']['edges'][0]['distance_m'] += 0.5
    json.dump(m, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def mut_order(d):
    p = os.path.join(d, 'data', 'p1-plan.json'); m = json.load(open(p, encoding='utf-8')); m['stations']['meadow']['buildOrder'][-1] = m['stations']['meadow']['buildOrder'][-1][1:]
    json.dump(m, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def mut_source(d):
    with open(os.path.join(d, 'source', 'w02_spec.py'), 'a', encoding='utf-8') as fh:
        fh.write('\n# tampered\n')


neg = {}
for name, fn, expect in (('edgeDistanceTampered', mut_edge, 'structureReproduced'), ('buildOrderTampered', mut_order, 'planConsistent'),
                         ('reusedSourceTampered', mut_source, 'p0SourceReusedVerbatim')):
    d = os.path.join(SCR, 'w02p1-negative-' + name)
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(T, d); fn(d); json.dump({'modes': {}}, open(os.path.join(d, 'reports', 'check-modes.json'), 'w', encoding='utf-8')); sums(d)
    code, log = run_check(d)
    neg[name] = {'exit': code, 'expectedFailure': expect, 'failedChecks': sorted({l.split()[2] for l in log.splitlines() if l.startswith('CHECK FAIL')})}
    shutil.rmtree(d)
json.dump({'note': 'w02p1_check.py report modes on an independent synthetic frozen copy; negativeExits: mutated synthetic packages that must exit 1 with the expected check failing',
           'files': len(t0), 'modes': modes, 'negativeExits': neg}, open(os.path.join(T, 'reports', 'check-modes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
if not all(v['ok'] for v in modes.values()) or not all(v['exit'] == 1 and v['expectedFailure'] in v['failedChecks'] for v in neg.values()):
    print(json.dumps({'modes': modes, 'neg': neg}, ensure_ascii=False, indent=1)); sys.exit('checker modes / negative exits failed; %s left for inspection' % T)
rep = os.path.join(SCR, 'w02p1-package-check.json')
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
print('PACKAGE_W02P1', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed2)[:5],
      'SHA256SUMS', sha(os.path.join(S_, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'modes', {k: v['ok'] for k, v in modes.items()},
      'negativeExits', {k: v['exit'] for k, v in neg.items()}, 'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed2 or after != before or any(v['mismatches'] for v in after.values()) else 0)
