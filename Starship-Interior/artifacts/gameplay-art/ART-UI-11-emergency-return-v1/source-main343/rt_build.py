# ART-UI-11 MAIN343 · 缺件返港 → 港口补给 → 再出航 (Claude, 2026-11-04): the decision frames the installed DriveWork342 chain lacks, on
# the same voyage (BR-001 青禾至石脊食品直运, 右推进 67%, 柜内 0 件, credits 1010; the real kit price at 启明港 is the run's own ledger
# entry kit_buy −91 CR). Each frame is an installed capture of that run with strings rebuilt on their own pixels:
#   rt-choice / rt-choice-haven  去向框: 「启明港　船坞」→「启明港　船坞 · 有抢修包」(石脊矿港 does not sell kits)   base return-choice / return-haven
#   rt-f3-nokit                  靠港缺件 F3: 柜内 0 件, 临修缺件 需 1 件抢修包, 查看港口补给 (primary)            base return-drive-equipped
#   rt-supply                    启明港 F2 补给: 备件柜 0 / 2, 抢修包 单价 91 CR, 购买 1 件 (primary)                 base return-stopover-order
# Fonts and positions are checked against the installed captures that really show those strings (return-drive-damaged; supply-counter).
# Usage: python rt_build.py <游戏 root> <work dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from fitkit import render, put, erase, measure, fit, right_of, erase_glyphs
ROOT, W = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
SA = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'ShippingAcceptance')
DW = {'1080': os.path.join(SA, '20261104-105254-playable273-drivework1080-3f69e4e2'), '720': os.path.join(SA, '20261104-104804-playable273-drivework720-547a7d2b')}
SUP = {'1080': os.path.join(SA, '20261103-160117-playable273-supply1080-bb6ec164', 'supply-counter.png'), '720': os.path.join(SA, '20261103-160753-playable273-supply720-e98f4cce', 'supply-counter.png')}
SAVE = {'1080': 'save_package_3f69e4e26c37450d8b971e29b09c8f75', '720': 'save_package_547a7d2b901c455fa17d59aee4f52e6d'}
VER = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Builds', 'Wayfarer-Playable-342', 'Windows', 'WayfarerCandidate', 'Automation', 'Verification')
REVIEW = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'DriveWork342', 'normal', 'visual-review.json')
HOS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
BARLOW = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Content', 'Slate', 'Wayfarer298', 'BarlowSemiCondensed-SemiBold.ttf')
FH = {w: HOS % w for w in ('Medium', 'Regular', 'Bold')}; FN = {'Barlow': BARLOW, **FH}
for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'rt_build.py', 'voyage': {}, 'bases': {}, 'images': {}, 'hot': {}, 'fits': {}, 'verify': {}}
run = {}
review = json.load(open(REVIEW, encoding='utf-8'))
# ---------------------------------------------------------------- the voyage record: the real kit price at 启明港
for r, pkg in SAVE.items():
    env = json.load(open(os.path.join(VER, pkg, 'campaign-unreal.json'), encoding='utf-8')); st = json.loads(env['payload']); E = st['economy']
    buy = [e for e in E['ledger'] if e['kind'] == 'kit_buy']; inst = [e for e in E['ledger'] if e['kind'] == 'kit_install']
    OUT['voyage'][r] = {'save': pkg, 'kitBuy': buy, 'kitInstall': inst, 'creditsEnd': st['credits'], 'opening': E['opening'], 'contract': st['contract_terms']['name'],
                        'delivery': st['contract_terms']['destination'], 'havenPartsAfter': E['stocks']['haven']['parts'], 'journal': st['journal']}
    run['%s run: one kit bought at 启明港 for 91 CR, one installed from the cabinet, 1010 → 919 CR' % r] = (
        len(buy) == 1 and buy[0]['port'] == 'haven' and buy[0]['delta'] == -91 and len(inst) == 1 and inst[0]['source'] == 'cabinet' and st['credits'] == 919 and E['opening'] == 1010
        and '抢修包入柜 · −91 CR' in st['journal'] and st['contract_terms']['destination'] == 'mine_surface' and st['destination'] == 'mine_surface')
PRICE = -OUT['voyage']['1080']['kitBuy'][0]['delta']


def amber_box(A, s, x0=1200, y0=900):
    A = np.asarray(A, float); m = (np.abs(A[..., 0] - 250) < 14) & (np.abs(A[..., 1] - 177) < 14) & (np.abs(A[..., 2] - 70) < 18)   # the in-flight capture's button is a few levels darker
    yy, xx = np.nonzero(m[int(y0 * s):, int(x0 * s):]); return (int(x0 * s) + int(xx.min()), int(y0 * s) + int(yy.min()), int(x0 * s) + int(xx.max()) + 1, int(y0 * s) + int(yy.max()) + 1)


