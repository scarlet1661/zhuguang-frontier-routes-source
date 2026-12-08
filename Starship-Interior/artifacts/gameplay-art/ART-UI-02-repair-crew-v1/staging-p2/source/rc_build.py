# ART-UI-02-P2 (Claude): formal interface sources for repair teaching and engineer collaboration (MAIN228 contract, IF-15..IF-20).
# Components as display lists (HUD in Slate units on a 1920x1080 reference, device screens in 1024x512 widget px), written as
# editable SVG; layout.json (1080p / 720p / device zones), data/bindings.json (IF field -> widget), fixtures (inputs + expected
# outputs of rc_model.py, the hand-written contract cases and event sequences), the copy table, the flow spec and 8 CPU boards.
# Every visible line comes from rc_model.py and the copy tables (rc_copy.json + ART-UI-01 b1 / b2, read only). Backgrounds are
# existing Shipping captures (read only) with the old HUD filled from surrounding pixels. Dynamic text is never baked.
# Usage: python rc_build.py <source dir> <out dir> <游戏 root>
import sys, os, json, shutil, csv, hashlib, math
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import ui_dl as D, ui_common as U, ui_screens as S, ui_hud as Hd, ui_devices as DV, ui_pages as P, rc_model as RM

FONT = Hd.FONT
CAPTION = 'CPU 合成设计图（非实机验收）'
UI01 = 'Starship-Interior/artifacts/gameplay-art/ART-UI-01-interface-rebuild-v1'
P0COPY = 'Starship-Interior/artifacts/gameplay-art/ART-UI-02-repair-guidance-proposal/staging-p0/copy/copy-table-p0.json'
CONTRACT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-02-repair-crew-main228.json'
REVIEW = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-02-P0-main229-review.json'
RTDIR = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
EV = 'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/'
SHOTS = {'pump': (EV + '20261027-141205-957da1ac/signage-13.png', [(20, 22, 334, 172), (620, 836, 980, 882), (776, 396, 922, 428)], None),
         'crew0': (EV + '20261029-140950-aef1c961/crew-flow-00.png', [(20, 22, 334, 194)], (0, 0, 1250, 703)),
         'crew1': (EV + '20261029-140950-aef1c961/crew-flow-01.png', [(20, 22, 334, 194)], (0, 0, 1250, 703)),
         'crew2': (EV + '20261029-140950-aef1c961/crew-flow-02.png', [(20, 22, 334, 194)], (0, 0, 1250, 703))}
SHOT_NOTE = {'pump': '10-27 维修区冷却泵组近景（标牌仍为 v132；泵身运行时字按 b2 故障状态重绘为“C-02 · 故障”）',
             'crew0': '10-29 轮机员验收固定相机（非玩家正常视角），裁去旧船员面板后放大 1.54 倍',
             'crew1': '10-29 轮机员验收固定相机（非玩家正常视角），裁去旧船员面板后放大 1.54 倍',
             'crew2': '10-29 轮机员验收固定相机（非玩家正常视角），裁去旧船员面板后放大 1.54 倍'}
SEATED_BAND = [424, 802, 1496, 1080]                                     # ART-UI-01 b1 ui_check: main instrument in the seated view
CARD = {'x': 32, 'y': 146, 'w': 440, 'maxH': 650}                        # b1 layout.json hud.detail
PAGE = {'x': 1508, 'y': 32, 'w': 380}                                   # b1 layout.json hud.page


# Text sizes in Slate units by role. 1080p keeps the b1 / b2 sizes; at 720p (DPI 720 / 1080) only the small roles are raised to the
# MAIN229 floor in real pixels: key caps and supporting text >= 12 px, primary actions and failure reasons >= 14 px.
BASE = {'sit': 17 * FONT, 'next': 15 * FONT, 'cap': 13 * FONT * 0.8, 'strip': 15 * FONT, 'toast': 17 * FONT, 'aux': 13 * FONT, 'title': 17 * FONT,
        'chip': 13 * FONT, 'line': 15 * FONT, 'reason': 14 * FONT, 'progress': 12 * FONT, 'cardTitle': 20 * FONT, 'step': 15 * FONT, 'alt': 14 * FONT,
        'blocked': 13 * FONT, 'cost': 13 * FONT}
MINPX720 = {'cap': 12, 'aux': 12, 'progress': 12, 'alt': 12, 'cost': 12, 'line': 12, 'strip': 12, 'sit': 12, 'title': 12,
            'next': 14, 'reason': 14, 'chip': 14, 'step': 14, 'blocked': 14, 'toast': 14, 'cardTitle': 14}
PRIMARY = ('next', 'reason', 'chip', 'step', 'blocked', 'toast', 'cardTitle')


def Z(res, k):
    return max(BASE[k], MINPX720[k] * 1080 / 720) if res == 720 else BASE[k]


def cap(C, x, y, key, res):
    """Key cap sized from its label (b1 keycap shape)."""
    sz = Z(res, 'cap'); h = max(22, sz * 1.6)
    dl = S.keycap(C, x, y, h, key, sz)
    dl[-1]['id'] = 'cap'
    return dl, max(h, D.text_w(key, 'medium', sz) + h * 0.5), h


def situation(C, x, y, sit, nxt, res, w=360):
    """b1 situation panel (row 1 situation, row 2 next step + optional key cap)."""
    h = 14 + 34 + (30 if nxt else 0) + 10
    dl = Hd.panel(C, x, y, x + w, y + h)
    icon, txt = sit
    dl.append(D.image(x + 14, y + 21, x + 34, y + 41, C.icons[icon], tint=C.c('text.secondary')))
    dl.append(D.text(x + 42, y + 31, txt, Z(res, 'sit'), C.c('text.primary'), 'medium', field='hud.situation', id='sit'))
    if nxt:
        label, key = nxt
        yy = y + 63
        dl.append(D.text(x + 42, yy, label, Z(res, 'next'), C.c('accent.teal'), 'medium', field='hud.next', id='next'))
        if key:
            kdl, kw, kh = cap(C, x + 42 + D.text_w(label, 'medium', Z(res, 'next')) + 10, yy - kh_of(res) / 2, key, res); dl += kdl
    return dl, h


def kh_of(res):
    return max(22, Z(res, 'cap') * 1.6)


def strip(C, s, keys, res):
    """Key strip: walking = bottom centre, seated = bottom-left (b1)."""
    h = 44 if res == 1080 else max(44, kh_of(res) + 18)
    w = 16 + sum(max(kh_of(res), D.text_w(k, 'medium', Z(res, 'cap')) + kh_of(res) * 0.5) + 6 + D.text_w(t, 'regular', Z(res, 'strip')) + 16 for k, t in keys) + 4
    x = 32 if s['seated'] else 960 - w / 2; y = 1048 - h
    dl = Hd.panel(C, x, y, x + w, y + h)
    xx = x + 16
    for k, t in keys:
        kdl, kw, kh = cap(C, xx, y + (h - kh_of(res)) / 2, k, res); dl += kdl
        dl.append(D.text(xx + kw + 6, y + h / 2, t, Z(res, 'strip'), C.c('text.secondary'), 'regular', id='strip'))
        xx += kw + 6 + D.text_w(t, 'regular', Z(res, 'strip')) + 16
    return dl, [x, y, x + w, y + h]


def toast(C, cx, ybot, txt, res):
    """b1 toast with the J 日志 hint."""
    h = 44 if res == 1080 else max(44, kh_of(res) + 18)
    jw = max(kh_of(res), D.text_w('J', 'medium', Z(res, 'cap')) + kh_of(res) * 0.5) + 6 + D.text_w('日志', 'regular', Z(res, 'aux'))
    w = 16 + 22 + 10 + D.text_w(txt, 'medium', Z(res, 'toast')) + 16 + jw + 14
    x = cx - w / 2; y = ybot - h
    dl = Hd.panel(C, x, y, x + w, y + h)
    dl.append(D.image(x + 16, y + h / 2 - 11, x + 38, y + h / 2 + 11, C.icons['info'], tint=C.c('text.secondary')))
    dl.append(D.text(x + 48, y + h / 2, txt, Z(res, 'toast'), C.c('text.primary'), 'medium', field='hud.toast', id='toast'))
    kdl, kw, kh = cap(C, x + w - 14 - jw, y + (h - kh_of(res)) / 2, 'J', res); dl += kdl
    dl.append(D.text(x + w - 14 - jw + kw + 6, y + h / 2, '日志', Z(res, 'aux'), C.c('text.secondary'), 'regular', id='aux'))
    return dl, [x, y, x + w, y + h]


