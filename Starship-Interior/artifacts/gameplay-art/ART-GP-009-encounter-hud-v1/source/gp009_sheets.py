# ART-GP-009-P1: CPU-composited design sheets over real Shipping screenshots (read only).
# Draws the kit exactly as layout.json describes (nine-slice, tint, rotation, placement rules from gp009_place.py)
# on top of existing in-game HUD captures. Every sheet carries a caption: CPU 合成设计图，不是实机验收.
# Usage: python gp009_sheets.py <kit dir with layout.json / textures / reused-assets.json> <spec json>
#        <游戏 root> <out previews dir> <out reports dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gp009_place as PL

EVID = 'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/'
SHOTS = {
    'crew-00': EVID + '20261028-162552-65e2dae7/crew-00.png',
    'player-00': EVID + '20261028-162552-65e2dae7/player-00.png',
    'player-03': EVID + '20261028-162552-65e2dae7/player-03.png',
    'player-04': EVID + '20261028-162552-65e2dae7/player-04.png',
    'stellar-11-00': EVID + '20261027-142454-49799b52/stellar-11-00.png',
    'stellar-11-01': EVID + '20261027-142454-49799b52/stellar-11-01.png',
    'stellar-11-02': EVID + '20261027-142454-49799b52/stellar-11-02.png',
    'stellar-11-04': EVID + '20261027-142454-49799b52/stellar-11-04.png',
    'stellar-11-06': EVID + '20261027-142454-49799b52/stellar-11-06.png',
}
CAPTION = 'CPU 合成设计图（非实机验收）'


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Kit:
    def __init__(self, kit, spec, root):
        self.kit, self.root = kit, root
        self.layout = json.load(open(os.path.join(kit, 'layout.json'), encoding='utf-8'))
        self.spec = spec
        self.reused = {a['key']: a for a in json.load(open(os.path.join(kit, 'reused-assets.json'), encoding='utf-8'))['assets']}
        self.tok = {k: v for k, v in spec['tokens'].items() if k != 'source'}
        self.cache = {}
        fdir = os.path.join(root, 'Starship-Interior/artifacts/freight-art-v132/staging/fonts/HarmonyOS_Sans_SC')
        self.fontfile = {k: os.path.join(fdir, spec['fonts'][k]) for k in ('regular', 'medium', 'bold')}
        self.fonts = {}

    def tex(self, name):
        if name not in self.cache:
            if name in self.layout['brushes']:
                p = os.path.join(self.kit, self.layout['brushes'][name]['file'])
            else:
                p = os.path.join(self.root, self.reused[name]['path'])
            self.cache[name] = Image.open(p).convert('RGBA')
        return self.cache[name]

    def font(self, weight, px):
        k = (weight, int(round(px)))
        if k not in self.fonts:
            self.fonts[k] = ImageFont.truetype(self.fontfile[weight], k[1])
        return self.fonts[k]

    def colour(self, key):
        c, a = self.tok[key]
        return rgb(c), a


def tinted(img, tint=None, opacity=1.0):
    a = np.asarray(img).astype(float)
    if tint is not None:
        a[..., :3] *= np.array(tint) / 255.0
    a[..., 3] *= opacity
    return Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8), 'RGBA')


def resize_pm(img, size):
    size = (max(1, int(round(size[0]))), max(1, int(round(size[1]))))
    return img.convert('RGBa').resize(size, Image.LANCZOS).convert('RGBA')


