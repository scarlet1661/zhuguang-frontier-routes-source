# ART-UI-02-P1 (Claude): CPU boards for the repair teaching / engineer collaboration plan (presentation only).
# Every visible line comes from rc_model.py (the rules of rc_flow.json) and the copy tables (rc_copy.json + ART-UI-01 b1 / b2,
# read only). Backgrounds are existing Shipping captures (read only) with the old HUD filled from surrounding pixels.
# Writes into <out>: copy/, flow/, previews/, source/ (SVG of the device screens, crew page and card), reports/.
# Usage: python rc_build.py <source dir> <out dir> <游戏 root>
import sys, os, json, re, shutil, csv
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import ui_dl as D, ui_common as U, ui_screens as S, ui_hud as Hd, ui_devices as DV, ui_pages as P, rc_model as RM

FONT = Hd.FONT
CAPTION = 'CPU 合成设计图（非实机验收）'
UI01 = 'Starship-Interior/artifacts/gameplay-art/ART-UI-01-interface-rebuild-v1'
EV = 'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/'
# capture, old-HUD rectangles in its own 1600x900 pixels (measured + margin), crop (None = whole frame)
SHOTS = {'pump': (EV + '20261027-141205-957da1ac/signage-13.png', [(20, 22, 334, 172), (620, 836, 980, 882), (776, 396, 922, 428)], None),
         'crew0': (EV + '20261029-140950-aef1c961/crew-flow-00.png', [(20, 22, 334, 194)], (0, 0, 1250, 703)),
         'crew1': (EV + '20261029-140950-aef1c961/crew-flow-01.png', [(20, 22, 334, 194)], (0, 0, 1250, 703)),
         'crew2': (EV + '20261029-140950-aef1c961/crew-flow-02.png', [(20, 22, 334, 194)], (0, 0, 1250, 703))}
SHOT_NOTE = {'pump': '10-27 维修区冷却泵组近景（标牌仍为 v132）；泵身运行时字“C-02 / ONLINE”已按 b2 改为故障状态“C-02 · 故障”重绘',
             'crew0': '10-29 轮机员验收固定相机（非玩家正常视角）；裁去右侧旧船员面板后放大 1.54 倍',
             'crew1': '10-29 轮机员验收固定相机（非玩家正常视角）；裁去右侧旧船员面板后放大 1.54 倍',
             'crew2': '10-29 轮机员验收固定相机（非玩家正常视角）；裁去右侧旧船员面板后放大 1.54 倍'}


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
    if key == 'pump':                                                    # b2 runtime pump label in its fault state
        dl = [D.text(1018, 494, 'C-02 · 故障', 22, '#E1E8E8', 'medium', anchor='m')]
        im = im.convert('RGBA'); im.alpha_composite(D.render(dl, 1920, 1080)); im = im.convert('RGB')
    return im


# ------------------------------------------------------------------ device screen (1024 x 512 widget px)
CHIP = {'fault': ('fault', 'error'), 'caution': ('caution', 'warning'), 'ok': ('normal', 'ok'), 'plain': ('plain', None), 'active': ('active', None), 'normal': ('normal', None)}


def device_dl(C, d):
    style, icon = CHIP[d['status'][0]]
    dl = DV.header(C, d['station'], d['status'][1], style, icon)
    dl[1] = D.text(24, 46, d['title'], 46, C.c('text.primary'), 'medium', id='device.title')
    y_row = 276
    if d['steps']:
        names, cur = d['steps']
        dl += DV.steps(C, 112, cur, 'pump' if len(names) == 4 else 'fan')
        dl += DV.row(C, 210, '原因', d['cause'], field='device.repair_cause')
    else:
        for i, (k, v) in enumerate(d.get('rows', [])):
            dl += DV.row(C, 150 + 70 * i, k, v)
        y_row = 150 + 70 * len(d.get('rows', []))
    if d['row']:
        r = d['row']
        col = {'caution': C.c('state.warn'), 'fault': C.c('state.error')}.get(r['style'], C.c('text.primary'))
        dl += DV.row(C, y_row, r['label'], r['text'], col, field='device.crew' if r['label'] == '轮机员' else 'device.repair', vsize=42)
        if r['progress']:
            p, t = r['progress']
            dl += [D.rect(250, y_row + 32, 860, y_row + 42, fill=C.c('screen.rule'), cut=2),
                   D.rect(250, y_row + 32, 250 + 610 * min(1, p / t), y_row + 42, fill=C.c('accent.teal'), cut=2),
                   D.text(1000, y_row + 37, '%g / %d 秒' % (round(p, 1), t), 30, C.c('screen.dim'), 'regular', anchor='r', field='device.crew.progress')]
    dl += DV.actions(C, 344, d['actions'])
    return dl