def copies(src, root):
    rc = {r['id']: r['new'] for r in json.load(open(os.path.join(src, 'rc_copy.json'), encoding='utf-8'))['rows']}
    b2 = {r['id']: r['new'] for r in json.load(open(os.path.join(root, UI01, 'staging-b2/copy/copy-table-b2.json'), encoding='utf-8'))['rows']}
    b1 = {r['id']: r['new'] for r in json.load(open(os.path.join(root, UI01, 'staging-b1/copy/copy-table-b1.json'), encoding='utf-8'))['rows']}
    allc = dict(b1); allc.update(b2); allc.update(rc)
    return rc, b2, b1, allc


def background(root, key):
    path, rects, crop = SHOTS[key]
    im = Image.open(os.path.join(root, path)).convert('RGB')
    m = Image.new('L', im.size, 0); d = ImageDraw.Draw(m)
    for r in rects:
        d.rectangle(r, fill=255)
    im = D.inpaint(im, m)
    if crop:
        im = im.crop(crop)
    im = im.resize((1920, 1080), Image.LANCZOS)
    if key == 'pump':
        dl = [D.text(1018, 494, 'C-02 · 故障', 22, '#E1E8E8', 'medium', anchor='m')]
        im = im.convert('RGBA'); im.alpha_composite(D.render(dl, 1920, 1080)); im = im.convert('RGB')
    return im


# ------------------------------------------------------------------ device screen (1024 x 512 widget px)
CHIP = {'fault': ('fault', 'error'), 'caution': ('caution', 'warning'), 'ok': ('normal', 'ok'), 'plain': ('plain', None), 'active': ('active', None),
        'normal': ('normal', None), 'paused': ('paused', None)}
DZ = {'header': [0, 0, 1024, 92], 'steps': [24, 112, 1000, 164], 'cause': 196, 'row': 256, 'rows0': 150, 'rowStep': 70, 'actionsTop': 312, 'actionsBottom': 496,
      'value_x': 250, 'bar': [250, 860], 'actionRow': 58}


def progress_bar(C, x0, x1, y, h, p, t, paused, scale_txt, label_x, label_size):
    """Committed progress only; paused = hatched fill and outline (b1 'paused' shape), never animated."""
    frac = 0 if not t else max(0.0, min(1.0, p / t))
    dl = [D.rect(x0, y, x1, y + h, fill=C.c('screen.rule'), cut=2)]
    if paused:
        dl += [D.hatch(x0, y, x0 + (x1 - x0) * frac, y + h, C.c('state.warn'), period=max(6, h), width=max(1.5, h * 0.25), alpha=0.8),
               D.rect(x0, y, x1, y + h, stroke=C.c('state.warn'), width=1.5, cut=2)]
    else:
        dl.append(D.rect(x0, y, x0 + (x1 - x0) * frac, y + h, fill=C.c('accent.teal'), cut=2))
    dl.append(D.text(label_x, y + h / 2, '%g / %g 秒' % (round(p, 1), t), label_size, C.c('screen.dim') if scale_txt else C.c('text.secondary'), 'regular', anchor='r', field='progress', id='progress'))
    return dl


def device_dl(C, d):
    style, icon = CHIP[d['status'][0]]
    dl = DV.header(C, d['station'], d['status'][1], style, icon)
    dl[1] = D.text(24, 46, d['title'], 46, C.c('text.primary'), 'medium', id='device.title')
    if d['steps']:
        names, cur = d['steps']
        dl += DV.steps(C, DZ['steps'][1], cur, 'pump' if len(names) == 4 else 'fan')
        dl += DV.row(C, DZ['cause'], '原因', d['cause'], field='device.repair_cause')
        y_row = DZ['row']
    else:
        for i, (k, v) in enumerate(d.get('rows', [])):
            dl += DV.row(C, DZ['rows0'] + DZ['rowStep'] * i, k, v, field='device.row')
        y_row = DZ['rows0'] + DZ['rowStep'] * len(d.get('rows', []))
    if d['row']:
        r = d['row']
        col = {'caution': C.c('state.warn'), 'fault': C.c('state.error')}.get(r['style'], C.c('text.primary'))
        dl += DV.row(C, y_row, r['label'], r['text'], col, field='device.crew' if r['label'] == '轮机员' else 'device.next', vsize=42)
        if r['progress'] and r['progress'][1]:
            p, t = r['progress']
            dl += progress_bar(C, DZ['bar'][0], DZ['bar'][1], y_row + 28, 8, p, t, r['paused'], True, 1000, 30)
    dl += actions_dl(C, d['actions'])
    return dl


def actions_dl(C, acts):
    """WFView::Actions with their real number keys; supplementary disabled items have no key (dashed empty cap)."""
    dl = []
    if not acts:
        return dl
    acts = acts[:3]
    rh = DZ['actionRow']
    y0 = max(DZ['actionsTop'], DZ['actionsBottom'] - len(acts) * rh)
    dl.append(D.line(24, y0 - 10, 1000, y0 - 10, C.c('screen.rule'), 2))
    for i, a in enumerate(acts):
        y = y0 + i * rh
        if a['key'] is not None:
            dl += S.keycap(C, 24, y + 6, 46, str(a['key']), 32, dark=False)
            dl.append(D.text(88, y + 29, a['name'], 42, C.c('text.primary') if a['enabled'] else C.c('text.disabled'), 'medium', field='device.action'))
            if a['tag']:
                dl.append(D.text(1000, y + 29, a['tag'], 36, C.c('accent.amber') if a['takeover'] else C.c('text.secondary'), 'regular', anchor='r', field='device.action_tag'))
        else:
            dl += [D.rect(24, y + 6, 70, y + 52, stroke=C.c('text.disabled'), width=2, dash=[8, 6], cut=8),
                   D.text(88, y + 29, a['name'], 42, C.c('text.disabled'), 'medium', field='device.action'),
                   D.text(1000, y + 29, a['tag'], 34, C.c('state.warn'), 'regular', anchor='r', field='device.action_reason')]
    return dl


# ------------------------------------------------------------------ crew page (Slate units, 380 wide right column)
def paused_chip(C, h, label, size):
    """b1 'paused' shape (outline + hatch) with the hatch kept to a leading block so the words stay readable."""
    col = C.c('state.warn'); pad = h * 0.32; hw = h * 0.7
    w = pad + hw + h * 0.25 + D.text_w(label, 'medium', size) + pad
    return [D.rect(0, 0, w, h, fill=C.c('bg.panel'), cut=h * 0.18), D.hatch(pad * 0.6, h * 0.2, pad * 0.6 + hw, h * 0.8, col, period=h * 0.24, width=h * 0.08),
            D.rect(0, 0, w, h, stroke=col, width=max(1.5, h * 0.05), cut=h * 0.18),
            D.text(pad * 0.6 + hw + h * 0.25, h / 2, label, size, col, 'medium')], w


