# ART-UI-11 p1r1 · 启明港船坞读数改正 (Claude, 2026-11-03): the p1 kit (yp_build.py) unchanged; only the arrival readings change. p1 drew
# every shipyard state on the ART-UI-10 A-line save (左推进限功 69%, B line 受损 39%), but in this flow the ship reaches 启明港 straight
# from the interception with the right drive at 0.6666 (Drive336, shown 67%) and no field patch (unpatched -> 「受损」). The run first
# rebuilds every p1 frame byte for byte (UI-10 originals and staging-p1/player), then draws the corrected frame with only these strings
# changed: 左推进机组 -> 右推进机组, 左推进舱装甲 -> 右推进舱装甲, 限功 69% / 受损 39% -> 受损 67%, 左推进已彻修 -> 右推进已彻修. Locker counts,
# balances, rows, buttons and reasons stay; every changed pixel must lie in the box of a changed string. Writes player/yr-*, diff/ maps,
# data/yardflow.json (new names) and data/audit.json. Usage: python yr_build.py <游戏 root> <work dir>
# (p1 header) ART-UI-11 p1 · 启明港船坞流程 (Claude, MAIN338): the ART-UI-10 staging-yardquote kit, copied unchanged except for hot-area output and a
# blank balance, extended by the states the quote set never had a player image for: 改用港供件 in the same save (A 线: 柜 1 / 2, 830 CR),
# 取消报价, a write failure on either part source (reason beside the action, 重试彻修 in place), and the success receipt for each source.
# The three ART-UI-10 originals (yq-own, yq-port, yq-short) are rebuilt only to prove the kit still reproduces them byte for byte (so their
# hot areas are exact); they are reused from staging-yardquote, not shipped again.
# (original header) ART-UI-10 · 船坞报价对照 (Claude): three shipyard quotes - 自备件, 港供件, 余额不足 - drawn with the installed workbench
# controls on the real installed F2 capture (Shipping supply1080 bb6ec164 / supply720 e98f4cce, 补给 page). Undecided prices stay blank.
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
        self.A = base.astype(float); self.s = s; self.boxes = []; self.ink = {}; self.cal = cal; self.buttons = {}; self.txt = {}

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
            yy, xx = np.nonzero(al[..., 0] > 0.5); self.ink[tag] = (X0 + int(xx.min()), Y0 + int(yy.min()), X0 + int(xx.max()), Y0 + int(yy.max())); self.txt[tag] = txt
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
        cv.buttons[cap] = [int(round(x0 * s)), int(round(y0 * s)), int(round(x1 * s)), int(round((y0 + bh) * s))]   # hot areas for the sample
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
    cv.text('余额', 'Medium', 18, C['Secondary'], x0, cy, tag='mid:余额')
    if isinstance(value, str): value_cell(cv, value, True, C['Text'], x1, cy, 'mid:余额=')          # p1: balance after an unpriced repair stays blank
    else: cv.text(money(value), 'Barlow', 26, C['Text'], x1, cy, 'right', tag='mid:余额=')


ERASE = [(50, 434, 312, 538), (352, 120, 1202, 224), (1244, 120, 1872, 230), (1244, 968, 1872, 1028)]
A_MID = [('左推进机组', '限功 69%', C['Loss']), ('左推进舱装甲', '破口', C['Loss']), ('备件柜', '1 / 2', C['Text'])]
OWN_ROWS = [('自备件', '抢修包 ×1　柜内 1 → 0', False, C['Text']), ('港供件', '不需要', False, C['Secondary']), ('工时', '{blank} CR', True, C['Text']),
            ('合计', '{blank} CR', True, C['Text']), ('修后余额', '{blank} CR', True, C['Text'])]
PORT_A_ROWS = [('自备件', '不用', False, C['Secondary']), ('港供件', '{blank} CR', True, C['Text']), ('工时', '{blank} CR', True, C['Text']),
               ('合计', '{blank} CR', True, C['Text']), ('修后余额', '{blank} CR', True, C['Text'])]
