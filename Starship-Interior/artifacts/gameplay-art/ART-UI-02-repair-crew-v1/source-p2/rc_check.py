# ART-UI-02-P2 checks (CPU, read only). Exit 1 if any check fails, 2 if the report path is refused.
# Copy table, flow spec, code sources, the hand-written contract cases (MAIN228 E228-01/02/04, MAIN229), IF-17 event sequences,
# rules over every combination of existing states, three-surface repetition, readings, text fit, 1080p / 720p layout and the
# seated instrument band, the 720p font floor, device-screen layout, fixtures, bindings, reused-asset SHAs, boards and files.
# Report policy (MAIN229 E229-TOOL): a frozen package (SHA256SUMS.txt present) or --package prints to stdout only; --report must
# resolve outside the checked package and outside every frozen package (links into them included), otherwise exit 2, nothing written.
# A work directory without --report writes <kit>/reports/check.json.
# Usage: python rc_check.py <kit or package dir> <游戏 root> [--package] [--report <file outside any package>]
import sys, os, re, json, itertools, csv, hashlib
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), 'source'))
import ui_dl as D, ui_common as U, ui_screens as S, rc_model as RM, rc_build as RB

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
UI01 = os.path.join(ROOT, 'Starship-Interior/artifacts/gameplay-art/ART-UI-01-interface-rebuild-v1')
P0COPY = os.path.join(ROOT, RB.P0COPY)
RT = os.path.join(ROOT, RB.RTDIR)
RES = []


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]))


def J(x):
    return json.loads(json.dumps(x, ensure_ascii=False, default=list))


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


spec, icons, _, _ = U.load(SRC, ROOT)
C = S.Ctx(spec['tokens'], icons)
rc, b2, b1, allc = RB.copies(SRC, ROOT)
copyd = json.load(open(os.path.join(SRC, 'rc_copy.json'), encoding='utf-8'))
rows = copyd['rows']
flow = json.load(open(os.path.join(SRC, 'rc_flow.json'), encoding='utf-8'))
RB.FLOW = flow
p0rows = json.load(open(P0COPY, encoding='utf-8'))['rows']
p0ids = {r['id'] for r in p0rows}
runtime = '\n'.join(open(os.path.join(RT, f), encoding='utf-8', errors='replace').read() for f in os.listdir(RT) if f.endswith(('.cpp', '.inl', '.h')) and 'Audit' not in f)
DEV = ['接口', '验收', 'Unreal', 'Unity', '审计', 'schema', 'IF-', 'TODO', '测试']
STATIONS = ['系统诊断台', '冷却泵组', '备件柜', '装卸与冷藏', '船员管理', '船员页']
SUCCESS = ['冷却正常', '冷却已恢复', '修复完成', '复测完成', '运行正常']
IFS = ['IF-%d' % n for n in range(15, 21)]


def resolve(n):
    f, lit = n.split('#', 1)
    p = os.path.join(RT, f)
    return os.path.isfile(p) and lit in open(p, encoding='utf-8', errors='replace').read()


# 1 copy table: stable IDs from P0, no clash with b1 / b2, fields, supersedes, old text, words players read
ids = [r['id'] for r in rows]
retired = copyd.get('retired', {})
bad = {'duplicate': sorted({i for i in ids if ids.count(i) > 1}), 'clash': sorted(set(ids) & (set(b1) | set(b2))), 'fields': [], 'supersedes': [], 'oldNotFound': [],
       'devTerm': [], 'reading': [], 'p0Missing': sorted(p0ids - set(ids) - set(retired)), 'retiredStillUsed': sorted(set(retired) & set(ids)),
       'retiredUnknown': sorted(set(retired) - p0ids)}
pool = runtime + '\n' + '\n'.join(list(b1.values()) + list(b2.values()) + [r.get('old', '') for r in json.load(open(os.path.join(UI01, 'staging-b1/copy/copy-table-b1.json'), encoding='utf-8'))['rows']
                                                                        + json.load(open(os.path.join(UI01, 'staging-b2/copy/copy-table-b2.json'), encoding='utf-8'))['rows']] + [r['new'] for r in p0rows])
