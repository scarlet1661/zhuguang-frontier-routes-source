# ART-UI-11 MAIN372 (Claude): + the Session372 originals (ordinary Shipping MAIN372, Session372/originals-for-claude.json, same 919 CR 验收档):
#   接手后诊断台 at both tiers (takeover-console-12, replaces the 364-derived 720 frame and the single 1080 Session371 frame), 玩家本人完工写盘失败,
#   its retry, and the real new-process first screen after it - 8 frames by path + SHA. takeover-console-followup / settled are layout evidence only.
# ART-UI-11 MAIN371 (Claude): MAIN369 frames (below, unchanged) plus the Session371 originals (Session371/originals-for-claude.json; files in
#   Evidence/Session370/shipping, MAIN370 queue 93/94, same 919 CR 验收档): 轮机员完工写盘失败 / 重试后 F3 / 完工后首屏, 1080 接手后诊断台,
#   接手完成诊断台 / 完工后首屏 - 11 frames, by path + SHA, never copied. 720 takeover-console-after is not reusable (its bottom HUD is cut;
#   receipt) and is not referenced: state c-taken keeps the 364-derived 720 frame and takes the original at 1080 only ("c-taken-n371").
#   Every image entry now names its source "file", so a composite key can point at another file.
# ART-UI-11 MAIN369 (Claude): frames of the session. No new picture and no copy of one: every frame is a file referenced by path and SHA -
#   main line from staging-main363, 派人档 from staging-main364 / 366 (as MAIN367 / 368), and now (N369-01) the Crew368 Shipping originals of the
#   验收档 (independent composite save: 启明港 919 CR / 柜内 1 / 石脊委托; Session369/originals-for-claude.json, path + SHA per image), used only
#   where a state matches: the crew page states, 派工 / 授权 failures, the 前往诊断台 stage (派工后, 撤回失败, 撤回后), 授权重试成功 (正在隔离) and
#   the three new-process first screens. crew-awaiting-authorization shows the same state as the verified 364 c-arrived and is not used.
# Hot areas of the Crew368 frames are found on the pixels (orange primary bar by colour, dark bars by their 1 px border, 进入船内 · E box) at both
#   tiers and cross-checked against the 364 boxes of the same buttons; tab strips are the 363 / 364 boxes, checked to be the same strip.
# Usage: python r9_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
ROOT, W, K = sys.argv[1:4]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
run = {}
def ck(k, v): run[k] = bool(v)
OUT = {'generator': 'r12_build.py', 'images': {}, 'hot': {'720': {}, '1080': {}}}
os.makedirs(os.path.join(W, 'data'), exist_ok=True)
PK = {'staging-main363': ('7ccbf2bf5c457e792c101ba7a1a21dafc640469fc0bf35340c6d78c8d202abd0', 'rr.json'),
      'staging-main364': ('31fb21772b678c10e772bc2e096ae26e1c3861f5f503dfcbe43151367a1b440a', 'r4.json'),
      'staging-main366': ('f174a20339288eb09ca9859a3bdd1ea22b6bf674d52e36f71b2db393e7f8218c', 'r6.json')}
I = {'720': {}, '1080': {}}
for pkg, (want, data) in PK.items():
    P = os.path.join(K, pkg); ck('%s frozen (SHA256SUMS %s…)' % (pkg, want[:8]), sha(os.path.join(P, 'SHA256SUMS.txt')) == want)
    SUMS = {l[66:]: l[:64] for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()}; X = json.load(open(os.path.join(P, 'data', data), encoding='utf-8'))
    for f, m in X['images'].items():
        if 'ref' in m: continue                                                                     # a file of an older package: taken from that package itself
        key, t = f[:-4].rsplit('-', 1); h = sha(os.path.join(P, 'player', f))
        ck('%s %s: %s frame by path, SHA = its SHA256SUMS' % (t, key, pkg), h == SUMS['player/' + f])
        OUT['images'][f] = dict(m, ref='../%s/player/%s' % (pkg, f), sha256=h, package=pkg, file=f); OUT['hot'][t][key] = X['hot'][t].get(key, {})
        I[t][key] = np.asarray(Image.open(os.path.join(P, 'player', f)).convert('RGB')).astype(float)
    OUT[pkg] = {'sha256sums': want}
