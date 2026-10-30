# ART-UI-04-P1-fix2 checks (CPU, read only). Exit 1 if any check fails, 2 if the report path is refused.
# P1-fix2 (MAIN246 E246-01) adds: the four unavailable / unknown-source probes (fix2 silent, frozen fix1 reproduces Codex's observation, no
# replay after recovery), EV9, negative tests for the new gate, staging-p1-fix as a frozen reference. Everything below still applies.
# The fix package carries only the reference logic, the checker and the fixtures; everything else is the frozen staging-p1, read through
# reuse-p1.json by path + SHA. 20 checks: copy unchanged, installed code sources, bindings and IF-35 payload names, rules E1-E10 over the
# states and an enumeration, the six MAIN241 counterexamples (fix passes, frozen P0 fails), the eight MAIN244 counterexamples (fix passes,
# frozen P1 fails), E241 / MAIN242 / MAIN244 acceptance items, event sequences EV1-EV8, broken-model negative tests, layout at 1080p / 720p,
# the frozen GP009 positions must still fail, the 720p font floor, the reused icon, fixtures, tables, boards still valid without re-rendering
# (old and fixed model give the same output for every board state and inset), references by SHA, frozen packages, no new image, files.
# Report policy (same as ART-UI-02 / 03 / 04): a frozen package or --package prints to stdout only; --report must resolve outside the
# checked package and outside every frozen package, otherwise exit 2 and nothing is written.
# Usage: python enc_check.py <kit or package dir> <游戏 root> [--package] [--report <file outside any package>]
import sys, os, re, json, csv, hashlib, math, copy as _copy, importlib.util
sys.dont_write_bytecode = True
KIT, ROOT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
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
SRC = os.path.join(KIT, 'source')
sys.path.insert(0, SRC)
import numpy as np
from PIL import Image
import ui_dl as D, ui_common as U, enc_model as M, enc_build as B, enc_icon as IC

GA = 'Starship-Interior/artifacts/gameplay-art/'
CONTRACT_SHA = '4647d4bc6920d501f6d2d91f5bd56769de165ca2d60ccdff42b701c901fb96b1'
REVIEW_SHA = '06ef6cfb1a44a703822adefbabc1e083441a8e5508d00a576346db667fa40cf0'
REVIEW244_SHA = '44c2699e3d45301fb3e6e9e0369dc3e6841353c3ca981802036ef4a79fddab3c'
REVIEW246_SHA = '4aea37ff3fbeed8c62418da6885b871735e7cf63437b9dd543ad67f5c8424eff'
RECEIPT246_SHA = '25679fcbd9f5d872371b2ce544352b33d6b6cbb9730ab968aef1f08e2dba9d3b'
FIX1_SUMS = '20e4e555cfe7c8ab18b25b1334c9ced22bda774ef3c00bb2857d96450ee051b6'
P1_SUMS = 'd209bb3f38dfa777a432e2cdb0d550173b1cb53b4ad9b215b1b940622cf7bee4'
P1D = os.path.join(ROOT, B.P1)
FROZEN_PKGS = [GA + p for p in ('ART-GP-007-interceptor-concept/staging', 'ART-GP-007-interceptor-concept-r2/staging', 'ART-GP-007-interceptor-concept-r3/staging',
               'ART-GP-007-interceptor-grey-v1/staging-p1', 'ART-GP-007-interceptor-grey-v1/staging-p1-notes', 'ART-GP-007-interceptor-visual-v1/staging-p2',
               'ART-GP-008-combat-feedback-v1/staging-p1', 'ART-GP-009-encounter-hud-v1/staging-p1', 'ART-GP-006-NPC-engineer-v1/staging-p1-r3',
               'ART-GP-006-ROBOT-engineer-v1/staging-p1', 'ART-UI-01-interface-rebuild-v1/staging-b1', 'ART-UI-01-interface-rebuild-v1/staging-b2',
               'ART-UI-01-interface-rebuild-v1/staging-b3', 'ART-UI-02-repair-guidance-proposal/staging-p0', 'ART-UI-02-repair-crew-v1/staging-p1',
               'ART-UI-02-repair-crew-v1/staging-p2', 'ART-UI-03-flight-guidance-proposal/staging-p0', 'ART-UI-03-flight-guidance-v1/staging-p1',
               'ART-FLIGHT-01-flight-visuals-v1/staging-p1', 'ART-FLIGHT-01-flight-visuals-v1/staging-p1-notes', 'ART-UI-04-encounter-guidance-proposal/staging-p0',
               'ART-UI-04-encounter-guidance-v1/staging-p1', 'ART-UI-04-encounter-guidance-v1/staging-p1-fix')] + ['Starship-Interior/artifacts/freight-art-v132/staging']
RT = os.path.join(ROOT, B.RTDIR)
RES = []
U.load(SRC, ROOT)


def P(rel):
    """A fix-package file when present, else the frozen staging-p1 file (verified through reuse-p1.json)."""
    a = os.path.join(KIT, rel)
    return a if os.path.exists(a) else os.path.join(P1D, rel)


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]))


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def resolve(n):
    f, lit = n.split('#', 1)
    p = os.path.join(RT, f)
    return os.path.isfile(p) and lit in open(p, encoding='utf-8', errors='replace').read()


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


P1M = load_module('enc_model_p1', os.path.join(P1D, 'source', 'enc_model.py'))
P0M = load_module('enc_model_p0', os.path.join(ROOT, B.P0, 'source', 'enc_model.py'))
F1M = load_module('enc_model_fix1', os.path.join(ROOT, B.FIX1, 'source', 'enc_model.py'))
STATE_IDS = {s['id'] for s in M.SPEC['states']}

