# ART-UI-10 · 船坞报价对照 (Claude): three shipyard quotes - 自备件, 港供件, 余额不足 - drawn with the installed workbench controls on the real
# installed F2 capture (Shipping supply1080 bb6ec164 / supply720 e98f4cce, 补给 page). Undecided prices stay blank (an underline before CR).
#   controls  WayfarerWorkbench298.inl / WayfarerClientHUD.cpp / WayfarerWorkbenchColors.h, as installed:
#             Line(Box, text, size) = Style(size) in Text, padding 0 / 4; Style(n) = HarmonyOS Sans, Bold >= 26, Medium >= 18, else Regular
#             Row298 / DataRow = label Style(18) Secondary + value Style(22) or BarlowSemiCondensed-SemiBold 26 (money), padding 0 / 7, centred
#             BenchButton = Style(19), padding 14 / 9; primary amber ffb547 + ink 231705; action fill 142024 (alpha .9) + 1 px 4e6c72;
#             disabled fill 131c1f + 1 px 2c3a3f + ink 56686c; F2 list rows padding 0 / 3, selected = 252622 + 4 px amber bar, ink Text
#             (others Secondary); list caption "名称    n"; column panels 22 px padding; actions stacked from the column bottom, padding 0 / 4.
#   geometry  1080p panels from the capture (left 33-325, mid 336-1216, right 1228-1888, 101-1048); 720p = 2/3 (measured: the capture's titles
#             and button sit at 2/3 of 1080 within 1 px). Slate units -> px: 96 / 72 x height / 1080.
#   check     the real 补给 page is first rebuilt with the same engine on the erased capture and compared glyph box by glyph box; outside the
#             edited boxes every pixel equals the capture.
# Usage: python yq_build.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]
EV = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'ShippingAcceptance')
BASES = {'1080': os.path.join(EV, '20261103-160117-playable273-supply1080-bb6ec164', 'supply-counter.png'),
         '720': os.path.join(EV, '20261103-160753-playable273-supply720-e98f4cce', 'supply-counter.png')}
HOS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
BARLOW = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Content', 'Slate', 'Wayfarer298', 'BarlowSemiCondensed-SemiBold.ttf')
HEX = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
C = {'Text': HEX('e9efed'), 'Secondary': HEX('a7b6b8'), 'Muted': HEX('6f8387'), 'Amber': HEX('ffb547'), 'OnAmber': HEX('231705'), 'Good': HEX('5fd3c3'),
     'Loss': HEX('ff8a72'), 'Disabled': HEX('56686c'), 'ActionFill': HEX('142024'), 'ActionEdge': HEX('4e6c72'), 'OffFill': HEX('131c1f'), 'OffEdge': HEX('2c3a3f'),
     'Chosen': HEX('252622')}
PANEL = {'left': (33, 325), 'mid': (336, 1216), 'right': (1228, 1888)}; TOP, BOTTOM, PAD = 101, 1048, 22
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
_fonts = {}


def font(face, slate, s):
    key = (face, slate, s)
    if key not in _fonts:
        px = slate * 96.0 / 72.0 * s
        path = BARLOW if face == 'Barlow' else HOS % face
        _fonts[key] = ImageFont.truetype(path, max(6, int(round(px))))
    return _fonts[key]


def style(n): return 'Bold' if n >= 26 else 'Medium' if n >= 18 else 'Regular'


def line_h(f):
    a, d = f.getmetrics(); return a + d


