# ART-UI-04-P1 checks (CPU, read only). Exit 1 if any check fails, 2 if the report path is refused.
# 21 checks: copy IDs / fields, installed code sources, MAIN241 coverage, bindings (43 + 2, planned, installedSource null), rules E1-E10
# over the states and an enumeration, Codex's six counterexamples (P1 gives the required result AND the frozen P0 model still shows the
# old behaviour), the E241-01..03 acceptance items, the event sequences, eight broken-model negative tests, layout at 1080p / 720p with
# measured two-line alerts / notices, the frozen GP009 positions must fail the same layout test, the 720p font floor, the new icon, fixtures,
# tables, boards, reused-asset / contract SHAs, frozen packages, the scope of new assets, files and flags.
# Report policy (same as ART-UI-02 / 03 / 04-P0): a frozen package (SHA256SUMS.txt present) or --package prints to stdout only; --report
# must resolve outside the checked package and outside every frozen package, otherwise exit 2 and nothing is written.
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


if REPORT:                                                               # decided before any work: a refused target writes nothing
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
FROZEN_PKGS = [GA + p for p in ('ART-GP-007-interceptor-concept/staging', 'ART-GP-007-interceptor-concept-r2/staging', 'ART-GP-007-interceptor-concept-r3/staging',
               'ART-GP-007-interceptor-grey-v1/staging-p1', 'ART-GP-007-interceptor-grey-v1/staging-p1-notes', 'ART-GP-007-interceptor-visual-v1/staging-p2',
               'ART-GP-008-combat-feedback-v1/staging-p1', 'ART-GP-009-encounter-hud-v1/staging-p1', 'ART-GP-006-NPC-engineer-v1/staging-p1-r3',
               'ART-GP-006-ROBOT-engineer-v1/staging-p1', 'ART-UI-01-interface-rebuild-v1/staging-b1', 'ART-UI-01-interface-rebuild-v1/staging-b2',
               'ART-UI-01-interface-rebuild-v1/staging-b3', 'ART-UI-02-repair-guidance-proposal/staging-p0', 'ART-UI-02-repair-crew-v1/staging-p1',
               'ART-UI-02-repair-crew-v1/staging-p2', 'ART-UI-03-flight-guidance-proposal/staging-p0', 'ART-UI-03-flight-guidance-v1/staging-p1',
               'ART-FLIGHT-01-flight-visuals-v1/staging-p1', 'ART-FLIGHT-01-flight-visuals-v1/staging-p1-notes', 'ART-UI-04-encounter-guidance-proposal/staging-p0')] + \
              ['Starship-Interior/artifacts/freight-art-v132/staging']
OTHER_COPY = [GA + p for p in ('ART-UI-01-interface-rebuild-v1/staging-b1/copy/copy-table-b1.json', 'ART-UI-01-interface-rebuild-v1/staging-b2/copy/copy-table-b2.json',
              'ART-UI-02-repair-guidance-proposal/staging-p0/copy/copy-table-p0.json', 'ART-UI-02-repair-crew-v1/staging-p1/copy/copy-table-p1.json',
              'ART-UI-02-repair-crew-v1/staging-p2/copy/copy-table-p2.json', 'ART-UI-03-flight-guidance-proposal/staging-p0/copy/copy-table-ff.json',
              'ART-UI-03-flight-guidance-v1/staging-p1/copy/copy-table-ff.json')]
P0_COPY = GA + 'ART-UI-04-encounter-guidance-proposal/staging-p0/copy/copy-table-enc.json'
RT = os.path.join(ROOT, B.RTDIR)
RES = []
U.load(SRC, ROOT)                                                        # real fonts for measured heights


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]))


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def ids_in(x, out):
    if isinstance(x, dict):
        if isinstance(x.get('id'), str):
            out.add(x['id'])
        for v in x.values():
            ids_in(v, out)
    elif isinstance(x, list):
        for v in x:
            ids_in(v, out)
    return out


def resolve(n):
    f, lit = n.split('#', 1)
    p = os.path.join(RT, f)
    return os.path.isfile(p) and lit in open(p, encoding='utf-8', errors='replace').read()


rows = M.COPYD['rows']; inst = M.COPYD['installed']; STATE_IDS = {s['id'] for s in M.SPEC['states']}
# 1 copy IDs
inl_ids = set()
for f in os.listdir(RT):
    if f.endswith('.inl'):
        inl_ids |= set(re.findall(r'\{TEXT\("([a-z0-9_.]+)"\)', open(os.path.join(RT, f), encoding='utf-8', errors='replace').read()))
other = set()
for p in OTHER_COPY:
    ids_in(json.load(open(os.path.join(ROOT, p), encoding='utf-8')), other)