for r in rows:
    if set(re.findall(r'\{(\w+)\}', r['new'])) != set(r['fields']):
        bad['fields'].append(r['id'])
    for sp in r.get('supersedes') or []:
        if sp not in b1 and sp not in b2 and sp not in p0ids:
            bad['supersedes'].append([r['id'], sp])
    if r['old']:
        pat = re.escape(r['old'].replace('{station}', '\x00').replace('%s', '\x00').replace('%d', '\x00')).replace('\x00', '.*?')
        if not re.search(pat, pool):
            bad['oldNotFound'].append([r['id'], r['old']])
    if any(t in r['new'] for t in DEV):
        bad['devTerm'].append(r['id'])
    if any(t in r['new'] for t in RM.FORBIDDEN):
        bad['reading'].append(r['id'])
check('copyTable', not any(bad.values()), rows=len(rows), p0Kept=len(p0ids & set(ids)), retired=retired, problems=bad)

# 2 code source or interface for every copy row and state; needles resolve in the current runtime
sg = {'unresolved': [], 'noInterface': [], 'unknownInterface': []}
for kind, items in (('copy', rows), ('state', flow['states'])):
    for it in items:
        un = [n for n in it.get('codeSource', []) if not resolve(n)]
        if un:
            sg['unresolved'].append([kind, it['id'], un])
        iface = [g.strip() for g in (it.get('interface') or '').split(',') if g.strip()]
        if not iface and not it.get('codeSource'):
            sg['noInterface'].append([kind, it['id']])
        if any(x not in IFS for x in iface):
            sg['unknownInterface'].append([kind, it['id'], iface])
    if kind == 'state':
        sg['noInterface'] += [['state', it['id']] for it in items if not it.get('interface')]
check('sourceAndInterface', not any(sg.values()), copyRows=len(rows), states=len(flow['states']), problems=sg)

# 3 flow spec: P0 state IDs kept, required views covered by states and boards, operations exist
sid = [s['id'] for s in flow['states']]
boards = {b['id'] for b in RB.BOARDS}
ops = [o['id'] for o in flow['operations']['repair']] + [o['id'] for o in flow['operations']['crew']]
fprob = {'p0StatesMissing': [i for i in flow['p0StateIds'] if i not in sid], 'duplicateStates': sorted({i for i in sid if sid.count(i) > 1}),
         'views': [[k, v] for k, v in flow['requiredViews'].items() if v['board'] not in boards or any(x not in sid for x in v['states'])],
         'operationsNotInRuntime': [o for o in ops if 'TEXT("%s")' % o not in runtime], 'viewCount': [] if len(flow['requiredViews']) == 10 else [len(flow['requiredViews'])]}
check('flowSpec', not any(fprob.values()), states=len(sid), p0States=len(flow['p0StateIds']), views=list(flow['requiredViews']), problems=fprob)


# 4 hand-written contract cases (E228-01 / 02 / 04, MAIN229)
def get(obj, path):
    for m in re.finditer(r'([^.\[\]]+)|\[(\d+)\]|\[id=([^\]]+)\]', path):
        if obj is None:
            return None
        if m.group(1) is not None:
            obj = obj.get(m.group(1)) if isinstance(obj, dict) else None
        elif m.group(2) is not None:
            i = int(m.group(2)); obj = obj[i] if isinstance(obj, list) and i < len(obj) else None
        else:
            obj = next((x for x in obj if isinstance(x, dict) and x.get('id') == m.group(3)), None) if isinstance(obj, list) else None
    return obj


def expect(snap, path, op, want):
    v = get(snap, path)
    if op == 'eq':
        return v == want
    if op == 'isNone':
        return v is None
    if op == 'contains':
        return isinstance(v, str) and want in v
    if op == 'notContains':
        return v is None or (isinstance(v, str) and not any(w in v for w in want))
    raise ValueError(op)


cases = json.load(open(os.path.join(SRC, 'rc_cases.json'), encoding='utf-8'))
cfail = []
for c in cases['cases']:
    st = dict(c['state'])
    if st.pop('crew', False):
        st = dict(cases['crew'], **st)
    snap = J(RB.snapshot(RM.base(**st), allc, b2))
    for path, op, want in c['expect']:
        if not expect(snap, path, op, want):
            cfail.append([c['id'], path, op, want, get(snap, path)])