def crew_dl(C, x, y0, cp, b2, rc, res=1080):
    dl, y = P.tabs(C, x, y0, 'crew')
    w = P.PW - 2 * P.PAD; xi = x + P.PAD
    lines = [(rc['page.crew.duty_label'], cp['duty'])] if cp['duty'] else []
    if cp['job']:
        lines.append((rc['page.crew.job_label'], cp['job']))
    title = rc['page.crew.card_title'] if cp['duty'] else b2['page.crew.brief_unhired']
    style, icon = CHIP[cp['status'][0]]
    chh = 26 if res == 1080 else 32
    ch, cw = paused_chip(C, chh, cp['status'][1], Z(res, 'chip')) if style == 'paused' else S.chip(C, 0, 0, chh, cp['status'][1], style, Z(res, 'chip'), icon=icon)
    for it in ch:
        if it['k'] == 'text':
            it['id'] = 'chip'
    own_line = xi + 42 + D.text_w(title, 'medium', Z(res, 'title')) + 10 > xi + w - 12 - cw   # chip too wide for the title row: its own row
    top = 52 + (chh + 8 if own_line else 0)
    hh = top + 30 * len(lines) + (24 if cp['progress'] else 0) + (30 if cp['reason'] else 0) + (54 if cp['wage'] else 0)
    warn = cp['reason'] and cp['status'][0] in ('caution', 'fault')
    dl.append(D.rect(xi, y, xi + w, y + hh, fill=C.c('bg.raised'), stroke=C.c('state.warn') if warn else C.c('stroke.soft'), width=1.5 if warn else 1, cut=6))
    dl.append(D.image(xi + 12, y + 12, xi + 34, y + 34, C.icons['seat'], tint=C.c('text.secondary')))
    dl.append(D.text(xi + 42, y + 23, title, Z(res, 'title'), C.c('text.primary'), 'medium', field='crew.card', id='title'))
    dl += D.shift(ch, xi + 12 if own_line else xi + w - 12 - cw, y + (46 if own_line else 10))
    yy = y + top
    for k, v in lines:
        dl.append(D.text(xi + 12, yy + 12, k, Z(res, 'aux'), C.c('text.secondary'), 'regular', id='aux'))
        dl.append(D.text(xi + 62, yy + 12, v, Z(res, 'line'), C.c('text.primary'), 'medium', field='crew.job' if k == rc['page.crew.job_label'] else 'crew.duty', id='line'))
        yy += 30
        if k == rc['page.crew.job_label'] and cp['progress']:
            p, t, paused = cp['progress']
            dl += progress_bar(C, xi + 62, xi + w - 86, yy + 2, 8, p, t, paused, False, xi + w - 12, Z(res, 'progress'))   # own row under the job line
            yy += 24
    if cp['reason']:
        col = C.c('state.warn') if cp['status'][0] in ('caution', 'fault', 'paused') else C.c('text.secondary')
        dl.append(D.image(xi + 12, yy + 2, xi + 30, yy + 20, C.icons['warning' if cp['status'][0] in ('caution', 'fault') else 'info'], tint=col))
        dl.append(D.text(xi + 38, yy + 12, cp['reason'], Z(res, 'reason'), col, 'medium', field='crew.reason', id='reason')); yy += 30
    if cp['wage']:
        dl.append(D.text(xi + 12, yy + 12, cp['wage'], Z(res, 'aux'), C.c('text.secondary'), 'regular', field='crew.wage', id='aux'))
        dl.append(D.text(xi + 12, yy + 36, cp['parts'], Z(res, 'aux'), C.c('text.secondary'), 'regular', field='crew.parts', id='aux'))
    y += hh + 10
    if cp['tip']:
        dl.append(D.image(xi, y + 2, xi + 18, y + 20, C.icons['info'], tint=C.c('text.secondary')))
        dl.append(D.text(xi + 26, y + 11, cp['tip'], Z(res, 'aux'), C.c('text.secondary'), 'regular', id='aux')); y += 28
    half = (w - 8) / 2
    btn = {b[1]: b for b in cp['buttons']}
    if 'retry' in btn:
        b = btn['retry']; dl += Hd.button(C, xi, y, w, 40, b[0], None, primary=b[3], disabled=not b[2]); y += 48
    if 'hire' in btn:
        b = btn['hire']; dl += Hd.button(C, xi, y, w, 40, b[0], None, disabled=not b[2]); y += 48
    else:
        for i, k in enumerate(('assist', 'standby')):
            b = btn[k]; dl += Hd.button(C, xi + i * (half + 8), y, half, 40, b[0], None, primary=b[3], disabled=not b[2])
        y += 48
        b = btn['parts'] if 'parts' in btn else btn['no_parts']
        dl += Hd.button(C, xi, y, w, 40, b[0], None, primary=b[3], disabled=not b[2]); y += 48
        b = btn['dismiss']; dl += Hd.button(C, xi, y, w, 40, b[0], None, disabled=not b[2]); y += 46
    h = y - y0 + P.PAD - 6
    return Hd.panel(C, x, y0, x + P.PW, y0 + h) + dl, [x, y0, x + P.PW, y0 + h]


# ------------------------------------------------------------------ Tab 维修步骤 card (IF-20, b1 detail overlay 440 wide)
def card_dl(C, x, y0, cd, s, allc, res=1080):
    w = CARD['w']; pad = 20
    dl = []
    y = y0 + pad
    dl.append(D.text(x + pad, y + 14, cd['title'], Z(res, 'cardTitle'), C.c('text.primary'), 'bold', field='detail.repair.title', id='cardTitle'))
    cw = D.text_w('关闭', 'regular', Z(res, 'aux'))
    kdl, kw, kh = cap(C, x + w - pad - cw - 6 - max(kh_of(res), D.text_w('Tab', 'medium', Z(res, 'cap')) + kh_of(res) * 0.5), y + 14 - kh_of(res) / 2, 'Tab', res)
    dl += kdl + [D.text(x + w - pad, y + 14, '关闭', Z(res, 'aux'), C.c('text.secondary'), 'regular', anchor='r', id='aux')]
    y += 44
    for i, st in enumerate(cd['steps']):
        yy = y + 16
        state = st['state']
        if state == 'done':
            dl.append(D.image(x + pad, yy - 10, x + pad + 20, yy + 10, C.icons['ok'], tint=C.c('state.ok')))
        elif state == 'current':
            dl.append(D.poly([(x + pad + 3, yy - 9), (x + pad + 19, yy), (x + pad + 3, yy + 9)], fill=C.c('accent.teal')))
        elif state == 'blocked':
            dl.append(D.image(x + pad, yy - 10, x + pad + 20, yy + 10, C.icons['warning'], tint=C.c('state.warn')))
        else:
            dl.append(D.rect(x + pad + 4, yy - 6, x + pad + 16, yy + 6, stroke=C.c('text.disabled'), width=1.5, cut=0))
        col = C.c('text.disabled') if state == 'done' else C.c('accent.teal') if state == 'current' else C.c('state.warn') if state == 'blocked' else C.c('text.primary')
        dl.append(D.text(x + pad + 30, yy, '%d  %s' % (i + 1, RM.ACTION[st['actionId']]), Z(res, 'step'), col, 'medium' if state in ('current', 'blocked') else 'regular',
                         field='detail.repair.step', id='step'))
        dl.append(D.text(x + pad + 168, yy, RM.STATION_HUD[st['stationId']], Z(res, 'aux'), C.c('text.secondary'), 'regular', field='detail.repair.station', id='aux'))
        txt = RM.step_text(s, st, allc)
        if state == 'blocked':
            y += 32
            dl.append(D.text(x + pad + 30, y + 14, txt, Z(res, 'blocked'), C.c('state.warn'), 'medium', field='detail.repair.blocked', id='blocked'))
        elif txt:
            dl.append(D.text(x + w - pad, yy, txt, Z(res, 'cost'), C.c('state.warn') if st['actionId'] == 'replace' else C.c('text.secondary'), 'medium', anchor='r',
                             field='detail.repair.cost', id='cost'))
        y += 32
    if cd.get('tip'):
        dl.append(D.image(x + pad, y + 6, x + pad + 18, y + 24, C.icons['info'], tint=C.c('text.secondary')))
        dl.append(D.text(x + pad + 26, y + 15, cd['tip'], Z(res, 'aux'), C.c('text.secondary'), 'regular', field='detail.repair.tip', id='aux')); y += 30
    if cd['alternatives']:
        y += 6
        dl.append(D.line(x + pad, y, x + w - pad, y, C.c('stroke.soft'), 1)); y += 12
        dl.append(D.text(x + pad, y + 10, allc['detail.repair.options'], Z(res, 'aux'), C.c('text.secondary'), 'regular', id='aux')); y += 26
        for a in cd['alternatives']:
            name = allc['detail.repair.alt.name.' + {'cold_bypass': 'bypass', 'defer_cooling': 'defer', 'backup': 'backup'}[a['id']]]
            ok = a['ruleAllowed'] or a['active']
            dl.append(D.text(x + pad, y + 12, name, Z(res, 'alt'), C.c('text.primary') if ok else C.c('text.disabled'), 'medium', field='detail.repair.alt', id='alt'))
            dl.append(D.text(x + pad + 104, y + 12, RM.alt_text(s, a, allc), Z(res, 'cost'), C.c('text.secondary') if ok else C.c('text.disabled'), 'regular',
                             field='detail.repair.alt_state', id='cost'))
            y += 28
    if cd['crewSummary']:
        y += 6
        dl.append(D.line(x + pad, y, x + w - pad, y, C.c('stroke.soft'), 1)); y += 12
        dl.append(D.image(x + pad, y + 2, x + pad + 20, y + 22, C.icons['seat'], tint=C.c('text.secondary')))
        dl.append(D.text(x + pad + 30, y + 12, cd['crewSummary'], Z(res, 'aux'), C.c('text.primary'), 'regular', field='detail.repair.crew', id='aux')); y += 30
    if cd['footer']:
        dl.append(D.text(x + pad, y + 10, cd['footer'], Z(res, 'aux'), C.c('text.secondary'), 'regular', field='detail.repair.footer', id='aux')); y += 26
    h = y - y0 + pad - 6
    return Hd.panel(C, x, y0, x + w, y0 + h) + dl, [x, y0, x + w, y0 + h]


