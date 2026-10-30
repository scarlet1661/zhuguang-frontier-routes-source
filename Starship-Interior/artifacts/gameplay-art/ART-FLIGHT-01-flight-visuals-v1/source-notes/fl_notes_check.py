# ART-FLIGHT-01 E237-01 notes checks (CPU, read only). Exit 1 if any check fails, 2 if the report path is refused.
# frozen staging-p1 intact and the notes anchored on its effects.json; patch reproduces the notes effects.json and touches only runtime /
# stateMapping / revision; clock contract (one-shots never gated or timed by Animate, continuous clock only by Animate, gate table complete);
# fixtures are true MAIN183 combinations and cover the required crossings; the reference consumer passes every fixture and reproduces the
# recorded timelines; mutant consumers (incl. the E237-01 Animate gate) and document faults are caught; references by SHA-256; frozen
# packages untouched; files and flags.
# Report policy (same as fl_check.py): a frozen package (SHA256SUMS.txt present) or --package prints to stdout only; --report must resolve
# outside the checked package and outside every frozen package, otherwise exit 2 and nothing is written.
# Usage: python fl_notes_check.py <package dir> <游戏 root> [--package] [--report <file outside any package>]
import sys, os, json, hashlib, copy
sys.dont_write_bytecode = True
KIT, ROOT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, os.path.join(KIT, 'source'))
import fl_clock as K
import fl_notes_build as B

PACKAGE = '--package' in sys.argv
REPORT = sys.argv[sys.argv.index('--report') + 1] if '--report' in sys.argv else None
FROZEN = os.path.isfile(os.path.join(KIT, 'SHA256SUMS.txt'))


def inside(path, base):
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


if REPORT:
    fa = frozen_ancestor(REPORT)
    if inside(REPORT, KIT) or fa:
        print('REPORT REFUSED: %s resolves inside %s' % (REPORT, KIT if inside(REPORT, KIT) else fa))
        sys.exit(2)
GA = 'Starship-Interior/artifacts/gameplay-art/'
BASE = os.path.join(ROOT, GA + 'ART-FLIGHT-01-flight-visuals-v1/staging-p1')
FROZEN_PKGS = [GA + 'ART-FLIGHT-01-flight-visuals-v1/staging-p1', GA + 'ART-GP-006-NPC-engineer-v1/staging-p1-r3', GA + 'ART-GP-007-interceptor-visual-v1/staging-p2',
               GA + 'ART-GP-008-combat-feedback-v1/staging-p1', GA + 'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/staging-p4', GA + 'ART-UI-01-interface-rebuild-v1/staging-b3',
               GA + 'ART-UI-02-repair-crew-v1/staging-p2', GA + 'ART-UI-03-flight-guidance-proposal/staging-p0', GA + 'ART-UI-03-flight-guidance-v1/staging-p1',
               GA + 'ART-GP-006-ROBOT-engineer-v1/staging-p0', GA + 'ART-GP-006-ROBOT-engineer-v1/staging-p0-fold', GA + 'ART-FUT-TRANSIT-01-concept-r2/staging']
RES = []


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]))


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def load(rel):
    return json.load(open(os.path.join(KIT, rel), encoding='utf-8'))


def sums_of(d):
    return dict((l[66:], l[:64]) for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip())


# 1 frozen base package intact, notes anchored on it
CL = load('effects-clock.json'); EFFN = load('effects.json'); bp = []
if sha(os.path.join(BASE, 'SHA256SUMS.txt')) != B.BASE_SUMS:
    bp.append('base SHA256SUMS.txt')
bl = sums_of(BASE)
bp += [f for f, h in bl.items() if sha(os.path.join(BASE, f)) != h]
if CL['base']['sha256sums'] != B.BASE_SUMS or CL['base']['effects.json'] != bl.get('effects.json') or EFFN['revision']['base']['sha256'] != bl.get('effects.json'):
    bp.append('notes anchor')
check('baseIntactAndAnchored', not bp, baseEntries=len(bl), baseSums=B.BASE_SUMS, problems=bp)
EFF0 = json.load(open(os.path.join(BASE, 'effects.json'), encoding='utf-8'))


# 2 patch reproduces the notes effects.json and touches only runtime / stateMapping / revision
def patch_problems(base, ops, notes):
    pr = []
    try:
        if B.apply_patch(base, ops) != notes:
            pr.append('patched frozen effects.json != notes effects.json')
    except Exception as ex:
        pr.append(['patch does not apply', str(ex)])
    pr += [['out of scope', o['path']] for o in ops if not o['path'].startswith(('/runtime/parameters', '/runtime/gameplay', '/stateMapping/', '/revision'))]
    keep = [k for k in base if k not in ('runtime', 'stateMapping')]
    pr += [['changed', k] for k in keep if notes.get(k) != base[k]]
    pr += [['runtime changed', k] for k in base['runtime'] if k not in ('parameters', 'gameplay') and notes['runtime'].get(k) != base['runtime'][k]]
    for k in ('continuous',):
        if notes['stateMapping'][k] != base['stateMapping'][k]:
            pr.append(['continuous curves changed'])
    if any(notes['stateMapping']['oneShots'][c][f] != base['stateMapping']['oneShots'][c][f] for c in K.SHOTS for f in base['stateMapping']['oneShots'][c]):
        pr.append('one-shot timing / textures changed')
    return pr