p0ids = {r['id'] for r in json.load(open(os.path.join(ROOT, P0_COPY), encoding='utf-8'))['rows']}
ids = [r['id'] for r in rows]
dup = sorted({i for i in ids if ids.count(i) > 1}); clash = sorted(i for i in ids if i in inl_ids or i in other)
lost = sorted(p0ids - set(ids))
allids = set(ids) | {r['id'] for r in inst}
badret = [r['id'] for r in rows if r['status'] == 'retired' and r.get('replacedBy') not in allids]
miss = [r['id'] for r in inst if r['id'] not in inl_ids]
check('copyIds', not dup and not clash and not lost and not badret and not miss and len(inl_ids) > 100 and len(other) > 100,
      rows=len(rows), statuses={k: sum(1 for r in rows if r['status'] == k) for k in ('keep', 'new', 'retired')}, installedReused=len(inst),
      duplicates=dup, clashes=clash, p0IdsMissing=lost, retiredWithoutReplacement=badret, installedMissing=miss)

# 2 copy fields
NEED = ['id', 'surface', 'scene', 'new', 'fields', 'key', 'source', 'status', 'interface', 'maxChars', 'note']
fp = []
for r in rows:
    if any(k not in r for k in NEED):
        fp.append([r['id'], 'keys']); continue
    if set(re.findall(r'\{(\w+)\}', r['new'])) != set(r['fields']):
        fp.append([r['id'], 'placeholders'])
    if r['key'] is not None:
        fp.append([r['id'], 'key'])
    fixed = re.sub(r'\{\w+\}', '', r['new'])
    if len(fixed) > r['maxChars'] or any(ch.isdigit() for ch in fixed):
        fp.append([r['id'], 'length/digits', fixed])
    if any(b in r['new'] for b in M.BANNED):
        fp.append([r['id'], 'banned'])
    if not set(r['interface']) <= {'IF-%d' % i for i in range(25, 36)}:
        fp.append([r['id'], 'interface'])
    if not set(r['scene']) <= STATE_IDS:
        fp.append([r['id'], 'scene'])
check('copyFields', not fp, problems=fp)

# 3 installed code sources
bd = json.load(open(os.path.join(KIT, 'bindings.json'), encoding='utf-8'))
needles = [v['source'] for v in M.INST.values() if '#' in v.get('source', '') and v['source'].split('#')[0].endswith(('.cpp', '.inl', '.h'))]
needles += [r['codeSource'] for r in inst] + [b['installedSource'] for b in bd['installed']] + [c['installedSource'] for c in bd['commands'] if c['installedSource']]
bad = [n for n in needles if not resolve(n)]
check('codeSources', not bad and len(needles) >= 30, needles=len(needles), unresolved=bad)

# 4 MAIN241 coverage: topics, retained P0 IDs, addCases, R3 semantics
contract = json.load(open(os.path.join(ROOT, B.CONTRACT), encoding='utf-8'))
TOPICS = ['威胁/识别', '应对选择', '执行/受阻', '组件受损', '独立冷链维修共存', '目标丢失', '暂停/失败/只读', '读档恢复', '结果未确认', '玩家C接回货运']
cov = M.SPEC['main241Coverage']
p0states = {s['id'] for s in json.load(open(os.path.join(ROOT, GA, 'ART-UI-04-encounter-guidance-proposal/staging-p0/source/enc_spec.json'), encoding='utf-8'))['states']}
ADD = {'逐字段未知与部分组件快照': ['N1', 'C1', 'N2'], '执行中保存失败/只读/终端冻结与恢复': ['S3', 'N3', 'N4', 'N5', 'N6', 'EV6', 'EV7'], '组件事件载荷/空事件/重复事件': ['EV2', 'EV3', 'EV4'],
       '遭遇结束但仍有真实故障': ['N8'], '无战斗冷却映射但已有冷链维修': ['N9'], '长警示两行与两行通知同时出现': ['N10']}
seq_ids = {q['id'] for q in M.SPEC['eventSequences']}
p4 = [t for t in TOPICS if not set(cov.get(t, [])) or not set(cov[t]) <= STATE_IDS]
p4 += ['p0 ids lost: %s' % sorted(p0states - STATE_IDS)] if p0states - STATE_IDS else []
p4 += [k for k, v in ADD.items() if not set(v) <= STATE_IDS | seq_ids or k not in contract['stateChanges']['addCases']]
nav_enum = set(contract['interfaces'][8]['fields']['navResume'].split('|')) - {'null'}
p4 += ['navResume %s' % s['id'] for s in M.SPEC['states'] if M.state(s['id'])['enc']['result']['navResume'] not in nav_enum | {None}]
r3 = M.state('R3')
if r3['enc']['result']['navResume'] != 'resumed_by_player' or not r3['flight']['navRunning'] or M.surfaces(r3)['toast']['text'] != M.COPY['notice.takeover']:
    p4.append('R3 is not the player takeover')
check('main241Coverage', not p4 and len(STATE_IDS) >= 50, topics={t: cov[t] for t in TOPICS}, addCases=ADD, problems=p4)