# ------------------------------------------------------------------ crew page (Slate units, 380 wide right column)
def crew_dl(C, x, y0, cp, b2, rc):
    dl, y = P.tabs(C, x, y0, 'crew')
    w = P.PW - 2 * P.PAD; xi = x + P.PAD
    lines = [(rc['page.crew.duty_label'], cp['duty'])] if cp['duty'] else []
    if cp['job']:
        lines.append((rc['page.crew.job_label'], cp['job']))
    hh = 52 + 30 * len(lines) + (18 if cp['progress'] else 0) + (30 if cp['reason'] else 0) + 54
    dl.append(D.rect(xi, y, xi + w, y + hh, fill=C.c('bg.raised'), stroke=C.c('state.warn') if cp['reason'] else C.c('stroke.soft'), width=1.5 if cp['reason'] else 1, cut=6))
    dl.append(D.image(xi + 12, y + 12, xi + 34, y + 34, C.icons['seat'], tint=C.c('text.secondary')))
    dl.append(D.text(xi + 42, y + 23, rc['page.crew.card_title'] if cp['duty'] else b2['page.crew.brief_unhired'], 17 * FONT, C.c('text.primary'), 'medium', field='crew.card'))
    style, icon = CHIP[cp['status'][0]]
    ch, cw = S.chip(C, 0, 0, 26, cp['status'][1], style, 13 * FONT, icon=icon)
    dl += D.shift(ch, xi + w - 12 - cw, y + 10)
    yy = y + 52
    for k, v in lines:
        dl.append(D.text(xi + 12, yy + 12, k, 13 * FONT, C.c('text.secondary'), 'regular'))
        dl.append(D.text(xi + 62, yy + 12, v, 15 * FONT, C.c('text.primary'), 'medium', field='crew.job' if k == rc['page.crew.job_label'] else 'crew.duty'))
        yy += 30
        if k == rc['page.crew.job_label'] and cp['progress']:
            p, t = cp['progress']
            dl += [D.rect(xi + 62, yy - 4, xi + w - 60, yy + 4, fill=C.c('stroke.soft'), cut=2), D.rect(xi + 62, yy - 4, xi + 62 + (w - 122) * min(1, p / t), yy + 4, fill=C.c('accent.teal'), cut=2),
                   D.text(xi + w - 12, yy, '%g / %d 秒' % (round(p, 1), t), 12 * FONT, C.c('text.secondary'), 'regular', anchor='r')]
            yy += 18
    if cp['reason']:
        dl.append(D.image(xi + 12, yy + 2, xi + 30, yy + 20, C.icons['warning'], tint=C.c('state.warn')))
        dl.append(D.text(xi + 38, yy + 12, cp['reason'], 14 * FONT, C.c('state.warn'), 'medium', field='crew.reason')); yy += 30
    dl.append(D.text(xi + 12, yy + 12, b2['page.crew.wage'].format(reserved=cp['reserved']), 13 * FONT, C.c('text.secondary'), 'regular'))
    dl.append(D.text(xi + 12, yy + 36, b2['page.crew.parts'].format(state='已授权', limit=120) if cp['parts'] else rc['page.crew.parts_off_line'], 13 * FONT, C.c('text.secondary'), 'regular'))
    y += hh + 10
    if cp['tip']:
        dl.append(D.image(xi, y + 2, xi + 18, y + 20, C.icons['info'], tint=C.c('text.secondary')))
        dl.append(D.text(xi + 26, y + 11, cp['tip'], 13 * FONT, C.c('text.secondary'), 'regular')); y += 28
    half = (w - 8) / 2
    btn = {b[1]: b for b in cp['buttons']}
    if 'retry' in btn:
        dl += Hd.button(C, xi, y, w, 40, btn['retry'][0], None, primary=True); y += 48
    if 'hire' in btn:
        dl += Hd.button(C, xi, y, w, 40, btn['hire'][0], None, disabled=not btn['hire'][2]); y += 48
    else:
        for i, k in enumerate(('assist', 'standby')):
            b = btn[k]; dl += Hd.button(C, xi + i * (half + 8), y, half, 40, b[0], None, primary=False, disabled=not b[2])
        y += 48
        k = 'parts' if 'parts' in btn else 'no_parts'; b = btn[k]
        dl += Hd.button(C, xi, y, w, 40, b[0], None, primary=b[3], disabled=not b[2]); y += 48
        b = btn['dismiss']; dl += Hd.button(C, xi, y, w, 40, b[0], None, disabled=not b[2]); y += 46
    h = y - y0 + P.PAD - 6
    return Hd.panel(C, x, y0, x + P.PW, y0 + h) + dl, [x, y0, x + P.PW, y0 + h]


