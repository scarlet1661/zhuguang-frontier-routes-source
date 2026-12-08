# ART-UI-02-P0 checks (CPU). Exit 1 if any check fails. Runs the presentation model over every combination of existing states
# and verifies the rules of rc_flow.json, the contract criteria (a code source or a named gap for every state and copy row, no long
# text repeated on HUD + device + crew page, no unimplemented readings, no overlap at 1080p and 720p), save failure never reading as
# success, text fit, copy-table integrity against ART-UI-01 b1 / b2 and the runtime source, and the boards.
# Writes only --report <file>, or <kit>/reports/check.json when the kit is not a frozen package.
# Usage: python rc_check.py <kit or package dir> <游戏 root> [--package] [--report <file>]
import sys, os, re, json, itertools, csv
import xml.etree.ElementTree as ET
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), 'source'))
import ui_dl as D, ui_common as U, ui_hud as Hd, ui_screens as S, rc_model as RM, rc_build as RB

KIT, ROOT = sys.argv[1:3]
PACKAGE = '--package' in sys.argv
REPORT = sys.argv[sys.argv.index('--report') + 1] if '--report' in sys.argv else None
SRC = os.path.join(KIT, 'source')
UI01 = os.path.join(ROOT, 'Starship-Interior/artifacts/gameplay-art/ART-UI-01-interface-rebuild-v1')
RT = os.path.join(ROOT, 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private')
FONT = Hd.FONT
RES = []


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False)[:700]))


spec, icons, _, _ = U.load(SRC, ROOT)                                   # fonts for text measurement
C = S.Ctx(spec['tokens'], icons)
rows = json.load(open(os.path.join(SRC, 'rc_copy.json'), encoding='utf-8'))['rows']
b1rows = json.load(open(os.path.join(UI01, 'staging-b1/copy/copy-table-b1.json'), encoding='utf-8'))['rows']
b2rows = json.load(open(os.path.join(UI01, 'staging-b2/copy/copy-table-b2.json'), encoding='utf-8'))['rows']
rc = {r['id']: r['new'] for r in rows}; b1 = {r['id']: r['new'] for r in b1rows}; b2 = {r['id']: r['new'] for r in b2rows}
hc = rc | {k: v for k, v in b1.items() if k.startswith('hud.')}
tc = rc | b2
flow = json.load(open(os.path.join(SRC, 'rc_flow.json'), encoding='utf-8'))
runtime = '\n'.join(open(os.path.join(RT, f), encoding='utf-8', errors='replace').read() for f in os.listdir(RT) if f.endswith(('.cpp', '.inl', '.h')) and 'Audit' not in f)
DEV = ['接口', '验收', 'Unreal', 'Unity', '审计', 'schema', 'IF-', 'TODO', '测试']
STATIONS = ['系统诊断台', '冷却泵组', '备件柜', '装卸与冷藏', '船员管理', '船员页']
SUCCESS = ['冷却正常', '冷却已恢复', '修复完成', '复测完成', '运行正常']
IFS = ['IF-%d' % n for n in range(15, 21)]


def resolve(needle):
    f, lit = needle.split('#', 1)
    p = os.path.join(RT, f)
    return os.path.isfile(p) and lit in open(p, encoding='utf-8', errors='replace').read()


def gaps(v):
    return [g.strip() for g in (v or '').split(',') if g.strip()]


# 1 copy table
ids = [r['id'] for r in rows]
bad = {'duplicate': sorted({i for i in ids if ids.count(i) > 1}), 'clash': sorted(set(ids) & (set(b1) | set(b2))), 'fields': [], 'supersedes': [], 'oldNotFound': [], 'devTerm': [], 'reading': []}
pool = runtime + '\n' + '\n'.join(list(b1.values()) + list(b2.values()) + [r.get('old', '') for r in b1rows + b2rows])
for r in rows:
    if set(re.findall(r'\{(\w+)\}', r['new'])) != set(r['fields']):
        bad['fields'].append(r['id'])
    if r.get('supersedes') and r['supersedes'] not in b1 and r['supersedes'] not in b2:
        bad['supersedes'].append(r['id'])
    if r['old']:
        pat = re.escape(r['old'].replace('{station}', '\x00').replace('%s', '\x00').replace('%d', '\x00')).replace('\x00', '.*?')
        if not re.search(pat, pool):
            bad['oldNotFound'].append([r['id'], r['old']])
    if any(t in r['new'] for t in DEV):
        bad['devTerm'].append(r['id'])
    if any(t in r['new'] for t in RM.FORBIDDEN):
        bad['reading'].append(r['id'])