# ------------------------------------------------------------------ HUD frame (IF-18) in the view of the state
def frame_dl(C, s, allc, b2, toast_txt, sit, res=1080):
    """The HUD of one state in Slate units; res = 720 raises only the small roles to the MAIN229 floor (layout stays b1)."""
    dl, boxes = [], {}
    h = RM.hud(s, allc)
    nx = h['next']
    sd, sh = situation(C, 32, 32, ('route', sit), (nx['text'], nx['key']) if nx['visible'] else None, res)
    dl += sd; boxes['situation'] = [32, 32, 392, 32 + sh]
    if h['alert']:
        dl += Hd.alert(C, 960, 32, (h['alert']['style'], h['alert']['text'], None, None)); boxes['alert'] = [680, 32, 1240, 80]
    sdl, sbox = strip(C, s, h['keys'], res)                              # b1: seated keys bottom-left, the instrument band stays clear
    dl += sdl; boxes['strip'] = sbox
    if toast_txt:
        ybot = ((92 if h['alert'] else 32) + 44) if s['seated'] else sbox[1] - 12
        tdl, tbox = toast(C, 960, ybot, toast_txt, res); dl += tdl; boxes['toast'] = tbox
    if s['panel'] == 'crew' or (RM.remote_services(s) and s.get('page') == 'crew'):
        cdl, cbox = crew_dl(C, PAGE['x'], PAGE['y'], RM.crew(s, allc, b2), b2, allc, res); dl += cdl; boxes['crew'] = cbox
    if s['tab'] and RM.card(s, allc):
        kdl, kbox = card_dl(C, CARD['x'], CARD['y'], RM.card(s, allc), s, allc, res); dl += kdl; boxes['card'] = kbox
    return dl, boxes, h


# ------------------------------------------------------------------ boards
FLOW = None


def flow_state(sid):
    return [x for x in FLOW['states'] if x['id'] == sid][0]


def st_of(sid, **over):
    ex = dict(flow_state(sid)['example']); ex.update(over)
    return RM.base(**ex)


def transition_toast(sid, allc, **over):
    f = flow_state(sid)
    if not f.get('from'):
        return None, None
    n = RM.Notices(); prev = RM.base(**f['from'])
    if RM.fault_active(prev):
        n.load(prev)
    evs = n.step(prev, st_of(sid, **over), f['ctx'], allc)
    t = [e['toast'] for e in evs if e['toast']]
    return (t[0] if t else None), ' / '.join(e['journalText'] for e in evs) or None


def inset(C, kind, s, allc, b2, toast_txt=None, sit='导航接管 · 远望站'):
    """Band insets: a device screen at half size, the crew page, the Tab card, or the HUD of a variant state (situation + alert + toast)."""
    if kind.startswith('device:'):
        d = RM.device(s, kind.split(':')[1], allc)
        return D.render(device_dl(C, d), 1024, 512, 0.5), device_dl(C, d), (1024, 512)
    if kind == 'crew':
        cdl, cbox = crew_dl(C, 0, 0, RM.crew(s, allc, b2), b2, allc)
        return D.render(cdl, 380, cbox[3] + 2, 1.0), cdl, (380, cbox[3] + 2)
    if kind == 'card':
        kdl, kbox = card_dl(C, 0, 0, RM.card(s, allc), s, allc)
        return D.render(kdl, CARD['w'], kbox[3] + 2, 1.0), kdl, (CARD['w'], kbox[3] + 2)
    if kind == 'hud':
        h = RM.hud(s, allc); nx = h['next']
        dl, sh = situation(C, 0, 0, ('route', sit), (nx['text'], nx['key']) if nx['visible'] else None, 1080)
        y = sh + 10; wmax = 360
        if h['alert']:
            dl += Hd.alert(C, 280, y, (h['alert']['style'], h['alert']['text'], None, None)); y += 58; wmax = 560
        if toast_txt:
            tdl, tbox = toast(C, 280, y + 44, toast_txt, 1080); dl += tdl; y += 54; wmax = max(wmax, tbox[2])
        return D.render(dl, int(wmax) + 2, int(y) + 2, 1.0), dl, (int(wmax) + 2, int(y) + 2)
    raise ValueError(kind)


def wrap(t, weight, size, maxw):
    out, cur = [], ''
    for ch in t:
        if D.text_w(cur + ch, weight, size) > maxw and cur:
            out.append(cur); cur = ch.lstrip()
        else:
            cur += ch
    return out + ([cur] if cur else [])