# 5 bindings: exactly the contract fields (+ two IF-32 additions), all planned with installedSource null; commands click-only
want = [(i['bindingPrefix'] + '.' + k) for i in contract['interfaces'] for k in list(i['fields']) + list(i.get('additionalFields', {}))]
have = [f['path'] for f in bd['fields']]
p5 = []
if sorted(want) != sorted(have) or len(have) != 45:
    p5.append(['fields', sorted(set(want) ^ set(have)), len(have)])
p5 += [f['path'] for f in bd['fields'] if f['planned'] is not True or f['installedSource'] is not None]
added = sorted(f['path'] for f in bd['fields'] if f['added'])
if added != ['encounter.holds.holdReason', 'encounter.holds.retryCommandId']:
    p5.append(['added', added])
enc_cmds = [c for c in bd['commands'] if c['id'].startswith('encounter:')]
if sorted(c['id'] for c in enc_cmds) != ['encounter:defend', 'encounter:escape'] or any(c['key'] is not None or c['installedSource'] is not None for c in enc_cmds):
    p5.append('encounter commands')
if bd['binding'] != {'mode': 'navigation_page', 'commands': {'escape': 'encounter:escape', 'defend': 'encounter:defend'}, 'keys': None}:
    p5.append('binding')
known = set(have) | {b['path'] for b in bd['installed']}
for e in bd['elements']:
    for b in e['binds']:
        if not (b in known or (b.endswith('.*') and any(k.startswith(b[:-2]) for k in known)) or b.split('.')[0] in ('flight', 'save')):
            p5.append(['element bind', e['element'], b])
check('bindings', not p5, fields=len(have), added=added, elements=len(bd['elements']), commands=[c['id'] for c in bd['commands']], problems=p5)

# 6 rules over the states and the enumeration
SPEC_STATES = [M.state(s['id']) for s in M.SPEC['states']]
ENUM = M.enumerate_states()
pr = M.rule_problems(SPEC_STATES) + M.rule_problems(ENUM)
check('rules', not pr, specStates=len(SPEC_STATES), enumerated=len(ENUM), problems=pr[:10])

# 7 Codex's six counterexamples: P1 gives the required result; the frozen P0 model still shows the old behaviour
rv = json.load(open(os.path.join(ROOT, B.REVIEW), encoding='utf-8'))
spec0 = importlib.util.spec_from_file_location('enc_model_p0', os.path.join(ROOT, B.P0, 'source', 'enc_model.py'))
P0M = importlib.util.module_from_spec(spec0); spec0.loader.exec_module(P0M)
CX = {}
for f in rv['findings']:
    n, inp = f['name'], f['input']
    try:
        o0 = P0M.surfaces(inp); exc0 = None
    except Exception as ex:
        o0, exc0 = None, type(ex).__name__
    s = M.from_p0(inp)
    try:
        o = M.surfaces(s); exc1 = None
    except Exception as ex:
        o, exc1 = None, type(ex).__name__
    if n == 'missing_component_defaults_to_normal':
        new = o['compDock'] == {'propulsion': 'degraded', 'sensor': None, 'power': None, 'cooling': None, 'weapon': None}
        old = o0['compDock'] == f['observed']
    elif n == 'missing_track_defaults_to_clear':
        new = o['target'] is None
        old = o0['target'] == f['observed']
    elif n == 'unknown_encounter_still_allows_takeover':
        new = o['page']['primary'][2] is False and o['page']['group'] is None and o['cardNext'] is None and o['intentDock'] is None
        old = o0['page']['primary'] == tuple(f['observed']['primary']) and o0['page']['primary'][2] is True
    elif n == 'save_failure_keeps_executing_caption_and_fire_suggestion':
        new = (o['intentDock'] is None or not o['intentDock']['executing']) and not any(c in w for w in o['world'] for c in M.CUE) and o['page']['primary'][0] == 'page.route.btn_retry' and o['page']['group'] is None
        old = o0['intentDock']['label'] == 'enc.intent.defending' and any('muzzle' in w for w in o0['world'])
    elif n == 'component_event_uses_first_nonempty_snapshot_entry':
        new = o['journal'] == '冷却失效'
        old = o0['journal'] == f['observed']
    elif n == 'empty_component_event_crashes_reference_model':
        new = exc1 is None and o['journal'] is None and any(d[0] == 'args' for d in o['diagnostics'])
        old = exc0 == f['observed']
    else:
        new = old = False
    fx_p = os.path.join(KIT, 'fixtures', 'counter', n + '.json')
    stored = os.path.isfile(fx_p) and json.load(open(fx_p, encoding='utf-8'))['p1Output']['journal'] == (o['journal'] if o else None)
    CX[n] = {'p1Required': bool(new) and exc1 is None, 'p0OldBehaviourShown': bool(old), 'fixture': bool(stored)}
check('counterexamples', len(CX) == 6 and all(all(v.values()) for v in CX.values()) and sha(os.path.join(ROOT, B.REVIEW)) == REVIEW_SHA, results=CX)

