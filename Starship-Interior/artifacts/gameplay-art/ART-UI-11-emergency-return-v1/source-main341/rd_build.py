# ART-UI-11 MAIN340 · 带伤再出航 (Claude, 2026-11-03): the F2 委托 decision at 青禾地表港, before taking the same high-risk contract again
# (mine_food 青禾至石脊食品直运, Ⅲ), with the ship in three states of the food voyage's right drive:
#   受损  capacity 0.6666, breached, not patched (Emergency339 native save)          -> 67 %, limit 170 m/s, 柜 0 / 2 (no repair_kits)
#   临修  capacity 0.8333, patched (FieldPatch337: one kit bought and installed)       -> 83 %, limit 175 m/s, 柜 0 / 2 (the kit is used)
#   彻修  capacity 1 (yard repair with port parts; yard price not set)                -> 100 %, limit 180 m/s, 柜 0 / 2, no damage shown
# limit = 180 x lerp(2/3, 1, mean of both sides) (WayfarerGameplay.cpp); 限速 badge whenever limit < 180 (CargoBadge).
# Rule of the new lines: only when the drive is limited AND the selected contract carries interception risk (tier >= Ⅱ) does the detail
# show the drive and the locker, plus one line when the locker is empty (installed wording 「柜内无抢修包」). Acceptance conditions stay as
# installed (no new block). A Ⅰ contract under the same damage shows no extra line (rd-damaged-low).
# List: the 12 catalog contracts quoted at 青禾 with the route 石脊矿港 chosen (as in the first voyage's journal), by the installed tariff:
# tier = 1 + min(2, lane exposure + value points), premium = gross x 0 / 15 / 35 %, net = gross - 70 + premium (WayfarerFreightSecurity.cpp,
# WayfarerSession.cpp OrderOffer, WayfarerCatalog.cpp). Controls: the yq / yp / yr kit (exec'd from yr_build.py) + the Orders299 list row.
# MAIN341 (E341-01 / E341-02): the 备件柜 row counts only economy.repair_kits; a kit already issued (in hand) is its own row 「已领用」, and with
# a kit in hand the field patch is possible, so no 缺件 line. A formal voyage generates a drive hit only when DriveDamageCandidate is on AND the
# route is Ⅲ (WayfarerSession.cpp accept: ArmedDrive); for Ⅱ, or with the candidate off, only the existing damage and its limit are shown.
# New cases: rd-hand (柜 0 手 1), rd-tier2 (Ⅱ 边境补给 with the route 远望站), rd-candidate-off (Ⅲ food, candidate off). The six MAIN340 frames
# keep their content under the narrowed rule and are rebuilt byte for byte (rebuild/), not shipped again.
# Usage: python rd_build.py <游戏 root> <work dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
exec(open(os.path.join(HERE, 'wb_badge.py'), encoding='utf-8').read())                               # tab geometry, 限速 badge, nav rows
PORTS = {'haven': '启明港', 'relay': '远望站', 'meadow': '麦穗站', 'agri_surface': '青禾地表港', 'mine_surface': '石脊矿港'}
LANES = {('haven', 'relay'): 0, ('haven', 'meadow'): 0, ('haven', 'agri_surface'): 0, ('relay', 'meadow'): 1, ('relay', 'agri_surface'): 1, ('meadow', 'agri_surface'): 0,
         ('haven', 'mine_surface'): 1, ('meadow', 'mine_surface'): 2, ('relay', 'mine_surface'): 2, ('agri_surface', 'mine_surface'): 2}
UV = {'precision': 900, 'medical': 650, 'greenhouse': 180, 'mine_supply': 180, 'surface_supply': 180, 'cold_bulk': 200, 'bulk': 90}
# id, name, batches (4 U each), gross, cold, fixed destination, fixed origin   (WayfarerCatalog.cpp History(), latest revisions)
CAT = [('relief', '边境补给', 3, 1200, False, '', ''), ('bulk', '工程物资', 5, 1700, False, '', ''), ('precision', '精密仪器转运', 2, 1600, False, 'relay', 'haven'),
       ('medical', '医疗专送', 1, 900, True, '', ''), ('greenhouse', '温室循环泵补给', 2, 1100, False, 'meadow', ''), ('cold_bulk', '整批冷链', 3, 1900, True, '', ''),
       ('meadow_return', '合作社收成回运', 2, 980, False, 'haven', 'meadow'), ('surface_supply', '青禾地表补给', 2, 1250, False, 'agri_surface', 'haven'),
       ('surface_return', '青禾收成运输', 2, 1050, False, 'haven', 'agri_surface'), ('mine_supply', '石脊矿场备件补给', 2, 1400, False, 'mine_surface', 'haven'),
       ('mine_ore', '石脊矿料外运', 3, 1650, False, 'haven', 'mine_surface'), ('mine_food', '青禾至石脊食品直运', 2, 1250, False, 'mine_surface', 'agri_surface')]
