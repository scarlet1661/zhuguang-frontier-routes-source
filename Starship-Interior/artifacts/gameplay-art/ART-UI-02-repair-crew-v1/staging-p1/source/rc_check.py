# ART-UI-02-P1 checks (CPU). Exit 1 if any check fails. Runs the presentation model over every combination of existing states
# and verifies the rules of rc_flow.json, text fit, copy-table integrity against ART-UI-01 b1 / b2 and the runtime source,
# and the boards. Writes only --report <file>, or <kit>/reports/check.json when the kit is not a frozen package.
# Usage: python rc_check.py <kit or package dir> <游戏 root> [--package] [--report <file>]
import sys, os, re, json, itertools
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), 'source'))
import ui_dl as D, ui_common as U, ui_hud as Hd, rc_model as RM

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


U.load(SRC, ROOT)                                                       # fonts for text measurement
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

# 2 flow spec: states, referenced copy ids, operations present in the runtime source, interfaces
refs = set(re.findall(r'\b((?:hud|notice|page|device|journal|detail)\.[a-z_]+(?:\.[a-z_]+)*)', json.dumps(flow, ensure_ascii=False)))
missing = sorted(r for r in refs if r not in rc and r not in b2 and r not in b1 and not r.endswith(('.', '_')) and r not in flow['surfaces'])
missing = [m for m in missing if not any(k.startswith(m + '.') for k in list(rc) + list(b2) + list(b1))]
sid = [s['id'] for s in flow['states']]
ops = [o['id'] for o in flow['operations']['repair']] + [o['id'] for o in flow['operations']['crew']]
noop = [o for o in ops if 'TEXT("%s")' % o not in runtime]
ifs = [i['id'] for i in flow['interfaces']]
check('flowSpec', not missing and len(sid) == len(set(sid)) and not noop and ifs == ['IF-%d' % n for n in range(15, 21)],
      states=len(sid), copyRefs=len(refs), missingRefs=missing, operations=len(ops), operationsNotInRuntime=noop, interfaces=ifs)

# 3 rules over every combination of existing states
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
viol = {k: [] for k in ('R1', 'R5', 'R6', 'R7', 'R9', 'R10', 'readings', 'IF15')}
n = 0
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
    allout = json.dumps([h, {k: v for k, v in devs.items()}, cp, cd], ensure_ascii=False)
    if any(t in allout for t in RM.FORBIDDEN):
        viol['readings'].append(tag)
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
# transitions (R3 / R4)
tv = []
s0 = RM.base(event='pump', step=1, employed=True, assist=True, parts=True)
for kind, extra, want in (('fault_start', {}, True), ('crew_wait', {'wait': 'wait_auth'}, True), ('crew_wait', {'wait': 'blocked'}, True), ('crew_done', {'action': 'retest'}, True),
                          ('backup_out', {}, True), ('crew_save_failed', {}, True), ('player_step', {'action': 'isolate'}, False), ('crew_step', {'action': 'diagnose'}, False),
                          ('crew_step', {'action': 'isolate'}, False), ('takeover', {}, False), ('overtemp_start', {}, False)):
    t, j = RM.toast(s0, dict(kind=kind, **extra), tc)
    if bool(t) != want or not j or (t and ('CR' in t or any(x in t for x in STATIONS))):
        tv.append([kind, t, j])
    if t:
        texts['toast'].add(t)
viol['R3/R4'] = tv
check('rulesOverAllStates', not any(viol.values()), states=n, violations={k: v[:3] for k, v in viol.items()}, counts={k: len(v) for k, v in viol.items()},
      note='IF15: the engineer and the player see the same next action except at 选择处理 / 已暂缓, where only the player has choices')

# 4 text fit (HarmonyOS Sans SC metrics, same sizes as the boards)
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

# 5 boards: present, captioned, layout boxes inside the frame and not overlapping
sheets = json.load(open(os.path.join(KIT, 'reports', 'sheets.json'), encoding='utf-8'))['sheets']
want = ['RC-A-player-fault.png', 'RC-B-crew-working.png', 'RC-C-crew-wait-auth.png', 'RC-D-takeover.png', 'RC-flow.png']
probs = [w for w in want if w not in [s['sheet'] for s in sheets] or not os.path.isfile(os.path.join(KIT, 'previews', w))]
for s in sheets:
    bx = s.get('boxes', {})
    for k, b in bx.items():
        if b[0] < 24 or b[1] < 24 or b[2] > 1896 or b[3] > 1056:
            probs.append([s['sheet'], k, 'outside safe area', [round(v) for v in b]])
    for (k1, a), (k2, b) in itertools.combinations(bx.items(), 2):
        if min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1]):
            probs.append([s['sheet'], k1, k2, 'overlap'])
check('boards', not probs, sheets=len(sheets), problems=probs)

# 6 flags and required files
need = ['README.md', 'copy/copy-table-p1.json', 'copy/copy-table-p1.csv', 'flow/rc_flow.json', 'flow/flow-table.csv', 'reused-assets.json'] + (['manifest.json'] if PACKAGE else [])
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
fl = []
if PACKAGE:
    m = json.load(open(os.path.join(KIT, 'manifest.json'), encoding='utf-8'))
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed') if m.get(k) is not False]
check('filesAndFlags', not mis and not fl, missing=mis, flags=fl)

out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'package' if PACKAGE else 'work', 'checks': RES}
target = REPORT or (os.path.join(KIT, 'reports', 'check.json') if PACKAGE or not os.path.exists(os.path.join(KIT, 'SHA256SUMS.txt')) else None)
if target:
    json.dump(out, open(target, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
else:
    print('frozen package: report not written (use --report <file>)')
print('%d/%d checks passed' % (out['passed'], out['total']))
sys.exit(0 if out['pass'] else 1)
