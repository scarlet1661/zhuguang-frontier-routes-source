# ART-UI-02-COLD-REPAIR (Claude, MAIN310 follow-up): the first cold-chain medical run (BR-003 医疗专送, 启明 -> 远望), a pump
# fault in flight and two routes from the same fault - the player repairs it, or the hired engineer does - back to the seat and
# settled at 远望. Reads the Cold311 engine replay (Automation/Evidence/Cold311/repair-branches.json: a CPU replay without
# pictures, still being revised by Codex, so a byte copy is kept here with its SHA) and writes work/repair.json:
# - every step's record, checked: 领件 costs nothing, 授权 costs nothing, the actual replacement books 120 CR of material, cash
#   moves only at settlement, a failed replacement save changes nothing and is retried at the same pump;
# - where the player goes now and who handles it, from the record (owner / station / crewPhase) and the installed rule that an
#   engineer waiting for permission points the player to 船员管理 (WayfarerRepairUI.cpp);
# - the reused surfaces drawn with the delivered ART-UI-02 P2 kit (source/p2kit, a read-only copy of staging-p2's source):
#   HUD situation / next / alert / toast at 1080p and 720p, the device screen (1024 x 512 world screen), the crew page;
#   installed copy where the installed HUD differs from P2 (situation lines, the stellar save alert, the failed-save message);
# - the P2 reference model fed with the same values, compared with the record (owner, next action, station).
# Usage: python cr_prep.py <游戏 root> <work dir>
import sys, os, json, hashlib, re, shutil
from PIL import Image
ROOT, W = sys.argv[1:3]
KIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'p2kit')
sys.dont_write_bytecode = True
sys.path.insert(0, KIT)
import ui_dl as D, ui_common as U, ui_screens as S, ui_hud as Hd, rc_model as RM, rc_build as B
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
REC = 'Automation/Evidence/Cold311/repair-branches.json'
SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
lab = lambda rel: os.path.join(LAB, *rel.split('/'))
sha = lambda b: hashlib.sha256(b).hexdigest()
rd = lambda rel: open(lab(rel), encoding='utf-8').read()
lineno = lambda text, s: text[:text.index(s)].count('\n') + 1
# ---------- the record (byte copy kept) ----------
raw = open(lab(REC), 'rb').read(); open(os.path.join(W, 'repair-branches.json'), 'wb').write(raw)
R = json.loads(raw)
routes = {r['actor']: r for r in R['routes']}
assert set(routes) == {'player', 'engineer'}
EV = {'player': ['fault-at-helm', 'diagnose', 'isolate', 'spare', 'replace-write-failed', 'replace', 'retest', 'back-at-helm', 'arrived', 'paid'],
      'engineer': ['fault-at-helm', 'crew-progress', 'crew-progress', 'crew-progress', 'authorization-required', 'material-authorized', 'crew-progress',
                   'crew-progress', 'back-at-helm', 'arrived', 'paid']}
for a, evs in EV.items():
    assert [f['event'] for f in routes[a]['frames']] == evs, (a, [f['event'] for f in routes[a]['frames']])
P, E = routes['player']['frames'], routes['engineer']['frames']
assert P[0] == E[0], 'both routes start from the same fault'
for a, r in routes.items():
    rc = r['receipt']; fr = r['frames']
    assert rc['net'] == rc['gross'] - rc['service'] - rc['parts'] - rc['fuel'] - rc['loss'], a
    assert fr[-1]['cashCr'] - fr[-2]['cashCr'] == rc['net'] and all(f['cashCr'] == fr[0]['cashCr'] for f in fr[:-1]), (a, 'cash moves only at settlement')
    assert rc['parts'] == 120 and r['contract'] == 'BR-003'
# 领件 / 写盘失败 / 实际更换 (player)
sp, wf, rp = P[3], P[4], P[5]
assert sp['spare'] and sp['materialCr'] == 0 and sp['panel'] == 'equipment' and sp['step'] == 2, '领件 is free'
assert wf['panel'] == 'pump' and wf['step'] == sp['step'] and wf['spare'] and wf['materialCr'] == 0 and not wf['auto'], 'the failed save changed nothing'
assert wf['nextAction'] == 'replace' and wf['station'] == 'pump' and wf['owner'] == 'player', 'retry at the same pump'
assert rp['step'] == 3 and not rp['spare'] and rp['materialCr'] == 120, 'the actual replacement books the material'
# 授权 / 领件 / 实际更换 (engineer)
assert E[4]['crewPhase'] == 'permission' and not E[4]['partsAuthorized'] and E[4]['materialCr'] == 0
assert E[5]['panel'] == 'crew' and E[5]['partsAuthorized'] and E[5]['materialCr'] == 0 and not E[5]['spare'], '授权 costs nothing and fetches nothing'
assert E[6]['spare'] and E[6]['materialCr'] == 0 and E[7]['step'] == 3 and E[7]['materialCr'] == 120 and not E[7]['spare']
for fr in (P, E):
    assert fr[-2]['dock'] == 'relay' and fr[-2]['event'] == 'arrived' and fr[-1]['event'] == 'paid'