# 1 copy and icon sources unchanged from staging-p1 (the fix touches no text and no graphic)
same = {f: sha(os.path.join(SRC, f)) == sha(os.path.join(P1D, 'source', f)) for f in ('enc_copy.json', 'enc_icon.py', 'ui_dl.py', 'ui_common.py', 'ui_hud.py', 'ui_screens.py', 'ui_spec.json')}
check('copyAndGraphicsSourcesUnchanged', all(same.values()), files=same)

# 2 installed code sources
bd = json.load(open(P('bindings.json'), encoding='utf-8'))
needles = [v['source'] for v in M.INST.values() if '#' in v.get('source', '') and v['source'].split('#')[0].endswith(('.cpp', '.inl', '.h'))]
needles += [r['codeSource'] for r in M.COPYD['installed']] + [b['installedSource'] for b in bd['installed']] + [c['installedSource'] for c in bd['commands'] if c['installedSource']]
bad = [n for n in needles if not resolve(n)]
check('codeSources', not bad and len(needles) >= 30, needles=len(needles), unresolved=bad)

# 3 bindings unchanged, all planned / installedSource null; the IF-35 payload names the model validates are the contract's
contract = json.load(open(os.path.join(ROOT, B.CONTRACT), encoding='utf-8'))
fxpay = contract['interfaces'][10]['eventPayload']
names = set(re.findall(r'[A-Za-z]+', fxpay))
p3 = [f['path'] for f in bd['fields'] if f['planned'] is not True or f['installedSource'] is not None]
p3 += [n for n in ('sourceActorId', 'positionCm', 'directionUE', 'normalUE', 'effectId') if n not in names]
check('bindingsAndFxPayload', not p3 and len(bd['fields']) == 45, fields=len(bd['fields']), contractFxPayload=fxpay, problems=p3)

# 4 rules over the states and the enumeration
SPEC_STATES = [M.state(s['id']) for s in M.SPEC['states']]
ENUM = M.enumerate_states()
pr = M.rule_problems(SPEC_STATES) + M.rule_problems(ENUM)
check('rules', not pr, specStates=len(SPEC_STATES), enumerated=len(ENUM), problems=pr[:10])

# 5 MAIN241 counterexamples kept: the fix gives the required result, the frozen P0 model still the old one
rv = json.load(open(os.path.join(ROOT, B.REVIEW), encoding='utf-8'))
CX = {}
for f in rv['findings']:
    n, inp = f['name'], f['input']
    try:
        o0 = P0M.surfaces(inp); exc0 = None
    except Exception as ex:
        o0, exc0 = None, type(ex).__name__
    o = M.surfaces(M.from_p0(inp))
    if n == 'missing_component_defaults_to_normal':
        new, old = o['compDock'] == {'propulsion': 'degraded', 'sensor': None, 'power': None, 'cooling': None, 'weapon': None}, o0['compDock'] == f['observed']
    elif n == 'missing_track_defaults_to_clear':
        new, old = o['target'] is None, o0['target'] == f['observed']
    elif n == 'unknown_encounter_still_allows_takeover':
        new, old = o['page']['primary'][2] is False and o['page']['group'] is None and o['cardNext'] is None, o0['page']['primary'][2] is True
    elif n == 'save_failure_keeps_executing_caption_and_fire_suggestion':
        new = (o['intentDock'] is None or not o['intentDock']['executing']) and not any(c in w for w in o['world'] for c in M.CUE) and o['page']['group'] is None
        old = o0['intentDock']['label'] == 'enc.intent.defending' and any('muzzle' in w for w in o0['world'])
    elif n == 'component_event_uses_first_nonempty_snapshot_entry':
        new, old = o['journal'] == '冷却失效', o0['journal'] == f['observed']
    elif n == 'empty_component_event_crashes_reference_model':
        new, old = o['journal'] is None and any(d[0] == 'args' for d in o['diagnostics']), exc0 == f['observed']
    else:
        new = old = False
    CX[n] = {'fix': bool(new), 'p0Old': bool(old)}
check('counterexamples241', len(CX) == 6 and all(all(v.values()) for v in CX.values()) and sha(os.path.join(ROOT, B.REVIEW)) == REVIEW_SHA, results=CX)

# 6 MAIN244 counterexamples: the fix gives the required result, the frozen staging-p1 model shows the observed failure
rv4 = json.load(open(os.path.join(ROOT, B.REVIEW244), encoding='utf-8'))
C4 = {}
for c in rv4['checks']:
    if c['passed']:
        continue
    n = c['name']
    try:
        old = B.run_finding(P1M, c); oexc = None
    except Exception as ex:
        old, oexc = None, type(ex).__name__
    try:
        new = B.run_finding(M, c); nexc = None
    except Exception as ex:
        new, nexc = None, type(ex).__name__
    if n.startswith('ended checkpoint'):
        ok_new = nexc is None and new['journal'] == [] and new['toasts'] == [] and new['watermark'].get('E1') == 100
        ok_old = old is not None and old['toasts'] == c['observed']['toasts'] and old['toasts']
    elif n.startswith('foreign epoch'):
        ok_new = nexc is None and new['toasts'] == [] and new['journal'] == [] and any(d[0] == 'epoch' for d in new['diagnostics'])
        ok_old = old is not None and old['toasts'] == c['observed']['toasts'] and old['toasts']
    elif n.startswith('missing spatial'):
        ok_new = nexc is None and new['fx'] == [] and any(d[0] == 'fx-args' for d in new['diagnostics'])
        ok_old = old is not None and old['fx'] == c['observed']['fx'] and old['fx']
    elif n.startswith('failure retry'):
        ok_new = nexc is None and new['holds']['retryCommandId'] == 'quit' and new['page']['primary'][0] != 'page.route.btn_retry' and new['page']['reason'] == 'enc.page.retry_menu'
        ok_old = old is not None and old['holds']['retryCommandId'] == c['observed']['retryCommandId'] == 'travel'
    elif n.startswith('zero projected'):
        ok_new = nexc is None and 'offscreen_arrow' not in new and new.get('directionUnknown') is True
        ok_old = oexc == 'ValueError'
    else:
        ok_new = ok_old = False
    stored = os.path.isfile(os.path.join(KIT, 'fixtures', 'counter244', B.slug(n) + '.json'))
    C4[n] = {'fix': bool(ok_new), 'p1Old': bool(ok_old), 'fixture': stored}