# 8 E241 acceptance items, each as a concrete assertion
ACC = {}
c1 = M.surfaces(M.state('C1'))['compDock']
ACC['E241-01 one component known'] = c1['propulsion'] == 'degraded' and all(c1[k] is None for k in ('sensor', 'power', 'cooling', 'weapon'))
ACC['E241-01 track null no clear frame'] = M.surfaces(M.state('N1'))['target'] is None
s5 = M.surfaces(M.state('S5'))
ACC['E241-01 unknown threat no advice / command'] = s5['cardNext'] is None and s5['intentDock'] is None and s5['page']['group'] is None and s5['page']['primary'][2] is False
a0, u0 = M.surfaces(M.state('A0')), M.surfaces(M.state('U0'))
ACC['E241-01 no encounter keeps installed navigation'] = a0['cardNext'] == ('installed', None) and u0['page']['primary'] == ('page.route.btn_takeover', 'C', True) and u0['strip'] is None
fire = [{'eventId': {'epoch': 'E1', 'sequence': 7}, 'sourceActorId': 'x', 'positionCm': [0, 0, 0], 'effectId': 'muzzle'}]
holdok, resumeok = True, True
for sid in ('B2', 'B4'):
    for over in ({'save': {'flight': True}}, {'view': 'terminal'}, {'paused': True}, {'save': {'readOnly': True}}):
        s = M.state(sid, **over); s['enc']['fx']['targetFired'] = fire
        o = M.surfaces(s)
        if (o['intentDock'] and o['intentDock']['executing']) or any(c in w for w in o['world'] for c in M.CUE) or (o['toast'] and '遭遇结束' in o['toast']['text']):
            holdok = False
        held = M.consume(s)                                              # the held event still advances the fx watermark
        r = M.state(sid); r['enc']['fx']['targetFired'] = fire; r['fxWatermark'] = held['fxWatermark']
        ro = M.surfaces(r)
        if any(c in w for w in ro['world'] for c in M.CUE):
            resumeok = False                                             # the held fire event is not replayed on resume
ACC['E241-02 escaping / defending held by save failure / terminal / pause / read-only'] = holdok
ACC['E241-02 resume does not replay held fire'] = resumeok
ACC['E241-02 no executing / success before a successful retry'] = all(not (M.surfaces(M.state(i))['intentDock'] or {}).get('executing') for i in ('S3', 'N3', 'N4'))
ACC['E241-02 threatening without a new targetFired: no fire cue'] = all(not any(c in w for w in M.surfaces(M.state(i))['world'] for c in M.CUE) for i in ('A7', 'A8', 'B1', 'B2', 'B4'))
pg = {i: M.surfaces(M.state(i))['page'] for i in ('S3', 'N3', 'N4')}
n7 = M.state('N7'); n7v = M.state('N7', paused=False, view='seated')
ACC['E241-02 retry only for the actual failure context'] = (pg['S3']['primary'][0] == 'page.route.btn_retry' and pg['N3']['reason'] == 'enc.page.retry_crew' and pg['N3']['primary'][2] is False
                                                           and pg['N4']['reason'] is None and pg['N4']['primary'][2] is False and M.page(n7v)['reason'] == 'enc.page.retry_menu'
                                                           and n7['enc']['holds']['retryCommandId'] == 'quit' and M.state('N4')['enc']['holds']['retryCommandId'] is None)
SEQ = {q['id']: (q, M.run_sequence(q)) for q in M.SPEC['eventSequences']}
ACC['E241-03 payload, any dictionary order'] = SEQ['EV2'][1]['journal'] == ['冷却失效', '冷却失效']
ACC['E241-03 empty / malformed: 0 exceptions, 0 success'] = SEQ['EV3'][1]['journal'] == [] and SEQ['EV3'][1]['toasts'] == [] and len(SEQ['EV3'][1]['diagnostics']) == 7
ACC['E241-03 duplicates / restore / view switch: one end notice'] = SEQ['EV4'][1]['toasts'] == ['遭遇结束 · 已脱离'] and M.surfaces(M.state('N13'))['toast'] is None
ACC['E241-03 legal new events each once'] = SEQ['EV1'][1]['journal'] == SEQ['EV1'][0]['expect']['journal'] and SEQ['EV5'][1]['journal'] == ['发现目标']
ACC['MAIN242 stale lower batch never repeats the end notice'] = SEQ['EV4'][1]['diagnostics'].count('duplicate') == 6 and len(SEQ['EV4'][1]['toasts']) == 1
ACC['MAIN242 held events consumed without presentation, no catch-up'] = SEQ['EV7'][1]['diagnostics'] == ['held', 'duplicate'] and SEQ['EV7'][1]['journal'] == ['遭遇结束 · 已脱离']
check('e241Acceptance', all(ACC.values()), items=ACC)