check('copyTable', not any(bad.values()), rows=len(rows), problems=bad)

# 2 flow spec: states, referenced copy ids, operations present in the runtime source, interfaces, required coverage
refs = set(re.findall(r'\b((?:hud|notice|page|device|journal|detail)\.[a-z_]+(?:\.[a-z_]+)*)', json.dumps(flow, ensure_ascii=False)))
missing = sorted(r for r in refs if r not in rc and r not in b2 and r not in b1 and not r.endswith(('.', '_')) and r not in flow['surfaces'])
missing = [m for m in missing if not any(k.startswith(m + '.') for k in list(rc) + list(b2) + list(b1))]
sid = [s['id'] for s in flow['states']]
ops = [o['id'] for o in flow['operations']['repair']] + [o['id'] for o in flow['operations']['crew']]
noop = [o for o in ops if 'TEXT("%s")' % o not in runtime]
ifs = [i['id'] for i in flow['interfaces']]
NEED_COV = ['缺件', '待授权', '受阻', '玩家接管', '保存失败', '复测成功']
cov = {k: v for k, v in flow['coverage'].items()}
covbad = [k for k in NEED_COV if not cov.get(k)] + [[k, i] for k, v in cov.items() for i in v if i not in sid]
check('flowSpec', not missing and len(sid) == len(set(sid)) and not noop and ifs == IFS and not covbad,
      states=len(sid), copyRefs=len(refs), missingRefs=missing, operations=len(ops), operationsNotInRuntime=noop, interfaces=ifs,
      coverage={k: cov.get(k) for k in NEED_COV}, coverageProblems=covbad)

# 3 contract: every state and every copy row has a code source that resolves in the current runtime, or a named interface gap
sg = {'unresolved': [], 'neither': [], 'unknownGap': []}
for kind, items in (('state', flow['states']), ('copy', rows)):
    for it in items:
        src = it.get('codeSource') or []
        un = [n for n in src if not resolve(n)]
        if un:
            sg['unresolved'].append([kind, it['id'], un])
        g = gaps(it.get('missingInterface'))
        if not src and not g:
            sg['neither'].append([kind, it['id']])
        if any(x not in IFS for x in g):
            sg['unknownGap'].append([kind, it['id'], g])
check('sourceOrGap', not any(sg.values()), states=len(flow['states']), copyRows=len(rows),
      withGap={'states': sum(bool(gaps(s.get('missingInterface'))) for s in flow['states']), 'copy': sum(bool(gaps(r.get('missingInterface'))) for r in rows)}, problems=sg)