def board(C, root, out, spec, allc, b2, log):
    s = st_of(spec['state'], **spec.get('over', {}))
    toast_txt, journal = transition_toast(spec['state'], allc, **spec.get('over', {})) if spec.get('toast', True) else (None, None)
    bg = background(root, spec['bg'])
    fdl, boxes, h = frame_dl(C, s, allc, b2, toast_txt, spec['situation'])
    frame = bg.convert('RGBA'); frame.alpha_composite(D.render(fdl, 1920, 1080))
    sv = os.path.join(out, 'source', 'svg', spec['id']); os.makedirs(sv, exist_ok=True)
    open(os.path.join(sv, 'hud.svg'), 'w', encoding='utf-8').write(D.to_svg(fdl, 1920, 1080, spec['id'] + ' HUD (Slate units)'))
    # band insets (each may use a variant state)
    ins = []
    for it in spec['insets']:
        si = st_of(it['state'], **it.get('over', {})) if it.get('state') else st_of(spec['state'], **dict(spec.get('over', {}), **it.get('over', {})))
        tt = transition_toast(it['state'], allc, **it.get('over', {}))[0] if it.get('toast') else None
        im, dl, size = inset(C, it['kind'], si, allc, b2, tt)
        name = it['kind'].replace(':', '-') + ('-' + it['state'] if it.get('state') else '')
        open(os.path.join(sv, name + '.svg'), 'w', encoding='utf-8').write(D.to_svg(dl, size[0], size[1], spec['id'] + ' ' + name))
        ins.append((it['title'], im))
    W = 1920; x, y, rowh = 24, 1080 + 18, 0
    place = []
    for title, im in ins:
        if x + im.width > W - 24:
            x = 24; y += rowh + 46; rowh = 0
        place.append((title, im, x, y)); x += im.width + 24; rowh = max(rowh, im.height)
    if x <= W - 24 - 700:                                                # room left in the last row of insets: list beside it
        owners_x, owners_y = max(x, 1100) if y == 1080 + 18 else x, y
    else:                                                                # otherwise below the insets
        owners_x, owners_y = 24, y + rowh + 46
    cp = RM.crew(s, allc, b2)
    items = [('HUD 下一步', h['next']['text'] or ('隐藏（终端已打开）' if s['panel'] else '无（航行信息照常）')),
             ('HUD 警示条', h['alert']['text'] if h['alert'] else '无'), ('通知', toast_txt or '不弹'), ('日志', journal or '—'),
             ('船员页', ' · '.join(t for t in (cp['status'][1], cp.get('reason') or cp.get('job') or '') if t)),
             ('按键条', '  '.join('%s %s' % k for k in h['keys']))]
    ow = W - owners_x - 24
    owners_h = 38 + sum(26 * len(wrap(v, 'regular', 18, ow - 164)) + 6 for _, v in items)
    band_h = max(y + rowh - 1080 + 30, owners_y + owners_h - 1080) + 110
    img = Image.new('RGB', (W, 1080 + band_h), (13, 20, 24)); img.paste(frame.convert('RGB'), (0, 0))
    dr = ImageDraw.Draw(img)
    for title, im, ix, iy in place:
        dr.text((ix, iy), title, font=D.font('regular', 18), fill=(169, 188, 186))
        img.paste(im.convert('RGB'), (ix, iy + 28), im if im.mode == 'RGBA' else None)   # transparent corners keep the band colour
    oy = owners_y
    dr.text((owners_x, oy), '这一刻各处显示什么', font=D.font('medium', 22), fill=(232, 239, 236)); oy += 38
    for k, v in items:
        dr.text((owners_x, oy), k, font=D.font('regular', 18), fill=(169, 188, 186))
        for ln in wrap(v, 'regular', 18, ow - 164):
            dr.text((owners_x + 140, oy), ln, font=D.font('regular', 18), fill=(232, 239, 236)); oy += 26
        oy += 6
    hb = 1080 + band_h
    dr.text((24, hb - 92), CAPTION + '　' + spec['title'], font=D.font('medium', 22), fill=(232, 239, 236))
    dr.text((24, hb - 58), '背景只读：%s；%s。' % (SHOTS[spec['bg']][0], SHOT_NOTE[spec['bg']]), font=D.font('regular', 16), fill=(169, 188, 186))
    dr.text((24, hb - 32), '数值为演示（倒计时、余额、进度秒数）；状态组合、可用操作与文字均由 rc_model.py 按现有规则生成。', font=D.font('regular', 16), fill=(169, 188, 186))
    name = '%s.png' % spec['id']
    img.save(os.path.join(out, 'previews', name), optimize=True)
    # 720p: the same layout at DPI 720 / 1080 with the small roles raised to the floor (frame built again with res = 720)
    f7dl, boxes7, _ = frame_dl(C, s, allc, b2, toast_txt, spec['situation'], 720)
    f720 = bg.resize((1280, 720), Image.LANCZOS).convert('RGBA'); f720.alpha_composite(D.render(f7dl, 1920, 1080, 720 / 1080))
    os.makedirs(os.path.join(out, 'reports', 'layout-720p'), exist_ok=True)
    f720.convert('RGB').save(os.path.join(out, 'reports', 'layout-720p', '%s-720p.png' % spec['id']), optimize=True)
    open(os.path.join(sv, 'hud-720p.svg'), 'w', encoding='utf-8').write(D.to_svg(f7dl, 1920, 1080, spec['id'] + ' HUD 720p (Slate units, DPI 0.667)'))
    log.append({'sheet': name, 'board': spec['id'], 'state': spec['state'], 'views': spec['views'], 'background': SHOTS[spec['bg']][0], 'view': s['view'],
                'boxes': boxes, 'boxes720': {k: [round(v * 720 / 1080, 1) for v in b] for k, b in boxes7.items()},
                'insets': [{'title': t, 'kind': it['kind'], 'state': it.get('state', spec['state'])} for (t, _), it in zip(ins, spec['insets'])],
                'toast': toast_txt, 'journal': journal, 'hudNext': h['next']['text'], 'alert': h['alert']['text'] if h['alert'] else None})


SIT = '导航接管 · 远望站'
BOARDS = [
 {'id': 'RC2-A-player-pump-card', 'state': 'P3b', 'over': {'tab': True}, 'bg': 'pump', 'situation': SIT, 'views': ['玩家泵故障完整步骤卡'], 'toast': False,
  'title': '玩家泵故障 · 完整步骤卡：泵芯已提前领取，站在冷却泵组前（自由航次当场扣；委托航次见右侧）',
  'insets': [{'kind': 'device:pump', 'title': '设备屏 · 冷却泵组（世界屏，半尺寸）'}, {'kind': 'device:engineering', 'title': '设备屏 · 系统诊断台'},
             {'kind': 'card', 'state': 'P3d', 'over': {'tab': True}, 'title': 'Tab 卡 · 委托航次余额 60 CR（结算扣，可换）'}]},
 {'id': 'RC2-B-fan-legacy', 'state': 'P2a', 'over': {'tab': True}, 'bg': 'crew0', 'situation': SIT, 'views': ['风机两步卡', '旧fault兼容'], 'toast': False,
  'title': '风机两步卡（已诊断，下一步复位风机）；右侧为旧档 fault 流程的同一套控件',
  'insets': [{'kind': 'device:engineering', 'title': '设备屏 · 系统诊断台（风机）'}, {'kind': 'card', 'state': 'L1', 'over': {'tab': True}, 'title': 'Tab 卡 · 旧 fault 流程（无冷链 / 轮机员）'},
             {'kind': 'device:pump', 'state': 'L1', 'title': '设备屏 · 冷却泵组（旧 fault）'}]},
 {'id': 'RC2-C-crew-world', 'state': 'C2', 'bg': 'crew2', 'situation': SIT, 'views': ['轮机员实际工作/世界屏'], 'toast': False,
  'title': '轮机员在冷却泵组作业 · 你站在旁边看世界屏（未打开终端，进度按已提交值阶梯更新）',
  'insets': [{'kind': 'device:pump', 'title': '设备屏 · 冷却泵组（2 / 4 秒，已提交）'}, {'kind': 'device:engineering', 'title': '设备屏 · 系统诊断台'},
             {'kind': 'device:pump', 'state': 'C2u', 'title': '读档后未采样到岗：只说负责，不爬条'}, {'kind': 'crew', 'title': '打开船员管理时他会暂缓（同一状态行）', 'state': 'C2', 'over': {'panel': 'crew'}}]},
 {'id': 'RC2-D-terminal-pause', 'state': 'PA', 'bg': 'crew1', 'situation': SIT, 'views': ['打开终端后的暂停进度'], 'toast': False,
  'title': '你打开了系统诊断台终端：轮机员暂停，进度停在已提交的 2 / 4 秒，HUD 下一步隐藏',
  'insets': [{'kind': 'device:engineering', 'title': '设备屏 · 系统诊断台（已打开）'}, {'kind': 'device:pump', 'title': '设备屏 · 冷却泵组（暂缓）'},
             {'kind': 'crew', 'state': 'C2', 'over': {'panel': 'crew'}, 'title': '船员页（打开船员管理时同样暂缓）'}]},
 {'id': 'RC2-E-auth', 'state': 'C3', 'over': {'panel': 'crew'}, 'bg': 'crew1', 'situation': SIT, 'views': ['等待授权/权限不可用'],
  'title': '待授权：在船员管理终端，主按钮就是解决办法；额度用完时不高亮授权；驾驶位不能远程授权',
  'insets': [{'kind': 'crew', 'state': 'C6', 'title': '船员页 · 额度已用完（授权不可执行，不高亮）'}, {'kind': 'hud', 'state': 'C3x', 'title': '驾驶位（航行中）：指向船员管理终端'},
             {'kind': 'device:equipment', 'title': '设备屏 · 备件柜'}]},
 {'id': 'RC2-F-funds-backup', 'state': 'P3c', 'over': {'tab': True, 'backup_left': 0.0, 'temperature': 7.2}, 'bg': 'pump', 'situation': SIT,
  'views': ['余额不足与保冷耗尽', '修复后仍过热降温'], 'toast': False,
  'title': '自由航次余额 60 CR：换泵不可执行，只推荐真实可用的旁路；应急保冷已耗尽；右侧为修好后仍超温',
  'insets': [{'kind': 'device:pump', 'title': '设备屏 · 冷却泵组（换泵无键位，写明原因）'}, {'kind': 'hud', 'state': 'C4', 'toast': True, 'title': '轮机员负责时：余额不足 + 保冷耗尽'},
             {'kind': 'hud', 'state': 'P8', 'title': '复测后柜温 9.6 °C：警示条保持超温'}, {'kind': 'device:cargo', 'state': 'P8', 'title': '设备屏 · 装卸与冷藏（降温中）'}]},
 {'id': 'RC2-G-takeover', 'state': 'T1', 'bg': 'crew0', 'situation': SIT, 'views': ['玩家接管/交还'],
  'title': '玩家接管：你在系统诊断台隔离了回路，轮机员停手；船员页“委派维修”即交还',
  'insets': [{'kind': 'device:engineering', 'state': 'C7', 'over': {'phase': 'working', 'route_blocked': False, 'progress': 1.0}, 'title': '接管前 · 系统诊断台（会接管的操作带标签）'},
             {'kind': 'crew', 'over': {'panel': 'crew'}, 'title': '接管后 · 船员页（委派维修 = 交还）'}, {'kind': 'hud', 'state': 'T3', 'title': '交还后：轮机员前往备件柜'}]},
 {'id': 'RC2-H-save-retry', 'state': 'C9', 'bg': 'crew0', 'situation': SIT, 'views': ['保存失败未生效及重试'],
  'title': '轮机员保存失败：这一步未生效，冷却仍故障；重试只允许离开界面后再试，不显示成功',
  'insets': [{'kind': 'crew', 'state': 'RT', 'title': '按“重试保存”后（界面仍开着：暂缓，不说成功）'}, {'kind': 'device:engineering', 'title': '设备屏 · 系统诊断台（停在复测）'},
             {'kind': 'crew', 'state': 'C9r', 'title': '换泵提交失败后你自己换好：仍按失败上下文写'},
             {'kind': 'hud', 'state': 'SF1', 'over': {'panel': ''}, 'toast': True, 'title': '你自己的操作保存失败（一定提示）'}]},
]