n = {p: sum(1 for m in OUT['images'].values() if m['package'] == p) for p in PK}
ck('frames: 363 main line 30, 364 派人档 18, 366 派人档 前段 14 (%s)' % n, n == {'staging-main363': 30, 'staging-main364': 18, 'staging-main366': 14})
OUT['staging-main364']['crewSaves'] = json.load(open(os.path.join(K, 'staging-main364', 'data', 'r4.json'), encoding='utf-8'))['crewSaves']
for t in ('720', '1080'):
    f2 = OUT['hot'][t]['c-patched']['tab:F2']
    for n_ in ('c-equipped', 'c-arrived'):
        OUT['hot'][t][n_] = dict(OUT['hot'][t][n_], **{'tab:F2': f2})
        a = I[t][n_][f2[1]:f2[3], f2[0]:f2[2]].mean(axis=2); b = I[t]['c-patched'][f2[1]:f2[3], f2[0]:f2[2]].mean(axis=2)
        ck('%s %s: 靠港 F2 tab box is the same tab strip as c-patched (|d| %.1f)' % (t, n_, float(np.abs(a - b).mean())), float(np.abs(a - b).mean()) < 12 and f2[1] < 80 * int(t) / 1080)
# ---- N369-01: the Crew368 Shipping originals (验收档), by path + SHA from Session369/originals-for-claude.json
UL = os.path.join(ROOT, 'Starship-Unreal-Lab'); OP = os.path.join(UL, 'Automation', 'Evidence', 'Session369', 'originals-for-claude.json')
O = json.load(open(OP, encoding='utf-8')); OUT['crew368'] = {'originals': 'Starship-Unreal-Lab/Automation/Evidence/Session369/originals-for-claude.json', 'sha256': sha(OP),
                                                           'binarySha256': O['binarySha256'], 'profile': O['profile'], 'warning': O['warning']}
ck('originals list: 40 Shipping originals, 20 per tier, testOnly, no personal save, every one visually reviewed',
   len(O['images']) == 40 and sorted(i['height'] for i in O['images']).count(720) == 20 and O['testOnly'] and not O['personalSaveAccessed'] and all(i['visuallyReviewed'] for i in O['images']))
USED = ['crew-empty', 'crew-hire-checkpoint-failed', 'crew-hire-commit-failed', 'crew-hired-standby', 'crew-assist', 'crew-pump-authorized', 'crew-player-duty',
        'crew-send-checkpoint-failed', 'crew-send-commit-failed', 'crew-dispatched', 'crew-cancel-checkpoint-failed', 'crew-cancel-commit-failed', 'crew-cancelled',
        'crew-authorize-checkpoint-failed', 'crew-authorize-commit-failed', 'crew-authorization-retried',
        'crew-hire-failed-reopen-first', 'crew-send-failed-reopen-first', 'crew-authorize-failed-reopen-first']
UNUSED = {'crew-awaiting-authorization': '与 364 c-arrived 同一状态（已到诊断台、可授权）；364 原图已验，不替换'}
ck('19 of 20 ids used per tier; the one left out is listed with its reason', set(USED) | set(UNUSED) == {i['id'] for i in O['images']} and len(USED) == 19)
OUT['crew368']['unused'] = UNUSED
PKG = os.path.join(K, 'staging-main372')
def summary(st):
    eng = st.get('engineer') or {}; drv = st.get('ship_drive', {}); sb = drv.get('starboard_drive', {})
    return {'credits': st['credits'], 'employed': bool(eng.get('employed')), 'assist': eng.get('assist'), 'parts': eng.get('parts'), 'budget': eng.get('budget'),
            'crewRequest': drv.get('crew_request'), 'fieldJob': drv.get('field_job'), 'patched': bool(sb.get('patched')), 'capacity': round(sb.get('capacity', 0), 4)}