# 4 rules over every combination of existing states
def states():
    for ev in ('pump', 'fan'):
        for step in ((0, 1, 2, 3) if ev == 'pump' else (0, 1)):
            for resp in (None, 'bypass', 'defer'):
                if resp == 'bypass' and not (ev == 'pump' and 1 <= step <= 2) or resp == 'defer' and step >= 3:
                    continue
                for spare, issued in (((False, False), (False, True), (True, True)) if step == 2 else ((False, False), (True, True)) if step < 2 and ev == 'pump' else ((False, step == 3),)):
                    for crew in ('none', 'off', 'taken') + tuple('on:' + p for p in ('travelling', 'working', 'permission', 'budget', 'funds', 'materials', 'blocked')):
                        ph = crew[3:]
                        # WFEngineer::Advance: the waits only arise before spare / replace; materials = the cabinet's spare already issued
                        if ph in ('permission', 'budget', 'funds', 'materials') and (ev != 'pump' or step != 2 or spare and ph == 'materials' or ph == 'materials' and not issued):
                            continue
                        for sf in ((False, True) if crew != 'none' else (False,)):
                            for panel in (None, 'terminal', 'crew'):
                                for cold in ((5.3, False), (9.6, False), (6.0, True)):
                                    kw = dict(event=ev, step=step, response=resp, spare=spare, spare_issued=issued, temperature=cold[0], backup_on=cold[1],
                                              terminal='engineering' if panel == 'terminal' else None, crew_page=panel == 'crew', save_failed=sf)
                                    if crew != 'none':
                                        kw.update(employed=True, assist=crew != 'off', held=crew == 'taken', parts=ph != 'permission',
                                                  phase=ph if crew.startswith('on:') else 'taken_over' if crew == 'taken' else 'idle',
                                                  budget=0 if ph == 'budget' else None, progress=1.0, free_voyage=ph == 'funds', credits=60 if ph == 'funds' else 640)
                                    yield RM.base(**kw)
    for crew in ('none', 'off', 'on:idle', 'on:complete'):                # no fault (normal and just recovered)
        for panel in (None, 'terminal', 'crew'):
            kw = dict(event='pump', step=3, resolved=True, terminal='engineering' if panel == 'terminal' else None, crew_page=panel == 'crew', temperature=7.4)
            if crew != 'none':
                kw.update(employed=True, assist=crew != 'off', parts=True, phase=crew[3:] if crew.startswith('on:') else 'idle')
            yield RM.base(**kw)


def surfaces(h, devs, cp):
    hud = [t for t in (h['next'], h['alert'][1] if h['alert'] else None) if t]
    dev = []
    for d in devs.values():
        dev += [d['status'][1], d['cause'] or '', d['row']['text'] if d['row'] else ''] + [v for _, v in d.get('rows', [])]
        dev += [a[0] for a in d['actions']] + [a[1] if len(a) < 3 else a[2] for a in d['actions']]
    crew = [cp['status'][1], cp.get('duty') or '', cp.get('job') or '', cp.get('reason') or '', cp.get('tip') or ''] + [b[0] for b in cp['buttons']]
    return hud, [t for t in dev if t], [t for t in crew if t]


def repeated3(hud, dev, crew, n=8):
    """A run of >= n characters (spaces and separators ignored) that appears on all three surfaces."""
    norm = lambda t: re.sub(r'[\s·，、；：（）()/]', '', t)
    dv = [norm(t) for t in dev]; cw = [norm(t) for t in crew]
    for t in hud:
        t = norm(t)
        for i in range(len(t) - n + 1):
            sub = t[i:i + n]
            if any(sub in x for x in dv) and any(sub in x for x in cw):
                return sub
    return None