# ------------------------------------------------------------------ data products
def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def resolve(root, needles):
    out = []
    for n in needles:
        f, lit = n.split('#', 1)
        t = open(os.path.join(root, RTDIR + f), encoding='utf-8', errors='replace').read(); k = t.find(lit)
        out.append('%s:%d' % (f, t.count('\n', 0, k) + 1) if k >= 0 else None)
    return out


def write_csv(path, rows, cols):
    with open(path, 'w', encoding='utf-8-sig', newline='') as fh:
        wr = csv.writer(fh); wr.writerow(cols)
        for r in rows:
            wr.writerow([r.get(c, '') if not isinstance(r.get(c), list) else ' '.join(r.get(c)) for c in cols])


def snapshot(s, allc, b2):
    """Everything the interface reads for one state (IF-15..20) plus what each surface shows: the expected output of a fixture."""
    return {'plan': RM.plan(s), 'engineer': RM.engineer(s), 'hud': RM.hud(s, allc),
            'actions': {st: RM.station_actions(s, st) for st in ('engineering', 'pump', 'equipment', 'cargo')},
            'devices': {st: RM.device(s, st, allc) for st in ('engineering', 'pump', 'equipment', 'cargo')},
            'crew': RM.crew(s, allc, b2), 'card': RM.card(s, allc),
            'cardText': None if not RM.card(s, allc) else {'steps': [RM.step_text(s, x, allc) for x in RM.card(s, allc)['steps']],
                                                           'alternatives': [RM.alt_text(s, x, allc) for x in RM.card(s, allc)['alternatives']]}}


def run_sequence(seq, allc):
    n = RM.Notices(); out = []
    prev = None
    for stp in seq['steps']:
        cur = RM.base(**stp['state'])
        if stp.get('load'):
            n.load(cur); evs = []
        else:
            evs = n.step(prev, cur, stp['ctx'], allc)
        out.append({'toasts': [e['toast'] for e in evs if e['toast']], 'events': [e['eventId'] for e in evs], 'journal': [e['journalText'] for e in evs],
                    'faultKeys': [e['faultKey'] for e in evs]})
        prev = cur
    return out