DOCK, ROUTE = 'agri_surface', 'mine_surface'


def offer(c, route=ROUTE):
    cid, name, b, gross, cold, fd, fo = c; units = 4 * b; o = fo or DOCK; d = fd or route
    ex = LANES.get((o, d), LANES.get((d, o)))
    q = {'id': cid, 'name': name, 'units': units, 'cold': cold, 'dest': PORTS[d], 'gross': gross, 'service': 70}
    if ex is None: q.update(tier=None, premium=0)
    else:
        declared = UV.get(cid, 60) * units; vp = 2 if declared >= 5000 else 1 if declared >= 2500 else 0; tier = 1 + min(2, ex + vp)
        q.update(tier=tier, exposure=ex, declared=declared, premium=gross * (35 if tier == 3 else 15 if tier == 2 else 0) // 100)
    q['net'] = gross - 70 + q['premium']; q['grossShown'] = gross + q['premium']; return q


OFFERS = [offer(c) for c in CAT]
OFFERS_BY = {'mine_surface': OFFERS, 'relay': [offer(c, 'relay') for c in CAT]}          # r341: the Ⅱ case is quoted with the F1 route 远望站
GRADE = {3: 'Ⅲ 高危', 2: 'Ⅱ 警戒', 1: 'Ⅰ 常规'}
def reason(q):
    v = q['declared'] >= 2500
    return ('无人区，高值货物' if v else '航线经过无人区') if q['exposure'] == 2 else ('巡逻稀疏，高值货物' if v else '沿线巡逻稀疏') if q['exposure'] == 1 else ('货物价值高' if v else '沿线有巡逻')
SHIP = {'damaged': {'cap': 0.6665993367039551, 'patched': False, 'kits': 0, 'source': 'Emergency339 journey returnChoiceSeed / finalState'},
        'patched': {'cap': 0.83329966835197755, 'patched': True, 'kits': 0, 'source': 'FieldPatch337 journey finalState (kit bought, kit_install)'},
        'repaired': {'cap': 1.0, 'patched': False, 'kits': 0, 'source': 'yard repair with port parts: capacity 1, breached / patched false; kits untouched'},
        'damaged-hand': {'cap': 0.6665993367039551, 'patched': False, 'kits': 0, 'hand': 1,
                         'source': 'FieldPatch337 drill run: a kit bought and issued to hand, cabinet empty (kit_issued true, repair_kits 0); damage as the food voyage'}}
for k_, v_ in SHIP.items():
    v_.setdefault('hand', 0)
    v_['limit'] = int(round(180 * (2 / 3 + (1 / 3) * (1 + v_['cap']) / 2))); v_['pct'] = int(round(v_['cap'] * 100))
    v_['limited'] = v_['limit'] < 180; v_['reading'] = None if not v_['limited'] else ('限功 %d%%' % v_['pct'] if v_['patched'] else '受损 %d%%' % v_['pct'])
HINT = '柜内无抢修包，途中再中弹无法临修。'
# key, ship, selected, F1 route, DriveDamageCandidate, shipped here (False = the MAIN340 frame, rebuilt byte for byte and loaded by path)
FRAMES = [('rd-damaged', 'damaged', 'mine_food', 'mine_surface', True, False), ('rd-patched', 'patched', 'mine_food', 'mine_surface', True, False),
          ('rd-repaired', 'repaired', 'mine_food', 'mine_surface', True, False), ('rd-damaged-low', 'damaged', 'surface_return', 'mine_surface', True, False),
          ('rd-patched-low', 'patched', 'surface_return', 'mine_surface', True, False), ('rd-repaired-low', 'repaired', 'surface_return', 'mine_surface', True, False),
          ('rd-hand', 'damaged-hand', 'mine_food', 'mine_surface', True, True), ('rd-tier2', 'damaged', 'relief', 'relay', True, True),
          ('rd-candidate-off', 'damaged', 'mine_food', 'mine_surface', False, True)]
M340 = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-11-emergency-return-v1', 'staging-main340', 'player')
NAV = ['交易    1', '委托    2', '升级    3', '船员    4', '账本    5', '补给    6']
ERASE_RD = [(50, 116, 320, 176), (50, 176, 312, 545), (352, 120, 1202, 224), (1244, 120, 1872, 230), (1244, 968, 1872, 1028), (762, 926, 1158, 986)]
for d_ in ('player', 'data', 'rebuild'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'rd_build.py', 'offers': OFFERS, 'ship': SHIP, 'hint': HINT, 'bases': {r: {'path': p, 'sha256': sha(p)} for r, p in BASES.items()}, 'images': {}, 'hot': {}, 'frames': {}}
run = {}


def list_row(cv, y, label, value, selected, tag):
    x0, x1 = col_x('mid'); s = cv.s; h = max(line_h(font('Medium', 18, s)), line_h(font('Barlow', 26, s))) / s; y0 = y + 2; y1 = y0 + 6 + h + 6
    if selected: cv.rect(x0, y0, x1, y1, C['Chosen']); cv.rect(x0, y0, x0 + 4, y1, C['Amber'])
    cy = y0 + 6 + h / 2
    cv.text(label, 'Medium', 18, C['Secondary'], x0 + 14, cy, tag='list:' + tag); cv.text(value, 'Barlow', 26, C['Text'], x1 - 14, cy, 'right', tag='list:' + tag + '=')
    cv.buttons['row:' + tag] = [int(round(x0 * s)), int(round(y0 * s)), int(round(x1 * s)), int(round(y1 * s))]
    return y1 + 2


def detail(q, ship, candidate=True):
    """the installed Orders299 detail for an offer (available stage), plus the lines when the damage bears on this choice (r341 rule):
    limited + route with interception risk (Ⅱ / Ⅲ) -> the existing damage and its limit; a drive hit possible on this voyage (candidate on and
    Ⅲ) -> also 备件柜 (cabinet only), 已领用 when a kit is in hand, and the 缺件 line only when there is no kit in the cabinet nor in hand"""
    items = [('line', q['name'], 30, C['Text']), ('row', '去向', q['dest'], False, C['Text']), ('row', '货量', '%d U' % q['units'], False, C['Text']),
             ('row', '储运', '冷藏' if q['cold'] else '常温', False, C['Text'])]
    if q['tier']:
        items.append(('row', '航线风险', GRADE[q['tier']], False, C['Text']))
        if q['premium'] > 0: items.append(('line', '%s，报酬含 %d CR 风险津贴。' % (reason(q), q['premium']), 17, C['Text']))
    extra = ship['limited'] and (q['tier'] or 0) >= 2
    hits = extra and candidate and q['tier'] == 3
    if extra:
        items.append(('row', '右推进', '%s　上限 %d m/s' % (ship['reading'], ship['limit']), False, C['Loss']))
    if hits:
        items.append(('row', '备件柜', '%d / 2' % ship['kits'], False, C['Text']))
        if ship['hand']: items.append(('row', '已领用', '抢修包 %d 件' % ship['hand'], False, C['Text']))
        if ship['kits'] == 0 and ship['hand'] == 0: items.append(('line', HINT, 17, C['Text']))
    items += [('row', '报酬', '%d CR' % q['grossShown'], True, C['Text']), ('row', '服务费', '%d CR' % -q['service'], True, C['Text']),
              ('row', '净收入上限', '%d CR' % q['net'], True, C['Text'])]
    return items, extra, hits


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
    for key, state, sel, route, cand, new in FRAMES:
        ship = SHIP[state]; offers = OFFERS_BY[route]; q = [o for o in offers if o['id'] == sel][0]
        cv = Canvas(base, s, cal)
        for b in ERASE_RD: cv.erase(*b)
        stack(cv, 'left', [('line', PORTS[DOCK], 28, C['Text'])])
        nav_rows(cv, NAV, '委托    2')
        y = stack(cv, 'mid', [('line', '委托', 30, C['Text']), ('row', '可选委托', '货量 / 上限 CR', False, C['Text'])])
        for o in offers:
            mark = {3: 'Ⅲ　', 2: 'Ⅱ　'}.get(o['tier'], '')
            y = list_row(cv, y, mark + o['name'], '%d U     %d' % (o['units'], o['net']), o['id'] == sel, o['id'])
        items, extra, hits = detail(q, ship, cand); low = stack(cv, 'right', items)
        actions(cv, 'right', [('接取委托', 'primary')])
        if ship['limited']: badge(cv)
        name = '%s-%s.png' % (key, r); dst = os.path.join(W, 'player' if new else 'rebuild', name); cv.save(dst)
        if not new: run['%s: the MAIN340 frame is unchanged under the r341 rule (byte for byte)' % name] = sha(dst) == sha(os.path.join(M340, name))
        img = np.asarray(Image.open(dst).convert('RGB')).astype(int); changed = np.abs(img - base.astype(int)).max(axis=2) > 0
        allowed = np.zeros(changed.shape, bool)
        for X0, Y0, X1, Y1 in cv.boxes: allowed[Y0:Y1, X0:X1] = True
        for t, (X0, Y0, X1, Y1) in cv.ink.items(): allowed[Y0 - 3:Y1 + 4, X0 - 3:X1 + 4] = True
        run['%s: only the edited controls differ from the capture' % name] = int((changed & ~allowed).sum()) == 0
        for col in ('left', 'mid', 'right'):
            lo, hi = int(round(col_x(col)[0] * s)) - 2, int(round(col_x(col)[1] * s)) + 2
            pre = {'left': ('left', 'nav'), 'mid': ('mid', 'list'), 'right': ('right', 'btn')}[col]
            run['%s: every %s text stays in its column' % (name, col)] = all(lo <= b[0] and b[2] <= hi for t, b in cv.ink.items() if t.split(':')[0] in pre)
        hb = cv.buttons['接取委托']; lastrow = max(b[3] for k2, b in cv.buttons.items() if k2.startswith('row:'))
        run['%s: the 12 rows end inside the mid panel' % name] = lastrow < (BOTTOM - PAD) * s
        run['%s: the detail ends above the action with room to spare' % name] = max(b[3] for t, b in cv.ink.items() if t.startswith('right:')) < hb[1] - 30 * s
        run['%s: one primary action 接取委托 (installed acceptance, no new block)' % name] = amber_mask(img[hb[1]:hb[3], hb[0]:hb[2]]).mean() > 0.6
        run['%s: 限速 badge exactly when the drive is limited' % name] = ('badge' in cv.ink) == ship['limited']
        run['%s: drive row iff limited and risky; locker / hand rows iff a drive hit is possible (candidate on, Ⅲ); 缺件 line iff no kit at all' % name] = (
            ('right:右推进' in cv.ink) == extra and ('right:备件柜' in cv.ink) == hits and ('right:已领用' in cv.ink) == (hits and ship['hand'] > 0)
            and (('right:' + HINT) in cv.ink) == (hits and ship['kits'] == 0 and ship['hand'] == 0))
        OUT['images'][name] = {'state': state, 'selected': sel, 'texts': dict(cv.txt), 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}, 'shipped': new}
        OUT['hot'].setdefault(r, {})[key] = {'accept': cv.buttons['接取委托'], 'pick-food': cv.buttons['row:mine_food'], 'pick-low': cv.buttons['row:surface_return'],
                                             'pick-relief': cv.buttons['row:relief']}
        OUT['frames'][key] = {'state': state, 'selected': sel, 'route': route, 'candidate': cand, 'extraLines': extra, 'hitLines': hits, 'shipped': new}