FAIL = '彻修未保存，余额、备件和船况未变。'
STATES = {
    # ---- ART-UI-10 staging-yardquote originals: rebuilt only to prove byte equality (their hot areas come from this run), reused by path
    'yq-own': {'reuse': True, 'mid': A_MID, 'balance': 830, 'title': '彻修报价', 'rows': OWN_ROWS,
               'buttons': [('确认彻修', 'primary'), ('改用港供件', 'action'), ('取消报价', 'action')], 'reason': None},
    'yq-port': {'reuse': True, 'mid': [('左推进机组', '受损 39%', C['Loss']), ('左推进舱装甲', '破口', C['Loss']), ('备件柜', '0 / 2', C['Text'])], 'balance': 2983, 'title': '彻修报价',
                'rows': [('自备件', '柜内无件', False, C['Secondary']), ('港供件', '{blank} CR', True, C['Text']), ('工时', '{blank} CR', True, C['Text']),
                         ('合计', '{blank} CR', True, C['Text']), ('修后余额', '{blank} CR', True, C['Text'])],
                'buttons': [('确认彻修', 'primary'), ('取消报价', 'action')], 'reason': None},
    'yq-short': {'reuse': True, 'mid': A_MID, 'balance': 0, 'title': '彻修报价',
                 'rows': [('自备件', '抢修包 ×1　柜内 1 → 0', False, C['Text']), ('港供件', '不需要', False, C['Secondary']), ('工时', '{blank} CR', True, C['Text']),
                          ('合计', '{blank} CR', True, C['Text']), ('修后余额', '−{blank} CR', True, C['Loss'])],
                 'buttons': [('确认彻修', 'disabled'), ('返回委托', 'action'), ('取消报价', 'action')], 'reason': '余额不足，还缺 {blank} CR。'},
    # ---- p1: the states the quote set never had a player image for (A 线 = the yq-own save: 柜 1 / 2, 830 CR, 左推进限功 69%)
    'yd-port': {'mid': A_MID, 'balance': 830, 'title': '彻修报价', 'rows': PORT_A_ROWS,
                'buttons': [('确认彻修', 'primary'), ('改用自备件', 'action'), ('取消报价', 'action')], 'reason': None},
    'yd-cancel': {'mid': A_MID, 'balance': 830, 'title': '左推进机组', 'rows': [('出力', '限功 69%', False, C['Loss']), ('装甲破口', '待修', False, C['Loss'])],
                  'buttons': [('查看报价', 'primary')], 'reason': None},
    'yd-fail-own': {'mid': A_MID, 'balance': 830, 'title': '彻修报价', 'rows': OWN_ROWS,
                    'buttons': [('重试彻修', 'primary'), ('改用港供件', 'action'), ('取消报价', 'action')], 'reason': FAIL},
    'yd-fail-port': {'mid': A_MID, 'balance': 830, 'title': '彻修报价', 'rows': PORT_A_ROWS,
                     'buttons': [('重试彻修', 'primary'), ('改用自备件', 'action'), ('取消报价', 'action')], 'reason': FAIL},
    'yd-done-own': {'mid': [('左推进机组', '正常', C['Text']), ('左推进舱装甲', '完好', C['Text']), ('备件柜', '0 / 2', C['Text'])], 'balance': '{blank} CR', 'title': '左推进已彻修',
                    'rows': [('用件', '抢修包 ×1　柜内 1 → 0', False, C['Text']), ('工时', '{blank} CR', True, C['Text']), ('扣款', '−{blank} CR', True, C['Text'])],
                    'after': '已记入账本。', 'buttons': [], 'reason': None},
    'yd-done-port': {'mid': [('左推进机组', '正常', C['Text']), ('左推进舱装甲', '完好', C['Text']), ('备件柜', '1 / 2', C['Text'])], 'balance': '{blank} CR', 'title': '左推进已彻修',
                     'rows': [('港供件', '{blank} CR', True, C['Text']), ('工时', '{blank} CR', True, C['Text']), ('扣款', '−{blank} CR', True, C['Text'])],
                     'after': '已记入账本。', 'buttons': [], 'reason': None}}