# ------------------------------------------------------------------ Tab 维修步骤 card
def card_dl(C, x, y0, c, rc):
    w = 600; pad = 20
    dl = []
    y = y0 + pad
    dl.append(D.text(x + pad, y + 14, c['title'], 22 * FONT, C.c('text.primary'), 'bold', field='detail.repair.title')); y += 46
    for i, (state, act, st, cost) in enumerate(c['steps']):
        yy = y + 18
        if state == 'done':
            dl.append(D.image(x + pad, yy - 11, x + pad + 22, yy + 11, C.icons['ok'], tint=C.c('state.ok')))
        elif state == 'now':
            dl.append(D.poly([(x + pad + 3, yy - 10), (x + pad + 21, yy), (x + pad + 3, yy + 10)], fill=C.c('accent.teal')))
        else:
            dl.append(D.rect(x + pad + 4, yy - 7, x + pad + 18, yy + 7, stroke=C.c('text.disabled'), width=1.5, cut=0))
        col = C.c('text.disabled') if state == 'done' else C.c('accent.teal') if state == 'now' else C.c('text.primary')
        dl.append(D.text(x + pad + 34, yy, '%d  %s' % (i + 1, act), 16 * FONT, col, 'medium' if state == 'now' else 'regular', field='detail.repair.step'))
        dl.append(D.text(x + pad + 230, yy, st, 14 * FONT, C.c('text.secondary'), 'regular'))
        if state == 'now':
            dl.append(D.text(x + pad + 380, yy, rc['detail.repair.state.now'], 13 * FONT, C.c('accent.teal'), 'medium'))
        if cost:
            dl.append(D.text(x + w - pad, yy, cost, 14 * FONT, C.c('state.warn'), 'medium', anchor='r'))
        y += 36
    if c.get('tip'):
        dl.append(D.image(x + pad, y + 6, x + pad + 18, y + 24, C.icons['info'], tint=C.c('text.secondary')))
        dl.append(D.text(x + pad + 26, y + 15, c['tip'], 13 * FONT, C.c('text.secondary'), 'regular')); y += 30
    y += 8
    dl.append(D.line(x + pad, y, x + w - pad, y, C.c('stroke.soft'), 1)); y += 14
    dl.append(D.text(x + pad, y + 10, c['optionsTitle'], 13 * FONT, C.c('text.secondary'), 'regular')); y += 28
    for o in c['options']:
        dl.append(D.text(x + pad, y + 12, o, 14 * FONT, C.c('text.primary'), 'regular', field='detail.repair.option')); y += 30
    y += 6
    dl.append(D.line(x + pad, y, x + w - pad, y, C.c('stroke.soft'), 1)); y += 14
    dl.append(D.image(x + pad, y + 2, x + pad + 22, y + 24, C.icons['seat'], tint=C.c('text.secondary')))
    dl.append(D.text(x + pad + 32, y + 13, c['crew'], 14 * FONT, C.c('text.primary'), 'regular', field='detail.repair.crew')); y += 34
    dl.append(D.text(x + pad, y + 10, c['footer'], 13 * FONT, C.c('text.secondary'), 'regular')); y += 28
    dl += [D.text(x + w - pad - 54, y0 + pad + 14, 'Tab', 13 * FONT * 0.8, C.c('text.secondary'), 'medium', anchor='r'),
           D.text(x + w - pad, y0 + pad + 14, '关闭', 13 * FONT, C.c('text.secondary'), 'regular', anchor='r')]
    h = y - y0 + pad - 8
    return Hd.panel(C, x, y0, x + w, y0 + h) + dl, [x, y0, x + w, y0 + h]