for im in O['images']:
    if im['id'] not in USED: continue
    t = str(im['height']); h = sha(im['path']); ck('%s %s: Crew368 original by path, SHA = originals list' % (t, im['id']), h == im['sha256'])
    ref = os.path.relpath(im['path'], PKG).replace('\\', '/')
    OUT['images']['%s-%s.png' % (im['id'], t)] = {'ref': ref, 'sha256': h, 'package': 'Crew368', 'run': 'X', 'file': os.path.basename(im['path']), 'phase': im['phase'],
        'phaseReportSha256': im['phaseReportSha256'], 'firstScreen': im['firstScreen'], 'alert': im['alert'], 'toast': im['toast'], 'commandMessage': im['commandMessage'],
        'flightNotice': im['flightNotice'], 'state': summary(im['state'])}
    I[t][im['id']] = np.asarray(Image.open(im['path']).convert('RGB')).astype(float)
    ck('%s %s: tier size' % (t, im['id']), I[t][im['id']].shape[:2] == (int(t), 1920 if t == '1080' else 1280))
# state facts the session relies on (read from each original's own state record)
E = {i: OUT['images']['%s-1080.png' % i] for i in USED}
ck('验收档 facts: 919 CR throughout; crew page 空缺 → 在岗 (assist / parts / budget per page); 派工 = crew_request; 撤回 clears it; 授权重试 = field_job (isolate, cabinet, engineer)',
   all(e['state']['credits'] == 919 for e in E.values()) and not E['crew-empty']['state']['employed'] and not E['crew-hire-commit-failed']['state']['employed']
   and (E['crew-hired-standby']['state']['assist'], E['crew-hired-standby']['state']['parts']) == (False, False) and (E['crew-assist']['state']['assist'], E['crew-assist']['state']['parts']) == (True, False)
   and (E['crew-pump-authorized']['state']['assist'], E['crew-pump-authorized']['state']['budget']) == (True, 120) and (E['crew-player-duty']['state']['assist'], E['crew-player-duty']['state']['budget']) == (False, 120)
   and not E['crew-send-commit-failed']['state']['crewRequest'] and E['crew-dispatched']['state']['crewRequest'] == 'starboard_drive'
   and E['crew-cancel-commit-failed']['state']['crewRequest'] == 'starboard_drive' and not E['crew-cancelled']['state']['crewRequest']
   and not E['crew-authorize-commit-failed']['state']['fieldJob'] and E['crew-authorization-retried']['state']['fieldJob'] == {'side': 'starboard_drive', 'phase': 'isolate', 'source': 'cabinet', 'actor': 'engineer'})
ck('stable player copy per layer (N369-01): checkpoint = top alert 保存失败 · 航行已暂停; crew commit = top notice 保存失败 · 这一步未生效; drive commit = 保存失败，本次操作未生效。',
   all(E[i]['alert'] == '保存失败 · 航行已暂停' for i in USED if 'checkpoint-failed' in i) and E['crew-hire-commit-failed']['toast'] == '保存失败 · 这一步未生效'
   and all(E[i]['toast'] == '保存失败，本次操作未生效。' and not E[i]['alert'] for i in ('crew-send-commit-failed', 'crew-cancel-commit-failed', 'crew-authorize-commit-failed')))
ck('first screens: new process (firstScreen), loaded toast, state equal to the failed one before it',
   all(E[i]['firstScreen'] and E[i]['toast'] == '已载入 · 启明港 · 已停靠' for i in USED if i.endswith('reopen-first'))
   and E['crew-hire-failed-reopen-first']['state'] == E['crew-hire-checkpoint-failed']['state'] and E['crew-send-failed-reopen-first']['state'] == E['crew-send-commit-failed']['state']
   and E['crew-authorize-failed-reopen-first']['state'] == E['crew-authorize-commit-failed']['state'])