class Canvas:
    def __init__(self, base, s, cal):
        self.A = base.astype(float); self.s = s; self.boxes = []; self.ink = {}; self.cal = cal

    def erase(self, x0, y0, x1, y1):
        """vertical interpolation between the rows just above and below the box (1080 units)"""
        s = self.s; X0, Y0, X1, Y1 = int(math.floor(x0 * s)), int(math.floor(y0 * s)), int(math.ceil(x1 * s)), int(math.ceil(y1 * s))
        top, bot = self.A[Y0 - 1, X0:X1].copy(), self.A[Y1, X0:X1].copy(); t = ((np.arange(Y0, Y1) - (Y0 - 1)) / (Y1 - Y0 + 1))[:, None, None]
        self.A[Y0:Y1, X0:X1] = top[None] * (1 - t) + bot[None] * t; self.boxes.append((X0, Y0, X1, Y1))

    def rect(self, x0, y0, x1, y1, fill, alpha=1.0, edge=None):
        s = self.s; X0, Y0, X1, Y1 = [int(round(v * s)) for v in (x0, y0, x1, y1)]; self.boxes.append((X0, Y0, max(X1, X0 + 1), max(Y1, Y0 + 1)))
        self.A[Y0:Y1, X0:X1] = self.A[Y0:Y1, X0:X1] * (1 - alpha) + np.array(fill, float) * alpha
        if edge is not None:
            e = np.array(edge, float); self.A[Y0, X0:X1] = e; self.A[Y1 - 1, X0:X1] = e; self.A[Y0:Y1, X0] = e; self.A[Y0:Y1, X1 - 1] = e

    def text(self, txt, face, slate, color, x, cy, align='left', tag=None):
        """draw txt with its line box vertically centred on cy (1080 units); x = left or right edge; returns the advance in 1080 units"""
        s = self.s; f = font(face, slate, s); a, d = f.getmetrics(); w = f.getlength(txt)
        X = x * s - (w if align == 'right' else 0); Y = cy * s - (a + d) / 2.0
        X0, Y0 = int(math.floor(X)), int(math.floor(Y)); im = Image.new('L', (int(w) + 8, a + d + 8), 0)
        ImageDraw.Draw(im).text((X - X0 + 2, Y - Y0 + 2), txt, font=f, fill=255)
        al = np.asarray(im, float)[..., None] / 255.0; h_, w_ = al.shape[:2]; X0 -= 2; Y0 -= 2
        self.A[Y0:Y0 + h_, X0:X0 + w_] = self.A[Y0:Y0 + h_, X0:X0 + w_] * (1 - al) + np.array(color, float) * al
        if tag:
            yy, xx = np.nonzero(al[..., 0] > 0.5); self.ink[tag] = (X0 + int(xx.min()), Y0 + int(yy.min()), X0 + int(xx.max()), Y0 + int(yy.max()))
        return w / s

    def save(self, path): Image.fromarray(np.clip(np.round(self.A), 0, 255).astype(np.uint8)).save(path)


# ---------------------------------------------------------------- the installed column layout (1080 units)
def col_x(col): x0, x1 = PANEL[col]; return x0 + PAD, x1 - PAD


def stack(cv, col, items):
    """top-down column content: ('line', text, size, color) / ('row', label, value, numeric, color); returns the next free y.
    cal['dy'] = the capture's offset of the column titles against the plain Slate line-box model (px, measured per resolution)"""
    x0, x1 = col_x(col); s = cv.s; y = TOP + PAD + cv.cal['dy'] / s
    for it in items:
        if it[0] == 'line':
            _, txt, size, color = it; f = font(style(size), size, s); h = line_h(f) / s
            cv.text(txt, style(size), size, color, x0, y + 4 + h / 2, tag='%s:%s' % (col, txt)); y += h + 8
        else:
            _, label, value, numeric, color = it; fl = font('Medium', 18, s); fv = font('Barlow', 26, s) if numeric else font('Medium', 22, s)
            h = max(line_h(fl), line_h(fv)) / s; cy = y + 7 + h / 2
            cv.text(label, 'Medium', 18, C['Secondary'], x0, cy, tag='%s:%s' % (col, label))
            if value is not None: value_cell(cv, value, numeric, color, x1, cy, '%s:%s=' % (col, label))
            y += h + 14
    return y


def value_cell(cv, value, numeric, color, x1, cy, tag):
    """a value right-aligned at x1; '{blank}' stands for an undecided amount: an underline the width of four digits before ' CR'"""
    if '{blank}' not in value:
        cv.text(value, 'Barlow' if numeric else 'Medium', 26 if numeric else 22, color, x1, cy, 'right', tag=tag); return
    head, tail = value.split('{blank}'); face, size = ('Barlow', 26) if numeric else ('Medium', 22)
    x = x1 - cv.text(tail, face, size, color, x1, cy, 'right', tag=tag + 'tail')
    gap = font(face, size, cv.s).getlength('0000') / cv.s; ux1, ux0 = x - 4, x - 4 - gap
    f = font(face, size, cv.s); a, _ = f.getmetrics(); base = cy - line_h(f) / cv.s / 2 + a / cv.s
    cv.rect(ux0, base - 1.5, ux1, base + 0.5, color if color != C['Text'] else C['Muted'])
    if head: cv.text(head, face, size, color, ux0 - 4, cy, 'right', tag=tag + 'head')