# ------------------------------------------------------------------ one state board
def frame_dl(C, s, rc, b2, b1, toast_txt, sit):
    dl, boxes = [], {}
    h = RM.hud(s, rc | {k: v for k, v in b1.items() if k.startswith('hud.')})
    sd, sh = Hd.situation(C, 32, 32, ('route', sit), (h['next'], None) if h['next'] else None)
    dl += sd; boxes['situation'] = [32, 32, 392, 32 + sh]
    if h['alert']:
        dl += Hd.alert(C, 960, 32, (h['alert'][0], h['alert'][1], None, None)); boxes['alert'] = [680, 32, 1240, 80]
    sdl, sbox = Hd.strip(C, 960, 1048, {}, h['keys'], False); dl += sdl; boxes['strip'] = sbox
    if toast_txt:
        tdl, tbox = Hd.toast(C, 960, sbox[1] - 12, toast_txt); dl += tdl; boxes['toast'] = tbox
    if s['crew_page']:
        cdl, cbox = crew_dl(C, 1508, 32, RM.crew(s, rc, b2), b2, rc); dl += cdl; boxes['crew'] = cbox
    if s['tab']:
        kdl, kbox = card_dl(C, 32, 32 + sh + 16, RM.card(s, rc), rc); dl += kdl; boxes['card'] = kbox
    return dl, boxes, h


def wrap(t, weight, size, maxw):
    out, cur = [], ''
    for ch in t:
        if D.text_w(cur + ch, weight, size) > maxw and cur:
            out.append(cur); cur = ch.lstrip()
        else:
            cur += ch
    return out + ([cur] if cur else [])


def state_board(C, root, out, spec, rc, b2, b1, log):
    s = RM.base(**spec['state'])
    bg = background(root, spec['bg'])
    tr = spec.get('transition')
    toast_txt, journal = RM.toast(s, tr, rc | b2) if tr else (None, None)
    fdl, boxes, h = frame_dl(C, s, rc, b2, b1, toast_txt, spec['situation'])
    frame = bg.convert('RGBA'); frame.alpha_composite(D.render(fdl, 1920, 1080))
    devs = [RM.device(s, st, rc) for st in spec['devices']]
    for d in devs:
        dl = device_dl(C, d)
        os.makedirs(os.path.join(out, 'source', 'devices', spec['id']), exist_ok=True)
        open(os.path.join(out, 'source', 'devices', spec['id'], d['station'] + '.svg'), 'w', encoding='utf-8').write(D.to_svg(dl, 1024, 512, '%s %s' % (spec['id'], d['station'])))
    # lower band: device screens at half size + what each surface shows in this state
    band_h = 600
    W = 1920; board = Image.new('RGB', (W, 1080 + band_h), (13, 20, 24)); board.paste(frame.convert('RGB'), (0, 0))
    dr = ImageDraw.Draw(board)
    x = 24
    for d in devs:
        im = D.render(device_dl(C, d), 1024, 512, 0.5)
        dr.text((x, 1080 + 18), '设备屏 · %s（1024×512 控件，半尺寸）' % d['title'], font=D.font('regular', 18), fill=(169, 188, 186))
        board.paste(im.convert('RGB'), (x, 1080 + 46)); x += 512 + 24
    if spec.get('crewInset'):
        cdl, cbox = crew_dl(C, 0, 0, RM.crew(s, rc, b2), b2, rc)
        im = D.render(cdl, 380, cbox[3] + 2, 1.0)
        dr.text((x, 1080 + 18), '船员页（右侧栏）', font=D.font('regular', 18), fill=(169, 188, 186))
        board.paste(im.convert('RGB'), (x, 1080 + 46)); x += 380 + 24
    # owner list
    ox = max(x, 1100); oy = 1080 + 18
    dr.text((ox, oy), '这一刻各处显示什么', font=D.font('medium', 22), fill=(232, 239, 236)); oy += 38
    cp = RM.crew(s, rc, b2)
    items = [('HUD 下一步', h['next'] or ('隐藏（屏幕已打开）' if s['terminal'] or s['crew_page'] else '无（航行信息照常）')),
             ('HUD 警示条', h['alert'][1] if h['alert'] else '无'),
             ('通知', toast_txt or '不弹'), ('日志', journal or '—'),
             ('船员页', ' · '.join(t for t in (cp['status'][1], cp.get('reason') or cp.get('job') or '') if t)),
             ('按键条', '  '.join('%s %s' % k for k in h['keys']))]
    for k, v in items:
        dr.text((ox, oy), k, font=D.font('regular', 18), fill=(169, 188, 186))
        for ln in wrap(v, 'regular', 18, W - ox - 160 - 24):
            dr.text((ox + 140, oy), ln, font=D.font('regular', 18), fill=(232, 239, 236)); oy += 26
        oy += 6
    dr.text((24, 1080 + band_h - 92), CAPTION + '　' + spec['title'], font=D.font('medium', 22), fill=(232, 239, 236))
    dr.text((24, 1080 + band_h - 58), '背景只读：%s；%s。' % (SHOTS[spec['bg']][0], SHOT_NOTE[spec['bg']]), font=D.font('regular', 16), fill=(169, 188, 186))
    dr.text((24, 1080 + band_h - 32), '数值为演示：倒计时、余额、进度秒数；状态组合与操作均来自现有维修和轮机员规则（rc_model.py）。', font=D.font('regular', 16), fill=(169, 188, 186))
    name = 'RC-%s.png' % spec['id']
    board.save(os.path.join(out, 'previews', name), optimize=True)
    log.append({'sheet': name, 'state': spec['id'], 'background': SHOTS[spec['bg']][0], 'boxes': boxes, 'hud': h, 'toast': toast_txt, 'journal': journal,
                'devices': [d['station'] for d in devs]})