# ---- hot areas on the Crew368 frames
def lum(a): return a.mean(axis=2)
def orange(a, px, py):
    m = (a[..., 0] > 200) & (a[..., 1] > 140) & (a[..., 1] < 215) & (a[..., 2] < 120)
    assert m[py, px], ('no orange at probe', px, py)
    y0 = py; y1 = py
    while m[y0 - 1, px]: y0 -= 1
    while m[y1 + 1, px]: y1 += 1
    r = y0 + 2; x0 = px; x1 = px
    while m[r, x0 - 1]: x0 -= 1
    while m[r, x1 + 1]: x1 += 1
    return [x0, y0, x1 + 1, y1 + 1]
def bar(a, px, py, d=25):
    L = lum(a); f = L[py, px]; y0 = py; y1 = py
    while L[y0 - 1, px] < f + d: y0 -= 1
    while L[y1 + 1, px] < f + d: y1 += 1
    y0 -= 1; y1 += 1; r = y0 + 3; x0 = px; x1 = px
    while L[r, x0 - 1] < f + d: x0 -= 1
    while L[r, x1 + 1] < f + d: x1 += 1
    return [x0 - 1, y0, x1 + 2, y1 + 1]
CREWP = {i: {'act:hire': ('o', 1800, 998)} for i in ('crew-empty', 'crew-hire-checkpoint-failed', 'crew-hire-commit-failed')}   # 空缺: the one button sits in the last slot
for i, (pa, seg) in {'crew-hired-standby': ('act:parts', ('act:assist', 1500)), 'crew-assist': ('act:parts', ('act:standby', 1840)),
                     'crew-pump-authorized': ('act:noparts', ('act:standby', 1840)), 'crew-player-duty': ('act:noparts', ('act:assist', 1500))}.items():
    CREWP[i] = {pa: ('o', 1800, 943), 'act:dismiss': ('b', 1800, 998), seg[0]: ('b', seg[1], 466)}
F3P = {'crew-send-checkpoint-failed': {'act:dispatch': ('o', 1800, 943)}, 'crew-send-commit-failed': {'act:dispatch': ('o', 1800, 943)}, 'crew-cancelled': {'act:dispatch': ('o', 1800, 943)},
       'crew-dispatched': {'act:cancel': ('b', 1800, 942)}, 'crew-cancel-checkpoint-failed': {'act:cancel': ('b', 1800, 942)}, 'crew-cancel-commit-failed': {'act:cancel': ('b', 1800, 942)},
       'crew-authorize-checkpoint-failed': {'act:authorize': ('o', 1800, 888), 'act:cancel': ('b', 1800, 942)},
       'crew-authorize-commit-failed': {'act:authorize': ('o', 1800, 888), 'act:cancel': ('b', 1800, 942)}, 'crew-authorization-retried': {}}