check('counterexamples244', len(C4) == 8 and all(all(v.values()) for v in C4.values()), results=C4)

# 6b MAIN246 E246-01: unavailable / active / epoch / hold unknown -> fix2 silent, frozen fix1 reproduces Codex, recovery never replays
rv6 = json.load(open(os.path.join(ROOT, B.REVIEW246), encoding='utf-8'))
C6 = {}
for c in rv6['checks']:
    if c['passed']:
        continue
    n = c['name']; new = M.consume(json.loads(json.dumps(c['input']))); old = F1M.consume(json.loads(json.dumps(c['input'])))
    rec = M.consume(B.recovered(c['input'], new)); obs = c.get('observed') or {}
    silent = lambda o: o['journal'] == [] and o['toasts'] == [] and o['fx'] == []
    C6[n] = {'fix2Silent': silent(new), 'recoveryNoReplay': silent(rec),
             'fix1ReproducesCodex': bool(old['toasts']) and all(old[k] == obs[k] for k in ('journal', 'toasts', 'fx') if k in obs),
             'noEventEpochAdopted': n.split(': ')[-1] not in ('unavailable', 'epoch-unknown') or new['watermark'] == (c['input'].get('watermark') or {}),
             'fixture': os.path.isfile(os.path.join(KIT, 'fixtures', 'counter246', B.slug(n) + '.json'))}
check('counterexamples246', len(C6) == 4 and all(all(v.values()) for v in C6.values()) and sha(os.path.join(ROOT, B.REVIEW246)) == REVIEW246_SHA, results=C6)

# 7 acceptance items (E241-01..03 kept, MAIN242, MAIN244)
ACC = {}
c1 = M.surfaces(M.state('C1'))['compDock']
ACC['E241-01 one component known'] = c1['propulsion'] == 'degraded' and all(c1[k] is None for k in ('sensor', 'power', 'cooling', 'weapon'))
ACC['E241-01 track null no clear frame'] = M.surfaces(M.state('N1'))['target'] is None
s5 = M.surfaces(M.state('S5'))
ACC['E241-01 unknown threat no advice / command'] = s5['cardNext'] is None and s5['intentDock'] is None and s5['page']['group'] is None and s5['page']['primary'][2] is False
u0 = M.surfaces(M.state('U0'))
ACC['E241-01 no encounter keeps installed navigation'] = u0['page']['primary'] == ('page.route.btn_takeover', 'C', True) and u0['strip'] is None
fire = [{'eventId': {'epoch': 'E1', 'sequence': 7}, 'sourceActorId': 'x', 'positionCm': [0, 0, 0], 'directionUE': [1, 0, 0], 'effectId': 'muzzle'}]
holdok = resumeok = True
for sid in ('B2', 'B4'):
    for over in ({'save': {'flight': True}}, {'view': 'terminal'}, {'paused': True}, {'save': {'readOnly': True}}):
        s = M.state(sid, **over); s['enc']['fx']['targetFired'] = fire
        o = M.surfaces(s)
        if (o['intentDock'] and o['intentDock']['executing']) or any(c in w for w in o['world'] for c in M.CUE):
            holdok = False
        r = M.state(sid); r['enc']['fx']['targetFired'] = fire; r['fxWatermark'] = M.consume(s)['fxWatermark']
        if any(c in w for w in M.surfaces(r)['world'] for c in M.CUE):
            resumeok = False
live_fire = M.state('B2'); live_fire['enc']['fx']['targetFired'] = fire
ACC['E241-02 held by save failure / terminal / pause / read-only'] = holdok
ACC['E241-02 resume does not replay held fire'] = resumeok
ACC['MAIN244 a complete new fire event still cues'] = 'GP008 muzzle' in M.surfaces(live_fire)['world']
ACC['E241-02 threatening without a new targetFired: no fire cue'] = all(not any(c in w for w in M.surfaces(M.state(i))['world'] for c in M.CUE) for i in ('A7', 'A8', 'B1', 'B2', 'B4'))
combo = M.state('B4', save={'flight': True, 'engineer': True, 'exit': True})
ACC['MAIN244 retry priority exit > engineer > flight'] = (combo['enc']['holds']['retryCommandId'] == 'quit' and M.state('B4', save={'flight': True, 'engineer': True})['enc']['holds']['retryCommandId'] == 'crew:retry'
                                                    and M.state('B4', save={'flight': True})['enc']['holds']['retryCommandId'] == 'travel'
                                                    and M.state('B4', save={'flight': True, 'exit': True, 'readOnly': True})['enc']['holds']['retryCommandId'] is None
                                                    and M.page(combo)['primary'][0] != 'page.route.btn_retry')