class Canvas:
    def __init__(self, kit, bg, dpi):
        self.kit, self.dpi = kit, dpi
        self.im = bg.convert('RGBA')
        self.draw = ImageDraw.Draw(self.im)

    def px(self, v):
        return v * self.dpi

    def paste(self, img, x, y, clip=None):
        x, y = int(round(x)), int(round(y))
        if clip is not None:
            cx0, cy0, cx1, cy1 = [int(round(self.px(v))) for v in clip]
            x0, y0 = max(x, cx0), max(y, cy0)
            x1, y1 = min(x + img.size[0], cx1), min(y + img.size[1], cy1)
            if x1 <= x0 or y1 <= y0:
                return
            img = img.crop((x0 - x, y0 - y, x1 - x, y1 - y)); x, y = x0, y0
        layer = Image.new('RGBA', self.im.size, (0, 0, 0, 0))
        layer.paste(img, (x, y))
        self.im = Image.alpha_composite(self.im, layer)
        self.draw = ImageDraw.Draw(self.im)

    def box(self, name, rect, image_size, margin, tint=None, opacity=1.0, clip=None):
        """Slate Box (nine-slice) draw: margins are fractions of the image; border size = margin x ImageSize (Slate)."""
        t = self.kit.tex(name)
        tw, th = t.size
        x0, y0, x1, y1 = [self.px(v) for v in rect]
        W, H = x1 - x0, y1 - y0
        ml, mt, mr, mb = margin
        bl, bt, br, bb = (ml * image_size[0] * self.dpi, mt * image_size[1] * self.dpi, mr * image_size[0] * self.dpi, mb * image_size[1] * self.dpi)
        sl, st, sr, sb = int(round(ml * tw)), int(round(mt * th)), int(round(mr * tw)), int(round(mb * th))
        out = Image.new('RGBA', (int(round(W)), int(round(H))), (0, 0, 0, 0))
        xs_src = [0, sl, tw - sr, tw]; ys_src = [0, st, th - sb, th]
        xs_dst = [0, bl, W - br, W]; ys_dst = [0, bt, H - bb, H]
        for i in range(3):
            for j in range(3):
                dw, dh = xs_dst[i + 1] - xs_dst[i], ys_dst[j + 1] - ys_dst[j]
                if dw < 0.5 or dh < 0.5:
                    continue
                # a zero-width source band (margin 0.5) stretches the one-texel seam, as Slate does
                sx0, sx1 = xs_src[i], xs_src[i + 1]
                sy0, sy1 = ys_src[j], ys_src[j + 1]
                if sx1 <= sx0:
                    sx0 = min(max(sx0 - 1, 0), tw - 1); sx1 = sx0 + 1
                if sy1 <= sy0:
                    sy0 = min(max(sy0 - 1, 0), th - 1); sy1 = sy0 + 1
                piece = t.crop((sx0, sy0, sx1, sy1))
                out.paste(resize_pm(piece, (dw, dh)), (int(round(xs_dst[i])), int(round(ys_dst[j]))))
        self.paste(tinted(out, tint, opacity), x0, y0, clip)

    def image(self, name, rect, tint=None, opacity=1.0, angle=0.0, clip=None):
        t = self.kit.tex(name)
        x0, y0, x1, y1 = [self.px(v) for v in rect]
        img = resize_pm(t, (x1 - x0, y1 - y0))
        if angle:
            img = img.convert('RGBa').rotate(-angle, resample=Image.BICUBIC).convert('RGBA')
        self.paste(tinted(img, tint, opacity), x0, y0, clip)

    def tile_x(self, name, rect, image_size, tint=None, opacity=1.0):
        t = self.kit.tex(name)
        x0, y0, x1, y1 = [self.px(v) for v in rect]
        tw = image_size[0] * self.dpi
        unit = resize_pm(t, (tw, y1 - y0))
        strip = Image.new('RGBA', (int(round(x1 - x0)), unit.size[1]), (0, 0, 0, 0))
        x = 0
        while x < strip.size[0]:
            strip.paste(unit, (int(round(x)), 0)); x += unit.size[0]
        self.paste(tinted(strip, tint, opacity), x0, y0)

    def text(self, s, x, yc, weight, pt, colour, opacity=1.0, clip=None):
        f = self.kit.font(weight, pt * 4 / 3 * self.dpi)
        layer = Image.new('RGBA', self.im.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((self.px(x), self.px(yc)), s, font=f, fill=colour + (int(255 * opacity),), anchor='lm')
        if clip is not None:
            m = Image.new('L', self.im.size, 0)
            ImageDraw.Draw(m).rectangle([self.px(v) for v in clip], fill=255)
            layer.putalpha(Image.fromarray((np.asarray(layer)[..., 3].astype(float) * np.asarray(m) / 255).astype(np.uint8)))
        self.im = Image.alpha_composite(self.im, layer)
        self.draw = ImageDraw.Draw(self.im)
        return f.getlength(s) / self.dpi


def text_w(kit, s, weight, pt):
    return kit.font(weight, pt * 4 / 3 * 4).getlength(s) / 4.0


def ellipsis(s, n=8):
    return s if len(s) <= n else s[:n - 1] + '…'


# ---------------------------------------------------------------- elements
def draw_strip(cv, rid, state, name, icon):
    kit = cv.kit; L = kit.layout; st = L['states']['threat'][state]
    phrase = st['phrase']; name = ellipsis(name)
    w = 70 + text_w(kit, phrase, 'medium', 17) + 12 + text_w(kit, name, 'regular', 17) + 20
    r = PL.strip_rect(L, rid, w)
    x, y = r[0], r[1]
    cv.box('T_GP009_Plate', r, (64, 64), (.25,) * 4)
    tint = kit.colour(st['stripeTint'])[0]
    if st['stripe'] == 'accent_bar':
        cv.image('accent_bar', [x + 12, y + 8, x + 16, y + 40], tint)
    else:
        cv.image(st['stripe'], [x + 8, y + 8, x + 20, y + 40], tint)
    cv.image(icon, [x + 28, y + 8, x + 60, y + 40], kit.colour(st['tint'])[0], 0.5 if state == 'lost' else 1.0)
    wp = cv.text(phrase, x + 70, y + 24, 'medium', 17, kit.colour('text.primary')[0])
    cv.text(name, x + 70 + wp + 12, y + 24, 'regular', 17, kit.colour('text.secondary')[0])
    return r


def frame_style(kit, threat, frame_state):
    L = kit.layout
    fs = L['states']['frame'][frame_state]
    tint_key = fs.get('tint') or L['states']['threat'][threat]['tint']
    return fs, kit.colour(tint_key)[0], fs['opacity']


def draw_target(cv, rid, centre, size, threat, frame_state, name, dist, icon, extra_opacity=1.0, scale=1.0):
    kit = cv.kit; L = kit.layout
    name = ellipsis(name)
    tw = 36 + text_w(kit, name, 'medium', 15) + 10 + text_w(kit, dist, 'medium', 13) + 10
    pl = PL.place_target(L, rid, centre, size, tw)
    if pl['mode'] != 'frame':
        return draw_arrow(cv, rid, centre, threat, frame_state, dist, icon, extra_opacity)
    fs, tint, op = frame_style(kit, threat, frame_state)
    F = PL.field_rect(L, rid)
    fr = pl['frame']
    if scale != 1.0:
        cx, cy = (fr[0] + fr[2]) / 2, (fr[1] + fr[3]) / 2; h = (fr[2] - fr[0]) * scale / 2
        fr = [cx - h, cy - h, cx + h, cy + h]
    cv.box(fs['sprite'], fr, (64, 64), (.375,) * 4, tint, op * extra_opacity, clip=F)
    t = pl['tag']
    cv.box('T_GP009_TagPlate', t, (32, 32), (.25,) * 4, None, extra_opacity, clip=F)
    cv.image(icon, [t[0] + 6, t[1] + 4, t[0] + 30, t[1] + 28], tint, (0.5 if frame_state == 'lost' else 1.0) * extra_opacity, clip=F)
    wn = cv.text(name, t[0] + 36, t[1] + 16, 'medium', 15, kit.colour('text.primary')[0], extra_opacity, clip=F)
    cv.text(dist, t[0] + 36 + wn + 10, t[1] + 16, 'medium', 13, kit.colour('text.secondary')[0], extra_opacity, clip=F)
    return pl


def draw_arrow(cv, rid, target, threat, frame_state, dist, icon, extra_opacity=1.0, behind=False):
    kit = cv.kit; L = kit.layout
    pw = 32 + text_w(kit, dist, 'medium', 13) + 10
    pl = PL.place_arrow(L, rid, target, pw, behind)
    fs, tint, op = frame_style(kit, threat, frame_state)
    cv.image(fs['arrow'], pl['arrow'], tint, op * extra_opacity, angle=pl['angle'])
    p = pl['pill']
    cv.box('T_GP009_TagPlate', p, (32, 32), (.25,) * 4, None, extra_opacity)
    cv.image(icon, [p[0] + 6, p[1] + 4, p[0] + 26, p[1] + 24], tint, (0.5 if frame_state == 'lost' else 1.0) * extra_opacity)
    cv.text(dist, p[0] + 32, p[1] + 14, 'medium', 13, kit.colour('text.primary')[0], extra_opacity)
    return pl


def draw_escape(cv, rid, state, progress=0.0):
    kit = cv.kit; L = kit.layout; st = L['states']['escape'][state]
    r = PL.fixed_rect(L, 'encounter.escape_status', rid)
    x, y = r[0], r[1]
    cv.box('T_GP009_Plate', r, (64, 64), (.25,) * 4)
    tint = kit.colour(st['tint'])[0]
    cv.image(st['icon'], [x + 14, y + 14, x + 42, y + 42], tint)
    cv.text(st['label'], x + 52, y + 28, 'medium', 17, kit.colour('text.primary')[0])
    track = [x + 164, y + 24, x + 424, y + 32]
    cv.box('bar_bg', track, (16, 8), (.5,) * 4)
    if state == 'inProgress':
        cv.box('bar_fill', [track[0], track[1], track[0] + 260 * progress, track[3]], (16, 8), (.5,) * 4, tint)
    elif state == 'escaped':
        cv.box('bar_fill', track, (16, 8), (.5,) * 4, tint)
    elif state == 'blocked':
        cv.tile_x('T_GP009_FillHatch', track, (16, 8), tint)
    return r


def draw_components(cv, rid, states):
    kit = cv.kit; L = kit.layout
    r = PL.fixed_rect(L, 'encounter.component_status', rid)
    cv.box('T_GP009_Plate', r, (64, 64), (.25,) * 4)
    for i, comp in enumerate(['propulsion', 'sensor', 'power', 'cooling', 'weapon']):
        s = states.get(comp, 'normal')
        tint = kit.colour(L['states']['component'][s]['tint'])[0]
        x, y = r[0] + 12 + 48 * i, r[1] + 8
        cv.box('T_GP009_ComponentSlot', [x, y, x + 40, y + 40], (40, 40), (.25,) * 4, tint)
        cv.image('dmg_%s_%s' % (comp, s), [x + 4, y + 4, x + 36, y + 36], tint)
    return r


# ---------------------------------------------------------------- backgrounds
def load(root, key):
    return Image.open(os.path.join(root, SHOTS[key])).convert('RGB')


def bg_scaled(root, key, size):
    im = load(root, key)
    return im if im.size == size else im.resize(size, Image.LANCZOS)


def bg_ultrawide(kit, root, key):
    """3440x1440 from a 16:9 capture: scale to 2560x1440, keep left / centre / right HUD pieces at their anchors,
    fill the two 440 px gaps by stretching a narrow scene band (blurred, darkened, hatched = not real pixels)."""
    im = load(root, key).resize((2560, 1440), Image.LANCZOS)
    dpi = 1440 / 1080.0
    A = int(round((392 + 490) / 2 * dpi))                 # between status card right and key bar left
    B = int(round((1430 + 1508) / 2 * dpi))               # between key bar right and service page left
    w = 40
    def band(c):
        b = im.crop((c - w, 0, c + w, 1440)).resize((2 * w + 440, 1440), Image.BICUBIC)
        b = b.filter(ImageFilter.GaussianBlur(6))
        b = Image.blend(b, Image.new('RGB', b.size, (8, 12, 14)), 0.45)
        d = ImageDraw.Draw(b)
        for k in range(-1440, b.size[0] + 1440, 28):
            d.line([(k, 0), (k + 1440, 1440)], fill=(70, 84, 88), width=1)
        return b
    out = Image.new('RGB', (3440, 1440))
    out.paste(im.crop((0, 0, A - w, 1440)), (0, 0))
    out.paste(band(A), (A - w, 0))
    out.paste(im.crop((A + w, 0, B - w, 1440)), (A + w + 440, 0))
    out.paste(band(B), (B - w + 440, 0))
    out.paste(im.crop((B + w, 0, 2560, 1440)), (B + w + 880, 0))
    return out, [(A - w, A + w + 440), (B - w + 440, B + w + 880)]


def caption(kit, img, lines):
    f = kit.font('medium', 22); f2 = kit.font('regular', 18)
    h = 20 + 30 + 26 * (len(lines) - 1) + 14
    out = Image.new('RGB', (img.size[0], img.size[1] + h), (13, 20, 24))
    out.paste(img.convert('RGB'), (0, 0))
    d = ImageDraw.Draw(out)
    d.text((24, img.size[1] + 16), lines[0], font=f, fill=(232, 239, 236))
    for i, s in enumerate(lines[1:]):
        d.text((24, img.size[1] + 50 + 26 * i), s, font=f2, fill=(169, 188, 186))
    return out


# ---------------------------------------------------------------- sheets
def situations(kit, root, out, log):
    L = kit.layout; rid = '1920x1080'
    sample = kit.spec['copy']['sampleOnly']; name = sample['targetName']; d1, d2, d3 = sample['distances']
    lost = kit.spec['copy']['lostDistance']
    S = [
        ('1-onscreen', '目标在屏内（清楚）', 'stellar-11-04', dict(strip=('contact', 'tgt_unknown'), target=((1210, 300), 64, 'contact', 'clear', d1, 'tgt_unknown'),
                                                         escape=('available', 0), comps={})),
        ('2-offscreen', '目标在屏外（方向箭头与距离）', 'stellar-11-00', dict(strip=('hostile', 'tgt_hostile'), arrow=((2300, 260), 'hostile', 'clear', d1, 'tgt_hostile', False),
                                                              escape=('available', 0), comps={})),
        ('3-threat', '受威胁（浅色船体前景）', 'stellar-11-06', dict(strip=('threatening', 'tgt_hostile_armed'), target=((830, 330), 96, 'threatening', 'clear', d2, 'tgt_hostile_armed'),
                                                     escape=('available', 0), comps={'cooling': 'degraded'})),
        ('4-escaping', '脱离中（进度由运行时提供）', 'stellar-11-01', dict(strip=('threatening', 'tgt_hostile_armed'), arrow=((900, 1400), 'threatening', 'clear', d2, 'tgt_hostile_armed', False),
                                                           escape=('inProgress', 0.45), comps={'power': 'degraded'})),
        ('5-escaped', '已脱离（目标框按关闭规则放大淡出，图为过渡中段）', 'stellar-11-02', dict(strip=('escaped', 'tgt_hostile_armed'), target=((1100, 420), 56, 'escaped', 'clear', d3, 'tgt_hostile_armed', 0.45, 1.06),
                                                                       escape=('escaped', 1.0), comps={'power': 'degraded'})),
        ('6-lost', '失去目标（停在最后位置，虚线框，距离显示占位）', 'stellar-11-04', dict(strip=('lost', 'tgt_hostile'), target=((1270, 280), 72, 'lost', 'lost', lost, 'tgt_hostile'),
                                                                   escape=('available', 0), comps={'sensor': 'failed'})),
        ('7-oppage', '操作页展开（示例映射：传感受损时目标框用弱化样式）', 'crew-00', dict(strip=('hostile', 'tgt_hostile'), target=((1300, 330), 80, 'hostile', 'weakened', d1, 'tgt_hostile'),
                                                              escape=('available', 0), comps={'sensor': 'degraded'})),
        ('8-walking', '舱内步行视图（不画目标框和箭头；示例状态：推进失效、无法脱离，因果由玩法决定）', 'player-00', dict(strip=('threatening', 'tgt_hostile_armed'), escape=('blocked', 0),
                                                                          comps={'propulsion': 'failed', 'weapon': 'isolated'})),
    ]
    files = []
    for sid, title, shot, c in S:
        cv = Canvas(kit, bg_scaled(root, shot, (1920, 1080)), 1.0)
        if 'target' in c:
            t = c['target']
            extra = t[6] if len(t) > 6 else 1.0
            scale = t[7] if len(t) > 7 else 1.0
            pl = draw_target(cv, rid, t[0], t[1], t[2], t[3], name, t[4], t[5], extra, scale)
            assert pl['mode'] == 'frame', sid
        if 'arrow' in c:
            a = c['arrow']
            draw_arrow(cv, rid, a[0], a[1], a[2], a[3], a[4], behind=a[5])
        draw_strip(cv, rid, c['strip'][0], name, c['strip'][1])
        draw_components(cv, rid, c['comps'])
        draw_escape(cv, rid, *c['escape'])
        src = SHOTS[shot]
        scale_note = '（1600×900 实机截图放大 1.2 倍）' if shot in ('crew-00', 'player-00') else '（1920×1080 实机截图）'
        img = caption(kit, cv.im, [CAPTION + '　情境 %s：%s' % (sid.split('-')[0], title),
                                   '背景只读：%s %s；HUD 截图来自现有 Shipping 验收，本套件元素按 layout.json 规则合成。' % (src, scale_note),
                                   '文字均为示例：目标名“%s”与距离由运行时提供，纹理不含文字；状态名只是设计映射，何时进入由玩法决定。' % name])
        fn = 'GP009-sample-%s.png' % sid
        img.save(os.path.join(out, fn), optimize=True)
        files.append(fn); log.append({'sheet': fn, 'background': src, 'view': 'walking' if sid.endswith('walking') else 'pilot'})
        print('sheet', fn)
    return files


def dashed_rect(d, r, fill, width=2, dash=10, gap=6):
    x0, y0, x1, y1 = r
    for (ax, ay, bx, by) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
        n = math.hypot(bx - ax, by - ay); k = 0.0
        while k < n:
            e = min(k + dash, n)
            d.line([(ax + (bx - ax) * k / n, ay + (by - ay) * k / n), (ax + (bx - ax) * e / n, ay + (by - ay) * e / n)], fill=fill, width=width)
            k += dash + gap


LABELS = {'hud.status_card': '左上状态卡', 'hud.detail_panel': 'Tab 详情（按需）', 'hud.op_page': '右侧操作页（展开）', 'hud.key_bar': '底部按键条',
          'hud.toast': '通知', 'hud.terminal_hint': '终端提示（终端视图）', 'hud.interact_prompt': '交互提示（步行）', 'hud.crosshair': '准星（步行）'}


def layout_sheets(kit, root, out, log):
    L = kit.layout
    files = []
    for r in L['resolutions']:
        rid = r['id']; W, H = r['px']; dpi = r['dpi']
        bands = []
        if (W, H) == (3440, 1440):
            bg, bands = bg_ultrawide(kit, root, 'crew-00')
        else:
            bg = bg_scaled(root, 'crew-00', (W, H))
        cv = Canvas(kit, bg, dpi)
        # encounter elements (pilot view)
        draw_strip(cv, rid, 'threatening', kit.spec['copy']['sampleOnly']['targetName'], 'tgt_hostile_armed')
        draw_components(cv, rid, {'sensor': 'degraded'})
        draw_escape(cv, rid, 'inProgress', 0.6)
        F = PL.field_rect(L, rid)
        cx, cy = (F[0] + F[2]) / 2, (F[1] + F[3]) / 2
        draw_target(cv, rid, (cx + 120, cy - 60), 110, 'threatening', 'clear', '截击艇', '1.1 km', 'tgt_hostile_armed')
        for tgt in [(-4000, cy + 100), (cx - 300, -3000), (8000, cy - 900)]:
            draw_arrow(cv, rid, tgt, 'hostile', 'clear', '2.4 km', 'tgt_hostile')
        ov = Image.new('RGBA', cv.im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        f = kit.font('medium', 15 * dpi)
        for pid, p in L['protected'].items():
            rr = [v * dpi for v in p['perResolution'][rid]['slate']]
            if 'pilot' in p['views']:
                d.rectangle(rr, fill=(255, 98, 90, 40), outline=(255, 98, 90, 235), width=max(2, int(2 * dpi)))
            else:
                dashed_rect(d, rr, (255, 154, 77, 220), max(1, int(dpi * 1.5)))
            lab = LABELS[pid]
            tw = f.getlength(lab)
            tx, ty = rr[0] + 6 * dpi, rr[1] + 4 * dpi
            if pid == 'hud.detail_panel':
                ty = rr[1] + (392 - 210 + 8) * dpi
            if pid == 'hud.toast':                      # overlaps the terminal line rect: label at the right end
                tx = rr[2] - tw - 8 * dpi; ty = rr[3] - 22 * dpi
            d.rectangle([tx - 3, ty - 2, tx + tw + 5, ty + 20 * dpi], fill=(60, 10, 8, 200))
            d.text((tx, ty), lab, font=f, fill=(255, 210, 200, 255))
        Fp = [v * dpi for v in F]
        dashed_rect(d, Fp, (94, 211, 197, 255), max(2, int(2 * dpi)), 14, 8)
        T = [v * dpi for v in L['field']['arrowTrackCentres'][rid]['slate']]
        dashed_rect(d, T, (94, 211, 197, 150), 1, 4, 6)
        lab = '目标框可用区（clip）· 虚线内圈为屏外箭头轨道'
        d.rectangle([Fp[0] + 6, Fp[1] + 6, Fp[0] + 12 + f.getlength(lab), Fp[1] + 8 + 20 * dpi], fill=(6, 30, 28, 200))
        d.text((Fp[0] + 9, Fp[1] + 7), lab, font=f, fill=(155, 232, 222, 255))
        for eid in ('encounter.threat_strip', 'encounter.component_status', 'encounter.escape_status'):
            mr = L['elements'][eid]['maxRectPerResolution'][rid]
            d.rectangle([v * dpi for v in mr], outline=(240, 180, 94, 230), width=max(1, int(dpi)))
        for b0, b1 in bands:
            lab = '超宽延展区（非实拍）'
            d.text((b0 + 12, 1440 * 0.45), lab, font=kit.font('medium', 20), fill=(200, 210, 210, 230))
        cv.im = Image.alpha_composite(cv.im, ov)
        note = '1600×900 实机截图 crew-00 放大 %.1f 倍' % (W / 1600.0) if not bands else 'crew-00 放大到 2560×1440 后按锚点拆成左 / 中 / 右三段，中间两条 440 px 延展区为拉伸模糊的场景（斜纹标记）'
        img = caption(kit, cv.im, [CAPTION + '　布局检查 %s（DPI %.3f，Slate %g×%g）' % (rid, dpi, r['slate'][0], r['slate'][1]),
                                   '红色实框：驾驶视图保护区（含展开的右侧操作页与 Tab 详情）；橙色虚框：仅步行或终端视图出现的保护区；琥珀细框：本套件固定元素的最大尺寸。',
                                   '背景只读：%s；%s。元素位置由 layout.json 与 gp009_place.py 计算，不是实机截图。' % (SHOTS['crew-00'], note)])
        fn = 'GP009-layout-%s.png' % rid
        img.save(os.path.join(out, fn), optimize=True)
        files.append(fn); log.append({'sheet': fn, 'background': SHOTS['crew-00'], 'resolution': rid, 'ultrawideBands': bands})
        print('sheet', fn)
    return files


def bg_patch(root, key, box, size):
    return load(root, key).crop(box).resize(size, Image.LANCZOS)


def readability(kit, root, out, log):
    """States on grey / bright port / dark space patches, plus a greyscale copy of the bright column."""
    L = kit.layout; rid = '1920x1080'
    rows = [('target', 220), ('arrow', 150), ('strip', 300), ('escape', 270), ('comp', 150)]
    H = sum(h for _, h in rows)
    # crops keep the 760:H aspect inside the 1600x900 captures (upscaled about 1.8x), away from their own HUD
    bgs = [('灰色船体 player-04', 'player-04', (700, 220, 1118, 820)),
           ('明亮机库 crew-00', 'crew-00', (330, 180, 748, 780)),
           ('暗色太空 player-03', 'player-03', (700, 200, 1118, 800))]
    cols = []
    for title, key, box in bgs:
        bg = bg_patch(root, key, box, (760, H))
        cols.append((title, bg))
    sheet_cols = []
    for title, bg in cols:
        cv = Canvas(kit, bg, 1.0)
        # local field so frames/tags do not clip: use a fake layout with a field covering the patch
        y = 0
        # row 1: frames clear / weakened / lost
        for i, (fsn, thr, ic) in enumerate([('clear', 'threatening', 'tgt_hostile_armed'), ('weakened', 'hostile', 'tgt_hostile'), ('lost', 'lost', 'tgt_hostile')]):
            x = 30 + i * 245
            fs, tint, op = frame_style(kit, thr, fsn)
            cv.box(fs['sprite'], [x + 40, y + 24, x + 160, y + 144], (64, 64), (.375,) * 4, tint, op)
            t = [x + 20, y + 154, x + 190, y + 186]
            cv.box('T_GP009_TagPlate', t, (32, 32), (.25,) * 4)
            cv.image(ic, [t[0] + 6, t[1] + 4, t[0] + 30, t[1] + 28], tint, 0.5 if fsn == 'lost' else 1.0)
            wn = cv.text('截击艇', t[0] + 36, t[1] + 16, 'medium', 15, kit.colour('text.primary')[0])
            cv.text('—' if fsn == 'lost' else '1.1 km', t[0] + 46 + wn, t[1] + 16, 'medium', 13, kit.colour('text.secondary')[0])
        y += 220
        for i, (fsn, thr, ic) in enumerate([('clear', 'hostile', 'tgt_hostile'), ('weakened', 'hostile', 'tgt_hostile'), ('lost', 'lost', 'tgt_hostile')]):
            x = 30 + i * 245
            fs, tint, op = frame_style(kit, thr, fsn)
            cv.image(fs['arrow'], [x + 10, y + 40, x + 58, y + 88], tint, op, angle=-20)
            p = [x + 70, y + 50, x + 170, y + 78]
            cv.box('T_GP009_TagPlate', p, (32, 32), (.25,) * 4)
            cv.image(ic, [p[0] + 6, p[1] + 4, p[0] + 26, p[1] + 24], tint, 0.5 if fsn == 'lost' else 1.0)
            cv.text('—' if fsn == 'lost' else '2.4 km', p[0] + 32, p[1] + 14, 'medium', 13, kit.colour('text.primary')[0])
        y += 150
        for i, (stn, ic) in enumerate([('contact', 'tgt_unknown'), ('hostile', 'tgt_hostile'), ('threatening', 'tgt_hostile_armed'), ('lost', 'tgt_hostile'), ('escaped', 'tgt_hostile_armed')]):
            st = L['states']['threat'][stn]
            r = [30, y + 6 + i * 58, 520, y + 54 + i * 58]
            cv.box('T_GP009_Plate', r, (64, 64), (.25,) * 4)
            tint = kit.colour(st['stripeTint'])[0]
            if st['stripe'] == 'accent_bar':
                cv.image('accent_bar', [r[0] + 12, r[1] + 8, r[0] + 16, r[1] + 40], tint)
            else:
                cv.image(st['stripe'], [r[0] + 8, r[1] + 8, r[0] + 20, r[1] + 40], tint)
            cv.image(ic, [r[0] + 28, r[1] + 8, r[0] + 60, r[1] + 40], kit.colour(st['tint'])[0], 0.5 if stn == 'lost' else 1.0)
            wp = cv.text(st['phrase'], r[0] + 70, r[1] + 24, 'medium', 17, kit.colour('text.primary')[0])
            cv.text('截击艇', r[0] + 82 + wp, r[1] + 24, 'regular', 17, kit.colour('text.secondary')[0])
        y += 300
        for i, (stn, prog) in enumerate([('available', 0), ('inProgress', 0.45), ('blocked', 0), ('escaped', 1)]):
            st = L['states']['escape'][stn]
            x0, y0 = 30, y + 6 + i * 64
            cv.box('T_GP009_Plate', [x0, y0, x0 + 440, y0 + 56], (64, 64), (.25,) * 4)
            tint = kit.colour(st['tint'])[0]
            cv.image(st['icon'], [x0 + 14, y0 + 14, x0 + 42, y0 + 42], tint)
            cv.text(st['label'], x0 + 52, y0 + 28, 'medium', 17, kit.colour('text.primary')[0])
            tr = [x0 + 164, y0 + 24, x0 + 424, y0 + 32]
            cv.box('bar_bg', tr, (16, 8), (.5,) * 4)
            if stn == 'inProgress':
                cv.box('bar_fill', [tr[0], tr[1], tr[0] + 260 * prog, tr[3]], (16, 8), (.5,) * 4, tint)
            elif stn == 'escaped':
                cv.box('bar_fill', tr, (16, 8), (.5,) * 4, tint)
            elif stn == 'blocked':
                cv.tile_x('T_GP009_FillHatch', tr, (16, 8), tint)
        y += 270
        for i, states in enumerate([{}, {'propulsion': 'degraded', 'sensor': 'failed', 'power': 'isolated', 'cooling': 'degraded', 'weapon': 'failed'}]):
            r = [30, y + 6 + i * 66, 286, y + 62 + i * 66]
            cv.box('T_GP009_Plate', r, (64, 64), (.25,) * 4)
            for k, comp in enumerate(['propulsion', 'sensor', 'power', 'cooling', 'weapon']):
                s = states.get(comp, 'normal')
                tint = kit.colour(L['states']['component'][s]['tint'])[0]
                x, yy = r[0] + 12 + 48 * k, r[1] + 8
                cv.box('T_GP009_ComponentSlot', [x, yy, x + 40, yy + 40], (40, 40), (.25,) * 4, tint)
                cv.image('dmg_%s_%s' % (comp, s), [x + 4, yy + 4, x + 36, yy + 36], tint)
        sheet_cols.append((title, cv.im))
    grey = ('明亮机库 · 灰度（不靠颜色也能分辨）', sheet_cols[1][1].convert('L').convert('RGBA'))
    sheet_cols.append(grey)
    head = 44
    out_im = Image.new('RGB', (len(sheet_cols) * 770 + 10, H + head), (13, 20, 24))
    d = ImageDraw.Draw(out_im)
    for i, (t, im) in enumerate(sheet_cols):
        out_im.paste(im.convert('RGB'), (10 + i * 770, head))
        d.text((14 + i * 770, 10), t, font=kit.font('medium', 22), fill=(232, 239, 236))
    img = caption(kit, out_im, [CAPTION + '　可读性与状态对照',
                                '行：目标框 清楚 / 弱化 / 失去；屏外箭头 清楚 / 弱化 / 失去；威胁条 接近 / 敌对 / 受威胁 / 丢失 / 已脱离；脱离 可用 / 进行中 / 受阻 / 已脱离；组件 全正常 / 混合状态。',
                                '状态除颜色外还靠形状区分：实线 / 细短线 / 虚线框，实心 / 空心 / 虚线箭头，细条 / 斜纹 / 虚线条，空槽 / 实心 / 斜纹进度，GP007 图标的下划线 / 斜杠 / 方括号。背景块裁自现有实机截图（只读）。'])
    fn = 'GP009-readability.png'
    img.save(os.path.join(out, fn), optimize=True)
    log.append({'sheet': fn, 'backgrounds': [SHOTS[k] for _, k, _ in bgs]})
    print('sheet', fn)
    return [fn]


def sprites_sheet(kit, out, log):
    L = kit.layout
    names = list(L['brushes'].keys())
    cell = 300
    out_im = Image.new('RGBA', (cell * 4 + 20, 120 + cell * 3 + 380), (13, 20, 24, 255))
    d = ImageDraw.Draw(out_im)
    f = kit.font('medium', 16); f2 = kit.font('regular', 14)
    for i, n in enumerate(names):
        cx, cy = 10 + (i % 4) * cell, 60 + (i // 4) * cell
        b = L['brushes'][n]
        t = kit.tex(n)
        sc = max(1, min(4, int(200 / max(t.size))))
        big = t.resize((t.size[0] * sc, t.size[1] * sc), Image.NEAREST)
        chk = Image.new('RGBA', (big.size[0] + 20, big.size[1] + 20), (0, 0, 0, 255))
        cd = ImageDraw.Draw(chk)
        for yy in range(0, chk.size[1], 10):
            for xx in range(0, chk.size[0], 10):
                cd.rectangle([xx, yy, xx + 9, yy + 9], fill=(90, 90, 90, 255) if (xx // 10 + yy // 10) % 2 else (150, 150, 150, 255))
        chk.alpha_composite(big, (10, 10))
        out_im.alpha_composite(chk, (cx, cy))
        d.text((cx, cy + chk.size[1] + 6), n.replace('T_GP009_', ''), font=f, fill=(232, 239, 236))
        info = '%d×%d px · %s%s' % (t.size[0], t.size[1], b['drawAs'], (' · 边距 %g' % b['margin']['left']) if 'margin' in b else (' · 平铺' if b.get('tiling') else ''))
        d.text((cx, cy + chk.size[1] + 28), info, font=f2, fill=(169, 188, 186))
    # nine-slice stretch demo at min / large size
    y0 = 60 + cell * 3 + 10
    demo = Canvas(kit, Image.new('RGB', (cell * 4, 360), (70, 76, 78)), 1.0)
    demo.box('T_GP009_TargetFrame_Clear', [20, 20, 76, 76], (64, 64), (.375,) * 4, kit.colour('state.error')[0])
    demo.box('T_GP009_TargetFrame_Clear', [100, 20, 260, 140], (64, 64), (.375,) * 4, kit.colour('state.error')[0])
    demo.box('T_GP009_TargetFrame_Weak', [290, 20, 650, 300], (64, 64), (.375,) * 4, kit.colour('state.warn')[0], 0.8)
    demo.box('T_GP009_TargetFrame_Lost', [680, 20, 840, 180], (64, 64), (.375,) * 4, kit.colour('text.secondary')[0], 0.85)
    demo.box('T_GP009_Plate', [870, 20, 1230, 68], (64, 64), (.25,) * 4)
    demo.box('T_GP009_Plate', [870, 90, 1126, 146], (64, 64), (.25,) * 4)
    demo.box('T_GP009_TagPlate', [870, 170, 990, 202], (32, 32), (.25,) * 4)
    demo.box('T_GP009_TagPlate', [1000, 170, 1072, 198], (32, 32), (.25,) * 4)
    demo.tile_x('T_GP009_FillHatch', [870, 230, 1130, 238], (16, 8), kit.colour('state.warn')[0])
    out_im.paste(demo.im, (10, y0))
    d.text((14, y0 + 320), '九宫格拉伸：目标框最小 56 与 120 / 160 / 360×280；底板 360×48 与 256×56；标签底板 120×32 与 72×28；受阻斜纹按 16×8 横向平铺。', font=f2, fill=(169, 188, 186))
    d.text((14, 16), 'ART-GP-009-P1 新绘纹理 12 张（2 px / Slate 单位，白色部分运行时着色）', font=kit.font('medium', 22), fill=(232, 239, 236))
    img = caption(kit, out_im, [CAPTION + '　纹理总览', '棋盘底显示透明区；所有纹理外圈至少 2 px 全透明（可平铺的受阻斜纹只在上下留透明）。矢量源见 source/svg/。'])
    fn = 'GP009-sprites.png'
    img.save(os.path.join(out, fn), optimize=True)
    log.append({'sheet': fn})
    print('sheet', fn)
    return [fn]


def main(kit_dir, spec_path, root, out, rep):
    spec = json.load(open(spec_path, encoding='utf-8'))
    kit = Kit(kit_dir, spec, root)
    os.makedirs(out, exist_ok=True); os.makedirs(rep, exist_ok=True)
    log = []
    files = sprites_sheet(kit, out, log) + readability(kit, root, out, log) + layout_sheets(kit, root, out, log) + situations(kit, root, out, log)
    json.dump({'note': 'CPU-composited design sheets; backgrounds are existing Shipping screenshots read only. Not in-game acceptance.',
               'sheets': log}, open(os.path.join(rep, 'sheets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(files), 'sheets')


if __name__ == '__main__':
    main(*sys.argv[1:6])