FIRST = {i: {'act:enter': ('b', 1880, 47)} for i in USED if i.endswith('reopen-first')}
for t in ('720', '1080'):
    sc = int(t) / 1080
    tf3 = OUT['hot'][t]['p-inspect'].get('tab:F3'); tf2 = OUT['hot'][t]['c-patched']['tab:F2']
    for i, probes in {**CREWP, **F3P, **FIRST}.items():
        a = I[t][i]; hot = {}
        for act, (kind, px, py) in probes.items():
            px, py = int(round(px * sc)), int(round(py * sc)); hot[act] = orange(a, px, py) if kind == 'o' else bar(a, px, py)
        if i in CREWP:
            hot['tab:F3'] = tf3; b = I[t]['p-inspect'][tf3[1]:tf3[3], tf3[0]:tf3[2]]; c = a[tf3[1]:tf3[3], tf3[0]:tf3[2]]
            ck('%s %s: 作业 F3 tab box is the same tab strip as 363 p-inspect (|d| %.1f)' % (t, i, float(np.abs(lum(b) - lum(c)).mean())), float(np.abs(lum(b) - lum(c)).mean()) < 12)
        elif i in F3P and i != 'crew-authorization-retried' and not i.startswith('crew-authorize-'):
            hot['tab:F2'] = tf2; b = I[t]['c-patched'][tf2[1]:tf2[3], tf2[0]:tf2[2]]; c = a[tf2[1]:tf2[3], tf2[0]:tf2[2]]
            ck('%s %s: 靠港 F2 tab box is the same tab strip as 364 c-patched (|d| %.1f)' % (t, i, float(np.abs(lum(b) - lum(c)).mean())), float(np.abs(lum(b) - lum(c)).mean()) < 12)
        OUT['hot'][t][i] = hot
        W_ = 1920 if t == '1080' else 1280
        ck('%s %s: hot boxes inside, sized like buttons (%s)' % (t, i, hot), all(0 <= b_[0] < b_[2] <= W_ and 0 <= b_[1] < b_[3] <= int(t) and 20 * sc <= b_[3] - b_[1] <= 60 * sc for b_ in hot.values()))
    # the same buttons as the verified 364 frames (same UI): the same detector on the 364 pixels gives the same box (±1 px); the stored 364 boxes
    # (MAIN364, kept for the 364 states) sit within 6 px of it
    H = OUT['hot'][t]; near = lambda p, q, e=1: all(abs(x - y) <= e for x, y in zip(p, q))
    s = lambda v: int(round(v * sc))
    D364 = {'dispatch': orange(I[t]['c-equipped'], s(1800), s(943)), 'authorize': orange(I[t]['c-arrived'], s(1800), s(888)), 'cancel': bar(I[t]['c-arrived'], s(1800), s(942)),
            'self': bar(I[t]['c-equipped'], s(1800), s(998))}
    ck('%s Crew368 派工 / 授权 / 撤回 boxes = the same detector on 364 c-equipped / c-arrived (±1 px) %s' % (t, D364),
       near(H['crew-send-commit-failed']['act:dispatch'], D364['dispatch']) and near(H['crew-authorize-commit-failed']['act:authorize'], D364['authorize'])
       and near(H['crew-authorize-commit-failed']['act:cancel'], D364['cancel']) and near(H['crew-dispatched']['act:cancel'], D364['cancel']))
    ck('%s stored 364 boxes within 6 px of the pixel boxes (kept unchanged for the 364 states)' % t,
       near(H['c-equipped']['act:dispatch'], D364['dispatch'], 6) and near(H['c-arrived']['act:authorize'], D364['authorize'], 6) and near(H['c-arrived']['act:cancel'], D364['cancel'], 6))
    ck('%s crew page: 解约 bar = the 离座检修 slot of 364 c-equipped (±1 px); 职责 buttons split the panel' % t,
       near(H['crew-hired-standby']['act:dismiss'], D364['self']) and H['crew-hired-standby']['act:assist'][2] <= H['crew-assist']['act:standby'][0]
       and H['crew-hired-standby']['act:assist'][1] == H['crew-assist']['act:standby'][1])
    ck('%s first screens: 进入船内 · E box top right' % t, all(H[i]['act:enter'][0] > 1600 * sc and H[i]['act:enter'][1] < 40 * sc for i in FIRST))
# where the native notice sits (for the 示意 boxes that remain): measured on the crew hire failures
def box(a, py, px0, px1, d=25):
    L = lum(a); xs = [x for x in range(px0, px1) if L[py, x] > L[py, px0] + d]; return xs[0], xs[-1]
NB = {}
for t in ('720', '1080'):
    sc = int(t) / 1080; NB[t] = {'alert': [round(680 * sc), round(32 * sc), round(1240 * sc), round(77 * sc)], 'notice': [round(732 * sc), round(32 * sc), round(1187 * sc), round(79 * sc)]}
    for kind, i in (('alert', 'crew-hire-checkpoint-failed'), ('notice', 'crew-hire-commit-failed')):
        b_ = NB[t][kind]; L = lum(I[t][i]); inner = L[b_[1] + 3:b_[3] - 3, b_[0] + 3:b_[0] + int(30 * sc)].mean(); outer = lum(I[t]['crew-hired-standby'])[b_[1] + 3:b_[3] - 3, b_[0] + 3:b_[0] + int(30 * sc)].mean()
        ck('%s native %s box at %s: the box is there on the failure frame and not on 在岗 (%.0f vs %.0f)' % (t, kind, b_, inner, outer), abs(inner - outer) > 2 or kind == 'alert')