check('contractCases', not cfail, cases=len(cases['cases']), expectations=sum(len(c['expect']) for c in cases['cases']),
      byContract={k: sum(1 for c in cases['cases'] if c['contract'] == k) for k in sorted({c['contract'] for c in cases['cases']})}, failures=cfail[:8])

# 5 IF-17 event sequences: expected toasts / events, failures never persisted or reported as success, fixture copy matches
seqs = json.load(open(os.path.join(SRC, 'rc_events.json'), encoding='utf-8'))
efail = []
for q in seqs['sequences']:
    n = RM.Notices(); prev = None
    for i, stp in enumerate(q['steps']):
        cur = RM.base(**stp['state'])
        evs = [] if stp.get('load') else n.step(prev, cur, stp['ctx'], allc)
        if stp.get('load'):
            n.load(cur)
        toasts = [e['toast'] for e in evs if e['toast']]
        if toasts != stp['expect'] or ('events' in stp and [e['eventId'] for e in evs] != stp['events']):
            efail.append([q['id'], i, toasts, [e['eventId'] for e in evs]])
        for e in evs:
            if e['result'] == 'failure' and (e['persistJournal'] or e['eventId'] != 'repair.save_failed'):
                efail.append([q['id'], i, 'failure persisted or not a save_failed event'])
            if stp.get('ctx', {}).get('commit') is False and e['result'] == 'success':
                efail.append([q['id'], i, 'success event from a failed commit'])
        prev = cur
fx = os.path.join(KIT, 'fixtures', 'events.json')
if os.path.isfile(fx):
    fq = json.load(open(fx, encoding='utf-8'))
    for q in fq['sequences']:
        if J(RB.run_sequence(q, allc)) != q['actual']:
            efail.append([q['id'], 'fixtures/events.json actual differs from the model'])
check('eventSequences', not efail, sequences=len(seqs['sequences']), steps=sum(len(q['steps']) for q in seqs['sequences']), failures=efail[:8])


# 6 rules over every combination of existing states
CREWD = {'employed': True, 'assist': True, 'parts': True, 'budget': 120}
FCTX = [None, {'actor': 'engineer', 'actionId': 'replace', 'kind': 'action_commit'}, {'actor': 'engineer', 'actionId': 'isolate', 'kind': 'progress_commit'}]


def states():
    for stage, dock, credits in (('available', '', 640), ('available', '', 60), ('available', 'haven', 640), ('rendezvous', '', 60), ('rendezvous', 'haven', 640)):
        for ev in ('pump', 'fan'):
            for step in ((0, 1, 2, 3) if ev == 'pump' else (0, 1)):
                for resp in (None, 'bypass', 'defer'):
                    if resp == 'bypass' and not (ev == 'pump' and 1 <= step <= 2) or resp == 'defer' and step >= 3:
                        continue
                    for spare, issued in (((False, False), (False, True), (True, True)) if step == 2 else ((False, False), (True, True)) if step < 2 and ev == 'pump' else ((False, step == 3),)):
                        for crew in ('none', 'off', 'taken') + tuple('on:' + p for p in ('travelling', 'working', 'permission', 'budget', 'funds', 'materials', 'blocked')):
                            ph = crew[3:]
                            if ph in ('permission', 'budget', 'funds', 'materials') and (ev != 'pump' or step != 2 or spare and ph == 'materials' or ph == 'materials' and not issued):
                                continue
                            if ph == 'funds' and not (stage == 'available' and credits < 120):
                                continue
                            for sf, fc in ((False, None),) + (((True, FCTX[0]), (True, FCTX[1]), (True, FCTX[2])) if crew != 'none' else ()):
                                for panel, view in (('', 'walking'), ('', 'seated'), ('engineering', 'walking'), ('crew', 'walking')):
                                    for cold in ((5.3, False, 90.0), (12.0, True, 30.0), (9.6, False, 0.0), (22.0, False, 0.0)):
                                        for att in ((True, False) if ph == 'working' else (True,)):
                                            kw = dict(stage=stage, dock=dock, credits=credits, event=ev, step=step, response=resp, spare=spare, spare_issued=issued,
                                                      temperature=cold[0], backup_on=cold[1], backup_left=cold[2], panel=panel, view=view,
                                                      engineer_save_failed=sf, failure_context=fc)
                                            if crew != 'none':
                                                kw.update(CREWD, held=crew == 'taken', assist=crew != 'off', parts=ph != 'permission', budget=0 if ph == 'permission' else 120,
                                                          spent=120 if ph == 'budget' else 0, phase=ph if crew.startswith('on:') else 'taken_over' if crew == 'taken' else 'standby',
                                                          progress=2.0 if ph == 'working' else 0.0, att_known=att, route_blocked=ph == 'blocked')
                                            yield RM.base(**kw)
    for fs in (0, 1, 2, 3):                                              # legacy fault flow
        for spare, issued in ((False, False), (True, True), (False, True)):
            for panel in ('', 'engineering', 'pump'):
                yield RM.base(legacy=True, stage='fault', event='none', fault_step=fs, spare=spare, spare_issued=issued, panel=panel)