YQ = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-10-damaged-return-v1', 'staging-yardquote', 'player')
P1 = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-11-emergency-return-v1', 'staging-p1', 'player')
# ---------------------------------------------------------------- p1r1: the arrival readings of this flow (only these strings change)
FIX = {'左推进机组': '右推进机组', '左推进舱装甲': '右推进舱装甲', '限功 69%': '受损 67%', '受损 39%': '受损 67%', '左推进已彻修': '右推进已彻修'}
used = set()
def fx(t):
    if t in FIX: used.add(t); return FIX[t]
    return t
def fixed(st):
    n = dict(st); n['mid'] = [(fx(a), fx(b), c) for a, b, c in st['mid']]; n['title'] = fx(st['title'])
    n['rows'] = [(fx(a), fx(b), nm, c) for a, b, nm, c in st['rows']]; n.pop('reuse', None); return n
NAME = {'yq-own': 'yr-own', 'yq-port': 'yr-nokit', 'yq-short': 'yr-short', 'yd-port': 'yr-port', 'yd-cancel': 'yr-cancel', 'yd-fail-own': 'yr-fail-own',
        'yd-fail-port': 'yr-fail-port', 'yd-done-own': 'yr-done-own', 'yd-done-port': 'yr-done-port'}
NEW = {NAME[k]: fixed(v) for k, v in STATES.items()}
TRUTH = {'side': '右', 'output': '受损 67%', 'source': 'Drive336 right capacity 0.6665993367039551 -> %.0f = 67; no field patch before 启明港 -> 受损'}
# ---------------------------------------------------------------- MAIN339 E339-01: the flow frames (player/), on the corrected readings
# A quote with any required price missing cannot be confirmed: 确认彻修 is drawn disabled with the reason beside it (yard-fields item 4,
# E325); 改用另一种件 and 取消报价 stay. The success line needs a complete quote, so it runs on test values (工时 120 CR, 港供件 260 CR) that
# are named as test values in the file names (yt-*), the map and the sample chrome - never inside the player image.
MID_R = [('右推进机组', '受损 67%', C['Loss']), ('右推进舱装甲', '破口', C['Loss']), ('备件柜', '1 / 2', C['Text'])]
DONE_MID = lambda k: [('右推进机组', '正常', C['Text']), ('右推进舱装甲', '完好', C['Text']), ('备件柜', k, C['Text'])]
HOLD_OWN, HOLD_PORT = '工时还没有报价，暂不能彻修。', '港供件和工时还没有报价，暂不能彻修。'
TEST = {'balance': 830, 'labour': 120, 'portPart': 260}
YT_OWN = [('自备件', '抢修包 ×1　柜内 1 → 0', False, C['Text']), ('港供件', '不需要', False, C['Secondary']), ('工时', '120 CR', True, C['Text']),
          ('合计', '120 CR', True, C['Text']), ('修后余额', '710 CR', True, C['Text'])]
YT_PORT = [('自备件', '不用', False, C['Secondary']), ('港供件', '260 CR', True, C['Text']), ('工时', '120 CR', True, C['Text']),
           ('合计', '380 CR', True, C['Text']), ('修后余额', '450 CR', True, C['Text'])]
FLOW = {
    'yh-own': {'mid': MID_R, 'balance': 830, 'title': '彻修报价', 'rows': OWN_ROWS, 'reason': HOLD_OWN,
               'buttons': [('确认彻修', 'disabled'), ('改用港供件', 'action'), ('取消报价', 'action')]},
    'yh-port': {'mid': MID_R, 'balance': 830, 'title': '彻修报价', 'rows': PORT_A_ROWS, 'reason': HOLD_PORT,
                'buttons': [('确认彻修', 'disabled'), ('改用自备件', 'action'), ('取消报价', 'action')]},
    'yt-own': {'mid': MID_R, 'balance': 830, 'title': '彻修报价', 'rows': YT_OWN, 'reason': None,
               'buttons': [('确认彻修', 'primary'), ('改用港供件', 'action'), ('取消报价', 'action')]},
    'yt-port': {'mid': MID_R, 'balance': 830, 'title': '彻修报价', 'rows': YT_PORT, 'reason': None,
                'buttons': [('确认彻修', 'primary'), ('改用自备件', 'action'), ('取消报价', 'action')]},
    'yt-fail-own': {'mid': MID_R, 'balance': 830, 'title': '彻修报价', 'rows': YT_OWN, 'reason': FAIL,
                    'buttons': [('重试彻修', 'primary'), ('改用港供件', 'action'), ('取消报价', 'action')]},
    'yt-fail-port': {'mid': MID_R, 'balance': 830, 'title': '彻修报价', 'rows': YT_PORT, 'reason': FAIL,
                     'buttons': [('重试彻修', 'primary'), ('改用自备件', 'action'), ('取消报价', 'action')]},
    'yt-done-own': {'mid': DONE_MID('0 / 2'), 'balance': 710, 'title': '右推进已彻修', 'after': '已记入账本。', 'buttons': [], 'reason': None,
                    'rows': [('用件', '抢修包 ×1　柜内 1 → 0', False, C['Text']), ('工时', '120 CR', True, C['Text']), ('扣款', '−120 CR', True, C['Text'])]},
    'yt-done-port': {'mid': DONE_MID('1 / 2'), 'balance': 450, 'title': '右推进已彻修', 'after': '已记入账本。', 'buttons': [], 'reason': None,
                     'rows': [('港供件', '260 CR', True, C['Text']), ('工时', '120 CR', True, C['Text']), ('扣款', '−380 CR', True, C['Text'])]}}