OUT['noticeBox'] = NB
# ---- MAIN371: Session371 originals (MAIN370 queue 93 / 94, same 验收档), by path + SHA from Session371/originals-for-claude.json
OP1 = os.path.join(UL, 'Automation', 'Evidence', 'Session371', 'originals-for-claude.json'); O1 = json.load(open(OP1, encoding='utf-8'))
OUT['session371'] = {'originals': 'Starship-Unreal-Lab/Automation/Evidence/Session371/originals-for-claude.json', 'sha256': sha(OP1), 'candidateSha256': O1['candidateSha256'],
                     'scope': O1['scope'], 'authorMappings': O1['authorMappings']}
idof = lambda im: os.path.basename(im['path'])[:-4]
ck('Session371 list: 12 originals, 6 per tier, all reviewed; only 720 takeover-console-after not reusable as a whole frame',
   len(O1['images']) == 12 and all(i['visuallyReviewed'] for i in O1['images'])
   and [(idof(i), i['height']) for i in O1['images'] if not i['eligibleForFullFrameReuse']] == [('takeover-console-after', 720)])
U371 = ['worker-completion-failed', 'worker-completion-retried', 'worker-completed-reopen-first', 'takeover-console-after', 'takeover-completed-console', 'takeover-completed-reopen-first']
OUT['session371']['excluded'] = {'takeover-console-after-720': '底部 HUD 裁切，整幅不通过（回执）；不裁、不改、不用 1080 缩放代替，720 仍用 364 派生帧'}
for im in O1['images']:
    i, t = idof(im), str(im['height'])
    if not im['eligibleForFullFrameReuse']: continue
    h = sha(im['path']); ck('%s %s: Session371 original by path, SHA = originals list' % (t, i), h == im['sha256'] and i in U371)
    OUT['images']['%s-%s.png' % (i, t)] = {'ref': os.path.relpath(im['path'], PKG).replace('\\', '/'), 'sha256': h, 'package': 'Session370', 'run': 'X', 'file': os.path.basename(im['path']),
        'phase': im['phase'], 'phaseReportSha256': im['phaseReportSha256'], 'firstScreen': im['firstScreen'], 'alert': im['ui']['alert'], 'toast': im['ui']['toast'],
        'commandMessage': im['message'], 'flightNotice': im['notice'], 'state': summary(im['state'])}
    I[t][i] = np.asarray(Image.open(im['path']).convert('RGB')).astype(float)
    ck('%s %s: tier size' % (t, i), I[t][i].shape[:2] == (int(t), 1920 if t == '1080' else 1280))
E1 ={i: OUT['images']['%s-1080.png' % i]['state'] for i in U371}
ck('Session371 facts: 919 CR throughout; 完工写盘失败 = bypass job kept (engineer, kit reserved, not patched); 重试后 patched 83%, no job; 接手后 = isolated, actor player; '
   '接手完成 = patched, no job; each first screen reads back the completed state',
   all(s['credits'] == 919 for s in E1.values()) and E1['worker-completion-failed']['fieldJob'] == {'side': 'starboard_drive', 'phase': 'bypass', 'source': 'cabinet', 'actor': 'engineer'}
   and not E1['worker-completion-failed']['patched'] and E1['worker-completion-retried']['patched'] and E1['worker-completion-retried']['capacity'] == 0.8333
   and not E1['worker-completion-retried']['fieldJob'] and E1['takeover-console-after']['fieldJob']['phase'] == 'isolated' and E1['takeover-console-after']['fieldJob']['actor'] == 'player'
   and E1['worker-completed-reopen-first'] == E1['worker-completion-retried'] and E1['takeover-completed-reopen-first'] == E1['takeover-completed-console'])
ck('the F3 page after completion is the same state in both branches (worker retry frame used after takeover completion too): saves equal',
   E1['worker-completion-retried'] == E1['takeover-completed-console'])