# 9 event sequences equal their expectation and the stored fixtures
p9 = []
for k, (q, r) in SEQ.items():
    for f in q['expect']:
        if r[f] != q['expect'][f]:
            p9.append([k, f, r[f]])
    fp_ = os.path.join(KIT, 'fixtures', 'events', k + '.json')
    if not os.path.isfile(fp_) or json.load(open(fp_, encoding='utf-8'))['actual'] != json.loads(json.dumps(r)):
        p9.append([k, 'fixture'])
check('eventSequences', not p9 and len(SEQ) == 7, sequences=sorted(SEQ), problems=p9)


# 10 broken-model negative tests: each must make its rule / test fail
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
    if M.live(s) and M.hold(s) not in ('none',) and s['enc']['response']['intent'] == 'defend' and not s['terminal']:
        o['intentDock'] = {'label': 'enc.intent.defending', 'icon': 'enc_intent_defend', 'tint': 'accent.teal', 'track': None, 'progress': None, 'executing': True}


def neg_retry_always_c(s, o):
    if o['page'] and M.failure_context(s) in ('engineer', 'exit', 'read_only'):
        o['page'] = dict(o['page'], primary=('page.route.btn_retry', 'C', True))


def neg_threat_fires(s, o):
    if M.live(s) and s['enc']['snapshot']['threat'] == 'threatening':
        o['world'] = o['world'] + ['GP008 muzzle', 'GP008 tracer']


def neg_drop_cold(s, o):
    if o['tab'] and o['tab']['rows']:
        o['tab'] = dict(o['tab'], coldCard=False)


NEG = {}
for name, fn, rule in (('unknownComponentAsNormal', neg_fill_normal, 'E4'), ('nullTrackAsClear', neg_track_clear, 'E4'), ('holdIgnored', neg_ignore_hold, 'E5'),
                       ('retryAlwaysC', neg_retry_always_c, 'E5'), ('fireFromThreatAlone', neg_threat_fires, 'E5'), ('coldCardDropped', neg_drop_cold, 'E9')):
    NEG[name] = bool([x for x in M.rule_problems(SPEC_STATES + ENUM[::9], model=broken(fn)) if x[0] == rule])
orig_entry, orig_consume = M.entry, M.consume
holder = {}


def p0_entry(ev):                                                        # the P0 behaviour: first non-empty entry of the current components
    if ev['kind'] == 'component':
        k, v = next(kv for kv in (holder['c'] or {}).items() if kv[1])
        return M.fmt('enc.log.component', component=M.COPY['enc.comp.' + k], cstate=M.COPY[M.CSTATE[v]])
    return orig_entry(ev)


def p0_consume(s, watermark=None):
    holder['c'] = s['enc']['components']
    return orig_consume(s, watermark)


try:
    M.entry, M.consume = p0_entry, p0_consume
    NEG['journalFromFirstEntry'] = M.run_sequence(SEQ['EV2'][0])['journal'] != ['冷却失效', '冷却失效']
finally:
    M.entry, M.consume = orig_entry, orig_consume
try:                                                                     # no watermark: every delivery counts as new
    M.consume = lambda s, watermark=None: orig_consume(s, watermark={})
    NEG['noDedupe'] = M.run_sequence(SEQ['EV4'][0])['toasts'] != ['遭遇结束 · 已脱离']
finally:
    M.consume = orig_consume
check('negativeTests', all(NEG.values()), caught=NEG)


# 11 layout: plan elements never overlap each other or the installed panels at 1080p / 720p; measured stack; field usable; seated docks above the dashboard
def hit(a, b, eps=0.5):
    return a[0] < b[2] - eps and b[0] < a[2] - eps and a[1] < b[3] - eps and b[1] < a[3] - eps


PLAN = ('threat_strip', 'alert', 'toast', 'component_dock', 'intent_dock', 'target_frame', 'target_tag', 'offscreen_arrow', 'distance_pill')


def layout_problems(states, gp009=False):
    P = []
    for s in states:
        R = M.layout(s, gp009=gp009); Pr = M.protected(s); sid = s.get('id', '?')
        for scale in (1.0, 2 / 3):
            r = {k: [round(v * scale) for v in x] for k, x in R.items() if isinstance(x, list)}; p = {k: [round(v * scale) for v in x] for k, x in Pr.items()}
            els = [k for k in r if k in PLAN]
            for i, a in enumerate(els):
                for b_ in els[i + 1:]:
                    if hit(r[a], r[b_]):
                        P.append((sid, scale, a, b_))
                if a in ('toast', 'alert') and r[a][1] > 400 * scale:
                    continue                                              # installed bottom notification, not moved by this plan
                for k, pr_ in p.items():
                    if hit(r[a], pr_):
                        P.append((sid, scale, a, k))
            if 'field' in r:
                f = r['field']
                if f[2] - f[0] < 300 * scale or f[3] - f[1] < 200 * scale:
                    P.append((sid, scale, 'field too small', f))
                for k, pr_ in p.items():
                    if hit(f, pr_):
                        P.append((sid, scale, 'field', k))
                for a in ('threat_strip', 'alert', 'toast', 'component_dock', 'intent_dock'):
                    if a in r and hit(f, r[a]):
                        P.append((sid, scale, 'field', a))
                for a in ('target_frame', 'target_tag', 'offscreen_arrow', 'distance_pill'):
                    if a in r and not gp009 and not (f[0] - 1 <= r[a][0] and r[a][2] <= f[2] + 1 and f[1] - 1 <= r[a][1] and r[a][3] <= f[3] + 1):
                        P.append((sid, scale, a, 'outside field'))
            if s['view'] == 'seated' and not gp009:
                for a in ('component_dock', 'intent_dock'):
                    if a in r and r[a][3] > round(M.L['seat']['dashTopSlate'] * scale):
                        P.append((sid, scale, a, 'below dashboard top'))
    return P