SEQ = {q['id']: (q, M.run_sequence(q)) for q in M.SPEC['eventSequences']}
ACC['E241-03 payload, any dictionary order'] = SEQ['EV2'][1]['journal'] == ['冷却失效', '冷却失效']
ACC['E241-03 empty / malformed: 0 exceptions, 0 success'] = SEQ['EV3'][1]['journal'] == [] and len(SEQ['EV3'][1]['diagnostics']) == 7
ACC['E241-03 duplicates / restore / view switch: one end notice'] = SEQ['EV4'][1]['toasts'] == ['遭遇结束 · 已脱离'] and M.surfaces(M.state('N13'))['toast'] is None
ACC['MAIN242 held events consumed without presentation'] = SEQ['EV7'][1]['diagnostics'] == ['held', 'duplicate']
ACC['MAIN244 ended + hold, foreign epoch, spatial fx payload'] = SEQ['EV8'][1]['diagnostics'] == ['held', 'duplicate', 'epoch', 'fx-args'] and SEQ['EV8'][1]['toasts'] == []
ACC['MAIN244 new epoch still records its own events'] = SEQ['EV5'][1]['journal'] == ['发现目标'] and SEQ['EV5'][1]['diagnostics'] == ['epoch']
# E244-01: the four ended + hold cases, then release against the consumed watermarks; a foreign epoch never rolls the current one back
rel_ok, epoch_ok = True, True
for c in rv4['checks']:
    if c['passed']:
        continue
    if c['name'].startswith('ended checkpoint'):
        first = M.consume(json.loads(json.dumps(c['input'])))
        r = json.loads(json.dumps(c['input']))
        r.update(paused=False, modal=None, view='seated' if r['view'] == 'terminal' else r['view'], watermark=first['watermark'], fxWatermark=first['fxWatermark'])
        r['save'] = {k: False for k in r['save']}
        r['enc']['holds'].update(holdReason='none', heldByPause=False, heldByTerminal=False, retryCommandId=None)
        again = M.consume(r)
        rel_ok &= first['toasts'] == first['journal'] == again['toasts'] == again['journal'] == [] and again['fx'] == []
    if c['name'].startswith('foreign epoch'):
        o = M.consume(json.loads(json.dumps(c['input'])))
        epoch_ok = o['watermark'] == (c['input'].get('watermark') or {}) and o['toasts'] == []
ACC['E244-01 ended + hold (4 cases), then release: nothing presented, nothing replayed'] = rel_ok
ACC['E244-01 E1 event on the E2 snapshot: no presentation, watermark unchanged'] = epoch_ok
fs = M.state('B2'); ep = fs['enc']['snapshot']['epoch']
GOOD = {'targetFired': {'eventId': {'epoch': ep, 'sequence': 7}, 'sourceActorId': 'interceptor-1', 'positionCm': [100.0, 0.0, 50.0], 'directionUE': [1.0, 0.0, 0.0], 'effectId': 'muzzle'},
        'ownHit': {'eventId': {'epoch': ep, 'sequence': 3}, 'sourceActorId': 'interceptor-1', 'positionCm': [0.0, 20.0, 40.0], 'normalUE': [0.0, 1.0, 0.0], 'effectId': 'hit'}}


def cues(kind, ev, fwm=None):
    s = _copy.deepcopy(fs); s['enc']['fx'] = {kind: ev if isinstance(ev, list) else [ev]}; s['fxWatermark'] = fwm or {}
    return M.consume(s)['fx']


fx_bad = {}
for kind, g in GOOD.items():
    need = ('sourceActorId', 'effectId', 'positionCm', 'directionUE' if kind == 'targetFired' else 'normalUE')
    for k in need:
        fx_bad['%s without %s' % (kind, k)] = cues(kind, {a: b for a, b in g.items() if a != k})
    for k, v in (('sourceActorId', ''), ('effectId', ''), ('positionCm', [0, float('nan'), 0]), ('positionCm', [0, 0]), ('positionCm', 'here'),
                 (need[3], [0.0, 0.0, 0.0]), (need[3], [float('inf'), 0, 0])):
        fx_bad['%s %s=%r' % (kind, k, v)] = cues(kind, dict(g, **{k: v}))
    fx_bad['%s unknown epoch' % kind] = cues(kind, dict(g, eventId={'epoch': 'E9', 'sequence': 7}))
    fx_bad['%s duplicate of watermark' % kind] = cues(kind, g, {'%s/%s' % (ep, kind): g['eventId']['sequence']})
fx_one = {kind: cues(kind, [g, _copy.deepcopy(g)]) for kind, g in GOOD.items()}
ACC['E244-01 each missing / malformed fx field, unknown epoch, duplicate: zero cues'] = all(v == [] for v in fx_bad.values()) and len(fx_bad) >= 24
ACC['E244-01 one valid new fx event: exactly one cue'] = all(fx_one[k] == M.FX_OF[k] for k in GOOD)
# E244-02: exact centre and a finite near-zero offset hide the arrow and its distance label; ordinary directions keep the arrow in the field
tg0 = next(c for c in rv4['checks'] if c['name'].startswith('zero projected'))['placementInput']
fld = tg0['field']; mx, my = (fld[0] + fld[2]) / 2, (fld[1] + fld[3]) / 2
hid = []
for off in (0.0, 1e-9, -1e-8):
    for behind in (True, False):
        t = dict(tg0['target'], centre=[mx + off, my - off], behind=behind)
        if behind or t.get('kind') != 'frame':
            o = M.place_target(t, fld); hid.append('offscreen_arrow' not in o and 'distance_pill' not in o and o.get('directionUnknown') is True)
