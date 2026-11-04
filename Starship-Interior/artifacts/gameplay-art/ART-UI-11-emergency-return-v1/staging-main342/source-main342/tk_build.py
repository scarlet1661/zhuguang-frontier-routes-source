# ART-UI-11 MAIN342 · 正式货运「派轮机员抢修 → 玩家在隔离后接管」交互提案 (Claude, 2026-11-04).
# Same voyage as the installed DriveWork342 run: 石脊矿港, right drive 0.6666 (67 %), one kit bought at the port (柜内 1 件).
# F3 decision frames (720p / 1080p) are edits of the installed MAIN342 capture return-drive-equipped (drivework1080 3f69e4e2 / 720 547a7d2b):
#   tk-choose  柜内 1 件, 工位 维修区 · 系统诊断台; 派轮机员抢修 (primary) · 离座检修
#   tk-auth    轮机员 到岗 · 等待授权; 授权使用抢修包 (primary) · 离座检修
#   tk-robot   after isolation: 右推进 0% · 正在接通旁路, 抢修包 柜内 1 件 · 已预留, 轮机员 接通应急旁路; 离座接手 (no primary: the robot goes on)
#   tk-reload  after a failed save and a reload: the same reserved kit, the job is the player's; 离座检修 (primary)
# 系统诊断台 screens (1024 x 512 render target, the same at both tiers) drawn with the installed SWayfarerDevice226 layout:
#   dv-takeover [1] 接手抢修 · dv-isolated [1] 接通应急旁路 · dv-bypass (none) · dv-savefail [1] 重试保存 · dv-done 限功运行
# Usage: python tk_build.py <游戏 root> <work dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the bench kit, as frozen in yr_build.py
SA = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'ShippingAcceptance')
DW = {'1080': os.path.join(SA, '20261104-105254-playable273-drivework1080-3f69e4e2'), '720': os.path.join(SA, '20261104-104804-playable273-drivework720-547a7d2b')}
REVIEW = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'DriveWork342', 'normal', 'visual-review.json')
UI01 = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-01-interface-rebuild-v1', 'staging-b1', 'textures', 'T_UI01_%s.png')
SYM = r'C:\Windows\Fonts\seguisym.ttf'
for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'tk_build.py', 'bases': {}, 'images': {}, 'hot': {}, 'states': {}, 'fidelity': {}, 'device': {}}
run = {}
# ---------------------------------------------------------------- F3: what the installed capture shows, and the four proposal states
MID0 = [('line', '设备', 30, C['Text']), ('row', '冷却泵组', '正常', False, C['Good']), ('row', '左推进', '100%', False, C['Good']),
        ('row', '右推进', '67%', False, C['Loss']), ('row', '抢修包', '柜内 1 件', False, C['Text'])]
RIGHT0 = [('line', '推进检修', 30, C['Text']), ('row', '工位', '维修区 · 系统诊断台', False, C['Text'])]
RESERVED = '柜内 1 件 · 已预留'
STATES = {
    'tk-choose': {'mid': {}, 'robot': None, 'buttons': [('派轮机员抢修', 'primary'), ('离座检修', 'action')]},
    'tk-auth': {'mid': {}, 'robot': '已到诊断台', 'buttons': [('授权使用抢修包', 'primary'), ('离座检修', 'action')]},
    'tk-robot': {'mid': {'右推进': '0% · 正在接通旁路', '抢修包': RESERVED}, 'robot': '在诊断台作业', 'buttons': [('离座接手', 'action')]},
    'tk-reload': {'mid': {'右推进': '0% · 正在接通旁路', '抢修包': RESERVED}, 'robot': None, 'buttons': [('离座检修', 'primary')]}}
HOT = {'派轮机员抢修': 'dispatch', '离座检修': 'self', '授权使用抢修包': 'authorize', '离座接手': 'takeover'}


def amber_mask(A):
    A = np.asarray(A, float); return (np.abs(A[..., 0] - 255) < 12) & (np.abs(A[..., 1] - 181) < 14) & (np.abs(A[..., 2] - 71) < 18)