LONG_ALERT = '保存失败 · 已停在最后确认位置，可在导航页重试保存'
LONG_TOAST = '已切回手动 · C 接管 · 继续前往远望站并检查冷链'
LSTATES = []
for s in SPEC_STATES:
    LSTATES.append(s)
    for tabo in (False, True):
        for al in (None, '保存失败 · 航行已暂停', LONG_ALERT):
            for to in (None, '已启航 · 到站自动停靠', LONG_TOAST):
                v = _copy.deepcopy(s); v['tab'] = tabo; v['alert'] = al; v['toast'] = to if not v.get('events') else v['toast']
                v['id'] = '%s/tab%d/alert%d/toast%d' % (s['id'], tabo, 0 if not al else len(al), 0 if not to else len(to))
                LSTATES.append(v)
lp = layout_problems(LSTATES)
n10 = M.layout(M.state('N10'))
stack = n10['alert'][1] == 92 and abs(n10['toast'][1] - (n10['alert'][3] + 12)) < 0.01 and n10['alert'][3] - n10['alert'][1] > 60 and n10['toast'][3] - n10['toast'][1] > 60
check('layoutNoOverlap', not lp and stack, combinations=len(LSTATES), resolutions=['1920x1080', '1280x720'], measuredStackN10={k: [round(v) for v in n10[k]] for k in ('threat_strip', 'alert', 'toast')},
      problems=lp[:12])

# 12 the frozen GP009 positions against the installed HUD must fail the same test
g9 = layout_problems(LSTATES, gp009=True)
kinds = sorted({(x[2], x[3]) for x in g9 if isinstance(x[3], str)})
need = {('threat_strip', 'alert'), ('component_dock', 'terminal_hint'), ('intent_dock', 'instrument_band'), ('field', 'detail')}
found = {k for k in need if k in kinds}
check('gp009AsIsConflicts', found == need, conflictsFound=len(g9), found=sorted(found))

# 13 720p font floor
ft = B.font_table()
low = [f for f in ft if f['ok'] is False]
check('font720', not low and len([f for f in ft if f['class'] == 'retired' and f['px720'] < 14]) == 2, items=[(f['element'], f['px720']) for f in ft], belowFloor=low)

# 14 the new icon: SVG is the source, sizes, straight alpha, transparent border, single colour, distinct from what it must not be confused with
p14 = []; iou = {}
svgp = os.path.join(KIT, 'source', 'svg', 'icons', IC.NAME + '.svg')
svg = open(svgp, encoding='utf-8').read() if os.path.isfile(svgp) else ''
if '<text' in svg or '<image' in svg or 'stroke-width="4.2"' not in svg:
    p14.append('svg content')
for n in IC.SIZES:
    pth = os.path.join(KIT, 'textures', 'icons', str(n), IC.NAME + '.png')
    im = Image.open(pth); a = np.asarray(im)
    if im.mode != 'RGBA' or im.size != (n, n) or a.dtype != np.uint8:
        p14.append([n, 'format']); continue
    al = a[..., 3]
    if max(al[:2].max(), al[-2:].max(), al[:, :2].max(), al[:, -2:].max()) != 0:
        p14.append([n, 'outer 2 px not transparent'])
    if (a[..., :3] != 255).any():
        p14.append([n, 'RGB not uniform white (bleed / tint)'])
    if al.max() != 255 or len(np.unique(al)) < 10 or not (0.12 < (al / 255.0).mean() < 0.45):
        p14.append([n, 'alpha range / coverage', float((al / 255.0).mean())])
    if not np.array_equal(a, np.asarray(IC.raster(svg, n))):
        p14.append([n, 'PNG differs from the SVG raster'])
    if n == 48:
        mine = al > 127
        for k, p in U.load(SRC, ROOT)[1].items():
            if k.startswith(('tgt_', 'dmg_')) or k in ('route', 'progress', 'error', 'ok', 'pause', 'warning', 'repair', 'ship'):
                o = np.asarray(Image.open(p).convert('RGBA').resize((48, 48), Image.LANCZOS))[..., 3] > 127
                iou[k] = round(float((mine & o).sum()) / max(1, float((mine | o).sum())), 3)
        if max(iou.values()) >= 0.5 or max(v for k, v in iou.items() if k.startswith('dmg_weapon')) >= 0.3:
            p14.append(['iou', max(iou.items(), key=lambda kv: kv[1])])