def surfaces(h, devs, cp):
    hud = [t for t in (h['next']['text'], h['alert']['text'] if h['alert'] else None) if t]
    dev = []
    for d in devs.values():
        dev += [d['status'][1], d['cause'] or '', d['row']['text'] if d['row'] else ''] + [v for _, v in d.get('rows', [])] + [a['name'] for a in d['actions']] + [a['tag'] for a in d['actions']]
    crew = [cp['status'][1], cp.get('duty') or '', cp.get('job') or '', cp.get('reason') or '', cp.get('tip') or ''] + [b[0] for b in cp['buttons']]
    return hud, [t for t in dev if t], [t for t in crew if t]


def repeated3(hud, dev, crew, n=8):
    norm = lambda t: re.sub(r'[\s·，、；：（）()/]', '', t)
    dv = [norm(t) for t in dev]; cw = [norm(t) for t in crew]
    for t in hud:
        t = norm(t)
        for i in range(len(t) - n + 1):
            sub = t[i:i + n]
            if any(sub in x for x in dv) and any(sub in x for x in cw):
                return sub
    return None


V = {k: [] for k in ('R1', 'R5', 'R9', 'authority', 'progress', 'unknownAttendance', 'saveFailNotSuccess', 'failureContext', 'deferEffect', 'alternatives', 'keys')}
contract = {'repeatedOnThree': [], 'paragraph': [], 'readings': []}
n = 0; longest = 0
texts = {'hud.next': set(), 'hud.alert': set(), 'device.row': set(), 'device.action': set(), 'crew.line': set(), 'crew.reason': set(), 'crew.chip': set(), 'card': set(), 'toast': set()}
for s in states():
    n += 1
    h = RM.hud(s, allc); pl = RM.plan(s); e = RM.engineer(s)
    devs = {st: RM.device(s, st, allc) for st in ('engineering', 'pump', 'equipment', 'cargo')}; cp = RM.crew(s, allc, b2); cd = RM.card(s, allc)
    tag = json.dumps({k: s[k] for k in ('stage', 'dock', 'credits', 'event', 'step', 'response', 'spare', 'phase', 'held', 'panel', 'view', 'engineer_save_failed', 'temperature', 'backup_on')}, ensure_ascii=False)
    nx = h['next']['text']
    if s['panel'] and nx:
        V['R1'].append(tag)
    for t in (nx or '', h['alert']['text'] if h['alert'] else ''):
        if 'CR' in t:
            V['R5'].append([t, tag])
    if h['alert'] and any(x in h['alert']['text'] for x in STATIONS):
        V['R9'].append(tag)
    # R11 authority: recommended act is allowed, primary only on an enabled command, keyed device actions are allowed
    rec = pl['recommendedActionId']
    if rec and not rec.startswith('crew:') and not RM.session_allowed(s, rec):
        V['authority'].append(['recommended not allowed', rec, tag])
    for c in e['commands']:
        if c['isPrimary'] and not c['enabled']:
            V['authority'].append(['primary on disabled', c['id'], tag])
    for st in ('engineering', 'pump', 'equipment', 'cargo'):
        for x in RM.station_actions(s, st):
            if x['key'] is not None and not x['ruleAllowed']:
                V['authority'].append(['keyed but not allowed', x['id'], tag])
            if x['key'] is None and x['ruleAllowed']:
                V['authority'].append(['allowed without key', x['id'], tag])
            if x['takeoverTagVisible'] and not x['enabled']:
                V['authority'].append(['takeover tag on a disabled action', x['id'], tag])
    if pl['alternatives'] and nx and (('可旁路' in nx and not RM.session_allowed(s, 'cold_bypass')) or ('可保冷' in nx and not RM.session_allowed(s, 'backup'))):
        V['alternatives'].append([nx, tag])
    # R12 progress: committed only, frozen while suspended / unknown, never 正在 then
    if s['employed']:
        if e['canAnimateProgress'] and (e['suspended'] or not e['attendanceKnown']):
            V['progress'].append(['animates while paused / unknown', tag])
        for d in devs.values():
            r = d['row']
            if r and r['progress'] and not r['paused'] and not e['canAnimateProgress']:
                V['progress'].append(['live bar without canAnimate', d['station'], tag])
        if (e['suspended'] or not e['attendanceKnown']) and any('正在' in (t or '') for t in (cp.get('job'), cp['status'][1])):
            V['progress'].append(['正在 while paused / unknown', cp['status'][1], cp.get('job'), tag])
        if not e['attendanceKnown'] and nx and any(w in nx for w in ('维修中', '前往')):
            V['unknownAttendance'].append([nx, tag])
    # save failure never reads as a finished repair; the failed action comes from the failure context only
    if s['engineer_save_failed'] and RM.fault_active(s):
        hud_t, dev_t, crew_t = surfaces(h, devs, cp)
        hit = [t for t in hud_t + dev_t + crew_t if any(x in t for x in SUCCESS)]
        if hit or cp['status'][0] == 'ok' or any(d['status'][0] == 'ok' for k, d in devs.items() if k in ('engineering', 'pump')):
            V['saveFailNotSuccess'].append([hit, tag])
        fc = s['failure_context'] or {}
        named = [a for a, w in RM.ACTION.items() if w in (cp.get('reason') or '')]
        want = [fc['actionId']] if fc.get('kind') == 'action_commit' else []
        if named != want:
            V['failureContext'].append([cp.get('reason'), fc, tag])
    # MAIN229 item 5: defer effect follows backup / bypass / temperature
    for x in devs['engineering']['actions']:
        if x['id'] == 'defer_cooling':
            t = x['tag']
            if (s['backup_on'] and s['backup_left'] > 0) != ('保冷不变' in t) or ('关闭旁路' in t) != RM.bypassed(s) or \
                    ('继续升温' in t and (s['backup_on'] or s['temperature'] >= 21.95)) or (s['temperature'] >= 21.95 and not s['backup_on'] and '故障持续' not in t):
                V['deferEffect'].append([t, tag])
    if RM.fault_active(s) and ('Tab', allc['hud.keys.repair_card']) not in h['keys']:
        V['keys'].append([h['keys'], tag])
    hud_t, dev_t, crew_t = surfaces(h, devs, cp)
    rep = repeated3(hud_t, dev_t, crew_t)
    if rep:
        contract['repeatedOnThree'].append([rep, tag])
    for t in hud_t + dev_t + crew_t:
        longest = max(longest, len(t))
        if len(t) > 24:
            contract['paragraph'].append([t, tag])
    allout = json.dumps([h, devs, cp, cd], ensure_ascii=False)
    if any(t in allout for t in RM.FORBIDDEN):
        contract['readings'].append(tag)
    if nx:
        texts['hud.next'].add(nx)
    if h['alert']:
        texts['hud.alert'].add(h['alert']['text'])
    for d in devs.values():
        if d['row']:
            texts['device.row'].add(d['row']['text'])
        for a in d['actions']:
            texts['device.action'].add((a['name'], a['tag']))
    for k in ('duty', 'job'):
        if cp.get(k):
            texts['crew.line'].add(cp[k])
    if cp.get('reason'):
        texts['crew.reason'].add(cp['reason'])
    texts['crew.chip'].add(cp['status'][1])
    if cd:
        texts['card'].update([cd['title']] + [cd['crewSummary'] or '', cd['footer'] or '', cd['tip'] or ''] + [RM.step_text(s, x, allc) for x in cd['steps']] +
                             [RM.alt_text(s, x, allc) for x in cd['alternatives']])