inside_ok = True
for i in range(16):
    a = 2 * math.pi * i / 16
    for behind in (True, False):
        t = dict(tg0['target'], centre=[mx + 2000 * math.cos(a), my + 2000 * math.sin(a)], behind=behind)
        o = M.place_target(t, fld); r = o.get('offscreen_arrow')
        inside_ok &= r is not None and fld[0] <= r[0] and r[2] <= fld[2] and fld[1] <= r[1] and r[3] <= fld[3]
ACC['E244-02 exact centre / near-zero: no arrow, no label, no exception'] = bool(hid) and all(hid)
ACC['E244-02 ordinary offscreen / behind directions: arrow inside the field'] = inside_ok


# E244-03: every combination of the installed gates against a transcription of MAIN242 WFEncounterUI::Context / Read
def ctx242(s):
    sv = s['save']; ro = sv['readOnly']; sf = sv['flight'] or sv['engineer'] or sv['exit']; term = s['view'] == 'terminal'
    h = 'read_only' if ro else 'save_failed' if sf else 'pause' if s['paused'] else 'modal' if s['modal'] else 'terminal' if term else 'none'
    rt = None if ro else 'quit' if sv['exit'] else 'crew:retry' if sv['engineer'] else 'travel' if sv['flight'] else None
    return {'holdReason': h, 'heldByPause': s['paused'] or h in ('pause', 'modal'), 'heldByTerminal': term or h == 'terminal', 'retryCommandId': rt if sf and not ro else None}


mism = []
for bits in range(128):
    sv = {k: bool(bits >> i & 1) for i, k in enumerate(('readOnly', 'flight', 'engineer', 'exit'))}
    s = M.state('B4', save=sv, paused=bool(bits & 16), modal='report' if bits & 32 else None, view='terminal' if bits & 64 else 'seated')
    s['enc']['holds'] = {k: None for k in s['enc']['holds']}; s = M.finish(s)
    want = ctx242(s); got = {k: s['enc']['holds'][k] for k in want}
    if got != want or M.hold(s) != want['holdReason'] or M.retry_of(s) != want['retryCommandId']:
        mism.append([bits, got, want])
ACC['E244-03 128 gate combinations: holds and retry equal MAIN242 Context / Read'] = not mism
ev9 = SEQ['EV9'][1]
ACC['E246-01 EV9: unknown source silent, recovery baselines, one valid new event once, stale batch never rewinds'] = \
    all(ev9[k] == SEQ['EV9'][0]['expect'][k] for k in SEQ['EV9'][0]['expect']) and ev9['watermark'] == {'E1': 107}
known_ok = all(not M.known(dict(M.state('R2'), enc=dict(M.state('R2')['enc'], **ch))) for ch in (
    {'available': False}, {'snapshot': dict(M.state('R2')['enc']['snapshot'], active=None)}, {'snapshot': dict(M.state('B2')['enc']['snapshot'], epoch=None)}))
ACC['E246-01 MAIN242 Known: unavailable / active null / active without epoch are not known'] = known_ok
check('acceptance', all(ACC.values()), items=ACC, gateMismatches=mism[:4], fxCues={k: v for k, v in fx_bad.items() if v})

# 8 event sequences equal their expectation and the fixtures
p8 = []
for k, (q, r) in SEQ.items():
    for f in q['expect']:
        if r[f] != q['expect'][f]:
            p8.append([k, f, r[f]])
    fp_ = os.path.join(KIT, 'fixtures', 'events', k + '.json')
    if not os.path.isfile(fp_) or json.load(open(fp_, encoding='utf-8'))['actual'] != json.loads(json.dumps(r)):
        p8.append([k, 'fixture'])
check('eventSequences', not p8 and len(SEQ) == 9, sequences=sorted(SEQ), problems=p8)


# 9 broken-model negative tests (P1's eight kept + the MAIN244 behaviours put back)
def broken(fn):
    def model(s):
        o = M.surfaces(s); fn(s, o); return o
    return model


def neg_fill_normal(s, o):
    if o['compDock']:
        o['compDock'] = {c: v or 'normal' for c, v in o['compDock'].items()}


def neg_track_clear(s, o):
    if M.live(s) and s['view'] in M.PILOT and not s['terminal'] and s['enc']['snapshot']['track'] is None and s['enc']['snapshot']['threat'] in ('hostile', 'threatening'):
        o['target'] = {'kind': 'frame', 'style': 'clear', 'tag': None, 'centre': [1000, 300], 'size': None, 'behind': False}


def neg_ignore_hold(s, o):
    if M.live(s) and M.hold(s) != 'none' and s['enc']['response']['intent'] == 'defend' and not s['terminal']:
        o['intentDock'] = {'label': 'enc.intent.defending', 'icon': 'enc_intent_defend', 'tint': 'accent.teal', 'track': None, 'progress': None, 'executing': True}


def neg_retry_flight_first(s, o):
    if o['page'] and M.live(s) and s['save']['flight'] and M.failure_context(s) in ('engineer', 'exit'):
        o['page'] = dict(o['page'], primary=('page.route.btn_retry', 'C', True))


def neg_threat_fires(s, o):
    if M.live(s) and s['enc']['snapshot']['threat'] == 'threatening':
        o['world'] = o['world'] + ['GP008 muzzle', 'GP008 tracer']