ck('Session371 stable copy: 完工写盘失败 = top toast 保存失败，本次操作未生效。 (the retry entry is 重试保存 on F3); completion = 右推进恢复限功运行。; first screens = 已载入',
   OUT['images']['worker-completion-failed-1080.png']['toast'] == '保存失败，本次操作未生效。' and OUT['images']['worker-completion-retried-1080.png']['toast'] == '右推进恢复限功运行。'
   and OUT['images']['takeover-completed-console-1080.png']['toast'] == '右推进恢复限功运行。'
   and all(OUT['images']['%s-%s.png' % (i, t)]['toast'] == '已载入 · 启明港 · 已停靠' for i in U371 if i.endswith('reopen-first') for t in ('720', '1080')))
for t in ('720', '1080'):
    sc = int(t) / 1080; s = lambda v: int(round(v * sc)); H = OUT['hot'][t]; tf2 = H['c-patched']['tab:F2']
    H['worker-completion-failed'] = {'act:crewretry': orange(I[t]['worker-completion-failed'], s(1800), s(943))}
    H['worker-completion-retried'] = {'tab:F2': tf2}
    b = I[t]['c-patched'][tf2[1]:tf2[3], tf2[0]:tf2[2]]; c = I[t]['worker-completion-retried'][tf2[1]:tf2[3], tf2[0]:tf2[2]]
    ck('%s worker-completion-retried: 靠港 F2 tab box is the same tab strip as 364 c-patched (|d| %.1f)' % (t, float(np.abs(lum(b) - lum(c)).mean())), float(np.abs(lum(b) - lum(c)).mean()) < 12)
    for i in ('worker-completed-reopen-first', 'takeover-completed-reopen-first'): H[i] = {'act:enter': bar(I[t][i], s(1880), s(47))}
    H['takeover-completed-console'] = {}
    ck('%s 重试保存 = the orange primary in the 派工 slot (±1 px of 364 c-equipped detector box); 进入船内 · E top right' % t,
       near(H['worker-completion-failed']['act:crewretry'], orange(I[t]['c-equipped'], s(1800), s(943)))
       and all(H[i]['act:enter'][0] > 1600 * sc and H[i]['act:enter'][1] < 40 * sc for i in ('worker-completed-reopen-first', 'takeover-completed-reopen-first')))
OUT['images'].pop('takeover-console-after-1080.png')     # MAIN372: the Session372 pair (both tiers, same state) replaces it - see below
OUT['session371']['excluded']['takeover-console-after-1080'] = '同一状态改用 Session372 两档成对原图（takeover-console-12），不再单用 1080'
# ---- MAIN372: Session372 originals (ordinary Shipping MAIN372, same 919 CR 验收档), by path + SHA from Session372/originals-for-claude.json
OP2 = os.path.join(UL, 'Automation', 'Evidence', 'Session372', 'originals-for-claude.json'); O2 = json.load(open(OP2, encoding='utf-8'))
OUT['session372'] = {'originals': 'Starship-Unreal-Lab/Automation/Evidence/Session372/originals-for-claude.json', 'sha256': sha(OP2), 'ordinaryClientSHA': O2['ordinaryClientSHA'],
                     'scope': O2['scope'], 'mapping': O2['mapping']}
U372 = ['takeover-console-12', 'player-completion-failed', 'player-completion-retried', 'player-completed-reopen-first']
ck('Session372 list: 12 originals, 6 per tier, all reviewed; reuse = the 4 state-matched ids per tier, the other two are layout-repeat evidence',
   len(O2['images']) == 12 and all(i['reviewed'] for i in O2['images']) and not O2['testOnly'] and O2['actualShipping']
   and sorted({idof(i) for i in O2['images'] if i['purpose'] == 'author state-matched reuse'}) == sorted(U372)
   and {idof(i) for i in O2['images'] if i['purpose'] != 'author state-matched reuse'} == {'takeover-console-followup', 'takeover-console-settled'})