# ---------- installed rules and copy (asserted, with lines) ----------
repui, iface, copy225, gameplay = rd(SRC + 'WayfarerRepairUI.cpp'), rd(SRC + 'WayfarerInterface225.cpp'), rd(SRC + 'WayfarerInterfaceCopy225.inl'), rd(SRC + 'WayfarerGameplay.cpp')
NEEDLE = {
    'permissionToCrew': (SRC + 'WayfarerRepairUI.cpp', repui, 'if(P.Owner==TEXT("engineer")&&In(Phase,{"permission","budget","funds","materials"}))Target=TEXT("crew");'),
    'nextVoyage': (SRC + 'WayfarerInterface225.cpp', iface, 'R.Auto?TEXT("can_leave"):!R.Docked?TEXT("takeover")'),
    'stellarAlert': (SRC + 'WayfarerInterface225.cpp', iface, 'R.AlertId=F.State.StellarTransfer?TEXT("stellar_save_failed"):TEXT("save_failed");'),
    'failedMessage': (SRC + 'WayfarerGameplay.cpp', gameplay, 'Message=TEXT("航行保存失败，本次操作未生效。");return false;'),
    'decks': (SRC + 'WayfarerClientHUD.cpp', rd(SRC + 'WayfarerClientHUD.cpp'), 'const TCHAR* Names[]={TEXT("驾驶舱"),TEXT("生活区"),TEXT("货舱"),TEXT("维修区")};'),
    'stations': (SRC + 'WayfarerGameplay.cpp', gameplay, '{TEXT("equipment"),FVector3f(1.6,0,-1)},{TEXT("engineering"),FVector3f(1.05,0,-8.35)},{TEXT("pump"),FVector3f(-1.05,0,-8.35)},{TEXT("crew"),FVector3f(-1.3,0,2.3)}'),
    # the seat's entry: the F3 bench in flight lists the devices and offers 离座检修 while there is a fault
    'benchDevices': (SRC + 'WayfarerWorkbench298.inl', rd(SRC + 'WayfarerWorkbench298.inl'), 'Line(Mid,TEXT("设备"),30);Row298(Mid,TEXT("冷却泵组"),UI.Pump,'),
    'benchEntry': (SRC + 'WayfarerWorkbench298.inl', rd(SRC + 'WayfarerWorkbench298.inl'), 'if(UI.Fault)BenchAction(TEXT("interact"),G.External?TEXT("进舱检修"):TEXT("离座检修")'),
    'pumpState': (SRC + 'WayfarerInterface225.cpp', iface, '&&I(V,"step")>=2&&!B(V,"resolved"))?TEXT("已隔离"):R.Fault&&S(V,"event")==TEXT("pump")?TEXT("故障"):TEXT("正常");'),
    'propulsion': (SRC + 'WayfarerInterface225.cpp', iface, 'R.Propulsion=F.SaveFailed?TEXT("暂停"):R.Limit<180?'),
}
SOURCE = {}
for k, (f, txt, s) in NEEDLE.items():
    assert s in txt, (k, s); SOURCE[k] = [f, lineno(txt, s)]
IC = {}   # installed copy: id -> current text (third column)
for m in re.finditer(r'\{TEXT\("([a-z0-9_.]+)"\),TEXT\("(.*?)"\),TEXT\("(.*?)"\)\}', copy225):
    IC[m[1]] = m[3]
for k in ('hud.sit.cruise', 'hud.sit.save_failed', 'hud.sit.paused', 'hud.sit.docked', 'hud.alert.stellar_save_failed', 'hud.next.takeover', 'hud.next.can_leave', 'hud.next.deliver'):
    assert k in IC, k
    SOURCE['copy.' + k] = [SRC + 'WayfarerInterfaceCopy225.inl', lineno(copy225, 'TEXT("%s")' % k)]