def neg_drop_cold(s, o):
    if o['tab'] and o['tab']['rows']:
        o['tab'] = dict(o['tab'], coldCard=False)


combo_states = [M.state(i, save=sv) for i in ('B2', 'B4', 'A8') for sv in ({'flight': True, 'exit': True}, {'flight': True, 'engineer': True})]
NEG = {}
for name, fn, rule in (('unknownComponentAsNormal', neg_fill_normal, 'E4'), ('nullTrackAsClear', neg_track_clear, 'E4'), ('holdIgnored', neg_ignore_hold, 'E5'),
                       ('retryFlightFirst', neg_retry_flight_first, 'E5'), ('fireFromThreatAlone', neg_threat_fires, 'E5'), ('coldCardDropped', neg_drop_cold, 'E9')):
    NEG[name] = bool([x for x in M.rule_problems(SPEC_STATES + combo_states + ENUM[::9], model=broken(fn)) if x[0] == rule])
orig = {k: getattr(M, k) for k in ('consume', 'presentation_held', '_valid_fx', 'current_epoch')}
EV9Q, EV9D = SEQ['EV9'][0], SEQ['EV9'][0]['expect']['diagnostics']
try:
    M.presentation_held = F1M.presentation_held                          # the frozen fix1 gate: unavailable presents, null hold on an ended encounter presents
    NEG['unavailableOrNullHoldPresents'] = M.run_sequence(EV9Q)['diagnostics'] != EV9D
    M.presentation_held = lambda s: orig['presentation_held'](dict(s, enc=dict(s['enc'], holds=dict(s['enc']['holds'], holdReason=s['enc']['holds'].get('holdReason') or 'none'))))
    NEG['nullHoldReadAsNone'] = M.run_sequence(EV9Q)['toasts'] != EV9Q['expect']['toasts']
    M.presentation_held = orig['presentation_held']
    M.current_epoch = lambda s: s['enc']['snapshot'].get('epoch') or 'E1'   # adopting the event's epoch when the current one is unknown
    NEG['eventEpochAdopted'] = M.run_sequence(EV9Q)['diagnostics'] != EV9D
    M.current_epoch = orig['current_epoch']
    M.consume = lambda s, watermark=None: orig['consume'](dict(s, cursorReady=True), watermark)   # recovery without an explicit baseline
    NEG['noBaselineOnRecovery'] = M.run_sequence(EV9Q)['toasts'] != EV9Q['expect']['toasts']
    M.consume = orig['consume']
    M.presentation_held = lambda s: s['enc']['available'] and s['enc']['snapshot']['active'] and M.hold(s) != 'none'      # the P1 gate (active only)
    NEG['holdGateOnlyWhileActive'] = M.run_sequence(SEQ['EV8'][0])['diagnostics'][:1] != ['held']
    M.presentation_held = orig['presentation_held']
    M._valid_fx = lambda kind, ev: True                                  # the P1 fx check (id only)
    NEG['fxWithoutSpatialPayload'] = M.run_sequence(SEQ['EV8'][0])['diagnostics'][-1:] != ['fx-args']
    M._valid_fx = orig['_valid_fx']
    M.consume = lambda s, watermark=None: orig['consume'](dict(s, enc=dict(s['enc'], snapshot=dict(s['enc']['snapshot'], epoch=None))), watermark)   # no epoch check
    NEG['foreignEpochAccepted'] = M.run_sequence(SEQ['EV8'][0])['diagnostics'][2:3] != ['epoch']
finally:
    for k, v in orig.items():
        setattr(M, k, v)
check('negativeTests', all(NEG.values()), caught=NEG)


# 10 layout (same test as staging-p1, fixed model)
def hit(a, b, eps=0.5):
    return a[0] < b[2] - eps and b[0] < a[2] - eps and a[1] < b[3] - eps and b[1] < a[3] - eps


PLAN = ('threat_strip', 'alert', 'toast', 'component_dock', 'intent_dock', 'target_frame', 'target_tag', 'offscreen_arrow', 'distance_pill')


def layout_problems(states, gp009=False):
    Pq = []
    for s in states:
        R = M.layout(s, gp009=gp009); Pr = M.protected(s); sid = s.get('id', '?')
        for scale in (1.0, 2 / 3):
            r = {k: [round(v * scale) for v in x] for k, x in R.items() if isinstance(x, list)}; p = {k: [round(v * scale) for v in x] for k, x in Pr.items()}
            els = [k for k in r if k in PLAN]
            for i, a in enumerate(els):
                for b_ in els[i + 1:]:
                    if hit(r[a], r[b_]):
                        Pq.append((sid, scale, a, b_))
                if a in ('toast', 'alert') and r[a][1] > 400 * scale:
                    continue
                for k, pr_ in p.items():
                    if hit(r[a], pr_):
                        Pq.append((sid, scale, a, k))
            if 'field' in r:
                f = r['field']
                if f[2] - f[0] < 300 * scale or f[3] - f[1] < 200 * scale:
                    Pq.append((sid, scale, 'field too small', f))
                for k, pr_ in p.items():
                    if hit(f, pr_):
                        Pq.append((sid, scale, 'field', k))
                for a in ('threat_strip', 'alert', 'toast', 'component_dock', 'intent_dock'):
                    if a in r and hit(f, r[a]):
                        Pq.append((sid, scale, 'field', a))
            if s['view'] == 'seated' and not gp009:
                for a in ('component_dock', 'intent_dock'):
                    if a in r and r[a][3] > round(M.L['seat']['dashTopSlate'] * scale):
                        Pq.append((sid, scale, a, 'below dashboard top'))
    return Pq