BOARDS = [
 {'id': 'A-player-fault', 'title': '刚报警 · 未雇佣轮机员 · 你负责（Tab 维修步骤已打开）', 'bg': 'pump', 'situation': '导航接管 · 远望站',
  'state': {'event': 'pump', 'step': 0, 'tab': True, 'lossIn': 37}, 'transition': {'kind': 'fault_start'}, 'devices': ['engineering', 'pump']},
 {'id': 'B-crew-working', 'title': '轮机员负责 · 正在更换泵芯（你在别处）', 'bg': 'crew2', 'situation': '导航接管 · 远望站',
  'state': {'event': 'pump', 'step': 2, 'spare': True, 'spare_issued': True, 'employed': True, 'assist': True, 'parts': True, 'phase': 'working', 'progress': 2.4, 'lossIn': 12},
  'transition': {'kind': 'crew_step', 'action': 'spare'}, 'devices': ['pump', 'engineering'], 'crewInset': True},
 {'id': 'C-crew-wait-auth', 'title': '轮机员等待材料授权 · 你在船员管理终端（船员页已打开）', 'bg': 'crew1', 'situation': '导航接管 · 远望站',
  'state': {'event': 'pump', 'step': 2, 'employed': True, 'assist': True, 'parts': False, 'phase': 'permission', 'crew_page': True, 'lossIn': 21},
  'transition': {'kind': 'crew_wait', 'wait': 'wait_auth'}, 'devices': ['equipment', 'engineering']},
 {'id': 'D-takeover', 'title': '你接手本次维修 · 轮机员停手（你刚在系统诊断台隔离了回路）', 'bg': 'crew0', 'situation': '导航接管 · 远望站',
  'state': {'event': 'pump', 'step': 2, 'employed': True, 'assist': True, 'parts': False, 'held': True, 'phase': 'taken_over', 'lossIn': 18},
  'transition': {'kind': 'takeover'}, 'devices': ['equipment', 'pump'], 'crewInset': True},
]