def render(text, f):
    w = int(f.getlength(text)) + 40; a, d = f.getmetrics(); im = Image.new('L', (w, a + d + 40), 0); ImageDraw.Draw(im).text((20, 20), text, font=f, fill=255)
    al = np.asarray(im, float) / 255.0; yy, xx = np.nonzero(al > 0.5); return (xx.min() - 20, yy.min() - 20, xx.max() - 20, yy.max() - 20), al


def put(F, text, f, color, ox, oy):
    """draw text with pen origin (ox, oy) in px on a float array; returns the ink box"""
    bb, al = render(text, f); X0, Y0 = int(round(ox)) - 20, int(round(oy)) - 20; h, w = al.shape
    F[Y0:Y0 + h, X0:X0 + w] = F[Y0:Y0 + h, X0:X0 + w] * (1 - al[..., None]) + np.array(color, float) * al[..., None]
    return (int(round(ox)) + bb[0], int(round(oy)) + bb[1], int(round(ox)) + bb[2], int(round(oy)) + bb[3])


def erase(F, ex, fill=None):
    X0, Y0, X1, Y1 = ex
    if fill is not None: F[Y0:Y1, X0:X1] = fill; return
    top, bot = F[Y0 - 1, X0:X1].copy(), F[Y1, X0:X1].copy(); t = ((np.arange(Y0, Y1) - (Y0 - 1)) / (Y1 - Y0 + 1))[:, None, None]
    F[Y0:Y1, X0:X1] = top[None] * (1 - t) + bot[None] * t


def measure(A, s, win, dark=False):
    X0, Y0, X1, Y1 = [int(round(v * s)) for v in win]; L = A[Y0:Y1, X0:X1].astype(float).mean(axis=2); m = (L < 110) if dark else (L > 100)
    yy, xx = np.nonzero(m); return (X0 + int(xx.min()), Y0 + int(yy.min()), X0 + int(xx.max()), Y0 + int(yy.max()))


def fit(A, s, win, text, dark=False, fill=None):
    """rebuild a captured string: face, px and pen origin (+-1 px) by the mean residual on its own pixels; colour = its brightest
    (darkest on amber) ink"""
    A = np.asarray(A, float); cb = measure(A, s, win, dark); ex = (cb[0] - 3, cb[1] - 3, cb[2] + 4, cb[3] + 4); reg = A[ex[1]:ex[3], ex[0]:ex[2]]
    L = reg.mean(axis=2); m = (L < 110) if dark else (L > 100); col = reg[m].min(axis=0) if dark else reg[m].max(axis=0)
    M = 60; lx, ly = ex[0] - M, ex[1] - M; bg = A[ly:ex[3] + M, lx:ex[2] + M].copy()
    erase(bg, (ex[0] - lx, ex[1] - ly, ex[2] - lx, ex[3] - ly), fill); best = None
    for face in ('Medium', 'Regular', 'Bold'):
        for px in range(int(10 * s), int(42 * s) + 1):
            f = ImageFont.truetype(HOS % face, px); bb, al = render(text, f)
            if abs((bb[2] - bb[0]) - (cb[2] - cb[0])) + abs((bb[3] - bb[1]) - (cb[3] - cb[1])) > 2: continue
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    P = bg.copy(); ox, oy = cb[0] - bb[0] + dx, cb[1] - bb[1] + dy; put(P, text, f, col, ox - lx, oy - ly)
                    res = float(np.abs(P[ex[1] - ly:ex[3] - ly, ex[0] - lx:ex[2] - lx] - reg).mean())
                    if best is None or res < best['res']: best = {'res': res, 'face': face, 'px': px, 'f': f, 'ox': ox, 'oy': oy, 'col': col, 'ex': ex, 'bb': bb, 'text': text}
    return best