viol = {k: [] for k in ('R1', 'R5', 'R6', 'R7', 'R9', 'R10', 'IF15', 'saveFailShownAsSuccess')}
contract = {'repeatedOnThree': [], 'paragraph': [], 'readings': []}
n = 0; longest = 0
texts = {'hud.next': set(), 'hud.alert': set(), 'device.row': set(), 'device.action': set(), 'crew.line': set(), 'crew.reason': set(), 'card': set(), 'toast': set()}
for s in states():
    n += 1
    h = RM.hud(s, hc); devs = {st: RM.device(s, st, rc) for st in ('engineering', 'pump', 'equipment', 'cargo')}; cp = RM.crew(s, rc, b2); cd = RM.card(s, rc)
    tag = json.dumps(s, ensure_ascii=False)
    if (s['terminal'] or s['crew_page']) and h['next']:
        viol['R1'].append(tag)
    for t in (h['next'] or '', h['alert'][1] if h['alert'] else ''):
        if 'CR' in t:
            viol['R5'].append([t, tag])
    on = RM.crew_on(s) and RM.broken(s) and not s['save_failed']
    if h['next'] and RM.broken(s) and not s['save_failed']:
        crewish = h['next'].startswith('轮机员') or any(h['next'] == hc['hud.next.crew_' + k].format(station=x) for k in ('wait_auth', 'limit') for x in ('船员管理', '船员页')) \
                  or h['next'] in (hc['hud.next.crew_no_cash'], hc['hud.next.crew_no_part'], hc['hud.next.crew_blocked'])
        if crewish != on:
            viol['R6'].append([h['next'], tag])
    for st in ('engineering', 'pump'):
        r = devs[st]['row']
        if RM.broken(s) and not s['save_failed'] and r and (r['label'] == rc['device.row.crew']) != on:
            viol['R6'].append([st, r, tag])
        for a in devs[st]['actions']:
            name = [k for k, v in RM.ACTION.items() if v == a[0]][0]
            if len(a) < 3 and name in RM.TAKEOVER and ((rc['device.tag.takeover'] in a[1]) != (RM.crew_on(s) and RM.broken(s))):
                viol['R7'].append([st, a, tag])
            texts['device.action'].add((a[0], a[1] if len(a) < 3 else a[2]))
    for st, d in devs.items():
        if d['row']:
            texts['device.row'].add(d['row']['text'])
    if h['alert'] and any(x in h['alert'][1] for x in STATIONS):
        viol['R9'].append([h['alert'], tag])
    w = RM.crew_wait(s)
    if w and not s['save_failed'] and not s['crew_page'] and not s['terminal']:
        if w in ('wait_auth', 'limit') and not any(b[1] == 'parts' and b[2] and b[3] for b in cp['buttons']):
            viol['R10'].append([w, cp['buttons'], tag])
        if w in ('no_cash', 'no_part') and not (RM.allowed(s, 'cold_bypass') or RM.allowed(s, 'backup') or s['backup_on'] or RM.bypassed(s)):
            viol['R10'].append([w, 'no free alternative', tag])
    if RM.broken(s):
        a, st = RM.player_next(s)
        if a not in ('choose', 'deferred') and a != RM.crew_action(s):
            viol['IF15'].append([a, RM.crew_action(s), tag])
    hud_t, dev_t, crew_t = surfaces(h, devs, cp)
    if s['save_failed'] and RM.broken(s):                                # a step that did not save never reads as a finished repair
        hit = [t for t in hud_t + dev_t + crew_t if any(x in t for x in SUCCESS)]
        if hit or cp['status'][0] == 'ok' or any(d['status'][0] == 'ok' for k, d in devs.items() if k in ('engineering', 'pump')):
            viol['saveFailShownAsSuccess'].append([hit, tag])
    rep = repeated3(hud_t, dev_t, crew_t)
    if rep:
        contract['repeatedOnThree'].append([rep, tag])
    for t in hud_t + dev_t + crew_t:
        longest = max(longest, len(t))
        if len(t) > 24:
            contract['paragraph'].append([t, tag])
    allout = json.dumps([h, {k: v for k, v in devs.items()}, cp, cd], ensure_ascii=False)
    if any(t in allout for t in RM.FORBIDDEN):
        contract['readings'].append(tag)
    if h['next']:
        texts['hud.next'].add(h['next'])
    if h['alert']:
        texts['hud.alert'].add(h['alert'][1])
    for k in ('duty', 'job'):
        if cp.get(k):
            texts['crew.line'].add(cp[k])
    if cp.get('reason'):
        texts['crew.reason'].add(cp['reason'])
    if cd:
        texts['card'].update([cd['title']] + cd['options'] + [cd['crew'], cd['footer']] + ([cd['tip']] if cd.get('tip') else []))