pp = patch_problems(EFF0, CL['patch'], EFFN)
check('patchReproducesNotesOnly', not pp, ops=len(CL['patch']), problems=pp)


# 3 clock contract
def clock_problems(cl, eff):
    pr = []; c, o = cl['clocks']['continuous'], cl['clocks']['oneShot']; sm = eff['stateMapping']
    if c['clockAdvanceWhile'] != ['Animate'] or 'ShowQuantum' not in c['visibleWhile'] or sorted(c['phases']) != sorted(K.QUANTUM):
        pr.append('continuous clock')
    if 'Animate' in o['advanceWhile'] or 'ShowQuantum' in o['advanceWhile'] or 'AllowCues' not in o['advanceWhile'] or not {'Animate', 'ShowQuantum'} <= set(o['independentOf']):
        pr.append('one-shot clock gated by Animate / ShowQuantum')
    if 'FCursor' not in o['startOn'] or o['feedsNavigation'] is not False or abs(o['maxLifetimeS'] - max(v['durationS'] for v in sm['oneShots'].values() if v)) > 1e-9:
        pr.append('one-shot start / lifetime')
    if not any('Suspended' in h for h in o['holdWhile']) or not {'BlockReason save_failed', 'BlockReason read_only', 'View interior'} <= set(o['clearOn']):
        pr.append('hold / clear sets')
    if not {'first bind', 'new Epoch (load / new session)', 'View change'} <= set(o['rebaselineOn']):
        pr.append('rebaseline set')
    if {k: (v['durationS'], v['gain']) for k, v in o['cues'].items()} != {k: (v['durationS'], v['gain']) for k, v in sm['oneShots'].items() if v}:
        pr.append('cue table differs from effects.json oneShots')
    if any('unknown Phase' in x for x in sm['off']) or 'ShowQuantum == false' not in sm['continuousOff']:
        pr.append('off list still kills one-shots on a non-quantum Phase')
    if 'Suspended' not in sm['frozen'] or 'NOT a freeze' not in sm['frozen'] or sm['frozen'].startswith('Animate == false'):
        pr.append('freeze rule gated on Animate')
    if 'never' not in sm['interrupted'] or 'FCursor' not in sm['interrupted']:
        pr.append('interrupted rule')
    if sm.get('clocks') != cl['clocks']:
        pr.append('clocks differ between effects.json and effects-clock.json')
    need = ['level off', 'Valid false', 'View interior', 'save_failed', 'Suspended', 'ShowQuantum false', 'Animate false and AllowCues true', 'Epoch', 'same Sequence', 'Cue None', 'dt']
    pr += [['gate missing', n] for n in need if not any(n in g['when'] for g in cl['gates'])]
    return pr


cp = clock_problems(CL, EFFN)
check('clockContract', not cp, gates=len(CL['gates']), problems=cp)

# 4 fixtures are true MAIN183 combinations and cover the required crossings
fp = []
if CL['fixtures'] != B.clean(K.FIXTURES):
    fp.append('effects-clock.json fixtures differ from source/fl_clock.py')
for fx in K.FIXTURES:
    sp = K.snapshot_problems(fx)
    if sp:
        fp.append([fx['id'], sp[:3]])
REQ = {'ExitCompleted + orbital_arrive': 'F01', 'Interrupted + manual': 'F02', 'manual without a cue': 'F03', 'pause': 'F04', 'save failure': 'F06', 'read-only': 'F07',
       'load': 'F08', 'view change': 'F09', 'interior': 'F10', 'level off': 'F11'}
ids = [fx['id'] for fx in K.FIXTURES]
fp += [['missing fixture', k] for k, v in REQ.items() if not any(i.startswith(v + '-') for i in ids)]
check('fixturesTrueCombinations', not fp, fixtures=len(ids), adversarialFrames=sum(f['adversarial'] for fx in K.FIXTURES for f in K.expand(fx)), problems=fp)

# 5 reference consumer passes every fixture and reproduces the recorded timelines
REC = load('reports/clock-fixtures.json')['fixtures']; rp = []
for fx in K.FIXTURES:
    tl = K.run(fx); pr = K.judge(fx, tl)
    if pr:
        rp.append([fx['id'], pr[:2]])
    if REC.get(fx['id'], {}).get('timeline') != [[o['shot'], o['age'], o['cont'], o['clock']] for o in tl]:
        rp.append([fx['id'], 'timeline differs from reports/clock-fixtures.json'])
check('referenceConsumerPasses', not rp, shots={fx['id']: [(s['cue'], s['start'], s['live'], s['held'], s['end']) for s in K.shots_of(K.run(fx))] for fx in K.FIXTURES}, problems=rp)

