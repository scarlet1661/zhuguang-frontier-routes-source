# ART-UI-11 MAIN339 · 远望临停续运 (Claude, 2026-11-03): the one new decision moment of 远望站临停 -> 石脊结算. Docked at 远望站 after the
# diversion, F2 opens on 委托 2: the contract in transit, its cargo still aboard and not delivered, and one primary action that departs for
# the contract destination (the same Depart298 as 启航 C on F1). Everything else of the leg is an existing delivery cited by path + hash.
# Same voyage data as Codex's native run (Emergency339 journey.json): BR-001 mine_food 青禾至石脊食品直运, 8 U, tier 3 (exposure 2, declared
# 480 -> premium 1250 x 35 % = 437), invoice gross 1687, service 70, net upper bound 1617 (= the native receipt).
# Controls: the yq / yp / yr kit itself - this script executes the kit part of yr_build.py (Canvas, stack, actions, nav metrics) unchanged
# and adds only the installed list row of Orders299 (SButton Row style: selected = 252622 fill + 4 px amber bar, content padding 14 / 6,
# DataRow label Medium 18 Secondary + value Barlow 26, slot padding 0 / 2). Base: the newest installed F2 capture (supply1080 bb6ec164 /
# supply720 e98f4cce); the port title, the six 远望站 nav rows (no 委托加工 away from haven, Workbench298.inl Dock list) and the 已载入 toast
# of the 启明港 load are redrawn / removed. Usage: python rw_build.py <游戏 root> <work dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
exec(open(os.path.join(HERE, 'wb_badge.py'), encoding='utf-8').read())   # r1: the 限速 tab badge of the damaged voyage (right drive 170 < 180)
CONTRACT = {'id': 'BR-001', 'order': 'mine_food', 'name': '青禾至石脊食品直运', 'tierMark': 'Ⅲ　', 'units': 8, 'dest': '石脊矿港', 'cold': False,
            'grade': 'Ⅲ 高危', 'reason': '航线经过无人区', 'premium': 437, 'gross': 1687, 'service': 70, 'net': 1617}
STATUS = '货物仍在船上，未交付'
ACTION = '续运至石脊矿港'
NAV = ['交易    1', '委托    2', '升级    3', '船员    4', '账本    5', '补给    6']
ERASE_RW = [(50, 116, 320, 176), (50, 176, 312, 545), (352, 120, 1202, 224), (1244, 120, 1872, 230), (1244, 968, 1872, 1028), (762, 926, 1158, 986)]
os.makedirs(os.path.join(W, 'player'), exist_ok=True); os.makedirs(os.path.join(W, 'data'), exist_ok=True)
OUT = {'generator': 'rw_build.py', 'contract': CONTRACT, 'bases': {r: {'path': p, 'sha256': sha(p)} for r, p in BASES.items()}, 'validation': {}, 'hot': {}, 'images': {}}
run = {}


def list_row(cv, y, label, value, selected):
    """installed Orders299 list row; returns the next free y (1080 units)"""
    x0, x1 = col_x('mid'); s = cv.s; h = max(line_h(font('Medium', 18, s)), line_h(font('Barlow', 26, s))) / s; y0 = y + 2; y1 = y0 + 6 + h + 6
    if selected: cv.rect(x0, y0, x1, y1, C['Chosen']); cv.rect(x0, y0, x0 + 4, y1, C['Amber'])
    cy = y0 + 6 + h / 2
    cv.text(label, 'Medium', 18, C['Secondary'], x0 + 14, cy, tag='list:' + label)
    if value: cv.text(value, 'Barlow', 26, C['Text'], x1 - 14, cy, 'right', tag='list:' + label + '=')
    return y1 + 2


def nav_rows(cv, items, selected):
    """the F2 nav rows from 交易 down; the captured 补给 row (index 5) fixes the grid: row k top = navTop - (5 - k) x (navH + 6)"""
    s = cv.s; x0, x1 = col_x('left'); bh = cv.cal['navH'] / s; top5 = cv.cal['navTop'] / s
    for k, cap in enumerate(items):
        y = top5 - (5 - k) * (bh + 6)
        if cap == selected: cv.rect(x0 - 1, y, x1 + 1, y + bh, C['Chosen']); cv.rect(x0 - 1, y, x0 + 3, y + bh, C['Amber']); ink = C['Text']
        else: ink = C['Secondary']
        cv.text(cap, 'Medium', 19, ink, x0 + 13, y + bh / 2, tag='nav:' + cap.split()[0])