for key, *_ in FRAMES:
    a, b = OUT['images']['%s-720.png' % key]['texts'], OUT['images']['%s-1080.png' % key]['texts']
    run['%s: 720p and 1080p carry the same strings' % key] = a == b
run['limits from the installed formula: 170 / 175 / 180 m/s'] = [SHIP[k_]['limit'] for k_ in ('damaged', 'patched', 'repaired')] == [170, 175, 180]
run['food contract quote: Ⅲ, premium 437, gross 1687, net 1617 (= the native receipt)'] = [(o['tier'], o['premium'], o['grossShown'], o['net']) for o in OFFERS if o['id'] == 'mine_food'] == [(3, 437, 1687, 1617)]
run['quotes cross-checked: 边境补给 to 石脊 Ⅲ 1550 (route-risk sample), fixed-route rows equal the installed 启明 capture'] = (
    [o['net'] for o in OFFERS if o['id'] == 'relief'] == [1550] and {o['id']: o['net'] for o in OFFERS if o['id'] in ('precision', 'meadow_return', 'surface_supply', 'surface_return', 'mine_supply', 'mine_ore', 'mine_food')} ==
    {'precision': 2090, 'meadow_return': 910, 'surface_supply': 1180, 'surface_return': 980, 'mine_supply': 1540, 'mine_ore': 1827, 'mine_food': 1617})
RL = {o['id']: (o['tier'], o['premium'], o['net']) for o in OFFERS_BY['relay']}
run['Ⅱ case quoted with the route 远望站: 边境补给 Ⅱ premium 180 net 1310; fixed-route rows unchanged'] = RL['relief'] == (2, 180, 1310) and all(
    RL[o['id']] == (o['tier'], o['premium'], o['net']) for o in OFFERS if o['id'] in ('precision', 'greenhouse', 'meadow_return', 'surface_supply', 'surface_return', 'mine_supply', 'mine_ore', 'mine_food'))
OUT['offersRelay'] = OFFERS_BY['relay']
TX = [t for v in OUT['images'].values() for t in v['texts'].values()]
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '临修后', '彻修']
run['player images carry no annotation words'] = not any(w_ in t for t in TX for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'redepart.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=int)
json.dump(res, open(os.path.join(W, 'rd-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RD checks', len(run), 'passed', res['passed'], [k_ for k_, v_ in run.items() if not v_])
print([(o['name'], o['tier'], o['net']) for o in OFFERS]); print({k_: (v_['limit'], v_['reading']) for k_, v_ in SHIP.items()})