check('iconIntentDefend', not p14 and len(iou) >= 26, problems=p14, maxIoU=max(iou.items(), key=lambda kv: kv[1]) if iou else None,
      weaponIoU={k: v for k, v in iou.items() if k.startswith('dmg_weapon')})

# 15 fixtures equal the model
fx = []
for s in M.SPEC['states']:
    st_p = os.path.join(KIT, 'fixtures', 'states', s['id'] + '.json'); ex_p = os.path.join(KIT, 'fixtures', 'expected', s['id'] + '.json')
    if not (os.path.isfile(st_p) and os.path.isfile(ex_p)):
        fx.append([s['id'], 'missing']); continue
    inp = json.load(open(st_p, encoding='utf-8'))
    if inp != json.loads(json.dumps(M.state(s['id']))):
        fx.append([s['id'], 'input'])
    now = json.loads(json.dumps({'surfaces': M.surfaces(inp), 'layout': M.layout(inp)}, default=list))
    if json.load(open(ex_p, encoding='utf-8')) != now:
        fx.append([s['id'], 'expected'])
check('fixtures', not fx and len(os.listdir(os.path.join(KIT, 'fixtures', 'counter'))) == 6, states=len(M.SPEC['states']), problems=fx)

# 16 tables
p16 = []
st_rows = list(csv.DictReader(open(os.path.join(KIT, 'state-table.csv'), encoding='utf-8-sig')))
if list(st_rows[0].keys()) != B.STATE_COLS or len(st_rows) != len(M.SPEC['states']):
    p16.append('state-table')
own = list(csv.DictReader(open(os.path.join(KIT, 'ownership.csv'), encoding='utf-8-sig')))
owners = ' '.join(r['item'] + r['owner'] + r['alsoShown'] for r in own)
for word in ('威胁条', '目标框', '组件面板', '应对面板', '导航页', 'Tab', '日志', '状态卡', '暂缓', '重试', '冷链', 'GP008'):
    if word not in owners:
        p16.append('ownership lacks ' + word)
flow = json.load(open(os.path.join(KIT, 'flow', 'enc_flow.json'), encoding='utf-8'))
if {i for g in flow['groups'] for i in g['states']} != STATE_IDS:
    p16.append(['flow', sorted(STATE_IDS ^ {i for g in flow['groups'] for i in g['states']})])
cr = list(csv.DictReader(open(os.path.join(KIT, 'copy-table.csv'), encoding='utf-8-sig')))
if len(cr) != len(rows) + len(inst):
    p16.append('copy-table')
check('tables', not p16, stateRows=len(st_rows), ownershipRows=len(own), copyRows=len(cr), problems=p16)

# 17 boards: 5-8 flow boards with 720p frames, background view = state view, seated boards on non-quantum captures, key states covered
sh = json.load(open(os.path.join(KIT, 'reports', 'sheets.json'), encoding='utf-8'))
p17 = []; covered = set()
for b in sh['sheets']:
    pth = os.path.join(KIT, 'previews', b['sheet'])
    if not os.path.isfile(pth) or list(Image.open(pth).size) != b['size']:
        p17.append([b['sheet'], 'png']); continue
    f720 = os.path.join(KIT, 'reports', 'layout-720p', b['board'] + '-720p.png')
    if not os.path.isfile(f720) or Image.open(f720).size != (1280, 720):
        p17.append([b['board'], '720p'])
    if B.CAP_VIEW[b['bgKey']] != b['view']:
        p17.append([b['board'], 'view', b['view'], B.CAP_VIEW[b['bgKey']]])
    if b['view'] == 'seated' and b['bgKey'] not in B.QUANTUM_FREE:
        p17.append([b['board'], 'quantum background'])
    covered.add(b['state']); covered |= {t.split(' ')[0] for t in b['insets']}
    pr_ = M.protected(M.state(b['state']))
    for k, r in b['boxes1080'].items():
        if r[0] < 0 or r[1] < 0 or r[2] > 1920 or r[3] > 1080:
            p17.append([b['board'], k, 'outside'])
        if k in ('threat_strip', 'component_dock', 'intent_dock', 'target_frame', 'target_tag', 'offscreen_arrow', 'distance_pill'):
            for pk, prr in pr_.items():
                if hit(r, prr):
                    p17.append([b['board'], k, pk])
for need_ in ('S3', 'S5', 'R5', 'R2', 'N9', 'B2', 'A5', 'D2'):
    if need_ not in covered:
        p17.append(['state not on a board', need_])
if not os.path.isfile(os.path.join(KIT, 'previews', sh['iconSheet'])):
    p17.append('icon sheet')
check('boards', 5 <= len(sh['sheets']) <= 8 and not p17, boards=[b['board'] for b in sh['sheets']], problems=p17)