check('rulesOverAllStates', not any(V.values()), states=n, counts={k: len(v) for k, v in V.items()}, examples={k: v[:2] for k, v in V.items() if v})
check('noRepeatOnThreeSurfaces', not contract['repeatedOnThree'] and not contract['paragraph'], states=n, longestLine=longest,
      repeatedOnThree=contract['repeatedOnThree'][:3], paragraphs=contract['paragraph'][:3])
check('noUnimplementedReadings', not contract['readings'] and not bad['reading'], states=n, forbidden=RM.FORBIDDEN, hits=contract['readings'][:3])

# 7 text fit at 1080p and 720p (HarmonyOS Sans SC metrics, sizes of the components)
LIM = {'hud.next': ('medium', 'next', 304), 'hud.alert': ('medium', None, 470), 'crew.line': ('medium', 'line', 278), 'crew.reason': ('medium', 'reason', 302),
       'crew.chip': ('medium', 'chip', 300), 'card': ('regular', 'cost', 296)}
over = []
for res in (1080, 720):
    for k, (wgt, role, mx) in LIM.items():
        size = RB.Z(res, role) if role else 17 * RB.FONT
        for t in texts[k]:
            w = D.text_w(t, wgt, size) + (D.text_w('Tab', 'medium', RB.Z(res, 'cap')) + 30 if k == 'hud.next' and t.endswith(allc['hud.next.alt.none']) else 0)
            if w > mx:
                over.append([res, k, t, round(w), mx])