# ------------------------------------------------------------------ flow table (one image)
def flow_board(C, out, rc, b2, b1, log):
    hc = rc | {k: v for k, v in b1.items() if k.startswith('hud.')}
    steps = [('报警 · 待诊断', {'step': 0}), ('泵 · 已诊断', {'step': 1}), ('已隔离 · 未领泵芯', {'step': 2}), ('泵芯在手', {'step': 2, 'spare': True, 'spare_issued': True}),
             ('已更换 · 待复测', {'step': 3, 'spare_issued': True})]
    me = {}

    def player(kw):
        s = RM.base(event='pump', **kw); h = RM.hud(s, hc); a, st = RM.player_next(s)
        dev = RM.device(s, st if st in ('engineering', 'pump', 'equipment') else 'engineering', rc)
        acts = '；'.join('%s%s' % (x[0], ('（%s）' % x[1]) if len(x) > 1 and x[1] else '') for x in dev['actions'] if len(x) < 3)
        return [h['next'], h['alert'][1] if h['alert'] else '—', '%s：%s' % (dev['title'], acts or '—'), '—', '你 · 上一步完成（日志）' if kw['step'] else '系统 · 冷链警报']

    def crewc(kw, phase='working'):
        s = RM.base(event='pump', employed=True, assist=True, parts=True, phase=phase, progress=1.0, **kw); h = RM.hud(s, hc)
        a = RM.crew_action(s); dev = RM.device(s, RM.crew_station(a), rc); cp = RM.crew(s, rc, b2)
        return [h['next'], h['alert'][1] if h['alert'] else '—', '%s：%s' % (dev['title'], dev['row']['text']), '%s · %s' % (cp['status'][1], cp['job'] or ''), '轮机员 · 每步完成（日志）']
    rowsP = ['HUD 下一步', 'HUD 警示条', '设备屏（下一步所在）', '船员页', '通知 / 日志']
    colsP = [player(kw) for _, kw in steps]
    colsC = [crewc(kw) for _, kw in steps]
    waits = [('wait_auth', 'permission'), ('limit', 'budget'), ('no_cash', 'funds'), ('no_part', 'materials'), ('blocked', 'blocked')]
    wrows = []
    for w, ph in waits:
        s = RM.base(event='pump', step=2, employed=True, assist=True, parts=w not in ('wait_auth',), budget=0 if w == 'limit' else None, phase=ph, credits=60, free_voyage=True)
        h = RM.hud(s, hc); cp = RM.crew(s, rc, b2); t, _ = RM.toast(s, {'kind': 'crew_wait', 'wait': w}, rc | b2)
        prim = [b[0] for b in cp['buttons'] if b[3]]
        wrows.append([cp['status'][1], h['next'], t, cp['reason'], prim[0] if prim else '—（HUD 下一步给出可用做法）'])
    W = 1920; colw = (W - 48 - 230) / 5
    img = Image.new('RGB', (W, 2000), (13, 20, 24)); dr = ImageDraw.Draw(img)
    f = lambda wgt, sz: D.font(wgt, sz)
    y = 24
    dr.text((24, y), '维修教学与轮机员协作 · 信息流程（冷却泵故障；风机故障为 诊断 → 复位风机 两步）', font=f('medium', 28), fill=(232, 239, 236)); y += 52

    def table(title, rows, cols, y):
        dr.text((24, y), title, font=f('medium', 22), fill=(94, 211, 197)); y += 36
        dr.text((24, y + 8), '', font=f('regular', 16))
        for j, (name, _) in enumerate(steps):
            dr.rectangle([24 + 230 + j * colw, y, 24 + 230 + (j + 1) * colw - 6, y + 34], fill=(29, 49, 57))
            dr.text((24 + 230 + j * colw + 10, y + 7), name, font=f('medium', 17), fill=(232, 239, 236))
        y += 40
        for i, rn in enumerate(rows):
            cells = [wrap(c[i] or '—', 'regular', 16, colw - 22) for c in cols]
            hh = max(len(c) for c in cells) * 22 + 14
            dr.rectangle([24, y, W - 24, y + hh], fill=(19, 34, 42) if i % 2 == 0 else (13, 24, 30))
            dr.text((34, y + 8), rn, font=f('regular', 17), fill=(169, 188, 186))
            for j, c in enumerate(cells):
                for k, ln in enumerate(c):
                    dr.text((24 + 230 + j * colw + 10, y + 8 + 22 * k), ln, font=f('regular', 16), fill=(232, 239, 236))
            y += hh + 2
        return y + 18
    y = table('你负责（未雇佣、未委派或本次已接管）', rowsP, colsP, y)
    y = table('轮机员负责（已委派、材料已授权；作业中）', rowsP, colsC, y)
    dr.text((24, y), '轮机员停下来等你（任何一步都可能；以下按“已隔离、待领泵芯”演示）', font=f('medium', 22), fill=(255, 154, 77)); y += 36
    heads = ['船员页状态', 'HUD 下一步', '通知（每次一次）', '船员页原因', '船员页主按钮']
    cw2 = (W - 48) / 5
    for j, hname in enumerate(heads):
        dr.rectangle([24 + j * cw2, y, 24 + (j + 1) * cw2 - 6, y + 34], fill=(29, 49, 57)); dr.text((34 + j * cw2, y + 7), hname, font=f('medium', 17), fill=(232, 239, 236))
    y += 40
    for i, r in enumerate(wrows):
        cells = [wrap(c or '—', 'regular', 16, cw2 - 22) for c in r]; hh = max(len(c) for c in cells) * 22 + 14
        dr.rectangle([24, y, W - 24, y + hh], fill=(19, 34, 42) if i % 2 == 0 else (13, 24, 30))
        for j, c in enumerate(cells):
            for k, ln in enumerate(c):
                dr.text((34 + j * cw2, y + 8 + 22 * k), ln, font=f('regular', 16), fill=(232, 239, 236))
        y += hh + 2
    y += 18
    rules = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rc_flow.json'), encoding='utf-8'))['rules']
    dr.text((24, y), '去重与归属规则', font=f('medium', 22), fill=(94, 211, 197)); y += 36
    for r in rules:
        for k, ln in enumerate(wrap(r['rule'], 'regular', 16, W - 48 - 60)):
            if k == 0:
                dr.text((24, y), r['id'], font=f('medium', 16), fill=(169, 188, 186))
            dr.text((84, y), ln, font=f('regular', 16), fill=(232, 239, 236)); y += 22
        y += 4
    y += 12
    dr.text((24, y), CAPTION + '　信息流程总表（内容由 rc_model.py 按规则生成，与样张同源）', font=f('medium', 20), fill=(232, 239, 236)); y += 40
    img = img.crop((0, 0, W, y)); img.save(os.path.join(out, 'previews', 'RC-flow.png'), optimize=True)
    log.append({'sheet': 'RC-flow.png', 'kind': 'flow'})
    # the same tables as CSV for editing / review
    with open(os.path.join(out, 'flow', 'flow-table.csv'), 'w', encoding='utf-8-sig', newline='') as fh:
        wr = csv.writer(fh); wr.writerow(['负责', '界面'] + [n for n, _ in steps])
        for who, cols in (('你', colsP), ('轮机员', colsC)):
            for i, rn in enumerate(rowsP):
                wr.writerow([who, rn] + [c[i] for c in cols])
        wr.writerow([]); wr.writerow(['等待'] + heads)
        for (w, _), r in zip(waits, wrows):
            wr.writerow([w] + r)