def actions(cv, col, buttons, reason=None):
    """installed BenchActions: stacked up from the column bottom; ('caption', kind) kind in primary / action / disabled"""
    x0, x1 = col_x(col); s = cv.s; bh = cv.cal['buttonH'] / s; y = cv.cal['buttonBottom'] / s + 4    # height and bottom measured on the capture
    for cap, kind in reversed(buttons):
        y0 = y - 4 - bh
        if kind == 'primary': cv.rect(x0, y0, x1, y0 + bh, C['Amber']); ink = C['OnAmber']
        elif kind == 'disabled': cv.rect(x0, y0, x1, y0 + bh, C['OffFill'], edge=C['OffEdge']); ink = C['Disabled']
        else: cv.rect(x0, y0, x1, y0 + bh, C['ActionFill'], alpha=0.9, edge=C['ActionEdge']); ink = C['Text']
        cv.text(cap, 'Medium', 19, ink, x0 + 14, y0 + bh / 2, tag='btn:' + cap); y = y0 - 4
    if reason:                                                                 # one Line just above the actions, beside the blocked one
        fr = font('Regular', 17, s); h = line_h(fr) / s; parts = reason.split('{blank}'); cy = y - 4 - h / 2; x = x0
        for i, p in enumerate(parts):
            x += cv.text(p, 'Regular', 17, C['Text'], x, cy, tag='reason:%d' % i)
            if i < len(parts) - 1:
                gap = fr.getlength('000') / s; a, _ = fr.getmetrics(); base = cy - line_h(fr) / s / 2 + a / s
                cv.rect(x + 3, base - 1.2, x + 3 + gap, base + 0.4, C['Muted']); x += gap + 6


def nav(cv, items, selected):
    """installed F2 list rows from 补给 down (the rows above stay as captured): caption '名称    n', padding 0 / 3"""
    s = cv.s; x0, x1 = col_x('left'); bh = cv.cal['navH'] / s; y = cv.cal['navTop'] / s             # the captured selected 补给 row
    for cap in items:
        if cap == selected:
            cv.rect(x0 - 1, y, x1 + 1, y + bh, C['Chosen']); cv.rect(x0 - 1, y, x0 + 3, y + bh, C['Amber']); ink = C['Text']
        else: ink = C['Secondary']
        cv.text(cap, 'Medium', 19, ink, x0 + 13, y + bh / 2, tag='nav:' + cap.split()[0]); y += bh + 6


def money(v): return '%d CR' % v


def balance_row(cv, value):
    """the installed mid-column 余额 row at the column bottom (trade page)"""
    x0, x1 = col_x('mid'); s = cv.s; h = max(line_h(font('Medium', 18, s)), line_h(font('Barlow', 26, s))) / s; cy = BOTTOM - PAD - 7 - h / 2
    cv.text('余额', 'Medium', 18, C['Secondary'], x0, cy, tag='mid:余额'); cv.text(money(value), 'Barlow', 26, C['Text'], x1, cy, 'right', tag='mid:余额=')


ERASE = [(50, 434, 312, 538), (352, 120, 1202, 224), (1244, 120, 1872, 230), (1244, 968, 1872, 1028)]
STATES = {
    'own': {'name': '自备件', 'balance': 830, 'damage': '限功 69%', 'kits': '1 / 2',
            'rows': [('自备件', '抢修包 ×1　柜内 1 → 0', False, C['Text']), ('港供件', '不需要', False, C['Secondary']), ('工时', '{blank} CR', True, C['Text']),
                     ('合计', '{blank} CR', True, C['Text']), ('修后余额', '{blank} CR', True, C['Text'])],
            'buttons': [('确认彻修', 'primary'), ('改用港供件', 'action'), ('取消报价', 'action')], 'reason': None},
    'port': {'name': '港供件', 'balance': 2983, 'damage': '受损 39%', 'kits': '0 / 2',
             'rows': [('自备件', '柜内无件', False, C['Secondary']), ('港供件', '{blank} CR', True, C['Text']), ('工时', '{blank} CR', True, C['Text']),
                      ('合计', '{blank} CR', True, C['Text']), ('修后余额', '{blank} CR', True, C['Text'])],
             'buttons': [('确认彻修', 'primary'), ('取消报价', 'action')], 'reason': None},
    'short': {'name': '余额不足', 'balance': 0, 'damage': '限功 69%', 'kits': '1 / 2',
              'rows': [('自备件', '抢修包 ×1　柜内 1 → 0', False, C['Text']), ('港供件', '不需要', False, C['Secondary']), ('工时', '{blank} CR', True, C['Text']),
                       ('合计', '{blank} CR', True, C['Text']), ('修后余额', '−{blank} CR', True, C['Loss'])],
              'buttons': [('确认彻修', 'disabled'), ('返回委托', 'action'), ('取消报价', 'action')], 'reason': '余额不足，还缺 {blank} CR。'}}