# transitions (R3 / R4) and the wording of failure vs success
tv = []
s0 = RM.base(event='pump', step=3, spare_issued=True, employed=True, assist=True, parts=True)
FAIL_KINDS = ('player_unsaved', 'cmd_unsaved', 'crew_save_failed')
for kind, extra, want in (('fault_start', {}, True), ('crew_wait', {'wait': 'wait_auth'}, True), ('crew_wait', {'wait': 'blocked'}, True), ('crew_done', {'action': 'retest'}, True),
                          ('backup_out', {}, True), ('crew_save_failed', {'action': 'retest'}, True), ('player_unsaved', {'action': 'isolate'}, True), ('cmd_unsaved', {}, True),
                          ('retry', {}, True), ('player_success', {'action': 'retest'}, False), ('player_step', {'action': 'isolate'}, False), ('crew_step', {'action': 'diagnose'}, False),
                          ('crew_step', {'action': 'isolate'}, False), ('takeover', {}, False), ('overtemp_start', {}, False)):
    t, j = RM.toast(s0, dict(kind=kind, **extra), tc)
    if bool(t) != want or not j or (t and ('CR' in t or any(x in t for x in STATIONS))):
        tv.append([kind, t, j])
    if kind in FAIL_KINDS and ('未生效' not in (t or '') or '未生效' not in j or any(x in t + j for x in SUCCESS)):
        tv.append([kind, 'failure must say 未生效 and never success', t, j])
    if kind in ('crew_done', 'player_success') and '未生效' in (t or '') + j:
        tv.append([kind, 'success wording', t, j])
    if t:
        texts['toast'].add(t)
viol['R3/R4'] = tv
check('rulesOverAllStates', not any(viol.values()), states=n, violations={k: v[:3] for k, v in viol.items()}, counts={k: len(v) for k, v in viol.items()},
      note='IF15: the engineer and the player see the same next action except at 选择处理 / 已暂缓, where only the player has choices')
check('noRepeatOnThreeSurfaces', not contract['repeatedOnThree'] and not contract['paragraph'], states=n, longestLine=longest,
      repeatedOnThree=contract['repeatedOnThree'][:3], paragraphs=contract['paragraph'][:3],
      rule='no run of >= 8 characters on HUD + a device screen + the crew page at once; no HUD / device / crew line over 24 characters')
check('noUnimplementedReadings', not contract['readings'] and not bad['reading'], states=n, forbidden=RM.FORBIDDEN, hits=contract['readings'][:3])

# 5 text fit (HarmonyOS Sans SC metrics, same sizes as the boards)
LIM = {'hud.next': ('medium', 15 * FONT, 304), 'hud.alert': ('medium', 17 * FONT, 470), 'toast': ('medium', 17 * FONT, 600), 'device.row': ('medium', 42, 750),
       'crew.line': ('medium', 15 * FONT, 278), 'crew.reason': ('medium', 14 * FONT, 300), 'card': ('regular', 14 * FONT, 560)}
over = []
for k, (wgt, size, mx) in LIM.items():
    for t in texts[k]:
        w = D.text_w(t, wgt, size)
        if w > mx:
            over.append([k, t, round(w), mx])
for label, tail in texts['device.action']:                               # b2 action row: name 42 medium from x 88, tag 36 right-aligned to x 1000
    if 88 + D.text_w(label, 'medium', 42) + 24 > 1000 - D.text_w(tail, 'regular', 36):
        over.append(['device.action', label + ' | ' + tail])
check('textFit', not over, measured={k: len(v) for k, v in texts.items()}, overflow=over[:12])

# 6 boards: present, layout boxes inside the frame and not overlapping at 1080p and 720p; smallest HUD text at 720p reported
sheets = json.load(open(os.path.join(KIT, 'reports', 'sheets.json'), encoding='utf-8'))['sheets']
boards = [s for s in sheets if s.get('state')]
want = ['RC-%s.png' % b['id'] for b in RB.BOARDS] + ['RC-ownership-table.png']
probs = [w for w in want if w not in [s['sheet'] for s in sheets] or not os.path.isfile(os.path.join(KIT, 'previews', w))]
if not 4 <= len(boards) <= 6:
    probs.append(['key-state boards', len(boards), 'contract: 4-6'])