for label, tail in texts['device.action']:
    if 88 + D.text_w(label, 'medium', 42) + 24 > 1000 - D.text_w(tail, 'regular', 36):
        over.append(['device', label + ' | ' + tail])
for t in texts['device.row']:
    if 250 + D.text_w(t, 'medium', 42) > 1000:
        over.append(['device.row', t])
check('textFit1080And720', not over, measured={k: len(v) for k, v in texts.items()}, overflow=over[:12])


# 8 HUD layout at 1080p and 720p for every fixture state in the walking and seated views (boxes, overlaps, seated band, text overlap)
def text_box(p):
    w = D.text_w(p['s'], p['weight'], p['size']); x = p['x'] - (w if p['anchor'] == 'r' else w / 2 if p['anchor'] == 'm' else 0)
    return [x, p['y'] - p['size'] * 0.55, x + w, p['y'] + p['size'] * 0.55]


def hit(a, b, eps=0.5):
    return min(a[2], b[2]) - max(a[0], b[0]) > eps and min(a[3], b[3]) - max(a[1], b[1]) > eps


def text_overlaps(dl):
    tb = [(p['s'], text_box(p)) for p in dl if p['k'] == 'text' and p['s'].strip()]
    return [[a[0], b[0]] for a, b in itertools.combinations(tb, 2) if hit(a[1], b[1])]


lay = []; fonts = {'min720': 99, 'minPrimary720': 99, 'low': []}
for f in flow['states']:
    for view, extra in (('walking', {}), ('seated', {'panel': ''}), ('walking', {'tab': True}), ('walking', {'panel': 'crew'})):
        s = RM.base(**dict(f['example'], view=view, **extra))
        toast_txt = RB.transition_toast(f['id'], allc)[0] if f.get('from') else None
        for res in (1080, 720):
            dl, boxes, _ = RB.frame_dl(C, s, allc, b2, toast_txt, RB.SIT, res)
            m = 24 if res == 1080 else 24                                 # Slate units; 720p margin 16 px = 24 Slate
            for k, b in boxes.items():
                if b[0] < m or b[1] < m or b[2] > 1920 - m or b[3] > 1080 - m:
                    lay.append([f['id'], view, res, k, 'outside safe area', [round(v) for v in b]])
            for (k1, a), (k2, b) in itertools.combinations(boxes.items(), 2):
                if hit(a, b):
                    lay.append([f['id'], view, res, k1, k2, 'overlap'])
            if s['seated']:
                for k, b in boxes.items():
                    if hit(b, RB.SEATED_BAND):
                        lay.append([f['id'], 'seated', res, k, 'enters the instrument band'])
            ov = text_overlaps(dl)
            if ov:
                lay.append([f['id'], view, res, 'text overlap', ov[:2]])
            if res == 720:
                for p in dl:
                    if p['k'] == 'text' and p['s'].strip():
                        px = p['size'] * 720 / 1080
                        fonts['min720'] = min(fonts['min720'], round(px, 2))
                        floor = 14 if p.get('id') in RB.PRIMARY else 12
                        if p.get('id') in RB.PRIMARY:
                            fonts['minPrimary720'] = min(fonts['minPrimary720'], round(px, 2))
                        if px < floor - 1e-6:
                            fonts['low'].append([f['id'], p['s'], p.get('id'), round(px, 2)])
