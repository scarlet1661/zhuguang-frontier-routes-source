# ART-UI-11 MAIN341 · F3 推进舱抢修 (Claude, 2026-11-04): the decision frames the existing deliveries lack - the F3 作业 → 维修 page in flight
# right after a drive hit, where the player sees which side is hurt, decides whether to trim, checks the kit at hand, and either sends the
# engineer (then authorises the kit) or takes the console. Same voyage damage as the food run: right drive 0.6666 (67 %), left 100 %, limit 170.
#   f3-hit    右推进受损; 备件柜 1 / 2; 派轮机员抢修 (primary) · 配平推力 · 接手检修台 · 查看备件柜
#   f3-trim   右推进受损 · 已配平; 左推进 67%（配平）; 派轮机员抢修 (primary) · 恢复双机全推 · 接手检修台 · 查看备件柜
#   f3-auth   轮机员到岗 · 等待授权; 领用抢修包 (primary) · 恢复双机全推 · 接手检修台 · 查看备件柜
#   f3-nokit  柜内和手中都没有抢修包: 派轮机员抢修 disabled with the reason beside it; 配平推力 is the primary exit
# Captions and stage lines are the installed drill's (WayfarerClientHUD.cpp practice / patch commands: practice:balance / fullthrust,
# patch:dispatch / authorize / take / locker), the side readout pattern is WayfarerDriveReadout326 「（配平）」; the F3 维修 page frame (设备,
# 冷却泵组, 推进 限速 N) is installed Work298. Operation count as installed: trim 1, dispatch 1, authorise 1, (bypass 1), or take 1.
# Base: the installed F3 capture (c4-unload-4: tabs with 作业 F3 selected, left 作业 panel, scene) with the mid and right panel interiors of the
# installed F2 supply capture (the panels' backgrounds agree within 3 levels), then edited with the kit. In flight: 靠港 F2 disabled, only 维修.
# Usage: python f3_build.py <游戏 root> <work dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
exec(open(os.path.join(HERE, 'wb_badge.py'), encoding='utf-8').read())
SA = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'ShippingAcceptance')
F3B = {'1080': os.path.join(SA, '20261103-012739-playable273-unload1080-3e3de997', 'c4-unload-4.png'), '720': os.path.join(SA, '20261103-013000-playable273-unload720-fe63afb3', 'c4-unload-4.png')}
DRIVE = {'cap': 0.6665993367039551, 'pct': 67, 'limit': 170}
# 文案必读: the card title already names the side and the mid column shows 受损 67%; trimming shows in the 左推进 reading and the toggled button.
# So the card carries a stage line only where the state is not visible elsewhere (the engineer waiting at the console).
TRIMMED = '%d%%（配平）' % DRIVE['pct']
NOKIT = '柜内和手中都没有抢修包，暂不能临修。'
STATES = {
    'f3-hit': {'status': None, 'left': '100%', 'kits': 1, 'reason': None,
               'buttons': [('派轮机员抢修', 'primary'), ('配平推力', 'action'), ('接手检修台', 'action'), ('查看备件柜', 'action')]},
    'f3-trim': {'status': None, 'left': TRIMMED, 'kits': 1, 'reason': None,
                'buttons': [('派轮机员抢修', 'primary'), ('恢复双机全推', 'action'), ('接手检修台', 'action'), ('查看备件柜', 'action')]},
    'f3-auth': {'status': '轮机员到岗 · 等待授权', 'left': TRIMMED, 'kits': 1, 'reason': None,
                'buttons': [('领用抢修包', 'primary'), ('恢复双机全推', 'action'), ('接手检修台', 'action'), ('查看备件柜', 'action')]},
    'f3-auth-untrim': {'status': '轮机员到岗 · 等待授权', 'left': '100%', 'kits': 1, 'reason': None,
                       'buttons': [('领用抢修包', 'primary'), ('配平推力', 'action'), ('接手检修台', 'action'), ('查看备件柜', 'action')]},
    'f3-nokit': {'status': None, 'left': '100%', 'kits': 0, 'reason': NOKIT,
                 'buttons': [('配平推力', 'primary'), ('派轮机员抢修', 'disabled'), ('接手检修台', 'action'), ('查看备件柜', 'action')]},
    'f3-nokit-trim': {'status': None, 'left': TRIMMED, 'kits': 0, 'reason': NOKIT,
                      'buttons': [('恢复双机全推', 'primary'), ('派轮机员抢修', 'disabled'), ('接手检修台', 'action'), ('查看备件柜', 'action')]}}