def bindings():
    """IF field -> widget slot, with the copy IDs, the condition and the refresh rule (MAIN228 contract)."""
    B = lambda w, f, c, cond, ref='same snapshot revision': {'widget': w, 'fields': f, 'copyIds': c, 'condition': cond, 'refresh': ref}
    return [
     B('hud.situation.next', ['IF-18 next.visible', 'next.owner', 'next.copyId', 'next.targetStationId', 'next.commandId'],
       ['hud.next.repair', 'hud.next.repair_choose', 'hud.next.repair_deferred', 'hud.next.crew_working', 'hud.next.crew_moving', 'hud.next.crew_unknown', 'hud.next.crew_wait_auth',
        'hud.next.crew_limit', 'hud.next.crew_blocked', 'hud.next.crew_stopped', 'hud.next.blocked', 'hud.next.board', 'hud.next.wait_cargo'],
       'hidden while a device terminal or the crew page is really open (G.Panel), or a modal is up; precedence = flow/rc_flow.json hudNextPrecedence'),
     B('hud.situation.next.reason', ['IF-15 blockedReasonId', 'IF-16 phaseId'], ['hud.next.reason.funds', 'hud.next.reason.missing_part', 'hud.next.reason.material_budget',
        'hud.next.reason.spare_used', 'hud.next.reason.conditions'], 'promptKind = blocked, or engineer phase funds / materials / budget without an allowed parts command'),
     B('hud.situation.next.alt', ['IF-15 recommendedActionId', 'IF-19 ruleAllowed'], ['hud.next.alt.bypass', 'hud.next.alt.backup', 'hud.next.alt.none'],
       'cold_bypass / backup only when ruleAllowed; otherwise 查看维修步骤 with the Tab key cap'),
     B('hud.situation.next.place', ['IF-18 next.targetStationId', 'G.RemoteServices'], [], '船员页 only while RemoteServices is true now, else 船员管理'),
     B('hud.alert', ['IF-18 alert.id', 'alert.seconds', 'alert.temperatureC'], ['hud.alert.cold_overtemp', 'hud.alert.cold_backup', 'hud.alert.cold_fault', 'hud.alert.save_failed'],
       'b1 safety alerts first; over 8 °C wins over the backup countdown; no M / station', 'state change immediately; seconds and temperature at most 1 Hz, ceil, no UI countdown'),
     B('hud.keys.tab', ['IF-20 keyLabel', 'IF-20 available'], ['hud.keys.repair_card'], 'faultActive and no save problem; M only where the view supports it (walking)'),
     B('hud.toast', ['IF-17 eventId', 'toastPolicy', 'faultKey', 'episode', 'result', 'copyId'],
       ['notice.cold.pump', 'notice.cold.fan', 'notice.crew.need_auth', 'notice.crew.need_cash', 'notice.crew.need_part', 'notice.crew.need_limit', 'notice.crew.blocked',
        'notice.crew.done', 'notice.crew.unsaved', 'notice.crew.unsaved_progress', 'notice.repair.unsaved', 'notice.crew.cmd_save_failed', 'notice.cold.backup_out'],
       'success steps and takeover: journal only; failures always; dedupe by in-memory faultKey + kind (+ reason + episode for waits); load = baseline, no replay',
       'event edge, once per consumer by sequence'),
     B('journal', ['IF-17 journalText', 'actor', 'persistJournal'], ['journal.player.step', 'journal.crew.step', 'journal.crew.diagnosed', 'journal.crew.takeover', 'journal.player.unsaved',
        'journal.crew.unsaved', 'journal.crew.unsaved_progress', 'journal.crew.unsaved_unknown', 'journal.crew.retry', 'journal.repair.recovered'],
       'every event with its actor; failure and retry lines are session records only (no write to a rejected save); old journal strings shown unchanged', 'event edge'),
     B('device.status', ['IF-15 faultActive', 'responseId', 'eventId'], [], 'b2 header chip; legacy uses fault_step', 'state change immediately'),
     B('device.steps', ['IF-15 stepIndex', 'eventId'], [], 'pump 4 steps, fan 2, legacy pump 4'),
     B('device.cause', ['IF-15 stepIndex', 'eventId'], [], 'faultActive'),
     B('device.next', ['IF-15 promptKind', 'canonicalActionId', 'targetStationId'], ['device.row.next', 'device.next.choose', 'device.next.deferred'],
       'player responsible and the next step is elsewhere, or choose / deferred'),
     B('device.crew', ['IF-16 phaseId', 'actionId', 'targetStationId', 'attendanceKnown', 'atStation', 'suspended', 'suspendReasonId', 'saveFailed'],
       ['device.row.crew', 'device.crew.moving', 'device.crew.working', 'device.crew.elsewhere', 'device.crew.paused', 'device.crew.elsewhere_paused', 'device.crew.unknown',
        'device.crew.wait_auth', 'device.crew.wait_cash', 'device.crew.wait_part', 'device.crew.wait_limit', 'device.crew.blocked', 'device.crew.stopped',
        'device.crew.stopped_progress', 'device.crew.stopped_unknown'] +
       ['device.crew.suspend.' + k for k in ('terminal', 'pause', 'report', 'readonly', 'exit_save')],
       'engineer responsible (or stopped by a save failure); replaces the next row'),
     B('device.crew.progress', ['IF-16 progressSeconds', 'durationSeconds', 'progress01', 'canAnimateProgress'], [],
       'only on the screen of the station he works at; committed value only; canAnimateProgress = false -> hatched (paused) style',
       'committed progress at most 10 Hz; no wall-clock interpolation'),
     B('device.actions', ['IF-19 id', 'key', 'ruleAllowed', 'accessAllowed', 'enabled', 'reasonId', 'takeoverTagVisible', 'costCr', 'paymentMode'],
       ['device.tag.cost_pay.on_success', 'device.tag.cost_pay.at_settlement', 'device.tag.spare', 'effect.bypass.short', 'effect.defer.bypassed', 'device.tag.defer_unbypassed',
        'effect.defer.backup', 'effect.defer.bypass_backup', 'effect.defer.at_limit', 'effect.defer.bypass_at_limit',
        'device.tag.takeover', 'device.reason.funds', 'device.reason.need_spare', 'device.reason.spare_used', 'device.reason.conditions'],
       'WFView::Actions order and number keys; supplementary disabled items (replace without spare / funds / spare used) have no key'),
     B('device.equipment', ['session spare', 'spare_issued'], ['device.equipment.status.in_cabinet', 'device.equipment.status.taken', 'device.equipment.status.used',
        'device.equipment.in_cabinet', 'device.equipment.taken', 'device.equipment.used', 'device.equipment.free'], 'spare = in hand; spare_issued = taken this voyage'),
     B('device.cargo', ['IF-18 alert.temperatureC', 'voyage.quality', 'WFCold::Active'], ['device.cargo.trend.cooling', 'device.cargo.trend.warming'],
       'trend only while the cold chain is active (targets of WFCold::Advance)', 'at most 1 Hz'),
     B('crew.status', ['IF-16 phaseId', 'suspended', 'suspendReasonId', 'attendanceKnown', 'saveFailed'],
       ['page.crew.status.paused.' + k for k in ('terminal', 'pause', 'report', 'readonly', 'exit_save')] + ['page.crew.status.unknown', 'page.crew.save_failed'] +
       ['page.crew.status.' + k for k in ('none', 'player', 'blocked', 'wait_auth', 'limit', 'no_part', 'no_cash', 'working', 'moving', 'done', 'idle')],
       'b2 chip words in the same status row; paused = hatched and replaces 正在检修 (MAIN229 RT / PA)'),
     B('crew.duty', ['IF-16 assist', 'held'], ['page.crew.duty_on', 'page.crew.duty_off', 'page.crew.duty_taken'], 'employed'),
     B('crew.job', ['IF-16 actionId', 'targetStationId', 'progressSeconds', 'durationSeconds', 'canAnimateProgress'], ['page.crew.job.working', 'page.crew.job.moving', 'page.crew.job.planned'],
       'engineer responsible and not waiting', 'committed progress at most 10 Hz'),
     B('crew.reason', ['IF-16 phaseId', 'saveFailed', 'failureContext.actionId', 'failureContext.kind', 'budgetRemainingCr'],
       ['page.crew.reason.' + k for k in ('wait_auth', 'no_cash', 'no_part', 'limit', 'limit_spent', 'blocked', 'stopped', 'stopped_progress', 'stopped_unknown')],
       'wait or save failure; the failed action comes from the failure context locked at the failure, never from the current next step (MAIN229 item 6)'),
     B('crew.wage_parts', ['IF-16 escrowCr', 'wageCr', 'partsAuthorized', 'budgetCr', 'spentCr', 'budgetRemainingCr'], ['page.crew.wage', 'page.crew.parts', 'page.crew.parts_spent', 'page.crew.parts_off_line'],
       'escrow read from engineer.escrow, never filled from docked'),
     B('crew.buttons', ['IF-16 commands[].enabled', 'commands[].isPrimary'], ['page.crew.retry', 'page.crew.assist', 'page.crew.standby', 'page.crew.authorize', 'page.crew.revoke', 'page.crew.dismiss', 'page.crew.hire'],
       'enabled = EngineerCommandAllowed; isPrimary only on an enabled resolving command (parts for permission / budget, retry for a save failure)'),
     B('card.title', ['IF-20 titleCopyId', 'available'], ['detail.repair.title', 'detail.repair.event.pump', 'detail.repair.event.fan'], 'faultActive (legacy included)'),
     B('card.steps', ['IF-20 steps[].actionId', 'stationId', 'state', 'costCr', 'paymentMode', 'reasonId'],
       ['detail.repair.cost.free', 'detail.repair.cost.pay.on_success', 'detail.repair.cost.pay.at_settlement'] + ['detail.repair.blocked.' + k for k in ('funds', 'spare_used', 'need_spare', 'readonly', 'conditions')],
       'state by shape: done ✓, current ▶, todo □, blocked ⚠ + reason line; spare done by spare_issued'),
     B('card.alternatives', ['IF-20 alternatives[] (IF-19 ruleAllowed, active, reasonId, effectCopyId)'],
       ['detail.repair.options'] + ['detail.repair.alt.name.' + k for k in ('bypass', 'defer', 'backup')] + ['detail.repair.alt.available.' + k for k in ('bypass', 'defer', 'backup')] +
       ['detail.repair.alt.active.' + k for k in ('bypass', 'defer', 'backup')] + ['detail.repair.alt.reason.' + k for k in ('needs_diagnosis', 'after_replace', 'backup_empty', 'docked', 'no_cargo', 'no_need', 'readonly', 'conditions')],
       'information only, no buttons in the card; none for legacy', 'backup seconds at most 1 Hz'),
     B('card.crew', ['IF-20 crewSummary (IF-16)'], ['detail.repair.crew_unhired', 'detail.repair.crew_on', 'detail.repair.crew_off', 'detail.repair.crew_taken', 'detail.repair.crew_stopped',
        'detail.repair.crew_paused', 'detail.repair.parts.on', 'detail.repair.parts.off'], 'modern faults only'),
     B('card.footer', ['IF-20 footerCopyId', 'backupSeconds'], ['detail.repair.quality', 'detail.repair.spare_early'], 'modern cold cargo only; spare tip before step 2 while not taken'),
    ]


def layout(log):
    return {
     'id': 'ART-UI-02-P2 layout', 'units': {'hud': 'Slate units, 1920x1080 reference, DPI = shortest side / 1080 (720p = 0.667)', 'device': '1024x512 widget px (WFUI226 screens)'},
     'resolutions': {'1080p': {'size': [1920, 1080], 'scale': 1.0, 'safeMargin': 24}, '720p': {'size': [1280, 720], 'scale': 720 / 1080, 'safeMargin': 16}},
     'hud': {'situation': {'x': 32, 'y': 32, 'w': 360, 'nextTextX': 42, 'nextMaxWidth': 304, 'nextFont': [15, 'medium'], 'keycapAfterText': True, 'source': 'b1 layout.json hud.situation'},
             'alert': {'center': 960, 'y': 32, 'w': 560, 'h': 48, 'textMaxWidth': 470, 'source': 'b1'},
             'strip': {'walking': 'bottom centre, y = 1048', 'seated': 'bottom-left x = 32 (b1 seatedAnchor)', 'keys': 'M 导览 (walking only) + Tab 维修步骤'},
             'toast': {'walking': 'above the strip', 'seated': 'top centre y = 32, or 92 under an alert (b1)', 'maxWidth': 560},
             'page': dict(PAGE, note='crew page, b1 hud.page; only when the crew terminal is open or RemoteServices'),
             'card': dict(CARD, note='b1 hud.detail; Tab toggles DetailsVisible only'),
             'seatedSafeBand': {'rect': SEATED_BAND, 'source': 'ART-UI-01 b1 source/ui_check.py: the main instrument visible in the seated view; no HUD box may enter it'}},
     'device': {'canvas': [1024, 512], 'zones': {'header': DZ['header'], 'steps': DZ['steps'], 'causeRowY': DZ['cause'], 'crewOrNextRowY': DZ['row'],
                'rowsY': [DZ['rows0'] + DZ['rowStep'] * i for i in range(3)], 'progressBar': [DZ['bar'][0], DZ['row'] + 28, DZ['bar'][1], DZ['row'] + 36],
                'actions': [24, DZ['actionsTop'], 1000, DZ['actionsBottom']], 'actionRowHeight': DZ['actionRow'], 'maxActions': 3}},
     'crewPage': {'width': 380, 'source': 'b2 page.crew + ART-UI-02 lines (duty, job + progress, reason, wage, parts)'},
     'boards': {s['board']: {'view': s['view'], '1080p': s['boxes'], '720p': s['boxes720']} for s in log}}