MIDROW = {'冷却泵组': 200, '左推进': 248, '右推进': 296, '抢修包': 344}          # row centres on the capture (1080 units)
review = json.load(open(REVIEW, encoding='utf-8'))
for r in ('1080', '720'):
    src = os.path.join(DW[r], 'return-drive-equipped.png'); A0 = np.asarray(Image.open(src).convert('RGB')); s = A0.shape[0] / 1080.0
    OUT['bases'][r] = {'path': os.path.relpath(src, ROOT).replace('\\', '/'), 'sha256': sha(src)}
    run['%s base is the capture Codex reviewed (visual-review.json SHA)' % r] = review['drivework' + r]['return-drive-equipped.png'] == sha(src)
    yy, xx = np.nonzero(amber_mask(A0)[int(900 * s):, int(1200 * s):]); bb = (int(1200 * s) + xx.min(), int(900 * s) + yy.min(), int(1200 * s) + xx.max() + 1, int(900 * s) + yy.max() + 1)
    amber = A0[(bb[1] + bb[3]) // 2, bb[0] + 4].astype(float)
    FIT = {}
    for label, cy in MIDROW.items():
        FIT['mid:' + label] = fit(A0, s, (352, cy - 17, 700, cy + 17), label)
    for label, val in (('右推进', '67%'), ('抢修包', '柜内 1 件'), ('左推进', '100%')):
        FIT['mid:%s=' % label] = fit(A0, s, (900, MIDROW[label] - 17, 1205, MIDROW[label] + 17), val)
    FIT['right:工位'] = fit(A0, s, (1244, 183, 1390, 217), '工位'); FIT['right:工位='] = fit(A0, s, (1450, 183, 1875, 217), '维修区 · 系统诊断台')
    FIT['btn'] = fit(A0, s, (bb[0] / s + 2, bb[1] / s + 2, bb[2] / s - 2, bb[3] / s - 2), '离座检修', dark=True, fill=amber)
    OUT['fidelity'][r] = {k_: {'face': v['face'], 'px': v['px'], 'meanAbsResidual': round(v['res'], 2)} for k_, v in FIT.items()}
    run['%s every captured string rebuilds on its own pixels (mean |diff| <= 5, worst %.2f)' % (r, max(v['res'] for v in FIT.values()))] = max(v['res'] for v in FIT.values()) <= 5
    pitch = FIT['mid:左推进']['oy'] - FIT['mid:冷却泵组']['oy']; OUT['fidelity'][r]['rowPitchPx'] = pitch
    run['%s row pitch is the same down the mid column (%d px)' % (r, pitch)] = abs((FIT['mid:抢修包']['oy'] - FIT['mid:右推进']['oy']) - pitch) <= 1
    bh = bb[3] - bb[1]; gap = int(round(8 * s))
    for key, st in STATES.items():
        F = A0.astype(float).copy(); ink = {}; txt = {}; boxes = []
        for label, new in st['mid'].items():                                   # a changed value: erase it, right-align the new one on the same pen line
            o = FIT['mid:%s=' % label]; erase(F, o['ex']); boxes.append(o['ex'])
            nb, _ = render(new, o['f']); ink['mid:%s=' % label] = put(F, new, o['f'], o['col'], o['ox'] + o['bb'][2] - nb[2], o['oy']); txt['mid:%s=' % label] = new
        if st['robot']:                                                        # a new row one pitch under 工位, same faces and edges
            lab, val = FIT['right:工位'], FIT['right:工位=']
            ink['right:轮机员'] = put(F, '轮机员', lab['f'], lab['col'], lab['ox'], lab['oy'] + pitch); txt['right:轮机员'] = '轮机员'
            nb, _ = render(st['robot'], val['f']); ink['right:轮机员='] = put(F, st['robot'], val['f'], val['col'], val['ox'] + val['bb'][2] - nb[2], val['oy'] + pitch)
            txt['right:轮机员='] = st['robot']
        ex = (bb[0] - 2, bb[1] - 2, bb[2] + 2, bb[3] + 2); erase(F, ex); boxes.append(ex)
        buttons = {}; y1 = bb[3]
        for cap, kind in reversed(st['buttons']):                              # BenchActions stack up from the captured bottom button
            y0 = y1 - bh; box = (bb[0], y0, bb[2], y1); buttons[cap] = list(map(int, box)); boxes.append(box)
            if kind == 'primary': F[y0:y1, bb[0]:bb[2]] = amber; tc = FIT['btn']['col']
            else:
                F[y0:y1, bb[0]:bb[2]] = F[y0:y1, bb[0]:bb[2]] * 0.1 + np.array(C['ActionFill'], float) * 0.9; e = np.array(C['ActionEdge'], float)
                F[y0, bb[0]:bb[2]] = e; F[y1 - 1, bb[0]:bb[2]] = e; F[y0:y1, bb[0]] = e; F[y0:y1, bb[2] - 1] = e; tc = C['Text']
            o = FIT['btn']; ink['btn:' + cap] = put(F, cap, o['f'], tc, o['ox'], o['oy'] - (bb[3] - y1)); txt['btn:' + cap] = cap
            y1 = y0 - gap
        name = '%s-%s.png' % (key, r); dst = os.path.join(W, 'player', name); Image.fromarray(np.clip(np.round(F), 0, 255).astype(np.uint8)).save(dst)
        cv = type('cv', (), {})(); cv.boxes = boxes; cv.ink = ink; cv.txt = txt; cv.buttons = buttons
        img = np.asarray(Image.open(dst).convert('RGB')).astype(int)
        prim = [c for c, k_ in st['buttons'] if k_ == 'primary']
        run['%s: at most one primary (%s)' % (name, prim[0] if prim else 'none - the robot goes on')] = len(prim) <= 1
        if prim:
            hb = cv.buttons[prim[0]]; run['%s: the primary is amber where its hot area is' % name] = amber_mask(img[hb[1]:hb[3], hb[0]:hb[2]]).mean() > 0.6
        changed = np.abs(img - A0.astype(int)).max(axis=2) > 0; allowed = np.zeros(changed.shape, bool)
        for X0, Y0, X1, Y1 in cv.boxes: allowed[max(0, Y0):Y1, max(0, X0):X1] = True
        for t, (X0, Y0, X1, Y1) in cv.ink.items(): allowed[Y0 - 3:Y1 + 4, X0 - 3:X1 + 4] = True
        run['%s: only the edited strings and buttons differ from the capture' % name] = int((changed & ~allowed).sum()) == 0
        lo, hi = int(round(col_x('mid')[0] * s)) - 2, int(round(col_x('right')[1] * s)) + 2
        run['%s: every new string sits inside the mid / right columns' % name] = all(lo <= b[0] and b[2] <= hi for t, b in cv.ink.items())
        OUT['images'][name] = {'texts': dict(cv.txt), 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}}
        OUT['hot'].setdefault(r, {})[key] = {HOT[c]: cv.buttons[c] for c, k_ in st['buttons']}
        OUT['states'][key] = {'mid': st['mid'], 'robot': st['robot'], 'buttons': st['buttons']}