# MAIN339 r1: the cancel page of the unrepaired ship joins the flow frames, and every flow frame before the repair carries the installed 限速
# tab badge (CargoBadge: the right drive is limited to 170 < 180); the two receipts after the repair do not (capacity back to 1).
FLOW['yh-cancel'] = dict(NEW['yr-cancel'])
LIMITED = {k_ for k_ in FLOW if not k_.startswith('yt-done')}
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wb_badge.py'), encoding='utf-8').read())
for d_ in ('player', 'correction', 'diff', 'data', os.path.join('rebuild-check')): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'yr_build.py', 'bases': {r: {'path': p, 'sha256': sha(p)} for r, p in BASES.items()}, 'validation': {}, 'images': {}, 'states': {}, 'hot': {},
       'renamed': NAME, 'fix': FIX, 'truth': TRUTH}
AUD = {'truth': TRUTH, 'frames': []}
run = {}


def draw(st, base, s, cal):
    cv = Canvas(base, s, cal)
    for b in ERASE: cv.erase(*b)
    nav(cv, ['补给    6', '船坞    7', '委托加工'], '船坞    7')
    stack(cv, 'mid', [('line', '船坞', 30, C['Text'])] + [('row', a, b, False, c) for a, b, c in st['mid']])
    balance_row(cv, st['balance'])
    right = [('line', st['title'], 30, C['Text'])] + [('row', a, b, n, c) for a, b, n, c in st['rows']]
    if st.get('after'): right.append(('line', st['after'], 17, C['Secondary']))
    stack(cv, 'right', right)
    if st['buttons'] or st['reason']: actions(cv, 'right', st['buttons'], st['reason'])
    return cv


def reading(st):
    m = {a: b for a, b, _ in st['mid']}; side = [a for a in m if a.endswith('推进机组')][0]
    return {'side': side[0], 'output': m[side], 'armour': [m[a] for a in m if a.endswith('推进舱装甲')][0], 'kits': m['备件柜'], 'title': st['title'],
            'rows': [(a, b) for a, b, _, _ in st['rows']], 'balance': st['balance']}