def main(src, out, root):
    global FLOW
    spec, icons, reused, extra = U.load(src, root)
    C = S.Ctx(spec['tokens'], icons)
    rc, b2, b1, allc = copies(src, root)
    FLOW = json.load(open(os.path.join(src, 'rc_flow.json'), encoding='utf-8'))
    for sub in ('previews', 'copy', 'flow', 'reports', 'source', 'data', 'fixtures/states', 'fixtures/expected'):
        os.makedirs(os.path.join(out, sub), exist_ok=True)
    log = []
    for b in BOARDS:
        board(C, root, out, b, allc, b2, log)
    # copy table (stable IDs, fields, supersedes, code source as File:line, the IF it binds to)
    rows = json.load(open(os.path.join(src, 'rc_copy.json'), encoding='utf-8'))
    json.dump(rows, open(os.path.join(out, 'copy', 'copy-table-p2.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    write_csv(os.path.join(out, 'copy', 'copy-table-p2.csv'),
              [dict(r, codeSourceLines=' '.join(x or 'MISSING' for x in resolve(root, r['codeSource']))) for r in rows['rows']],
              ['id', 'surface', 'scene', 'old', 'new', 'fields', 'supersedes', 'interface', 'change', 'codeSourceLines', 'note'])
    # flow spec + state table
    shutil.copy2(os.path.join(src, 'rc_flow.json'), os.path.join(out, 'flow', 'rc_flow.json'))
    st_rows = []
    for f in FLOW['states']:
        s = RM.base(**f['example']); h = RM.hud(s, allc); cp = RM.crew(s, allc, b2); pl = RM.plan(s)
        t, j = transition_toast(f['id'], allc)
        st_rows.append({'stateId': f['id'], 'name': f['name'], 'owner': pl['owner'], 'prompt': pl['promptKind'], 'next': h['next']['text'] or ('隐藏' if s['panel'] else '—'),
                        'alert': h['alert']['text'] if h['alert'] else '—', 'toast': t or '不弹', 'journal': j or '—',
                        'crew': ' · '.join(x for x in (cp['status'][1], cp.get('reason') or cp.get('job') or '') if x),
                        'codeSource': ' '.join(x or 'MISSING' for x in resolve(root, f['codeSource'])), 'reachability': f['reachability'], 'note': f.get('note', '')})
    write_csv(os.path.join(out, 'flow', 'state-table.csv'), st_rows, ['stateId', 'name', 'owner', 'prompt', 'next', 'alert', 'toast', 'journal', 'crew', 'codeSource', 'reachability', 'note'])
    # fixtures: inputs and expected outputs of every flow state; hand-written contract cases; event sequences
    for f in FLOW['states']:
        s = RM.base(**f['example'])
        json.dump({'id': f['id'], 'name': f['name'], 'input': f['example'], 'normalized': s}, open(os.path.join(out, 'fixtures', 'states', f['id'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        json.dump(snapshot(s, allc, b2), open(os.path.join(out, 'fixtures', 'expected', f['id'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    shutil.copy2(os.path.join(src, 'rc_cases.json'), os.path.join(out, 'fixtures', 'cases.json'))
    seqs = json.load(open(os.path.join(src, 'rc_events.json'), encoding='utf-8'))
    for q in seqs['sequences']:
        q['actual'] = run_sequence(q, allc)
    json.dump(seqs, open(os.path.join(out, 'fixtures', 'events.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # bindings, layout, contract reference, reused assets
    json.dump({'id': 'ART-UI-02-P2 bindings', 'contract': CONTRACT, 'bindings': bindings()}, open(os.path.join(out, 'data', 'bindings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(layout(log), open(os.path.join(out, 'layout.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    c = json.load(open(os.path.join(root, CONTRACT), encoding='utf-8')); r9 = json.load(open(os.path.join(root, REVIEW), encoding='utf-8'))
    json.dump({'contract': {'path': CONTRACT, 'sha256': sha(os.path.join(root, CONTRACT)), 'id': c['id'], 'revision': c['revision'], 'status': c['status'],
                            'runtimeImplemented': c['runtimeImplemented'], 'sourcePackage': c['sourcePackage']},
               'review': {'path': REVIEW, 'sha256': sha(os.path.join(root, REVIEW)), 'id': r9['id'], 'status': r9['status'], 'sourcePackage': r9['sourcePackage'],
                          'baseContract': r9['baseContract']},
               'corrections': list(FLOW['corrections']) + ['MAIN229 item 5', 'MAIN229 item 6', 'MAIN229 P7/C8', 'MAIN229 C9/SF1/SF3', 'MAIN229 RT/PA', 'E229-TOOL', 'MAIN229 font720'],
               'requiredViews': list(FLOW['requiredViews'])},
              open(os.path.join(out, 'contract-reference.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    fonts = [{'key': k, 'kind': 'font', 'path': spec['fonts']['dir'] + '/' + spec['fonts'][k], 'sha256': sha(os.path.join(root, spec['fonts']['dir'], spec['fonts'][k]))} for k in ('regular', 'medium', 'bold')]
    refs = [{'key': 'contract', 'kind': 'contract', 'path': CONTRACT, 'sha256': sha(os.path.join(root, CONTRACT))},
            {'key': 'review', 'kind': 'contract-review', 'path': REVIEW, 'sha256': sha(os.path.join(root, REVIEW))},
            {'key': 'p0-model', 'kind': 'source', 'path': P0COPY.replace('copy/copy-table-p0.json', 'source/rc_model.py'),
             'sha256': sha(os.path.join(root, P0COPY.replace('copy/copy-table-p0.json', 'source/rc_model.py')))},
            {'key': 'b1-copy', 'kind': 'copy-table', 'path': UI01 + '/staging-b1/copy/copy-table-b1.json', 'sha256': sha(os.path.join(root, UI01, 'staging-b1/copy/copy-table-b1.json'))},
            {'key': 'b2-copy', 'kind': 'copy-table', 'path': UI01 + '/staging-b2/copy/copy-table-b2.json', 'sha256': sha(os.path.join(root, UI01, 'staging-b2/copy/copy-table-b2.json'))},
            {'key': 'p0-copy', 'kind': 'copy-table', 'path': P0COPY, 'sha256': sha(os.path.join(root, P0COPY))}]
    refs += [{'key': k, 'kind': 'screenshot', 'path': v[0], 'sha256': sha(os.path.join(root, v[0]))} for k, v in SHOTS.items()]
    json.dump({'note': 'Read-only inputs, each by path and SHA-256. No new PNG / FBX / Niagara: icons are the existing HUD set, fonts the existing HarmonyOS Sans SC.',
               'assets': reused + fonts, 'references': refs, **extra}, open(os.path.join(out, 'reused-assets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for f in os.listdir(src):
        if f.endswith(('.py', '.json')):
            shutil.copy2(os.path.join(src, f), os.path.join(out, 'source', f))
    json.dump({'note': CAPTION + '; read-only captures', 'sheets': log}, open(os.path.join(out, 'reports', 'sheets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('RC_BUILD_P2 ok', len(log), 'boards', len(rows['rows']), 'copy rows', len(FLOW['states']), 'fixtures')


if __name__ == '__main__':
    main(*sys.argv[1:4])