for key in STATES:
    a, b = OUT['images']['%s-720.png' % key]['texts'], OUT['images']['%s-1080.png' % key]['texts']
    run['%s: 720p and 1080p carry the same strings' % key] = a == b


# ---------------------------------------------------------------- 系统诊断台 screen: installed SWayfarerDevice226 (1024 x 512 widget px)
INK_D = {'Bg': '08141A', 'Rule': '24404A', 'Dim': '5E777C', 'Main': 'E8EFEC', 'Sub': 'A9BCBA', 'Warn': 'FF9A4D', 'Error': 'FF625A', 'Teal': '5ED3C5'}
INK_D = {k_: HEX(v) for k_, v in INK_D.items()}
rint = lambda v: int(math.floor(v + 0.5))                                       # FMath::RoundToInt for positive values


def dfont(size, sym=False):
    pt = max(1, rint(size * .75)); return ImageFont.truetype(SYM if sym else HOS % 'Regular', int(round(pt * 96 / 72))), pt


def nine(im, key, x, y, w, h, tint, border=False):
    """Slate Box / Border brush, margin .25 of a 64 px texture = 16 px corners; edges stretched (Box) or tiled (Border)"""
    t = Image.open(UI01 % key).convert('RGBA'); m = 16; T = t.size[0]; x, y, w, h = int(round(x)), int(round(y)), int(round(w)), int(round(h))
    tint_im = Image.new('RGBA', t.size, tint + (255,)); a = np.asarray(t, float); ti = np.asarray(tint_im, float)
    t = Image.fromarray(np.dstack([ti[..., :3] * a[..., :3] / 255.0, a[..., 3:]]).astype(np.uint8), 'RGBA')
    parts = {(0, 0): (0, 0, m, m), (2, 0): (T - m, 0, T, m), (0, 2): (0, T - m, m, T), (2, 2): (T - m, T - m, T, T),
             (1, 0): (m, 0, T - m, m), (1, 2): (m, T - m, T - m, T), (0, 1): (0, m, m, T - m), (2, 1): (T - m, m, T, T - m)}
    dst = {0: (0, m), 1: (m, None), 2: (None, m)}
    for (cx, cy), box in parts.items():
        piece = t.crop(box); dx = x if cx == 0 else x + m if cx == 1 else x + w - m; dy = y if cy == 0 else y + m if cy == 1 else y + h - m
        pw = m if cx != 1 else w - 2 * m; ph = m if cy != 1 else h - 2 * m
        if pw <= 0 or ph <= 0: continue
        if border and (cx == 1 or cy == 1):
            tile = Image.new('RGBA', (pw, ph));
            for ox in range(0, pw, piece.size[0]):
                for oy in range(0, ph, piece.size[1]): tile.paste(piece, (ox, oy))
            piece = tile
        else: piece = piece.resize((pw, ph), Image.BILINEAR)
        im.alpha_composite(piece, (dx, dy))