# 18 reused assets / screenshots / contract / P0 by SHA
ra = json.load(open(os.path.join(KIT, 'reused-assets.json'), encoding='utf-8'))
rp = [a['path'] for a in ra['assets'] + ra['installedHud'] + ra['screenshots'] if sha(os.path.join(ROOT, a['path'])) != a['sha256']]
rp += [a['path'] for a in ra['assets'] if not a['shaVerified']]
cref = json.load(open(os.path.join(KIT, 'contract-reference.json'), encoding='utf-8'))
csha = sha(os.path.join(ROOT, B.CONTRACT)); p0s = sha(os.path.join(ROOT, B.P0, 'SHA256SUMS.txt'))
okref = csha == CONTRACT_SHA == cref['contract']['sha256'] and p0s == B.P0_SUMS == cref['p0Package']['sha256sums'] and cref['originalContract']['sha256'] == sha(os.path.join(ROOT, B.CONTRACT0))
check('referencesBySha', not rp and okref, assets=len(ra['assets']), mismatches=rp[:5], contractSha256=csha, pinned=CONTRACT_SHA, p0Sums=p0s)

# 19 frozen packages untouched
fz = []; counted = {}
for p in FROZEN_PKGS:
    d = os.path.join(ROOT, p); sums = os.path.join(d, 'SHA256SUMS.txt')
    if not os.path.isfile(sums):
        fz.append([p, 'SHA256SUMS.txt missing']); continue
    listed = {}
    for ln in open(sums, encoding='utf-8-sig').read().splitlines():
        if ln.strip():
            h, f = ln.split(None, 1); listed[f.strip().lstrip('*').replace('\\', '/')] = h
    actual = {os.path.relpath(os.path.join(a, f), d).replace('\\', '/') for a, _, fs in os.walk(d) for f in fs} - {'SHA256SUMS.txt'}
    badf = [f for f, h in listed.items() if not os.path.isfile(os.path.join(d, f)) or sha(os.path.join(d, f)) != h]
    extra = sorted(actual - set(listed))
    counted[p.split('/')[-2] + '/' + p.split('/')[-1]] = {'files': len(listed), 'sumsSha256': sha(sums)}
    if badf or extra:
        fz.append([p, badf[:3], extra[:3]])
check('frozenPackagesUntouched', not fz, packages=counted, problems=fz)

# 20 scope of new assets: exactly the two icon PNGs as runtime images; other images are boards / 720p frames / flow diagram
imgs = [os.path.relpath(os.path.join(a, f), KIT).replace('\\', '/') for a, _, fs in os.walk(KIT) for f in fs if f.lower().endswith(('.png', '.fbx', '.uasset', '.blend', '.tga'))]
runtime = sorted(p for p in imgs if p.startswith('textures/'))
other_img = [p for p in imgs if not p.startswith(('textures/', 'previews/', 'reports/layout-720p/', 'prep/')) and p != 'flow/flow-diagram.png']
lay = json.load(open(os.path.join(KIT, 'layout.json'), encoding='utf-8'))
fl20 = [k for k in ('unrealVerified', 'gpuVerified', 'installed') if lay.get(k) is not False]
check('newAssetScope', runtime == ['textures/icons/48/enc_intent_defend.png', 'textures/icons/64/enc_intent_defend.png'] and not other_img and not fl20,
      runtimeImages=runtime, unexpected=other_img, layoutFlags=fl20)

# 21 files and flags
needf = ['README.md', 'contract-reference.json', 'bindings.json', 'state-table.csv', 'ownership.csv', 'copy-table.csv', 'copy/copy-table-enc-p1.json', 'reuse-table.csv',
         'reused-assets.json', 'layout.json', 'flow/enc_flow.json', 'flow/flow-diagram.svg', 'flow/flow-diagram.png', 'reports/sheets.json',
         'source/enc_model.py', 'source/enc_build.py', 'source/enc_check.py', 'source/enc_icon.py', 'source/enc_spec.json', 'source/enc_copy.json'] + \
        (['manifest.json', 'reports/check-modes.json', 'source/package_enc.py'] if PACKAGE or FROZEN else [])
mis = [f for f in needf if not os.path.isfile(os.path.join(KIT, f))]
svgs = [f for a, _, fs in os.walk(os.path.join(KIT, 'source', 'svg')) for f in fs if f.endswith('.svg')]
fl = []; cm = []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = json.load(open(os.path.join(KIT, 'manifest.json'), encoding='utf-8'))
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed') if m.get(k) is not False] + [k for k in ('candidateOnly', 'prototypeOnly') if m.get(k) is not True]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cm = [k for k, v in json.load(open(os.path.join(KIT, 'reports', 'check-modes.json'), encoding='utf-8'))['modes'].items() if not v['ok']]
check('filesAndFlags', not mis and not fl and not cm and len(svgs) >= 30, missing=mis, svgs=len(svgs), flags=fl, checkerModesFailed=cm)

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