# ---------- P2 kit ----------
spec, icons, reused, extra = U.load(KIT, ROOT)
C = S.Ctx(spec['tokens'], icons)
rc, b2, b1, allc = B.copies(KIT, ROOT)
PHASE = {'idle': 'idle', 'travelling': 'travelling', 'permission': 'permission', 'complete': 'complete', 'taken_over': 'idle'}
STATION = {'engineering': '系统诊断台', 'equipment': '备件柜', 'pump': '冷却泵组', 'crew': '船员管理', 'bridge': '驾驶座'}
ACTION = {'diagnose': '诊断', 'isolate': '隔离回路', 'spare': '领取泵芯', 'replace': '更换泵芯', 'retest': '复测'}
def state(f, issued):
    """The P2 model input for one recorded step (fields the record does not carry keep the P2 defaults)."""
    return RM.base(stage='rendezvous', dock=f['dock'], credits=f['cashCr'], has_cargo=True, event='pump', step=f['step'], resolved=not f['broken'],
                   spare=f['spare'], spare_issued=issued, temperature=f['temperatureC'], quality=f['quality'], employed=True, assist=True,
                   held=f['crewPhase'] == 'taken_over', parts=f['partsAuthorized'], budget=120 if f['partsAuthorized'] else 0,
                   spent=f['materialCr'] if f['owner'] == 'engineer' or f['crewPhase'] == 'complete' else 0, phase=PHASE[f['crewPhase']],
                   att_known=f['atStation'] is not None, at_station=f['atStation'], panel=f['panel'], view='seated' if f['seated'] else 'walking',
                   flight_save_failed=f['event'] == 'replace-write-failed')
def situation(f):
    if f['dock']:
        return IC['hud.sit.docked'].replace('{port}', '远望站'), 'hud.sit.docked'
    if f['event'] == 'replace-write-failed':
        return IC['hud.sit.save_failed'], 'hud.sit.save_failed'
    return (IC['hud.sit.cruise' if f['auto'] else 'hud.sit.paused'].replace('{destination}', '远望站'), 'hud.sit.cruise' if f['auto'] else 'hud.sit.paused')
def hud(f, s):
    """HUD as the reused surfaces show it: P2 next cue while a fault is handled, the installed voyage cue after it, installed alerts."""
    h = RM.hud(s, allc); nx, al = h['next'], h['alert']
    nxt = (nx['text'], nx['key'], 'P2 ' + nx['owner']) if nx['visible'] and nx['text'] else None
    if not RM.fault_active(s) and not f['panel']:
        k = 'hud.next.deliver' if f['dock'] and f['event'] == 'arrived' else None if f['dock'] else 'hud.next.can_leave' if f['auto'] else 'hud.next.takeover'
        nxt = (IC[k], 'C' if k == 'hud.next.takeover' else None, k) if k else None
    alert = (al['style'], al['text'], 'P2 ' + al['id']) if al else None
    if f['event'] == 'replace-write-failed':
        alert = ('fault', IC['hud.alert.stellar_save_failed'], 'hud.alert.stellar_save_failed')
    toast = '航行保存失败，本次操作未生效。' if f['event'] == 'replace-write-failed' else None
    return nxt, alert, toast
def render_hud(sit, nxt, alert, toast, res):
    dl, sh = B.situation(C, 0, 0, ('route', sit), (nxt[0], nxt[1]) if nxt else None, res)
    y = sh + 10; wmax = 360
    if alert:
        dl += Hd.alert(C, 280, y, (alert[0], alert[1], None, None)); y += 58; wmax = 560
    if toast:
        tdl, tbox = B.toast(C, 280, y + 44, toast, res); dl += tdl; y += 54
        if tbox[0] < 0:
            dl = D.shift(dl, -tbox[0], 0); wmax = max(wmax - tbox[0], tbox[2] - tbox[0])
        else:
            wmax = max(wmax, tbox[2])
    return D.render(dl, int(wmax) + 2, int(y) + 2, res / 1080)
def where_who(f):
    """Where the player goes now and who handles the repair, from the record."""
    own = f['owner']; ph = f['crewPhase']
    if f['dock']:
        return ('bridge', '你') if f['event'] == 'arrived' else (None, '搬运车')         # 交付 at the helm; then the carrier unloads
    if own == 'player':
        return f['station'], '你'
    if own == 'engineer':
        if ph == 'permission':
            return (None, '轮机员') if f['partsAuthorized'] else ('crew', '轮机员')     # authorized: leaving the terminal is all that is left
        return None, '轮机员'
    return (None if f['seated'] else 'bridge'), '—'
out = {'record': REC, 'recordSha256': sha(raw), 'recordScope': R['scope'], 'originSha256': R['originSha256'], 'source': SOURCE,
       'kit': {'from': 'Starship-Interior/artifacts/gameplay-art/ART-UI-02-repair-crew-v1/source-p2', 'files': {n: sha(open(os.path.join(KIT, n), 'rb').read()) for n in sorted(os.listdir(KIT)) if not n.startswith('__')}},
       'receipts': {a: r['receipt'] for a, r in routes.items()}, 'routes': {}}