LONG_ALERT = '保存失败 · 已停在最后确认位置，可在导航页重试保存'
LONG_TOAST = '已切回手动 · C 接管 · 继续前往远望站并检查冷链'
LSTATES = []
for s in SPEC_STATES:
    LSTATES.append(s)
    for tabo in (False, True):
        for al in (None, LONG_ALERT):
            for to in (None, LONG_TOAST):
                v = _copy.deepcopy(s); v['tab'] = tabo; v['alert'] = al; v['toast'] = to if not v.get('events') else v['toast']
                v['id'] = '%s/%d/%d/%d' % (s['id'], tabo, bool(al), bool(to)); LSTATES.append(v)
lp = layout_problems(LSTATES)
zero = M.state('A5'); zero['enc']['target'].update(screen='behind', behind=True)
zf = M.layout(zero)['field']; zero['enc']['target']['projectedCentre'] = {'x': (zf[0] + zf[2]) / 2, 'y': (zf[1] + zf[3]) / 2}   # projection exactly on the field centre
zl = M.layout(zero)
check('layoutNoOverlap', not lp and 'offscreen_arrow' not in zl and zl.get('directionUnknown') is True, combinations=len(LSTATES), zeroDirection=zl.get('directionUnknown'), problems=lp[:12])

# 11 the frozen GP009 positions must still fail the same test
g9 = layout_problems(LSTATES, gp009=True)
kinds = {(x[2], x[3]) for x in g9 if isinstance(x[3], str)}
need = {('threat_strip', 'alert'), ('component_dock', 'terminal_hint'), ('intent_dock', 'instrument_band'), ('field', 'detail')}
check('gp009AsIsConflicts', need <= kinds, found=sorted(need & kinds))

# 12 720p font floor
ft = B.font_table()
check('font720', not [f for f in ft if f['ok'] is False], items=[(f['element'], f['px720']) for f in ft])

# 13 the reused icon is the staging-p1 icon and still equals its SVG raster
p13 = []
svg = open(P('source/svg/icons/enc_intent_defend.svg'), encoding='utf-8').read()
for n in IC.SIZES:
    pth = P('textures/icons/%d/enc_intent_defend.png' % n)
    if not pth.startswith(P1D) or not np.array_equal(np.asarray(Image.open(pth)), np.asarray(IC.raster(svg, n))):
        p13.append(n)
check('iconReused', not p13, problems=p13)

# 14 fixtures equal the fixed model
fx = []
for s in M.SPEC['states']:
    st_p = os.path.join(KIT, 'fixtures', 'states', s['id'] + '.json'); ex_p = os.path.join(KIT, 'fixtures', 'expected', s['id'] + '.json')
    if not (os.path.isfile(st_p) and os.path.isfile(ex_p)):
        fx.append([s['id'], 'missing']); continue
    inp = json.load(open(st_p, encoding='utf-8'))
    if inp != json.loads(json.dumps(M.state(s['id']))):
        fx.append([s['id'], 'input'])
    if json.load(open(ex_p, encoding='utf-8')) != json.loads(json.dumps({'surfaces': M.surfaces(inp), 'layout': M.layout(inp)}, default=list)):
        fx.append([s['id'], 'expected'])
n6 = len(os.listdir(os.path.join(KIT, 'fixtures', 'counter'))); n8 = len(os.listdir(os.path.join(KIT, 'fixtures', 'counter244')))
n4 = len(os.listdir(os.path.join(KIT, 'fixtures', 'counter246')))
check('fixtures', not fx and n6 == 6 and n8 == 8 and n4 == 4, states=len(M.SPEC['states']), counter=n6, counter244=n8, counter246=n4, problems=fx)

# 15 tables: the state table of the fix; ownership / flow / copy table of staging-p1
p15 = []
st_rows = list(csv.DictReader(open(os.path.join(KIT, 'state-table.csv'), encoding='utf-8-sig')))
if list(st_rows[0].keys()) != B.STATE_COLS or len(st_rows) != len(M.SPEC['states']):
    p15.append('state-table')
flow = json.load(open(P('flow/enc_flow.json'), encoding='utf-8'))
if {i for g in flow['groups'] for i in g['states']} != STATE_IDS:
    p15.append('flow')
if len(list(csv.DictReader(open(P('copy-table.csv'), encoding='utf-8-sig')))) != len(M.COPYD['rows']) + len(M.COPYD['installed']):
    p15.append('copy-table')
check('tables', not p15, stateRows=len(st_rows), problems=p15)

# 16 boards of staging-p1 stay valid: the frozen P1 model and the fixed model give the same output for every board state and inset
SURF = ('strip', 'target', 'compDock', 'intentDock', 'cardNext', 'alert', 'toast', 'page', 'tab', 'world', 'hudVisible')   # what the boards draw
DOC = {('S5', 'hold')}                                                    # P1-fix2: S5 hold reads 'unknown' (MAIN242 Known); not drawn, state table updated
p16 = []; compared = 0; doc_seen = set()
for b in B.boards():
    items = [(b['state'], b.get('over', {}))] + [(i['state'], i.get('over', {})) for i in b['insets'] if i.get('state')]
    for sid, over in items:
        o_new = M.surfaces(M.state(sid, **_copy.deepcopy(over))); o_old = P1M.surfaces(P1M.state(sid, **_copy.deepcopy(over)))
        l_new = {k: v for k, v in M.layout(M.state(sid, **_copy.deepcopy(over))).items() if isinstance(v, list)}
        l_old = {k: v for k, v in P1M.layout(P1M.state(sid, **_copy.deepcopy(over))).items() if isinstance(v, list)}
        diff = [k for k in SURF if json.dumps(o_new[k], default=str, sort_keys=True) != json.dumps(o_old[k], default=str, sort_keys=True)]
        if o_new['hold'] != o_old['hold']:
            if (sid, 'hold') in DOC:
                doc_seen.add((sid, 'hold'))
            else:
                diff.append('hold')
        if diff or l_new != l_old:
            p16.append([b['id'], sid, diff, l_new != l_old])
        compared += 1