HOT = {'派轮机员抢修': 'dispatch', '配平推力': 'trim', '恢复双机全推': 'fullthrust', '接手检修台': 'take', '查看备件柜': 'locker', '领用抢修包': 'authorize'}
for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'f3_build.py', 'drive': DRIVE, 'states': {}, 'bases': {}, 'images': {}, 'hot': {}, 'fits': {}}
run = {}


def erase_px(cv, X0, Y0, X1, Y1):
    X0, Y0, X1, Y1 = int(X0), int(Y0), int(X1), int(Y1)
    top, bot = cv.A[Y0 - 1, X0:X1].copy(), cv.A[Y1, X0:X1].copy(); t = ((np.arange(Y0, Y1) - (Y0 - 1)) / (Y1 - Y0 + 1))[:, None, None]
    cv.A[Y0:Y1, X0:X1] = top[None] * (1 - t) + bot[None] * t; cv.boxes.append((X0, Y0, X1, Y1))


def render(text, f):
    w = int(f.getlength(text)) + 40; a, d = f.getmetrics(); im = Image.new('L', (w, a + d + 40), 0); ImageDraw.Draw(im).text((20, 20), text, font=f, fill=255)
    al = np.asarray(im, float) / 255.0; yy, xx = np.nonzero(al > 0.5); return (xx.min() - 20, yy.min() - 20, xx.max() - 20, yy.max() - 20), al


def put(cv, text, f, color, ox, oy, tag):
    bb, al = render(text, f); X0, Y0 = int(round(ox)) - 20, int(round(oy)) - 20; h, w = al.shape
    cv.A[Y0:Y0 + h, X0:X0 + w] = cv.A[Y0:Y0 + h, X0:X0 + w] * (1 - al[..., None]) + np.array(color, float) * al[..., None]
    ink = (int(round(ox)) + bb[0], int(round(oy)) + bb[1], int(round(ox)) + bb[2], int(round(oy)) + bb[3]); cv.ink[tag] = ink; cv.txt[tag] = text; return ink


def recolor(cv, capA, box, text, color, fill, tag):
    """the same string in another colour (a disabled tab): rebuild it on its capture (font, size, pen origin +-1 px by pixel residual), paint the
    opaque tab fill over it and draw it again in the new colour"""
    s = cv.s; X0, Y0, X1, Y1 = [int(round(v * s)) for v in box]; A = np.asarray(capA, float)
    m = A[Y0:Y1, X0:X1].mean(axis=2) > 110; yy, xx = np.nonzero(m); cb = (X0 + xx.min(), Y0 + yy.min(), X0 + xx.max(), Y0 + yy.max())
    ex = (cb[0] - 2, cb[1] - 2, cb[2] + 3, cb[3] + 3); reg = (slice(ex[1], ex[3]), slice(ex[0], ex[2])); best = None
    oldcol = A[cb[1]:cb[3] + 1, cb[0]:cb[2] + 1][m[cb[1] - Y0:cb[3] - Y0 + 1, cb[0] - X0:cb[2] - X0 + 1]].max(axis=0)
    for face in ('Medium', 'Regular'):
        for px in range(10, 40):
            f = ImageFont.truetype(HOS % face, px); bb, al = render(text, f)
            if abs((bb[2] - bb[0]) - (cb[2] - cb[0])) + abs((bb[3] - bb[1]) - (cb[3] - cb[1])) > 2: continue
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    P = A.copy(); P[ex[1]:ex[3], ex[0]:ex[2]] = fill; pc = Canvas(P, s, cv.cal); put(pc, text, f, oldcol, cb[0] - bb[0] + dx, cb[1] - bb[1] + dy, 'p')
                    res = float(np.abs(pc.A[reg] - A[reg]).mean())
                    if best is None or res < best[0]: best = (res, face, px, f, cb[0] - bb[0] + dx, cb[1] - bb[1] + dy)
    res, face, px, f, ox, oy = best
    cv.A[ex[1]:ex[3], ex[0]:ex[2]] = fill; cv.boxes.append(ex); put(cv, text, f, color, ox, oy, tag)
    OUT['fits'].setdefault(cv.r, {})[tag] = {'face': face, 'px': px, 'meanAbsResidual': round(res, 2), 'capInk': list(map(int, cb))}
    return res