def dtext(im, d, x, y, s, size, col, mx=976, right=False):
    """Text(): Slate size = Size*.75 pt (96 dpi), shrunk to fit Max, centred on y by the line height; a leading status symbol from the
    symbol font (HarmonyOS Sans has no ⚠ ✓ ⊗ - see device-notes)"""
    if not s: return None
    f, pt = dfont(size); sym = s[0] in '⚠✓⊗'
    fs = dfont(size, True)[0] if sym else None
    width = lambda f_, fs_: (fs_.getlength(s[0]) + f_.getlength(s[1:])) if sym else f_.getlength(s)
    w = width(f, fs)
    if w > mx:
        pt = max(1, int(math.floor(pt * mx / w))); f = ImageFont.truetype(HOS % 'Regular', int(round(pt * 96 / 72)))
        fs = ImageFont.truetype(SYM, int(round(pt * 96 / 72))) if sym else None; w = width(f, fs)
    a, dd = f.getmetrics(); top = y - (a + dd) / 2.0; x0 = x - w if right else x
    if sym:
        d.text((x0, top), s[0], font=fs, fill=col); d.text((x0 + fs.getlength(s[0]), top), s[1:], font=f, fill=col)
    else: d.text((x0, top), s, font=f, fill=col)
    return (x0, top, x0 + w, top + a + dd)


def device(rows, actions_, status='推进受损', warning=True):
    im = Image.new('RGBA', (1024, 512), INK_D['Bg'] + (255,)); d = ImageDraw.Draw(im); boxes = {}
    dtext(im, d, 24, 46, '系统诊断台', 48, INK_D['Main'], 580)
    nine(im, 'ChipFrame', 650, 18, 350, 58, INK_D['Warn'] if warning else INK_D['Teal']); d = ImageDraw.Draw(im)
    dtext(im, d, 668, 47, ('⚠ ' if warning else '✓ ') + status, 36, INK_D['Main'], 314)
    d.rectangle((24, 90, 24 + 976 - 1, 91), fill=INK_D['Rule'])
    for j, (k_, v) in enumerate(rows):
        dtext(im, d, 24, 142 + 58 * j, k_, 30, INK_D['Dim'], 190); boxes['row%d' % j] = dtext(im, d, 230, 142 + 58 * j, v, 42, INK_D['Main'], 770)
    n = len(actions_); top = 512 - 16 - 58 * n
    if n:
        d.rectangle((24, top - 6, 24 + 976 - 1, top - 5), fill=INK_D['Rule'])
        for j, (key, name, tail, enabled) in enumerate(actions_):
            y = top + 58 * j; nine(im, 'ChipFrame' if enabled else 'DashFrame', 24, y + 5, 46, 46, INK_D['Sub'] if enabled else INK_D['Dim'], border=not enabled); d = ImageDraw.Draw(im)
            dtext(im, d, 36, y + 28, str(key) if key else '—', 32, INK_D['Main'] if enabled else INK_D['Dim'], 28)
            nw = 330 if len(tail) > 14 else 430 if len(tail) > 8 else 580
            dtext(im, d, 90, y + 28, name, 42, INK_D['Main'] if enabled else INK_D['Dim'], nw)
            if tail: dtext(im, d, 1000, y + 28, tail, 36 if enabled else 34, INK_D['Warn'] if enabled else INK_D['Sub'], 900 - nw, True)
            boxes['action%d' % j] = [24, y, 1000, y + 58]
    else: dtext(im, d, 24, 466, '无可执行操作', 38, INK_D['Dim'])
    return im.convert('RGB'), boxes