for r, path in BASES.items():
    base = np.asarray(Image.open(path).convert('RGB')); s = base.shape[0] / 1080.0
    # -------- validation: rebuild the captured 补给 page with the same engine and compare glyph boxes (unchanged from yq_build / yp_build)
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
    # -------- every p1 state: rebuild the shipped frame byte for byte, then draw the corrected one and diff the two
    for key, st in STATES.items():
        nk = NAME[key]; nst = NEW[nk]
        old = draw(st, base, s, cal); oname = '%s-%s.png' % (key, r); odst = os.path.join(W, 'rebuild-check', oname); old.save(odst)
        shipped = os.path.join(YQ if st.get('reuse') else P1, oname)
        run['%s %s: p1 frame rebuilt byte for byte (%s)' % (key, r, 'UI-10 original' if st.get('reuse') else 'staging-p1/player')] = sha(odst) == sha(shipped)
        new = draw(nst, base, s, cal); name = '%s-%s.png' % (nk, r); dst = os.path.join(W, 'correction', name); new.save(dst)
        A0 = np.asarray(Image.open(odst).convert('RGB')).astype(int); A1 = np.asarray(Image.open(dst).convert('RGB')).astype(int)
        changed = np.abs(A1 - A0).max(axis=2) > 0
        # tags carry the row label ('mid:左推进机组='), so key the old frame's strings by the corrected label: a row is then the same tag in
        # both frames and an unchanged value (破口, 1 / 2) is not a changed string - its pixels must not move
        def nt(t):
            for a_, b_ in FIX.items(): t = t.replace(a_, b_)
            return t
        otxt = {nt(t): v_ for t, v_ in old.txt.items()}; oink = {nt(t): v_ for t, v_ in old.ink.items()}
        tags = sorted(set(otxt) | set(new.txt)); ctag = [t for t in tags if otxt.get(t) != new.txt.get(t) or oink.get(t) != new.ink.get(t)]
        allowed = np.zeros(changed.shape, bool); boxes = []
        for t in ctag:
            for ink_, isnew in ((oink, False), (new.ink, True)):
                if t in ink_:
                    X0, Y0, X1, Y1 = ink_[t]; allowed[Y0 - 3:Y1 + 4, X0 - 3:X1 + 4] = True; boxes.append((t, isnew, [X0, Y0, X1, Y1]))
        outside = int((changed & ~allowed).sum())
        run['%s %s: every changed pixel lies in the box of a changed string' % (nk, r)] = outside == 0
        run['%s %s: the correction changes the frame' % (nk, r)] = bool(changed.any())
        run['%s %s: buttons and hot areas unchanged' % (nk, r)] = old.buttons == new.buttons
        ro, rn = reading(st), reading(nst)
        run['%s %s: locker, balance, armour and rows other than the output keep their p1 values' % (nk, r)] = (
            ro['kits'] == rn['kits'] and ro['balance'] == rn['balance'] and ro['armour'] == rn['armour'] and st['buttons'] == nst['buttons'] and st['reason'] == nst['reason']
            and [a for a, _ in ro['rows']] == [fx(a) for a, _ in rn['rows']] or False)
        run['%s %s: reads the arrival truth (side 右, output 受损 67%% or repaired)' % (nk, r)] = rn['side'] == '右' and rn['output'] in ('受损 67%', '正常')
        # diff map: the corrected frame at 40 %, changed pixels magenta, each changed string boxed
        dm = (A1 * 0.4).astype(np.uint8); dm[changed] = (255, 60, 200); im = Image.fromarray(dm); dd = ImageDraw.Draw(im)
        for t, isnew, (X0, Y0, X1, Y1) in boxes: dd.rectangle((X0 - 4, Y0 - 4, X1 + 4, Y1 + 4), outline=(94, 211, 197) if isnew else (255, 181, 71), width=2 if r == '1080' else 1)
        im.save(os.path.join(W, 'diff', '%s-diff-%s.png' % (nk, r)))
        ys, xs = np.nonzero(changed)
        OUT['images'][name] = {'state': nk, 'from': oname, 'fromPath': os.path.relpath(shipped, ROOT).replace('\\', '/'), 'size': r, 'changedPx': int(changed.sum()),
                               'changedBox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], 'changedOutsideStrings': outside,
                               'changedStrings': [{'tag': t, 'before': otxt.get(t), 'after': new.txt.get(t)} for t in ctag], 'ink': {k_: list(map(int, b)) for k_, b in new.ink.items()}}
        OUT['hot'].setdefault(r, {})[nk] = dict(new.buttons)
        if r == '1080': AUD['frames'].append({'p1': key, 'p1Path': OUT['images'][name]['fromPath'], 'p1r1': nk, 'before': ro, 'after': rn,
                                              'changed': [(otxt.get(t), new.txt.get(t)) for t in ctag]})
    # -------- E339-01 flow frames: same engine, corrected readings; checked against the corrected quote frame they replace
    for fk, st in FLOW.items():
        cv = draw(st, base, s, cal)
        if fk in LIMITED: badge(cv)
        run['%s %s: 限速 badge exactly while the drive is limited' % (fk, r)] = ('badge' in cv.ink) == (fk in LIMITED)
        name = '%s-%s.png' % (fk, r); dst = os.path.join(W, 'player', name); cv.save(dst)
        img = np.asarray(Image.open(dst).convert('RGB')).astype(int); changed = np.abs(img - base.astype(int)).max(axis=2) > 0
        allowed = np.zeros(changed.shape, bool)
        for X0, Y0, X1, Y1 in cv.boxes: allowed[Y0:Y1, X0:X1] = True
        for t, (X0, Y0, X1, Y1) in cv.ink.items(): allowed[Y0 - 3:Y1 + 4, X0 - 3:X1 + 4] = True
        run['%s %s: only the edited controls differ from the capture' % (fk, r)] = int((changed & ~allowed).sum()) == 0
        x_lo, x_hi = int(round(col_x('right')[0] * s)) - 2, int(round(col_x('right')[1] * s)) + 2
        run['%s %s: every right-column text stays in the column' % (fk, r)] = all(x_lo <= b[0] and b[2] <= x_hi for t, b in cv.ink.items() if t.startswith(('right', 'btn', 'reason')))
        prices = [b for a, b, n, _ in st['rows'] if n]
        if fk == 'yh-cancel':
            run['%s %s: cancel page: one primary 查看报价, no price' % (fk, r)] = st['buttons'] == [('查看报价', 'primary')] and not prices
        elif fk.startswith('yh-'):
            run['%s %s: a missing price -> 确认彻修 disabled, reason beside it, source switch and cancel stay' % (fk, r)] = (
                any('{blank}' in p for p in prices) and st['buttons'][0] == ('确认彻修', 'disabled') and bool(st['reason']) and
                [c for c, k_ in st['buttons'][1:]] in (['改用港供件', '取消报价'], ['改用自备件', '取消报价']) and not any(k_ == 'primary' for _, k_ in st['buttons']))
        else:
            run['%s %s: test quote is complete (no blank amount)' % (fk, r)] = not any('{blank}' in p for p in prices) and not isinstance(st['balance'], str)
        OUT['hot'].setdefault(r, {})[fk] = dict(cv.buttons)
        OUT['images'][name] = {'state': fk, 'size': r, 'flow': True, 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}}
    OUT['states'] = {k_: {'title': v_['title'], 'mid': [(a, b) for a, b, _ in v_['mid']], 'balance': v_['balance'], 'rows': [(a, b) for a, b, _, _ in v_['rows']],
                          'after': v_.get('after'), 'buttons': v_['buttons'], 'reason': v_['reason']} for k_, v_ in list(NEW.items()) + list(FLOW.items())}
    OUT['test'] = TEST
    # the test arithmetic the frames show: 830 - 120 = 710 (自备件), 830 - (260 + 120) = 450 (港供件)
    run['test arithmetic (%s)' % r] = TEST['balance'] - TEST['labour'] == 710 and TEST['balance'] - TEST['labour'] - TEST['portPart'] == 450
run['every mapped string was used'] = used == set(FIX)
for k_ in list(NEW) + list(FLOW):
    a, b = OUT['images']['%s-720.png' % k_]['ink'], OUT['images']['%s-1080.png' % k_]['ink']
    run['%s: 720p and 1080p draw the same controls' % k_] = sorted(a) == sorted(b)
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '左推进', '测试']
SHOWN = [t for st_ in list(NEW.values()) + list(FLOW.values()) for t in [st_['title'], st_.get('after') or '', st_['reason'] or ''] + [a for a, *_ in st_['rows']] + [b for _, b, *_ in st_['rows']] +
         [c for c, _ in st_['buttons']] + [a for a, *_ in st_['mid']] + [b for _, b, *_ in st_['mid']]]
run['player images carry no annotation words and no left-side reading'] = not any(w in t for t in SHOWN for w in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'yardflow.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=int)
json.dump(AUD, open(os.path.join(W, 'data', 'audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=int)
json.dump(res, open(os.path.join(W, 'yr-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('YR checks', len(run), 'passed', res['passed'], [k_ for k_, v_ in run.items() if not v_])