for r, path in BASES.items():
    base = np.asarray(Image.open(path).convert('RGB')); s = base.shape[0] / 1080.0
    bright = base.astype(float).mean(axis=2) > 150
    def cap_ink(x0, y0, x1, y1, thr=None):
        X0, Y0, X1, Y1 = [int(round(v * s)) for v in (x0, y0, x1, y1)]; m = bright if thr is None else base.astype(float).mean(axis=2) > thr
        yy, xx = np.nonzero(m[Y0:Y1, X0:X1]); return (X0 + xx.min(), Y0 + yy.min(), X0 + xx.max(), Y0 + yy.max())
    def amber_mask(A):
        A = np.asarray(A, float); return (np.abs(A[..., 0] - 255) < 12) & (np.abs(A[..., 1] - 181) < 14) & (np.abs(A[..., 2] - 71) < 18)
    def amber_box(A):
        yy, xx = np.nonzero(amber_mask(A)[int(900 * s):, int(1200 * s):]); return (int(1200 * s) + xx.min(), int(900 * s) + yy.min(), int(1200 * s) + xx.max(), int(900 * s) + yy.max())
    # -------- calibration exactly as yr_build (mid title offset, nav grid, button box)
    bar = amber_mask(base)[int(150 * s):, :int(70 * s)]; yy, _ = np.nonzero(bar); bb = amber_box(base)
    cal = {'navTop': int(150 * s) + int(yy.min()), 'navH': int(yy.max() - yy.min() + 1), 'buttonH': bb[3] - bb[1] + 1, 'buttonBottom': bb[3] + 1, 'dy': 0.0}
    probe = Canvas(base, s, cal); probe.erase(*ERASE_RW[2]); stack(probe, 'mid', [('line', '随船备件', 30, C['Text'])])     # = yr_build ERASE[1]
    cal['dy'] = float(cap_ink(340, 110, 900, 180)[1] - probe.ink['mid:随船备件'][1])
    # -------- validation on the capture itself: the left title (Line 28) and the five unselected nav rows above 补给 rebuilt in place
    ref = {'left:启明港': cap_ink(50, 116, 320, 176)}
    for k, cap in enumerate(NAV[:5]):
        top = cal['navTop'] / s - (5 - k) * (cal['navH'] / s + 6); ref['nav:' + cap.split()[0]] = cap_ink(55, top + 2, 300, top + cal['navH'] / s - 2, thr=120)
    v = Canvas(base, s, cal)
    for b in ERASE_RW[:2]: v.erase(*b)
    stack(v, 'left', [('line', '启明港', 28, C['Text'])]); dyl = ref['left:启明港'][1] - v.ink['left:启明港'][1]
    cal_l = dict(cal); cal_l['dy'] = cal['dy'] + dyl                                        # the left title sits dyl px off the mid-title model
    v = Canvas(base, s, cal_l)
    for b in ERASE_RW[:2]: v.erase(*b)
    stack(v, 'left', [('line', '启明港', 28, C['Text'])]); v.cal = cal; nav_rows(v, NAV[:5] + ['补给    6'], '补给    6')
    dev = {k_: [int(g - c) for g, c in zip(v.ink[k_], rb)] for k_, rb in ref.items()}
    OUT['validation'][r] = {'deviationPx': dev, 'maxAbs': max(abs(x) for d in dev.values() for x in d), 'leftTitleDyPx': int(dyl)}
    run['rebuild of the captured left title and nav rows within 2 px (%s)' % r] = OUT['validation'][r]['maxAbs'] <= 2
    # -------- the 远望站 委托 page, contract in transit
    cv = Canvas(base, s, cal_l)
    for b in ERASE_RW: cv.erase(*b)
    stack(cv, 'left', [('line', '远望站', 28, C['Text'])]); cv.cal = cal
    nav_rows(cv, NAV, '委托    2')
    # 文案必读: the list and the detail beside it are one screen - with a single row in transit the list names the contract only; units and
    # the net upper bound stay once, in the detail where the player decides (the column header 「货量 / 上限 CR」 goes with them)
    y = stack(cv, 'mid', [('line', '委托', 30, C['Text']), ('row', '在途委托', None, False, C['Text'])])
    list_row(cv, y, CONTRACT['tierMark'] + CONTRACT['name'], '', True)
    stack(cv, 'right', [('line', CONTRACT['name'], 30, C['Text']), ('row', '去向', CONTRACT['dest'], False, C['Text']), ('row', '货量', '%d U' % CONTRACT['units'], False, C['Text']),
                        ('row', '储运', '冷藏' if CONTRACT['cold'] else '常温', False, C['Text']), ('row', '航线风险', CONTRACT['grade'], False, C['Text']),
                        ('line', '%s，报酬含 %d CR 风险津贴。' % (CONTRACT['reason'], CONTRACT['premium']), 17, C['Text']),
                        ('row', '报酬', '%d CR' % CONTRACT['gross'], True, C['Text']), ('row', '服务费', '%d CR' % -CONTRACT['service'], True, C['Text']),
                        ('row', '净收入上限', '%d CR' % CONTRACT['net'], True, C['Text']), ('line', STATUS, 22, C['Text'])])
    actions(cv, 'right', [(ACTION, 'primary')])
    badge(cv); dv = tab_check(base, s)                                         # r1: 限速 after the tabs, as on every bench of this voyage
    run['tab labels sit where the badge geometry predicts, within 3 px (%s)' % r] = max(abs(v) for d in dv for v in d) <= 3
    name = 'rw-transit-%s.png' % r; dst = os.path.join(W, 'player', name); cv.save(dst)
    img = np.asarray(Image.open(dst).convert('RGB')).astype(int); changed = np.abs(img - base.astype(int)).max(axis=2) > 0
    allowed = np.zeros(changed.shape, bool)
    for X0, Y0, X1, Y1 in cv.boxes: allowed[Y0:Y1, X0:X1] = True
    for t, (X0, Y0, X1, Y1) in cv.ink.items(): allowed[Y0 - 3:Y1 + 4, X0 - 3:X1 + 4] = True
    run['%s: only the edited controls differ from the capture' % name] = int((changed & ~allowed).sum()) == 0
    for col in ('left', 'mid', 'right'):
        lo, hi = int(round(col_x(col)[0] * s)) - 2, int(round(col_x(col)[1] * s)) + 2
        run['%s: every %s text stays in its column' % (name, col)] = all(lo <= b[0] and b[2] <= hi for t, b in cv.ink.items() if t.split(':')[0] in ({'left': ('left', 'nav'), 'mid': ('mid', 'list'), 'right': ('right', 'btn')}[col]))
    hb = cv.buttons[ACTION]; low = max(b[3] for t, b in cv.ink.items() if t.startswith('right:'))
    run['%s: the status line sits above the action with room to spare' % name] = low < hb[1] - 40 * s
    run['%s: one primary action, amber, at the column bottom' % name] = len(cv.buttons) == 1 and amber_mask(img[hb[1]:hb[3], hb[0]:hb[2]]).mean() > 0.6
    run['%s: the 启明港 load toast is gone' % name] = not (np.abs(img[int(940 * s):int(972 * s), int(800 * s):int(1140 * s)].astype(float).mean(axis=2) - 0).max() > 150)
    OUT['hot'][r] = {'resume': hb}
    OUT['images'][name] = {'size': r, 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}, 'texts': cv.txt}
a, b = OUT['images']['rw-transit-720.png']['ink'], OUT['images']['rw-transit-1080.png']['ink']
run['720p and 1080p draw the same controls'] = sorted(a) == sorted(b)
run['net upper bound = gross - service = native receipt'] = CONTRACT['gross'] - CONTRACT['service'] == CONTRACT['net'] == 1617 and CONTRACT['gross'] == 1250 + CONTRACT['premium']
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '临停']
run['player image carries no annotation words'] = not any(w in t for t in OUT['images']['rw-transit-1080.png']['texts'].values() for w in BANNED)
TX = list(OUT['images']['rw-transit-1080.png']['texts'].values())
run['units and net upper bound appear once on the screen (detail only)'] = sum('8 U' in t for t in TX) == 1 and sum('1617' in t for t in TX) == 1
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'transit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=int)
json.dump(res, open(os.path.join(W, 'rw-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RW checks', len(run), 'passed', res['passed'], [k_ for k_, v_ in run.items() if not v_], OUT['validation'])