img = os.path.join(W, 'img'); os.makedirs(img, exist_ok=True)
mism = []
for a in ('player', 'engineer'):
    issued = False; steps = []
    for i, f in enumerate(routes[a]['frames']):
        issued = issued or f['spare'] or f['materialCr'] > 0
        s = state(f, issued)
        pl = RM.plan(s); nc = RM.next_cue(dict(s, panel=''), allc)
        own_m = pl['owner'] if pl['faultActive'] else 'none'
        cmp_ = {'owner': [f['owner'], own_m], 'nextAction': [f['nextAction'], pl['canonicalActionId']], 'station': [f['station'], pl['targetStationId']]}
        bad = {k: v for k, v in cmp_.items() if v[0] != v[1]}
        if bad: mism.append({'route': a, 'step': i, 'event': f['event'], 'diff': bad})
        go, who = where_who(f)
        sit, sit_id = situation(f); nxt, alert, toast = hud(f, s)
        base_id = '%s-%02d' % (a[0], i)
        files = {}
        for res in (1080, 720):
            im = render_hud(sit, nxt, alert, toast, res); p = os.path.join(img, '%s-hud-%d.png' % (base_id, res)); im.save(p); files['hud%d' % res] = os.path.basename(p)
        # the seat shows the fault and the entry only (MAIN311): no device screen there; elsewhere the screen of the device in use
        dev = None if f['seated'] else f['panel'] if f['panel'] in ('engineering', 'equipment', 'pump') else \
            f['station'] if f['owner'] == 'engineer' and f['station'] in ('engineering', 'equipment', 'pump') and f['crewPhase'] != 'permission' else None
        bench = None
        if f['seated'] and not f['dock']:
            pump = '已隔离' if f['step'] >= 2 and f['broken'] else '故障' if f['broken'] else '正常'
            bench = {'rows': [['冷却泵组', pump], ['推进', '暂停' if f['event'] == 'replace-write-failed' else '正常'], ['冷藏货柜', '%.1f °C' % f['temperatureC']]],
                     'entry': '离座检修' if f['broken'] else None}
        att = None if f['owner'] != 'engineer' else '在' if f['atStation'] else '前往' if f['atStation'] is False else '负责（到岗未采样）'
        devtxt = None
        if dev:
            d = RM.device(s, dev, allc); dl = B.device_dl(C, d); im = D.render(dl, 1024, 512, 1.0)
            p = os.path.join(img, '%s-device.png' % base_id); im.save(p); files['device'] = os.path.basename(p)
            devtxt = {'station': dev, 'open': d['open'], 'title': d['title'], 'status': d['status'][1], 'cause': d['cause'], 'steps': d['steps'],
                      'row': [d['row']['label'], d['row']['text']] if d['row'] else None, 'rows': d['rows'],
                      'actions': [[x['key'], x['name'], x['tag'], x['enabled']] for x in d['actions']]}
        crewtxt = None
        if f['panel'] == 'crew' or f['crewPhase'] == 'permission':
            cs = dict(s, panel='crew', seated=False, view='walking'); cp = RM.crew(cs, allc, b2)
            for res in (1080, 720):
                cdl, cbox = B.crew_dl(C, 0, 0, cp, b2, allc, res); im = D.render(cdl, 380, cbox[3] + 2, res / 1080)
                p = os.path.join(img, '%s-crew-%d.png' % (base_id, res)); im.save(p); files['crew%d' % res] = os.path.basename(p)
            crewtxt = {'status': cp['status'][1], 'duty': cp['duty'], 'job': cp['job'], 'reason': cp['reason'], 'parts': cp['parts'],
                       'buttons': [[b[0], b[1], b[2], b[3]] for b in cp['buttons']]}
        files = {k: {'file': v, 'sha256': sha(open(os.path.join(img, v), 'rb').read()), 'w': Image.open(os.path.join(img, v)).size[0]} for k, v in files.items()}
        steps.append({'i': i, 'id': base_id, 'record': f, 'go': go, 'who': who, 'attendance': att, 'bench': bench, 'situation': [sit, sit_id], 'next': list(nxt) if nxt else None,
                      'alert': list(alert) if alert else None, 'toast': toast, 'device': devtxt, 'crew': crewtxt, 'model': cmp_, 'files': files})
    out['routes'][a] = steps
out['modelMismatches'] = mism
json.dump(out, open(os.path.join(W, 'repair.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for a in ('player', 'engineer'):
    for st in out['routes'][a]:
        f = st['record']
        print('%s %-22s 去 %-11s 谁 %-3s | sit %s | next %s | alert %s | dev %s | crew %s' % (st['id'], f['event'], st['go'], st['who'], st['situation'][0],
              st['next'][0] if st['next'] else '—', st['alert'][1] if st['alert'] else '—', (st['device'] or {}).get('status'), (st['crew'] or {}).get('status')))
print('MODEL MISMATCHES', json.dumps(mism, ensure_ascii=False))
print('CR_PREP record', sha(raw)[:12])