# 6 negative tests: mutant consumers and document faults must fail
NEG = {}
for m, d in K.MUTANTS.items():
    failed = [fx['id'] for fx in K.FIXTURES if K.judge(fx, K.run(fx, m))]
    NEG['mutant:' + m] = all(f in failed for f in d['mustFail']) and CL['mutants'][m]['failedFixtures'] == failed
c2 = copy.deepcopy(CL); c2['clocks']['oneShot']['advanceWhile'] = ['Animate', 'not held']
NEG['doc:oneShotAdvanceOnAnimate'] = len(clock_problems(c2, dict(EFFN, stateMapping=dict(EFFN['stateMapping'], clocks=c2['clocks'])))) > 0
e2 = copy.deepcopy(EFFN); e2['stateMapping']['frozen'] = EFF0['stateMapping']['frozen']
NEG['doc:P1FreezeRuleRestored'] = len(clock_problems(CL, e2)) > 0
e3 = copy.deepcopy(EFFN); e3['stateMapping']['off'] = EFF0['stateMapping']['off']
NEG['doc:P1OffListRestored'] = len(clock_problems(CL, e3)) > 0
e4 = copy.deepcopy(EFFN); e4['stateMapping']['interrupted'] = 'Interrupted when Phase == manual'
NEG['doc:interruptFromPhase'] = len(clock_problems(CL, e4)) > 0
o5 = copy.deepcopy(CL['patch']) + [{'op': 'replace', 'path': '/effects/sheath/emissive', 'was': EFF0['effects']['sheath']['emissive'], 'value': 0.9}]
NEG['doc:patchTouchesAssets'] = len(patch_problems(EFF0, o5, B.apply_patch(EFF0, o5))) > 0
o6 = copy.deepcopy(CL['patch']); o6[0]['was'] = ['changed anchor']
NEG['doc:patchAnchorMoved'] = len(patch_problems(EFF0, o6, EFFN)) > 0
fx7 = copy.deepcopy(K.FIXTURES[0]); fx7['segments'][1]['state'] = dict(fx7['segments'][1]['state'], suspended=True)
NEG['fixture:cueWhileSuspended'] = len(K.judge(fx7, K.run(fx7))) > 0
check('negativeTests', all(NEG.values()), caught=NEG)

# 7 referenced contracts by SHA-256 (read only)
ref = load('source/notes_reuse.json')
rf = [r['path'] for r in ref['files'] if not os.path.isfile(os.path.join(ROOT, r['path'])) or sha(os.path.join(ROOT, r['path'])) != r['sha256']]
check('referencesBySha', not rf, files=len(ref['files']), mismatches=rf)

# 8 frozen packages untouched
fz, counted = [], {}
for p in FROZEN_PKGS:
    d = os.path.join(ROOT, p)
    if not os.path.isfile(os.path.join(d, 'SHA256SUMS.txt')):
        fz.append([p, 'no SHA256SUMS.txt']); continue
    listed = sums_of(d)
    actual = {os.path.relpath(os.path.join(a, f), d).replace('\\', '/') for a, _, fs in os.walk(d) for f in fs} - {'SHA256SUMS.txt'}
    badf = [f for f, h in listed.items() if not os.path.isfile(os.path.join(d, f)) or sha(os.path.join(d, f)) != h]
    counted[p.split('/', 3)[-1]] = len(listed)
    if badf or actual - set(listed):
        fz.append([p, badf[:3], sorted(actual - set(listed))[:3]])
check('frozenPackagesUntouched', not fz, packages=len(counted), problems=fz)

# 9 files and flags
need = ['README.md', 'effects-clock.json', 'effects.json', 'reports/clock-fixtures.json', 'source/fl_clock.py', 'source/fl_notes_build.py', 'source/fl_notes_check.py',
        'source/package_notes.py', 'source/notes_reuse.json'] + (['manifest.json', 'reports/check-modes.json'] if PACKAGE or FROZEN else [])
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
extra = [os.path.relpath(os.path.join(a, f), KIT).replace('\\', '/') for a, _, fs in os.walk(KIT) for f in fs if f.lower().endswith(('.fbx', '.png', '.blend', '.blend1'))]
fl, cm = [], []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = load('manifest.json'); fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed') if m.get(k) is not False]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cm = [k for k, v in load('reports/check-modes.json')['modes'].items() if not v['ok']]
check('filesAndFlags', not mis and not extra and not fl and not cm, missing=mis, assetsInNotes=extra, flags=fl, checkerModesFailed=cm)

out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'frozen' if FROZEN else 'package' if PACKAGE else 'work', 'checks': RES}
if REPORT:
    os.makedirs(os.path.dirname(os.path.abspath(REPORT)), exist_ok=True)
    json.dump(out, open(REPORT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    print('report written outside the package:', REPORT)
elif FROZEN or PACKAGE:
    print('frozen / package mode: stdout only (use --report <file outside the package>)')
else:
    json.dump(out, open(os.path.join(KIT, 'reports', 'check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print('%d/%d checks passed' % (out['passed'], out['total']))
sys.exit(0 if out['pass'] else 1)
