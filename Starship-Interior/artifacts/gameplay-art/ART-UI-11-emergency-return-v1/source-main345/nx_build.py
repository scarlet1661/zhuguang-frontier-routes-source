# ART-UI-11 MAIN345 · 石脊下一单 (Claude, 2026-11-04): after 查看新订单 at 石脊矿港 (the 临修 route: right drive 83 % · 临修, limit 175 m/s,
# cabinet 0, 2536 CR), compare the next order's income and route risk, accept, start loading. Same drawing as the accepted MAIN340 / 341
# 委托 frames (the yq / yr kit on the installed F2 capture, Orders299 list and detail), quoted for 石脊 by the installed tariff:
#   after next: Fresh() -> order_key relief, destination Other(石脊) = 启明港 (WayfarerSession.cpp)
#   selectable at 石脊: relief / bulk / medical / cold_bulk (origin = dock, to 启明港) and mine_ore (fixed origin 石脊); the rest are listed
#   with their own fixed routes and refuse with the installed reason (请到…接取 / 本站是交付地点)
# Detail = installed Orders299 + the accepted MAIN341 rule (the existing damage on Ⅱ / Ⅲ routes); on a Ⅲ route with no kit aboard the installed
# drive-risk line names the consequence instead of the generic one (one line, not two).
#   nx-relief    default after 查看新订单: 边境补给 Ⅱ 12 U 1310
#   nx-ore       石脊矿料外运 Ⅱ 12 U 1827
#   nx-medical   医疗专送 Ⅲ 4 U 1145 (drive hit possible, no kit aboard, 石脊 sells none)
#   nx-accepted  石脊矿料外运 accepted: 已接单, 一键装货
# Usage: python nx_build.py <游戏 root> <work dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
exec(open(os.path.join(HERE, 'wb_badge.py'), encoding='utf-8').read())                               # tab geometry, 限速 badge, nav rows
PORTS = {'haven': '启明港', 'relay': '远望站', 'meadow': '麦穗站', 'agri_surface': '青禾地表港', 'mine_surface': '石脊矿港'}
LANES = {('haven', 'relay'): 0, ('haven', 'meadow'): 0, ('haven', 'agri_surface'): 0, ('relay', 'meadow'): 1, ('relay', 'agri_surface'): 1, ('meadow', 'agri_surface'): 0,
         ('haven', 'mine_surface'): 1, ('meadow', 'mine_surface'): 2, ('relay', 'mine_surface'): 2, ('agri_surface', 'mine_surface'): 2}
UV = {'precision': 900, 'medical': 650, 'greenhouse': 180, 'mine_supply': 180, 'surface_supply': 180, 'cold_bulk': 200, 'bulk': 90}
CAT = [('relief', '边境补给', 3, 1200, False, '', ''), ('bulk', '工程物资', 5, 1700, False, '', ''), ('precision', '精密仪器转运', 2, 1600, False, 'relay', 'haven'),
       ('medical', '医疗专送', 1, 900, True, '', ''), ('greenhouse', '温室循环泵补给', 2, 1100, False, 'meadow', ''), ('cold_bulk', '整批冷链', 3, 1900, True, '', ''),
       ('meadow_return', '合作社收成回运', 2, 980, False, 'haven', 'meadow'), ('surface_supply', '青禾地表补给', 2, 1250, False, 'agri_surface', 'haven'),
       ('surface_return', '青禾收成运输', 2, 1050, False, 'haven', 'agri_surface'), ('mine_supply', '石脊矿场备件补给', 2, 1400, False, 'mine_surface', 'haven'),
       ('mine_ore', '石脊矿料外运', 3, 1650, False, 'haven', 'mine_surface'), ('mine_food', '青禾至石脊食品直运', 2, 1250, False, 'mine_surface', 'agri_surface')]
DOCK = 'mine_surface'; ROUTE = 'haven'                                                          # Fresh(): destination = Other(石脊) = 启明港