check('hudLayout1080And720', not lay, frames=len(flow['states']) * 4 * 2, seatedBand=RB.SEATED_BAND, problems=lay[:10])
check('font720Floor', not fonts['low'], minTextPx720=fonts['min720'], minPrimaryPx720=fonts['minPrimary720'], floors={'keycapAndSupporting': 12, 'primaryActionAndFailureReason': 14},
      low=fonts['low'][:8], note='CPU measurement of the Slate layout at DPI 720 / 1080; real legibility still needs the Shipping client')

# 9 device screens: inside 1024 x 512, no text overlaps, at most 3 action rows (WFUI226 widget)
dprob = []
for f in flow['states']:
    s = RM.base(**f['example'])
    for st in ('engineering', 'pump', 'equipment', 'cargo'):
        d = RM.device(s, st, allc)
        dl = RB.device_dl(C, d)
        for p in dl:
            if p['k'] == 'text' and p['s'].strip():
                b = text_box(p)
                if b[0] < 0 or b[2] > 1024 or b[1] < 0 or b[3] > 512:
                    dprob.append([f['id'], st, p['s'], 'outside'])
        ov = text_overlaps(dl)
        if ov:
            dprob.append([f['id'], st, ov[:2]])
        if len(d['actions']) > 3:
            dprob.append([f['id'], st, 'more than 3 actions'])
check('deviceLayout', not dprob, screens=len(flow['states']) * 4, problems=dprob[:10])

# 10 fixtures: inputs and expected outputs match the model (traceable from the contract cases and the flow states)
fprob = []
for f in flow['states']:
    pin = os.path.join(KIT, 'fixtures', 'states', f['id'] + '.json'); pex = os.path.join(KIT, 'fixtures', 'expected', f['id'] + '.json')
    if not (os.path.isfile(pin) and os.path.isfile(pex)):
        fprob.append([f['id'], 'missing']); continue
    if json.load(open(pin, encoding='utf-8'))['input'] != f['example'] or json.load(open(pex, encoding='utf-8')) != J(RB.snapshot(RM.base(**f['example']), allc, b2)):
        fprob.append([f['id'], 'differs'])
if os.path.isfile(os.path.join(KIT, 'fixtures', 'cases.json')) and json.load(open(os.path.join(KIT, 'fixtures', 'cases.json'), encoding='utf-8')) != cases:
    fprob.append(['cases.json', 'differs from source'])
check('fixtures', not fprob, states=len(flow['states']), problems=fprob[:8])

# 11 bindings: every copy row is bound to a widget, every bound copy ID exists, every binding names IF fields or existing data
bd = json.load(open(os.path.join(KIT, 'data', 'bindings.json'), encoding='utf-8'))['bindings'] if os.path.isfile(os.path.join(KIT, 'data', 'bindings.json')) else RB.bindings()
bound = {c for b in bd for c in b['copyIds']}
UNBOUND_OK = {'page.crew.card_title', 'page.crew.duty_label', 'page.crew.job_label', 'device.row.crew', 'device.row.next', 'detail.repair.options',
              'journal.crew.paid', 'page.crew.tip_preauth', 'page.crew.parts_off_line', 'hud.alert.cold_backup', 'detail.repair.state.done', 'detail.repair.state.now'}