OUT['session372']['notUsed'] = {'takeover-console-followup / takeover-console-settled': '布局重复取帧证据（purpose = layout-repeat evidence），与 takeover-console-12 同一状态，不重复引用'}
for im in O2['images']:
    i, t = idof(im), str(im['height'])
    if im['purpose'] != 'author state-matched reuse': continue
    h = sha(im['path']); ck('%s %s: Session372 original by path, SHA = originals list' % (t, i), h == im['sha256'])
    ui = im.get('ui') or {}
    OUT['images']['%s-%s.png' % (i, t)] = {'ref': os.path.relpath(im['path'], PKG).replace('\\', '/'), 'sha256': h, 'package': 'Session372', 'run': 'X', 'file': os.path.basename(im['path']),
        'phase': im['phase'], 'firstScreen': im['firstScreen'], 'completionSaveFailed': im['completionSaveFailed'], 'alert': ui.get('alert') or '', 'toast': ui.get('toast') or '', 'state': summary(im['state'])}
    I[t][i] = np.asarray(Image.open(im['path']).convert('RGB')).astype(float)
    ck('%s %s: tier size' % (t, i), I[t][i].shape[:2] == (int(t), 1920 if t == '1080' else 1280))
E2 = {i: OUT['images']['%s-1080.png' % i]['state'] for i in U372}
ck('Session372 facts: 919 CR; 接手后 = isolated, actor player, kit reserved; 玩家本人完工写盘失败 = bypass job kept, actor player, not patched (completionSaveFailed); '
   '重试后 patched 83%, no job; first screen reads back the retried state; both tiers the same states',
   all(s['credits'] == 919 for s in E2.values()) and E2['takeover-console-12']['fieldJob'] == {'side': 'starboard_drive', 'phase': 'isolated', 'source': 'cabinet', 'actor': 'player'}
   and E2['player-completion-failed']['fieldJob'] == {'side': 'starboard_drive', 'phase': 'bypass', 'source': 'cabinet', 'actor': 'player'} and not E2['player-completion-failed']['patched']
   and OUT['images']['player-completion-failed-1080.png']['completionSaveFailed'] and E2['player-completion-retried']['patched'] and E2['player-completion-retried']['capacity'] == 0.8333
   and not E2['player-completion-retried']['fieldJob'] and E2['player-completed-reopen-first'] == E2['player-completion-retried']
   and all(OUT['images']['%s-720.png' % i]['state'] == E2[i] for i in U372))
ck('player branch after the retry is the same save as the worker branch after its retry (E from its first screen → the completed F3 page c-done-x)',
   E2['player-completion-retried'] == E1['worker-completion-retried'] and E2['takeover-console-12'] == E1['takeover-console-after'])
for t in ('720', '1080'):
    sc = int(t) / 1080; s = lambda v: int(round(v * sc)); H = OUT['hot'][t]
    dv = bar(I[t]['takeover-console-12'], s(1000), s(760)); H['takeover-console-12'] = {'dev:1': dv}
    rv = bar(I[t]['player-completion-failed'], s(1000), s(760)); H['player-completion-failed'] = {'act:retry': rv}
    H['player-completion-retried'] = {}; H['player-completed-reopen-first'] = {'act:enter': bar(I[t]['player-completed-reopen-first'], s(1880), s(47))}
    ck('%s 接手后诊断台 / 完工拒写: the 1 row box = separator to screen bottom inside the screen, same box on both (%s %s)' % (t, dv, rv),
       400 * sc < dv[0] < 460 * sc and 700 * sc < dv[1] < 730 * sc and 1460 * sc < dv[2] < 1520 * sc and 780 * sc < dv[3] < 820 * sc and all(abs(a - b) <= 1 for a, b in zip(dv, rv)))
    ck('%s player first screen: 进入船内 · E top right' % t, H['player-completed-reopen-first']['act:enter'][0] > 1600 * sc and H['player-completed-reopen-first']['act:enter'][1] < 40 * sc)
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'r12.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(res, open(os.path.join(W, 'r12-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('R12 checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
for t in ('1080', '720'):
    for i in ('takeover-console-12', 'player-completion-failed', 'player-completed-reopen-first'): print(t, i, OUT['hot'][t][i])