POWER = ('供电检查', '已完成')
DEV = {'dv-takeover': ([POWER, ('右推进', '0% · 正在接通旁路'), ('抢修包', RESERVED), ('轮机员', '作业中')], [(1, '接手抢修', '旁路由你重接', True)], '推进受损'),
       'dv-isolated': ([POWER, ('右推进', '0% · 已隔离'), ('抢修包', RESERVED)], [(1, '接通应急旁路', '', True)], '推进受损'),
       'dv-bypass': ([POWER, ('右推进', '0% · 正在接通旁路'), ('抢修包', RESERVED)], [], '推进受损'),
       'dv-savefail': ([POWER, ('右推进', '0% · 正在接通旁路'), ('抢修包', RESERVED)], [(1, '重试保存', '', True)], '推进受损'),
       'dv-done': ([POWER, ('右推进', '83% · 临修'), ('抢修包', '柜内 0 件')], [], '限功运行')}
run['symbol font present for the status glyph'] = os.path.exists(SYM)
for key, (rows, acts, status) in DEV.items():
    im, boxes = device(rows, acts, status); dst = os.path.join(W, 'player', key + '.png'); im.save(dst)
    OUT['device'][key] = {'rows': rows, 'actions': [[k_, n_, t_] for k_, n_, t_, _ in acts], 'status': status, 'boxes': boxes}
    run['%s: every row value fits its 770 px cell' % key] = all(b[2] <= 230 + 770 + 1 for k_, b in boxes.items() if k_.startswith('row'))
    if acts:
        last_row = max(b[3] for k_, b in boxes.items() if k_.startswith('row')); run['%s: rows end above the action rule' % key] = last_row < 512 - 16 - 58 * len(acts) - 6
# readings from the same voyage (installed formula and DriveSideStatus)
cap = 0.6665993367039551
lim = lambda l, r_: int(round(180 * (2 / 3 + (1 / 3) * (l + r_) / 2)))
run['67 / 0 / 83 %% and 170 / 150 / 175 m/s from the installed formulas'] = (round(100 * cap) == 67 and round(100 * (cap + (1 - cap) * .5)) == 83 and
                                                                           lim(1, cap) == 170 and lim(1, 0) == 150 and lim(1, cap + (1 - cap) * .5) == 175)
OUT['readings'] = {'capacity': cap, 'damaged': '67%', 'isolatedOrBypass': '0%', 'patched': '83%', 'limits': {'damaged': 170, 'isolated': 150, 'patched': 175}}
TX = [t for v in OUT['images'].values() for t in v['texts'].values()] + [x for v in DEV.values() for row in v[0] for x in row] + [a[1] for v in DEV.values() for a in v[1]]
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练']
run['player images carry no annotation words'] = not any(w_ in t for t in TX for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'takeover.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=int)
json.dump(res, open(os.path.join(W, 'tk-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('TK checks', len(run), 'passed', res['passed'], [k_ for k_, v_ in run.items() if not v_], OUT['fidelity'])