bprob = {'unknownCopyIds': sorted(c for c in bound if c not in allc), 'unboundRows': sorted(r['id'] for r in rows if r['id'] not in bound and r['id'] not in UNBOUND_OK),
         'noFields': [b['widget'] for b in bd if not b['fields']]}
check('bindings', not any(bprob.values()), widgets=len(bd), boundCopyIds=len(bound), problems=bprob, note='labels listed in UNBOUND_OK are fixed words of a bound widget')

# 12 reused assets and contract references by SHA-256
rprob = []
ra = os.path.join(KIT, 'reused-assets.json')
if os.path.isfile(ra):
    r = json.load(open(ra, encoding='utf-8'))
    for a in r['assets'] + r['references']:
        if sha(os.path.join(ROOT, a['path'])) != a['sha256']:
            rprob.append(a['path'])
cr = os.path.join(KIT, 'contract-reference.json')
if os.path.isfile(cr):
    c = json.load(open(cr, encoding='utf-8'))
    for k in ('contract', 'review'):
        if sha(os.path.join(ROOT, c[k]['path'])) != c[k]['sha256']:
            rprob.append(c[k]['path'])
else:
    rprob.append('contract-reference.json missing')
check('referencesBySha', not rprob and os.path.isfile(ra), mismatches=rprob)

# 13 boards: 6-8 key-state boards, every required view on a board, 720p frames, inside the safe area, no overlaps at either resolution
sheets = json.load(open(os.path.join(KIT, 'reports', 'sheets.json'), encoding='utf-8'))['sheets'] if os.path.isfile(os.path.join(KIT, 'reports', 'sheets.json')) else []
bprob = []
if not 6 <= len(sheets) <= 8:
    bprob.append(['boards', len(sheets)])
covered = {v for s in sheets for v in s['views']}
bprob += [['view not on a board', v] for v in flow['requiredViews'] if v not in covered]
for s in sheets:
    if not os.path.isfile(os.path.join(KIT, 'previews', s['sheet'])) or not os.path.isfile(os.path.join(KIT, 'reports', 'layout-720p', s['board'] + '-720p.png')):
        bprob.append([s['sheet'], 'image missing'])
    for res, key, (Wd, Hd_), m in (('1080p', 'boxes', (1920, 1080), 24), ('720p', 'boxes720', (1280, 720), 16)):
        for k, b in s[key].items():
            if b[0] < m or b[1] < m or b[2] > Wd - m or b[3] > Hd_ - m:
                bprob.append([s['sheet'], res, k, 'outside safe area'])
        for (k1, a), (k2, b) in itertools.combinations(s[key].items(), 2):
            if hit(a, b):
                bprob.append([s['sheet'], res, k1, k2, 'overlap'])
check('boards', not bprob, boards=len(sheets), views=sorted(covered), problems=bprob)

# 14 files, columns and flags
need = ['README.md', 'contract-reference.json', 'copy/copy-table-p2.json', 'copy/copy-table-p2.csv', 'data/bindings.json', 'layout.json', 'flow/rc_flow.json', 'flow/state-table.csv',
        'fixtures/cases.json', 'fixtures/events.json', 'reports/sheets.json', 'reused-assets.json', 'source/rc_model.py', 'source/rc_build.py', 'source/rc_check.py'] + (['manifest.json', 'reports/check-modes.json'] if PACKAGE or FROZEN else [])
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
fl = []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = json.load(open(os.path.join(KIT, 'manifest.json'), encoding='utf-8'))
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed') if m.get(k) is not False]
cm = []
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cmj = json.load(open(os.path.join(KIT, 'reports', 'check-modes.json'), encoding='utf-8'))
    cm = [k for k, v in cmj['modes'].items() if not v['ok']]
if os.path.isfile(os.path.join(KIT, 'copy', 'copy-table-p2.csv')):
    head = next(csv.reader(open(os.path.join(KIT, 'copy', 'copy-table-p2.csv'), encoding='utf-8-sig')))
    if head[:7] != ['id', 'surface', 'scene', 'old', 'new', 'fields', 'supersedes']:
        mis.append(['copy csv columns', head])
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