min720 = {}
for s in boards:
    for res, key, (W, H), m in (('1080p', 'boxes', (1920, 1080), 24), ('720p', 'boxes720', (1280, 720), 16)):
        bx = s.get(key, {})
        for k, b in bx.items():
            if b[0] < m or b[1] < m or b[2] > W - m or b[3] > H - m:
                probs.append([s['sheet'], res, k, 'outside safe area', [round(v) for v in b]])
        for (k1, a), (k2, b) in itertools.combinations(bx.items(), 2):
            if min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1]):
                probs.append([s['sheet'], res, k1, k2, 'overlap'])
    if not os.path.isfile(os.path.join(KIT, 'reports', 'layout-720p', s['sheet'].replace('.png', '-720p.png'))):
        probs.append([s['sheet'], '720p frame missing'])
    b = [x for x in RB.BOARDS if x['id'] == s['state']][0]
    st = RM.base(**b['state']); tr = b.get('transition'); t, _ = RM.toast(st, tr, tc) if tr else (None, None)
    fdl, _, _ = RB.frame_dl(C, st, rc, b2, b1, t, b['situation'])
    min720[s['sheet']] = round(min(p['size'] for p in fdl if p['k'] == 'text') * 720 / 1080, 1)
check('boards1080And720', not probs, sheets=len(sheets), keyStateBoards=len(boards), minTextPx720=min720, problems=probs,
      note='720p = the same Slate layout at DPI 720 / 1080; smallest HUD text is reported, legibility at 720p still needs the in-game check')

# 7 contract files, columns and flags
need = ['README.md', 'state-ownership.csv', 'copy-proposal.csv', 'flow.svg', 'flow-preview.png', 'copy/copy-table-p0.json', 'flow/rc_flow.json', 'flow/flow-table.csv',
        'reused-assets.json'] + (['manifest.json'] if PACKAGE else [])
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
fp = []
if os.path.isfile(os.path.join(KIT, 'copy-proposal.csv')):
    cr = list(csv.reader(open(os.path.join(KIT, 'copy-proposal.csv'), encoding='utf-8-sig')))
    if cr[0] != ['stableId', 'surface', 'state', 'copy', 'dynamicFields', 'codeSource', 'missingInterface']:
        fp.append(['copy-proposal columns', cr[0]])
    if sorted(r[0] for r in cr[1:]) != sorted(ids):
        fp.append('copy-proposal rows differ from rc_copy.json')
    fp += [['copy-proposal', r[0], 'MISSING source'] for r in cr[1:] if 'MISSING' in r[5]]
if os.path.isfile(os.path.join(KIT, 'state-ownership.csv')):
    sr = list(csv.DictReader(open(os.path.join(KIT, 'state-ownership.csv'), encoding='utf-8-sig')))
    if [r['stateId'] for r in sr] != sid:
        fp.append('state-ownership rows differ from rc_flow.json states')
    fp += [['state-ownership', r['stateId'], 'no source or gap'] for r in sr if 'MISSING' in r['codeSource'] or (not r['codeSource'] and r['missingInterface'] == '—')]
    covered = {k for r in sr for k in r['coverage'].split(' / ') if k}
    if set(NEED_COV) - covered:
        fp.append(['state-ownership coverage', sorted(set(NEED_COV) - covered)])
if os.path.isfile(os.path.join(KIT, 'flow.svg')):
    try:
        ET.parse(os.path.join(KIT, 'flow.svg'))
    except ET.ParseError as e:
        fp.append(['flow.svg', str(e)])
fl = []
if PACKAGE:
    m = json.load(open(os.path.join(KIT, 'manifest.json'), encoding='utf-8'))
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed') if m.get(k) is not False]
check('filesAndFlags', not mis and not fp and not fl, missing=mis, contentProblems=fp, flags=fl)

out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'package' if PACKAGE else 'work', 'checks': RES}
target = REPORT or (os.path.join(KIT, 'reports', 'check.json') if PACKAGE or not os.path.exists(os.path.join(KIT, 'SHA256SUMS.txt')) else None)
if target:
    json.dump(out, open(target, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
else:
    print('frozen package: report not written (use --report <file>)')
print('%d/%d checks passed' % (out['passed'], out['total']))
sys.exit(0 if out['pass'] else 1)