def save(F, name, A0, boxes, ink, texts, hot):
    dst = os.path.join(W, 'player', name); Image.fromarray(np.clip(np.round(F), 0, 255).astype(np.uint8)).save(dst)
    img = np.asarray(Image.open(dst).convert('RGB')).astype(int); changed = np.abs(img - A0.astype(int)).max(axis=2) > 0; allowed = np.zeros(changed.shape, bool)
    for X0, Y0, X1, Y1 in boxes: allowed[max(0, Y0):Y1, max(0, X0):X1] = True
    for X0, Y0, X1, Y1 in ink.values(): allowed[Y0 - 3:Y1 + 4, X0 - 3:X1 + 4] = True
    run['%s: only the edited strings, rows and buttons differ from the capture' % name] = int((changed & ~allowed).sum()) == 0
    OUT['images'][name] = {'texts': texts, 'ink': {k: list(map(int, v)) for k, v in ink.items()}}
    key, r = name[:-4].rsplit('-', 1); OUT['hot'].setdefault(r, {})[key] = hot


def same(a, b, tol=1):
    return a['face'] == b['face'] and abs(a['px'] - b['px']) <= 0 and abs(a['oy'] - b['oy']) <= tol


for r in ('1080', '720'):
    s = int(r) / 1080.0; fits = OUT['fits'].setdefault(r, {}); ver = OUT['verify'].setdefault(r, {})
    load = lambda n: np.asarray(Image.open(os.path.join(DW[r], n + '.png')).convert('RGB'))
    for n in ('return-choice', 'return-haven', 'return-drive-equipped', 'return-stopover-order', 'return-drive-damaged'):
        OUT['bases'].setdefault(r, {})[n] = {'path': os.path.relpath(os.path.join(DW[r], n + '.png'), ROOT).replace('\\', '/'), 'sha256': sha(os.path.join(DW[r], n + '.png'))}
        if n + '.png' in review['drivework' + r]:
            run['%s %s is the capture Codex reviewed' % (r, n)] = review['drivework' + r][n + '.png'] == sha(os.path.join(DW[r], n + '.png'))
    OUT['bases'][r]['supply-counter'] = {'path': os.path.relpath(SUP[r], ROOT).replace('\\', '/'), 'sha256': sha(SUP[r])}
    # ------------------------------------------------ D1 去向框: the 启明港 row says it sells kits
    for key, base in (('rt-choice', 'return-choice'), ('rt-choice-haven', 'return-haven')):
        A0 = load(base); F = A0.astype(float).copy()
        o = fit(A0, s, (785, 484, 1145, 520), '启明港　船坞', FH); fits[key + ':row'] = {'face': o['face'], 'px': o['px'], 'res': round(o['res'], 2)}
        top = fit(A0, s, (785, 434, 1145, 470), '石脊矿港　最近 · 交付地', FH)
        run['%s %s: the rows rebuild on their pixels (%.2f, %.2f) with one face' % (r, key, o['res'], top['res'])] = o['res'] <= 5 and top['res'] <= 5 and same(o, top, 99)
        erase(F, o['ex']); new = '启明港　船坞 · 有抢修包'; ink = {'row:启明港': put(F, new, o['f'], o['col'], o['ox'], o['oy'])}
        # the row's inner right edge: the button frame column right of the text, found on the row's middle line
        y = int((o['ink'][1] + o['ink'][3]) / 2); row = A0[y, int(1100 * s):int(1170 * s)].astype(float).mean(axis=1); edge = int(1100 * s) + int(np.argmax(np.abs(np.diff(row))))
        pad = o['ink'][0] - int(round(767 * s))
        run['%s %s: the longer caption keeps the row padding on the right (%d px to the frame)' % (r, key, edge - ink['row:启明港'][2])] = ink['row:启明港'][2] <= edge - pad
        rows = {'shiji': [int(round(767 * s)), int(round(434 * s)) - 6, edge, int(round(470 * s)) + 6], 'haven': [int(round(767 * s)), int(round(484 * s)) - 6, edge, int(round(520 * s)) + 6]}
        save(F, '%s-%s.png' % (key, r), A0, [o['ex']], ink, {'row:启明港': new, 'row:石脊矿港': top['text']}, rows)
    # ------------------------------------------------ D2 靠港缺件 F3 (equipped capture → no kit), checked against the in-flight no-kit capture
    A0 = load('return-drive-equipped'); DM = load('return-drive-damaged'); F = A0.astype(float).copy(); bb = amber_box(A0, s); amber = A0[(bb[1] + bb[3]) // 2, bb[0] + 4].astype(float)
    kit = fit(A0, s, (900, 327, 1205, 361), '柜内 1 件', FH); lab = fit(A0, s, (1244, 183, 1390, 217), '工位', FH); val = fit(A0, s, (1450, 183, 1875, 217), '维修区 · 系统诊断台', FH)
    btn = fit(A0, s, (bb[0] / s + 2, bb[1] / s + 2, bb[2] / s - 2, bb[3] / s - 2), '离座检修', FH, dark=True, fill=amber)
    for k_, o in (('kit', kit), ('label', lab), ('value', val), ('button', btn)): fits['rt-f3-nokit:' + k_] = {'face': o['face'], 'px': o['px'], 'res': round(o['res'], 2)}
    boxes = []; ink = {}
    for o, new, align in ((kit, '柜内 0 件', 'right'), (lab, '临修缺件', 'left'), (val, '需 1 件抢修包', 'right')):
        erase(F, o['ex']); boxes.append(o['ex']); nb, _ = render(new, o['f'])
        ink[o['text']] = put(F, new, o['f'], o['col'], o['ox'] + (o['bb'][2] - nb[2] if align == 'right' else 0), o['oy'])
    ex = (bb[0] - 2, bb[1] - 2, bb[2] + 2, bb[3] + 2); erase(F, ex); boxes.append(ex); F[bb[1]:bb[3], bb[0]:bb[2]] = amber
    ink['button'] = put(F, '查看港口补给', btn['f'], btn['col'], btn['ox'], btn['oy'])
    # the same strings as the installed client really draws them in the in-flight no-kit capture
    d_kit = fit(DM, s, (900, 327, 1205, 361), '柜内 0 件', FH); d_lab = fit(DM, s, (1244, 183, 1400, 217), '临修缺件', FH); d_val = fit(DM, s, (1450, 183, 1875, 217), '需 1 件抢修包', FH)
    bd = amber_box(DM, s); d_btn = fit(DM, s, (bd[0] / s + 2, bd[1] / s + 2, bd[2] / s - 2, bd[3] / s - 2), '返回航行台', FH, dark=True, fill=DM[(bd[1] + bd[3]) // 2, bd[0] + 4].astype(float))
    ver['rt-f3-nokit'] = {k_: {'mine': list(map(int, ink[t])), 'installed': list(map(int, d['ink']))} for k_, t, d in (('kit', '柜内 1 件', d_kit), ('label', '工位', d_lab), ('value', '维修区 · 系统诊断台', d_val))}
    run['%s rt-f3-nokit: 「柜内 0 件」「临修缺件」「需 1 件抢修包」land on the installed no-kit capture\'s ink boxes (+-1 px)' % r] = all(
        max(abs(a - b) for a, b in zip(v['mine'], v['installed'])) <= 1 for v in ver['rt-f3-nokit'].values())
    run['%s rt-f3-nokit: the button font and pen line equal the installed 「返回航行台」 button' % r] = same(btn, d_btn) and abs(btn['ox'] - d_btn['ox']) <= 1 and bb == bd
    run['%s rt-f3-nokit: every captured string rebuilds on its pixels (worst %.2f)' % (r, max(o['res'] for o in (kit, lab, val, btn, d_kit, d_lab, d_val, d_btn)))] = max(o['res'] for o in (kit, lab, val, btn, d_kit, d_lab, d_val, d_btn)) <= 5
    save(F, 'rt-f3-nokit-%s.png' % r, A0, boxes, ink, {'kit': '柜内 0 件', 'label': '临修缺件', 'value': '需 1 件抢修包', 'button': '查看港口补给'}, {'supply': list(map(int, bb))})
    # ------------------------------------------------ D3 启明港 F2 补给 on the same voyage's F2 capture; page layout from the installed supply capture
    A0 = load('return-stopover-order'); S0 = np.asarray(Image.open(SUP[r]).convert('RGB')); F = A0.astype(float).copy(); boxes = []; ink = {}
    sp = lambda n: ['%s%s%d' % (n[0], ' ' * k_, n[1]) for k_ in (2, 3, 4, 5)]
    nav_sel = fit(A0, s, (60, 236, 300, 270), sp(('委托', 2)), FH); nav_sup = fit(A0, s, (60, 447, 300, 481), sp(('补给', 6)), FH); nav_up = fit(A0, s, (60, 289, 300, 323), sp(('升级', 3)), FH)
    m = (np.abs(A0[..., 0].astype(int) - 255) < 12) & (np.abs(A0[..., 1].astype(int) - 181) < 14) & (np.abs(A0[..., 2].astype(int) - 71) < 18)
    yy, xx = np.nonzero(m[int(220 * s):int(290 * s), int(40 * s):int(80 * s)]); bar = (int(40 * s) + xx.min(), int(220 * s) + yy.min(), int(40 * s) + xx.max() + 1, int(220 * s) + yy.max() + 1)
    yr = bar[1] + 2; ref = A0[yr, bar[2] + 4].astype(int); x = bar[2] + 4
    while x < int(330 * s) and np.abs(A0[yr, x].astype(int) - ref).max() <= 6: x += 1
    hl = (bar[0], bar[1], x, bar[3]); band = A0[hl[1]:hl[3], hl[0]:hl[2]].astype(float).copy()
    tb = (nav_sel['ex'][0] - hl[0], nav_sel['ex'][1] - hl[1], nav_sel['ex'][2] - hl[0], nav_sel['ex'][3] - hl[1]); erase(band, tb)
    shift = nav_sup['oy'] - nav_sel['oy']
    erase(F, (hl[0], hl[1], hl[2] + 1, hl[3])); boxes.append((hl[0], hl[1], hl[2] + 1, hl[3]))       # 委托 row back to plain panel
    ink['nav:委托'] = put(F, nav_sel['text'], nav_sel['f'], nav_up['col'], nav_sel['ox'], nav_sel['oy'])
    erase(F, nav_sup['ex']); boxes.append(nav_sup['ex']); F[hl[1] + shift:hl[3] + shift, hl[0]:hl[2]] = band; boxes.append((hl[0], hl[1] + shift, hl[2], hl[3] + shift))
    ink['nav:补给'] = put(F, nav_sup['text'], nav_sup['f'], nav_sel['col'], nav_sup['ox'], nav_sup['oy'])
    run['%s rt-supply: nav rows rebuild (worst %.2f), one highlight moves %d px down' % (r, max(nav_sel['res'], nav_sup['res'], nav_up['res']), shift)] = max(nav_sel['res'], nav_sup['res'], nav_up['res']) <= 5 and shift > 0
    # page strings and their places from the installed supply page
    t_mid = fit(S0, s, (352, 118, 760, 182), '随船备件', FH); l_cab = fit(S0, s, (352, 183, 600, 217), '备件柜', FH); v_cab = fit(S0, s, (1000, 183, 1205, 219), '1 / 2', FN)
    t_r = fit(S0, s, (1244, 118, 1600, 182), '抢修包', FH); l_pr = fit(S0, s, (1244, 186, 1400, 224), '单价', FH); v_pr = fit(S0, s, (1600, 186, 1875, 228), '98 CR', FN)
    sb = amber_box(S0, s); b_s = fit(S0, s, (sb[0] / s + 2, sb[1] / s + 2, sb[2] / s - 2, sb[3] / s - 2), '购买 1 件', FH, dark=True, fill=S0[(sb[1] + sb[3]) // 2, sb[0] + 4].astype(float))
    for k_, o in (('mid-title', t_mid), ('cabinet', l_cab), ('cabinet-value', v_cab), ('right-title', t_r), ('price', l_pr), ('price-value', v_pr), ('button', b_s)): fits['rt-supply:' + k_] = {'face': o['face'], 'px': o['px'], 'res': round(o['res'], 2)}
    a_mid = fit(A0, s, (352, 118, 760, 182), '在途委托', FH); a_r = fit(A0, s, (1244, 118, 1875, 182), '青禾至石脊食品直运', FH); ab = amber_box(A0, s)
    run['%s rt-supply: the two captures share the page layout (titles on one pen line, the same button box)' % r] = same(a_mid, t_mid) and abs(a_mid['ox'] - t_mid['ox']) <= 1 and same(a_r, t_r) and abs(a_r['ox'] - t_r['ox']) <= 1 and ab == sb
    run['%s rt-supply: every supply-page string rebuilds on its pixels (worst %.2f)' % (r, max(o['res'] for o in (t_mid, l_cab, v_cab, t_r, l_pr, v_pr, b_s, a_mid, a_r)))] = max(o['res'] for o in (t_mid, l_cab, v_cab, t_r, l_pr, v_pr, b_s, a_mid, a_r)) <= 5
    boxes += erase_glyphs(F, A0, (int(352 * s), int(118 * s), int(1205 * s), int(240 * s)))
    boxes += erase_glyphs(F, A0, (int(1244 * s), int(118 * s), int(1876 * s), int(640 * s)))
    ex = (ab[0] - 2, ab[1] - 2, ab[2] + 2, ab[3] + 2); erase(F, ex); boxes.append(ex); F[ab[1]:ab[3], ab[0]:ab[2]] = A0[(ab[1] + ab[3]) // 2, ab[0] + 4].astype(float)
    texts = {}
    for tag, o, new, align in (('mid-title', t_mid, '随船备件', 'left'), ('cabinet', l_cab, '备件柜', 'left'), ('cabinet-value', v_cab, '0 / 2', 'right'),
                               ('right-title', t_r, '抢修包', 'left'), ('price', l_pr, '单价', 'left'), ('price-value', v_pr, '%d CR' % PRICE, 'right'), ('button', b_s, '购买 1 件', 'left')):
        nb, _ = render(new, o['f']); ink[tag] = put(F, new, o['f'], o['col'], o['ox'] + (o['bb'][2] - nb[2] if align == 'right' else 0), o['oy']); texts[tag] = new
    texts['nav:委托'] = nav_sel['text']; texts['nav:补给'] = nav_sup['text']
    save(F, 'rt-supply-%s.png' % r, A0, boxes, ink, texts, {'buy': list(map(int, ab))})
    # ------------------------------------------------ D4 the purchase did not save: installed SupplyError Line (size 17) under the 单价 row, the same button retries
    # place: the same F2 detail column of the stopover capture holds a Line(17) after a text row and rows of both heights, so
    # line pen y = 单价 label pen y + (Line after a text row) + (numeric row pitch − text row pitch) / 2
    lab_go = fit(A0, s, (1244, 183, 1420, 217), '去向', FH); lab_qty = fit(A0, s, (1244, 231, 1420, 265), '货量', FH); lab_risk = fit(A0, s, (1244, 327, 1420, 361), '航线风险', FH)
    line17 = fit(A0, s, (1244, 368, 1875, 402), '航线经过无人区，报酬含 437 CR 风险津贴。', FH)
    lab_pay = fit(A0, s, (1244, 416, 1420, 450), '报酬', FH); lab_fee = fit(A0, s, (1244, 472, 1420, 506), '服务费', FH)
    pitch_t, pitch_n, after_t = lab_qty['oy'] - lab_go['oy'], lab_fee['oy'] - lab_pay['oy'], line17['oy'] - lab_risk['oy']
    oy_err = l_pr['oy'] + after_t + (pitch_n - pitch_t) / 2.0
    fits['rt-supply-fail:line17'] = {'face': line17['face'], 'px': line17['px'], 'res': round(line17['res'], 2), 'textPitch': int(pitch_t), 'numericPitch': int(pitch_n), 'lineAfterTextRow': int(after_t)}
    run['%s rt-supply-fail: the detail-column rows and the Line(17) rebuild on the same voyage capture (worst %.2f)' % (r, max(o['res'] for o in (lab_go, lab_qty, lab_risk, line17, lab_pay, lab_fee)))] = max(o['res'] for o in (lab_go, lab_qty, lab_risk, line17, lab_pay, lab_fee)) <= 5 and pitch_n > pitch_t
    ERR = '保存失败，本次操作未生效。'
    F2 = F.copy(); ink2 = dict(ink); ink2['error'] = put(F2, ERR, line17['f'], line17['col'], line17['ox'], int(round(oy_err)))
    run['%s rt-supply-fail: the error line sits between the price row and the button' % r] = ink['price-value'][3] < ink2['error'][1] and ink2['error'][3] < ab[1]
    save(F2, 'rt-supply-fail-%s.png' % r, A0, boxes, ink2, {**texts, 'error': ERR}, {'buy': list(map(int, ab))})
for key in ('rt-choice', 'rt-choice-haven', 'rt-f3-nokit', 'rt-supply', 'rt-supply-fail'):
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
TX = [t for v in OUT['images'].values() for t in v['texts'].values()]
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练']
run['player images carry no annotation words'] = not any(w_ in t for t in TX for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'return-supply.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=int)
json.dump(res, open(os.path.join(W, 'rt-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RT checks', len(run), 'passed', res['passed'], [k_ for k_, v_ in run.items() if not v_])
print(json.dumps(OUT['fits'], ensure_ascii=False)); print(json.dumps(OUT['verify'], ensure_ascii=False))