os.makedirs(os.path.join(W, 'player'), exist_ok=True); os.makedirs(os.path.join(W, 'data'), exist_ok=True)
OUT = {'generator': 'yq_build.py', 'bases': {r: {'path': p, 'sha256': sha(p)} for r, p in BASES.items()}, 'validation': {}, 'images': {}, 'states': {}}
run = {}
for r, path in BASES.items():
    base = np.asarray(Image.open(path).convert('RGB')); s = base.shape[0] / 1080.0
    # -------- validation: rebuild the captured 补给 page with the same engine and compare glyph boxes
    bright = base.astype(float).mean(axis=2) > 150
    def cap_ink(x0, y0, x1, y1):
        X0, Y0, X1, Y1 = [int(round(v * s)) for v in (x0, y0, x1, y1)]; yy, xx = np.nonzero(bright[Y0:Y1, X0:X1]); return (X0 + xx.min(), Y0 + yy.min(), X0 + xx.max(), Y0 + yy.max())
    ref = {'mid:随船备件': cap_ink(340, 110, 900, 180), 'mid:备件柜': cap_ink(340, 185, 700, 225), 'mid:备件柜=': cap_ink(900, 180, 1210, 228),
           'right:抢修包': cap_ink(1235, 110, 1600, 180), 'right:单价': cap_ink(1235, 185, 1500, 230), 'right:单价=': cap_ink(1600, 180, 1880, 232),
           'nav:补给': cap_ink(60, 445, 200, 484), 'nav:委托加工': cap_ink(60, 495, 320, 545)}
    def amber_mask(A):
        A = np.asarray(A, float); return (np.abs(A[..., 0] - 255) < 12) & (np.abs(A[..., 1] - 181) < 14) & (np.abs(A[..., 2] - 71) < 18)
    def amber_box(A):
        yy, xx = np.nonzero(amber_mask(A)[int(900 * s):, int(1200 * s):]); return (int(1200 * s) + xx.min(), int(900 * s) + yy.min(), int(1200 * s) + xx.max(), int(900 * s) + yy.max())
    def dark_ink(A, box):
        x0, y0, x1, y1 = box; m = np.asarray(A, float)[y0 + 2:y1 - 1, x0 + 2:x1 - 1].mean(axis=2) < 110; yy, xx = np.nonzero(m)
        return (x0 + 2 + xx.min(), y0 + 2 + yy.min(), x0 + 2 + xx.max(), y0 + 2 + yy.max())
    # -------- calibration on the capture: the selected list row (its amber accent), the action button, the column-title offset
    bar = amber_mask(base)[int(150 * s):, :int(70 * s)]; yy, _ = np.nonzero(bar); bb = amber_box(base)
    cal = {'navTop': int(150 * s) + int(yy.min()), 'navH': int(yy.max() - yy.min() + 1), 'buttonH': bb[3] - bb[1] + 1, 'buttonBottom': bb[3] + 1, 'dy': 0.0}
    probe = Canvas(base, s, cal); probe.erase(*ERASE[1]); stack(probe, 'mid', [('line', '随船备件', 30, C['Text'])])
    cal['dy'] = float(ref['mid:随船备件'][1] - probe.ink['mid:随船备件'][1]); OUT.setdefault('calibration', {})[r] = cal
    v = Canvas(base, s, cal)
    for b in ERASE: v.erase(*b)
    stack(v, 'mid', [('line', '随船备件', 30, C['Text']), ('row', '备件柜', '1 / 2', False, C['Text'])])
    stack(v, 'right', [('line', '抢修包', 30, C['Text']), ('row', '单价', '98 CR', True, C['Text'])])
    nav(v, ['补给    6', '委托加工'], '补给    6')
    actions(v, 'right', [('购买 1 件', 'primary')])
    ref['button box'] = bb; ref['btn:购买 1 件'] = dark_ink(base, bb)
    got = dict(v.ink); got['button box'] = amber_box(v.A); got['btn:购买 1 件'] = dark_ink(v.A, got['button box'])
    dev = {k_: ([int(g - c) for g, c in zip(got[k_], rb)] if k_ in got else None) for k_, rb in ref.items()}
    OUT['validation'][r] = {'deviationPx': dev, 'maxAbs': max(abs(x) for d in dev.values() if d for x in d)}
    run['rebuild of the captured 补给 page within 2 px (%s)' % r] = OUT['validation'][r]['maxAbs'] <= 2
    print(r, 'validation max deviation', OUT['validation'][r]['maxAbs'], dev)
    # -------- the three quotes
    for key, st in STATES.items():
        cv = Canvas(base, s, cal)
        for b in ERASE: cv.erase(*b)
        nav(cv, ['补给    6', '船坞    7', '委托加工'], '船坞    7')
        stack(cv, 'mid', [('line', '船坞', 30, C['Text']), ('row', '左推进机组', st['damage'], False, C['Loss']), ('row', '左推进舱装甲', '破口', False, C['Loss']),
                          ('row', '备件柜', st['kits'], False, C['Text'])])
        balance_row(cv, st['balance'])
        stack(cv, 'right', [('line', '彻修报价', 30, C['Text'])] + [('row', a, b, n, c) for a, b, n, c in st['rows']])
        actions(cv, 'right', st['buttons'], st['reason'])
        name = 'yq-%s-%s.png' % (key, r); cv.save(os.path.join(W, 'player', name))
        img = np.asarray(Image.open(os.path.join(W, 'player', name)).convert('RGB')).astype(int); changed = np.abs(img - base.astype(int)).max(axis=2) > 0
        allowed = np.zeros(changed.shape, bool)
        for X0, Y0, X1, Y1 in cv.boxes: allowed[Y0:Y1, X0:X1] = True
        for t, (X0, Y0, X1, Y1) in cv.ink.items(): allowed[Y0 - 3:Y1 + 4, X0 - 3:X1 + 4] = True
        bx = int(round(col_x('right')[0] * s)) - 1; allowed[int(780 * s):int(1030 * s), bx:int(round(col_x('right')[1] * s)) + 2] = True                 # action stack
        allowed[int(434 * s):int(600 * s), int(50 * s):int(312 * s)] = True                                                                          # nav rows
        allowed[int(955 * s):int(1030 * s), int(352 * s):int(1202 * s)] = True                                                                      # balance row
        OUT['images'][name] = {'state': key, 'size': r, 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}, 'changedOutsideAllowed': int((changed & ~allowed).sum())}
        run['%s %s: only the edited controls differ from the capture' % (key, r)] = int((changed & ~allowed).sum()) == 0
        x_lo, x_hi = int(round(col_x('right')[0] * s)) - 2, int(round(col_x('right')[1] * s)) + 2
        run['%s %s: every right-column text stays in the column' % (key, r)] = all(x_lo <= b[0] and b[2] <= x_hi for t, b in cv.ink.items() if t.startswith(('right', 'btn', 'reason')))
    OUT['states'] = {k_: {'name': v_['name'], 'balance': v_['balance'], 'rows': [(a, b) for a, b, _, _ in v_['rows']], 'buttons': v_['buttons'], 'reason': v_['reason']} for k_, v_ in STATES.items()}
for k_ in STATES:                                                             # the same controls in the same order at both sizes
    a, b = OUT['images']['yq-%s-720.png' % k_]['ink'], OUT['images']['yq-%s-1080.png' % k_]['ink']
    run['%s: 720p and 1080p draw the same controls' % k_] = sorted(a) == sorted(b)
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO']
SHOWN = [t for st_ in STATES.values() for t in [a for a, *_ in st_['rows']] + [b for _, b, *_ in st_['rows']] + [c for c, _ in st_['buttons']] + [st_['reason'] or '']]
run['player images carry no annotation words'] = not any(w in t for t in SHOWN for w in BANNED)
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'yardquote.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=int)
json.dump(res, open(os.path.join(W, 'yq-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('YQ checks', len(run), 'passed', res['passed'], [k_ for k_, v_ in run.items() if not v_])