def offer(c):
    cid, name, b, gross, cold, fd, fo = c; units = 4 * b; o = fo or DOCK; d = fd or ROUTE
    ex = LANES.get((o, d), LANES.get((d, o)))
    q = {'id': cid, 'name': name, 'units': units, 'cold': cold, 'dest': PORTS[d], 'gross': gross, 'service': 70, 'origin': o}
    declared = UV.get(cid, 60) * units; vp = 2 if declared >= 5000 else 1 if declared >= 2500 else 0; tier = 1 + min(2, ex + vp)
    q.update(tier=tier, exposure=ex, declared=declared, premium=gross * (35 if tier == 3 else 15 if tier == 2 else 0) // 100)
    q['net'] = gross - 70 + q['premium']; q['grossShown'] = gross + q['premium']
    q['reason'] = ('请到%s接取这份委托。' % PORTS[fo]) if fo and fo != DOCK else ('本站是交付地点，请从始发港接取。' if fd == DOCK else '')
    if cid == 'greenhouse' and not q['reason']: q['reason'] = '当前港没有可接取的温室补给。'          # GreenhouseOffer: only at 启明港 / 远望站
    if cid == 'mine_ore' and MINING_ORE < 12: q['reason'] = '可外运矿料仅%dU，需12U；先补足备件和食品，再完成其他航次推动生产。' % MINING_ORE
    return q


MINING_ORE = json.load(open(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Supply345', '20261104-131439-039637', 'journey.json'), encoding='utf-8'))['finalState']['economy']['mining']['ore']


OFFERS = [offer(c) for c in CAT]
GRADE = {3: 'Ⅲ 高危', 2: 'Ⅱ 警戒', 1: 'Ⅰ 常规'}
def reason(q):
    v = q['declared'] >= 2500
    return ('无人区，高值货物' if v else '航线经过无人区') if q['exposure'] == 2 else ('巡逻稀疏，高值货物' if v else '沿线巡逻稀疏') if q['exposure'] == 1 else ('货物价值高' if v else '沿线有巡逻')
SHIP = {'cap': 0.83329966835176261, 'patched': True, 'kits': 0, 'hand': 0}
SHIP['limit'] = int(round(180 * (2 / 3 + (1 / 3) * (1 + SHIP['cap']) / 2))); SHIP['pct'] = int(round(SHIP['cap'] * 100)); SHIP['reading'] = '限功 %d%%' % SHIP['pct']
DRIVE_INSTALLED = '推进舱可能中弹，临修只能恢复部分推力。'
DRIVE_NOKIT = '推进舱可能中弹，柜内无抢修包，中弹后无法临修。'
FRAMES = [('nx-relief', 'relief', False), ('nx-ore', 'mine_ore', False), ('nx-medical', 'medical', False), ('nx-accepted', 'mine_ore', True)]
NAV = ['交易    1', '委托    2', '升级    3', '船员    4', '账本    5', '补给    6']
ERASE_RD = [(50, 116, 320, 176), (50, 176, 312, 545), (352, 120, 1202, 224), (1244, 120, 1872, 230), (1244, 968, 1872, 1028), (762, 926, 1158, 986)]
for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'nx_build.py', 'offers': OFFERS, 'ship': SHIP, 'bases': {r: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for r, p in BASES.items()},
       'images': {}, 'hot': {}, 'frames': {}}
run = {}


def list_row(cv, y, label, value, selected, tag):
    x0, x1 = col_x('mid'); s = cv.s; h = max(line_h(font('Medium', 18, s)), line_h(font('Barlow', 26, s))) / s; y0 = y + 2; y1 = y0 + 6 + h + 6
    if selected: cv.rect(x0, y0, x1, y1, C['Chosen']); cv.rect(x0, y0, x0 + 4, y1, C['Amber'])
    cy = y0 + 6 + h / 2
    cv.text(label, 'Medium', 18, C['Secondary'], x0 + 14, cy, tag='list:' + tag); cv.text(value, 'Barlow', 26, C['Text'], x1 - 14, cy, 'right', tag='list:' + tag + '=')
    cv.buttons['row:' + tag] = [int(round(x0 * s)), int(round(y0 * s)), int(round(x1 * s)), int(round(y1 * s))]
    return y1 + 2


def detail(q, accepted):
    items = [('line', q['name'], 30, C['Text']), ('row', '去向', q['dest'], False, C['Text']), ('row', '货量', '%d U' % q['units'], False, C['Text']),
             ('row', '储运', '冷藏' if q['cold'] else '常温', False, C['Text']), ('row', '航线风险', GRADE[q['tier']], False, C['Text'])]
    at_risk = q['tier'] == 3 and not q['reason']                                                 # installed driveAtRisk (candidate on) and selectable
    if at_risk: items.append(('line', DRIVE_NOKIT if SHIP['kits'] + SHIP['hand'] == 0 else DRIVE_INSTALLED, 17, C['Text']))
    if q['premium'] > 0: items.append(('line', '%s，报酬含 %d CR 风险津贴。' % (reason(q), q['premium']), 17, C['Text']))
    if q['tier'] >= 2: items.append(('row', '右推进', '%s　上限 %d m/s' % (SHIP['reading'], SHIP['limit']), False, C['Loss']))
    items += [('row', '报酬', '%d CR' % q['grossShown'], True, C['Text']), ('row', '服务费', '%d CR' % -q['service'], True, C['Text']),
              ('row', '净收入上限', '%d CR' % q['net'], True, C['Text'])]
    if accepted: items.append(('line', '已接单', 22, C['Text']))
    return items, at_risk


for r, path in BASES.items():
    base = np.asarray(Image.open(path).convert('RGB')); s = base.shape[0] / 1080.0
    def amber_mask(A):
        A = np.asarray(A, float); return (np.abs(A[..., 0] - 255) < 12) & (np.abs(A[..., 1] - 181) < 14) & (np.abs(A[..., 2] - 71) < 18)
    bar = amber_mask(base)[int(150 * s):, :int(70 * s)]; yy, _ = np.nonzero(bar)
    yy2, xx2 = np.nonzero(amber_mask(base)[int(900 * s):, int(1200 * s):]); bb = (int(1200 * s) + xx2.min(), int(900 * s) + yy2.min(), int(1200 * s) + xx2.max(), int(900 * s) + yy2.max())
    cal = {'navTop': int(150 * s) + int(yy.min()), 'navH': int(yy.max() - yy.min() + 1), 'buttonH': bb[3] - bb[1] + 1, 'buttonBottom': bb[3] + 1, 'dy': 0.0}
    bright = base.astype(float).mean(axis=2) > 150; X0, Y0, X1, Y1 = [int(round(v * s)) for v in (340, 110, 900, 180)]; yyb, _ = np.nonzero(bright[Y0:Y1, X0:X1])
    probe = Canvas(base, s, cal); probe.erase(*ERASE_RD[2]); stack(probe, 'mid', [('line', '随船备件', 30, C['Text'])]); cal['dy'] = float(Y0 + yyb.min() - probe.ink['mid:随船备件'][1])
    dv = tab_check(base, s); run['tab labels sit where the badge geometry predicts, within 3 px (%s)' % r] = max(abs(v) for d in dv for v in d) <= 3
    for key, sel, accepted in FRAMES:
        q = [o for o in OFFERS if o['id'] == sel][0]
        cv = Canvas(base, s, cal)
        for b in ERASE_RD: cv.erase(*b)
        stack(cv, 'left', [('line', PORTS[DOCK], 28, C['Text'])])
        nav_rows(cv, NAV, '委托    2')
        y = stack(cv, 'mid', [('line', '委托', 30, C['Text']), ('row', '可选委托', '货量 / 上限 CR', False, C['Text'])])
        for o in OFFERS:
            mark = {3: 'Ⅲ　', 2: 'Ⅱ　'}.get(o['tier'], '')
            y = list_row(cv, y, mark + o['name'], '%d U     %d' % (o['units'], o['net']), o['id'] == sel, o['id'])
        items, at_risk = detail(q, accepted); stack(cv, 'right', items)
        act = '一键装货' if accepted else '接取委托'; actions(cv, 'right', [(act, 'primary')])
        badge(cv)
        name = '%s-%s.png' % (key, r); dst = os.path.join(W, 'player', name); cv.save(dst)
        img = np.asarray(Image.open(dst).convert('RGB')).astype(int); changed = np.abs(img - base.astype(int)).max(axis=2) > 0
        allowed = np.zeros(changed.shape, bool)
        for X0, Y0, X1, Y1 in cv.boxes: allowed[Y0:Y1, X0:X1] = True
        for t, (X0, Y0, X1, Y1) in cv.ink.items(): allowed[Y0 - 3:Y1 + 4, X0 - 3:X1 + 4] = True
        run['%s: only the edited controls differ from the capture' % name] = int((changed & ~allowed).sum()) == 0
        for col in ('left', 'mid', 'right'):
            lo, hi = int(round(col_x(col)[0] * s)) - 2, int(round(col_x(col)[1] * s)) + 2
            pre = {'left': ('left', 'nav'), 'mid': ('mid', 'list'), 'right': ('right', 'btn')}[col]
            run['%s: every %s text stays in its column' % (name, col)] = all(lo <= b[0] and b[2] <= hi for t, b in cv.ink.items() if t.split(':')[0] in pre)
        hb = cv.buttons[act]; lastrow = max(b[3] for k2, b in cv.buttons.items() if k2.startswith('row:'))
        run['%s: the 12 rows end inside the mid panel' % name] = lastrow < (BOTTOM - PAD) * s
        run['%s: the detail ends above the action with room to spare' % name] = max(b[3] for t, b in cv.ink.items() if t.startswith('right:')) < hb[1] - 30 * s
        run['%s: one primary action %s' % (name, act)] = amber_mask(img[hb[1]:hb[3], hb[0]:hb[2]]).mean() > 0.6
        run['%s: drive row on Ⅱ / Ⅲ; the drive-risk line only on a selectable Ⅲ' % name] = ('right:右推进' in cv.ink) == (q['tier'] >= 2) and (('right:' + DRIVE_NOKIT) in cv.ink) == at_risk
        OUT['images'][name] = {'selected': sel, 'texts': dict(cv.txt), 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}}
        OUT['hot'].setdefault(r, {})[key] = {'act': cv.buttons[act], **{'row:' + o['id']: cv.buttons['row:' + o['id']] for o in OFFERS}}
        OUT['frames'][key] = {'selected': sel, 'accepted': accepted, 'tier': q['tier'], 'net': q['net'], 'driveLine': at_risk}
for key, *_ in FRAMES:
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
NET = {o['id']: (o['tier'], o['net']) for o in OFFERS}
run['fixed-route rows equal the installed 启明 capture (MAIN343 intercept-offer): 精密 Ⅲ 2090, 医疗? no; 回运 910, 地表补给 1180, 收成 980, 矿场备件 Ⅱ 1540, 矿料 Ⅱ 1827, 食品 Ⅲ 1617'] = (
    NET['precision'] == (3, 2090) and NET['meadow_return'] == (1, 910) and NET['surface_supply'] == (1, 1180) and NET['surface_return'] == (1, 980)
    and NET['mine_supply'] == (2, 1540) and NET['mine_ore'] == (2, 1827) and NET['mine_food'] == (3, 1617))
run['石脊 quotes for the flexible orders to 启明港 (lane exposure 1): 边境补给 Ⅱ 1310, 工程物资 Ⅱ 1885, 医疗专送 Ⅲ 1145, 整批冷链 Ⅱ 2115'] = (
    NET['relief'] == (2, 1310) and NET['bulk'] == (2, 1885) and NET['medical'] == (3, 1145) and NET['cold_bulk'] == (2, 2115))
run['selectable at 石脊 (mining ore %d U): relief, bulk, medical, cold_bulk, mine_ore' % MINING_ORE] = sorted(o['id'] for o in OFFERS if not o['reason']) == sorted(['relief', 'bulk', 'medical', 'cold_bulk', 'mine_ore'])
TX = [t for v in OUT['images'].values() for t in v['texts'].values()]
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练']
run['player images carry no annotation words'] = not any(w_ in t for t in TX for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'next-order.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=int)
json.dump(res, open(os.path.join(W, 'nx-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('NX checks', len(run), 'passed', res['passed'], [k_ for k_, v_ in run.items() if not v_])
print([(o['name'], o['tier'], o['net'], o['reason'][:6]) for o in OFFERS])