def main(src, out, root):
    spec, icons, reused, extra = U.load(src, root)
    C = S.Ctx(spec['tokens'], icons)
    rc, b2, b1, allc = copies(src, root)
    for sub in ('previews', 'copy', 'flow', 'reports', 'source'):
        os.makedirs(os.path.join(out, sub), exist_ok=True)
    log = []
    for b in BOARDS:
        state_board(C, root, out, b, rc, b2, b1, log)
    flow_board(C, out, rc, b2, b1, log)
    rows = json.load(open(os.path.join(src, 'rc_copy.json'), encoding='utf-8'))['rows']
    json.dump({'note': 'ART-UI-02-P1 copy table (stable IDs, usage scene, dynamic fields); see rc_copy.json in source/', 'rows': rows},
              open(os.path.join(out, 'copy', 'copy-table-p1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open(os.path.join(out, 'copy', 'copy-table-p1.csv'), 'w', encoding='utf-8-sig', newline='') as fh:
        wr = csv.writer(fh); wr.writerow(['id', 'surface', 'scene', 'old', 'new', 'fields', 'supersedes', 'note'])
        for r in rows:
            wr.writerow([r['id'], r['surface'], r['scene'], r['old'], r['new'], ' '.join(r['fields']), r.get('supersedes', ''), r['note']])
    shutil.copy2(os.path.join(src, 'rc_flow.json'), os.path.join(out, 'flow', 'rc_flow.json'))
    for f in os.listdir(src):                                            # editable sources travel with the output
        if f.endswith(('.py', '.json')):
            shutil.copy2(os.path.join(src, f), os.path.join(out, 'source', f))
    json.dump({'note': CAPTION + '; read-only captures', 'sheets': log}, open(os.path.join(out, 'reports', 'sheets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'note': 'Icons this plan uses but does not draw (read only).', 'assets': reused, **extra}, open(os.path.join(out, 'reused-assets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('RC_BUILD ok', len(log), 'sheets', len(rows), 'copy rows')


if __name__ == '__main__':
    main(*sys.argv[1:4])