for r in ('1080', '720'):
    U4 = np.asarray(Image.open(F3B[r]).convert('RGB')); SUP = np.asarray(Image.open(BASES[r]).convert('RGB')); s = U4.shape[0] / 1080.0
    OUT['bases'][r] = {'f3': {'path': os.path.relpath(F3B[r], ROOT).replace('\\', '/'), 'sha256': sha(F3B[r])}, 'panels': {'path': os.path.relpath(BASES[r], ROOT).replace('\\', '/'), 'sha256': sha(BASES[r])}}
    # composite base: F3 capture + the supply capture's mid and right panel interiors
    comp = U4.copy(); spans = []
    for col in ('mid', 'right'):
        x0, x1 = PANEL[col]; X0, X1, Y0, Y1 = int(round((x0 + 3) * s)), int(round((x1 - 3) * s)), int(round((TOP + 3) * s)), int(round((BOTTOM - 3) * s))
        d = np.abs(U4[Y0:Y1, X0:X1].astype(int) - SUP[Y0:Y1, X0:X1].astype(int)).max(axis=2)
        clean = d[int(420 * s) - Y0: int(880 * s) - Y0].max() if col == 'right' else d[int(860 * s) - Y0: int(900 * s) - Y0].max()   # content-free in both captures
        run['%s %s panel: supply background agrees with the F3 capture away from content (max %d)' % (r, col, clean)] = clean <= 4
        comp[Y0:Y1, X0:X1] = SUP[Y0:Y1, X0:X1]; spans.append((X0, Y0, X1, Y1))
    # calibration as yr_build (mid title offset; button box from the supply capture's 购买 1 件)
    def amber_mask(A):
        A = np.asarray(A, float); return (np.abs(A[..., 0] - 255) < 12) & (np.abs(A[..., 1] - 181) < 14) & (np.abs(A[..., 2] - 71) < 18)
    yy2, xx2 = np.nonzero(amber_mask(SUP)[int(900 * s):, int(1200 * s):]); bb = (int(1200 * s) + xx2.min(), int(900 * s) + yy2.min(), int(1200 * s) + xx2.max(), int(900 * s) + yy2.max())
    yy, _ = np.nonzero(amber_mask(U4)[int(150 * s):int(300 * s), :int(70 * s)]); row0 = int(150 * s) + int(yy.min()); rowH = int(yy.max() - yy.min() + 1)   # the selected 装卸 row
    cal = {'navTop': row0, 'navH': rowH, 'buttonH': bb[3] - bb[1] + 1, 'buttonBottom': bb[3] + 1, 'dy': 0.0}
    bright = SUP.astype(float).mean(axis=2) > 150; X0, Y0, X1, Y1 = [int(round(v * s)) for v in (340, 110, 900, 180)]; yyb, _ = np.nonzero(bright[Y0:Y1, X0:X1])
    probe = Canvas(SUP, s, cal); probe.erase(352, 120, 1202, 224); stack(probe, 'mid', [('line', '随船备件', 30, C['Text'])]); cal['dy'] = float(Y0 + yyb.min() - probe.ink['mid:随船备件'][1])
    dv = tab_check(U4, s); run['tab labels sit where the badge geometry predicts, within 3 px (%s)' % r] = max(abs(v) for d in dv for v in d) <= 3
    boxes_, _ = tab_boxes(s); t2 = boxes_[1]
    tabfill = U4[int(round((t2[1] + 6) * s)), int(round((t2[0] + 4) * s))].astype(float)
    for key, st in STATES.items():
        cv = Canvas(comp, s, cal); cv.r = r; cv.boxes += spans
        recolor(cv, U4, (t2[0] + 2, t2[1] + 2, t2[2] - 2, t2[3] - 2), '靠港   F2', C['Disabled'], tabfill, 'tab:dock')    # in flight the dock tab is disabled
        erase_px(cv, 50 * s, 176 * s, 312 * s, 300 * s)                                                                   # 装卸 + 维修 rows -> only 维修 in flight
        x0l, x1l = col_x('left'); y0r = row0 / s
        cv.rect(x0l - 1, y0r, x1l + 1, y0r + rowH / s, C['Chosen']); cv.rect(x0l - 1, y0r, x0l + 3, y0r + rowH / s, C['Amber'])
        cv.text('维修', 'Medium', 19, C['Text'], x0l + 13, y0r + rowH / s / 2, tag='nav:维修')
        for b in ((352, 120, 1202, 224), (762, 926, 1158, 986), (1244, 120, 1872, 230), (1244, 968, 1872, 1028)): cv.erase(*b)
        stack(cv, 'mid', [('line', '设备', 30, C['Text']), ('row', '冷却泵组', '正常', False, C['Good']), ('row', '推进', '限速 %d' % DRIVE['limit'], False, C['Text']),
                          ('row', '左推进', st['left'], False, C['Text']), ('row', '右推进', '受损 %d%%' % DRIVE['pct'], False, C['Loss'])])
        stack(cv, 'right', [('line', '右推进舱', 30, C['Text'])] + ([('line', st['status'], 22, C['Amber'])] if st['status'] else []) +
              [('row', '备件柜', '%d / 2' % st['kits'], False, C['Text'])])
        actions(cv, 'right', st['buttons'], st['reason'])
        badge(cv)
        name = '%s-%s.png' % (key, r); dst = os.path.join(W, 'player', name); cv.save(dst)
        img = np.asarray(Image.open(dst).convert('RGB')).astype(int); changed = np.abs(img - U4.astype(int)).max(axis=2) > 0
        allowed = np.zeros(changed.shape, bool)
        for X0, Y0, X1, Y1 in cv.boxes: allowed[max(0, Y0):Y1, max(0, X0):X1] = True
        for t, (X0, Y0, X1, Y1) in cv.ink.items(): allowed[Y0 - 3:Y1 + 4, X0 - 3:X1 + 4] = True
        run['%s: outside the panel swap, only the edited controls differ from the F3 capture' % name] = int((changed & ~allowed).sum()) == 0
        for col in ('mid', 'right'):
            lo, hi = int(round(col_x(col)[0] * s)) - 2, int(round(col_x(col)[1] * s)) + 2
            run['%s: every %s text stays in its column' % (name, col)] = all(lo <= b[0] and b[2] <= hi for t, b in cv.ink.items() if t.split(':')[0] in ((col,) if col == 'mid' else ('right', 'btn', 'reason')))
        prim = [c for c, k_ in st['buttons'] if k_ == 'primary']
        run['%s: exactly one primary action (%s)' % (name, prim[0] if prim else '-')] = len(prim) == 1
        hb = cv.buttons[prim[0]]; run['%s: the primary is drawn amber where its hot area is' % name] = amber_mask(img[hb[1]:hb[3], hb[0]:hb[2]]).mean() > 0.6
        top_btn = min(b[1] for b in cv.buttons.values()); low_txt = max(b[3] for t, b in cv.ink.items() if t.startswith(('right:', 'reason')))
        run['%s: the card and the reason end above the action stack' % name] = low_txt < top_btn
        run['%s: 限速 badge drawn (the drive is limited)' % name] = 'badge' in cv.ink
        OUT['images'][name] = {'texts': dict(cv.txt), 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}}
        OUT['hot'].setdefault(r, {})[key] = {HOT[c]: cv.buttons[c] for c, k_ in st['buttons']}
        OUT['states'][key] = {'status': st['status'], 'left': st['left'], 'kits': st['kits'], 'reason': st['reason'], 'buttons': st['buttons']}
    for tag, f_ in OUT['fits'][r].items(): run['%s %s: the tab label rebuilds on its capture (residual %.1f)' % (r, tag, f_['meanAbsResidual'])] = f_['meanAbsResidual'] < 8
for key in STATES:
    a, b = OUT['images']['%s-720.png' % key]['texts'], OUT['images']['%s-1080.png' % key]['texts']
    run['%s: 720p and 1080p carry the same strings' % key] = a == b
run['limit 170 from the installed formula with the right drive at 0.6666'] = int(round(180 * (2 / 3 + (1 / 3) * (1 + DRIVE['cap']) / 2))) == DRIVE['limit']
TX = [t for v in OUT['images'].values() for t in v['texts'].values()]
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练']
run['player images carry no annotation words'] = not any(w_ in t for t in TX for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'f3repair.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=int)
json.dump(res, open(os.path.join(W, 'f3-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('F3 checks', len(run), 'passed', res['passed'], [k_ for k_, v_ in run.items() if not v_], OUT['fits'])