new_lines = B.seq_lines(); B.M = P1M
try:
    old_lines = B.seq_lines()                                            # board 7 text as staging-p1 drew it (frozen model + frozen spec)
finally:
    B.M = M
if new_lines != old_lines:
    p16.append(['UI4P1-7 lines', new_lines, old_lines])
sheets = json.load(open(P('reports/sheets.json'), encoding='utf-8'))['sheets']
p16 += [s['sheet'] for s in sheets if not os.path.isfile(P('previews/' + s['sheet']))]
check('boardsStillValid', not p16 and compared >= 30, boardStatesCompared=compared, problems=p16, documentedNotDrawn=sorted(doc_seen),
      note='EV8 / EV9 are new and not drawn on board 7; their results are in fixtures/events')

# 17 references by SHA: every reused staging-p1 file, contract, reviews, P1 SUMS
ru = json.load(open(os.path.join(KIT, 'reuse-p1.json'), encoding='utf-8'))
rp = [f['path'] for f in ru['files'] if sha(os.path.join(ROOT, f['path'])) != f['sha256']]
p1_listed = {ln[66:] for ln in open(os.path.join(P1D, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if ln.strip()}
cover = {f['path'][len(B.P1) + 1:] for f in ru['files']} | {f for f in p1_listed if B.fix_owned(f)}
rp += sorted(p1_listed ^ cover)                                          # every staging-p1 file is either reused by SHA or carried by the fix
cref = json.load(open(os.path.join(KIT, 'contract-reference.json'), encoding='utf-8'))
ok17 = (sha(os.path.join(ROOT, B.CONTRACT)) == CONTRACT_SHA and sha(os.path.join(P1D, 'SHA256SUMS.txt')) == P1_SUMS == ru['sha256sums'] == cref['p1Package']['sha256sums']
        and cref['main244']['review']['sha256'] == sha(os.path.join(ROOT, B.REVIEW244)) == REVIEW244_SHA
        and cref['fix1Package']['sha256sums'] == sha(os.path.join(ROOT, B.FIX1, 'SHA256SUMS.txt')) == FIX1_SUMS
        and cref['main246']['review']['sha256'] == REVIEW246_SHA and cref['main246']['receipt']['sha256'] == sha(os.path.join(ROOT, B.RECEIPT246)) == RECEIPT246_SHA)
check('referencesBySha', not rp and ok17 and len(ru['files']) >= 60, reusedP1Files=len(ru['files']), mismatches=rp[:5], p1Sums=P1_SUMS)

# 18 frozen packages untouched (staging-p1 included)
fz = []; counted = {}
for p in FROZEN_PKGS:
    d = os.path.join(ROOT, p); sums = os.path.join(d, 'SHA256SUMS.txt')
    listed = {}
    for ln in open(sums, encoding='utf-8-sig').read().splitlines():
        if ln.strip():
            h, f = ln.split(None, 1); listed[f.strip().lstrip('*').replace('\\', '/')] = h
    actual = {os.path.relpath(os.path.join(a, f), d).replace('\\', '/') for a, _, fs in os.walk(d) for f in fs} - {'SHA256SUMS.txt'}
    badf = [f for f, h in listed.items() if not os.path.isfile(os.path.join(d, f)) or sha(os.path.join(d, f)) != h]
    counted[p.split('/')[-2] + '/' + p.split('/')[-1]] = len(listed)
    if badf or actual - set(listed):
        fz.append([p, badf[:3], sorted(actual - set(listed))[:3]])
check('frozenPackagesUntouched', not fz, packages=counted, problems=fz)

# 19 no new image in the fix package
imgs = [os.path.relpath(os.path.join(a, f), KIT) for a, _, fs in os.walk(KIT) for f in fs if f.lower().endswith(('.png', '.fbx', '.uasset', '.blend', '.tga', '.svg'))]
check('noNewImages', not imgs, images=imgs[:5])

# 20 files and flags
needf = ['README.md', 'contract-reference.json', 'reuse-p1.json', 'diff-vs-p1.json', 'diff-vs-fix1.json', 'state-table.csv', 'source/enc_model.py', 'source/enc_build.py', 'source/enc_check.py',
         'source/enc_spec.json', 'source/enc_copy.json'] + (['manifest.json', 'reports/check-modes.json', 'source/package_enc.py'] if PACKAGE or FROZEN else [])
mis = [f for f in needf if not os.path.isfile(os.path.join(KIT, f))]
fl = []; cm = []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = json.load(open(os.path.join(KIT, 'manifest.json'), encoding='utf-8'))
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed') if m.get(k) is not False] + [k for k in ('candidateOnly', 'prototypeOnly') if m.get(k) is not True]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cm = [k for k, v in json.load(open(os.path.join(KIT, 'reports', 'check-modes.json'), encoding='utf-8'))['modes'].items() if not v['ok']]
check('filesAndFlags', not mis and not fl and not cm, missing=mis, flags=fl, checkerModesFailed=cm)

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
