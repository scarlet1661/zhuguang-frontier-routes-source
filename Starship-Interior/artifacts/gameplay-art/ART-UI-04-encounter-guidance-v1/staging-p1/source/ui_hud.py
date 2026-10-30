# ART-UI-01 batch 1: HUD elements, route page and pause menu as display lists (Slate units).
# One owner per piece of information and view: the page holds actions while it is open, the instruments hold flight data
# in the cockpit view, the HUD strip holds it in the external view; the situation line never repeats a page button.
import ui_dl as D
from ui_screens import chip, keycap

FONT = 4.0 / 3.0  # Slate font size -> design px


def panel(C, x0, y0, x1, y1, cut=8):
    return [D.rect(x0, y0, x1, y1, fill=C.c('bg.panel'), alpha=0.88, stroke=C.c('stroke.soft'), width=1, cut=cut)]


def content(s, copy):
    """HUD content for a state: situation, next action, alert, keys, toast, prompt, page buttons."""
    v = s['view']; mode = s.get('mode')
    dest = s.get('destination', '')
    out = {'next': None, 'alert': None, 'toast': None, 'prompt': s.get('prompt'), 'page': v.startswith('pilot')}
    if mode is None:
        if s.get('stage') == 'loading':
            out['sit'] = ('cargo', copy['hud.sit.loading'].format(port=s['port']))
        else:
            out['sit'] = ('location', (copy['hud.sit.landed'] if s.get('landed') else copy['hud.sit.docked']).format(port=s['port']))
        if v == 'walking':
            out['next'] = (copy['hud.next.choose'], 'V')
    elif mode == 'manual':
        out['sit'] = ('speed', copy['hud.sit.manual'].format(destination=dest))
    elif mode in ('quantum', 'charge', 'exit'):
        out['sit'] = ('route', copy['hud.sit.quantum_cruise'].format(destination=dest))
    elif mode == 'docking':
        out['sit'] = ('route', copy['hud.sit.docking'].format(destination=dest))
    elif mode == 'save':
        # the alert states the problem once; the remedy is the page's primary button when the page is open,
        # otherwise the alert carries the key. The situation line keeps the flight context instead of repeating it.
        out['sit'] = ('pause', copy['hud.sit.paused'].format(destination=dest))
        page_open = v.startswith('pilot')
        out['alert'] = ('fault', copy[s.get('alert', 'hud.alert.save_failed')], None if page_open else 'C', None if page_open else '重试')
    elif mode in ('paused', 'idle'):
        out['sit'] = ('pause', copy['hud.sit.manual_idle'].format(destination=dest))
        out['toast'] = copy['notice.loaded'].format(situation=copy['hud.sit.manual_idle'].split(' · ')[0])
    if s.get('cooling') == 'fault':
        # the cost (time to cargo loss) must stay visible in every view: caution alert with the place to go
        cold = s.get('cold') or {}
        if cold.get('temperature', 0) > 8:
            out['alert'] = ('fault', copy['hud.alert.cold_overtemp'].format(temperature='%.1f °C' % cold['temperature']), 'M', s.get('station', '系统诊断台'))
        else:
            out['alert'] = ('caution', copy['hud.alert.cold_fault'].format(seconds=cold.get('lossIn', '—')), 'M', s.get('station', '系统诊断台'))
    if s.get('cargoBusy'):
        out['toast'] = copy['notice.loading']
    # keys: only what no visible button already offers
    if v == 'walking':
        out['keys'] = [('M', '导览'), ('Tab', '详情')]
    else:
        out['keys'] = [('Tab', '详情')]
    return out


def situation(C, x, y, sit, nxt, w=360):
    h = 14 + 34 + (30 if nxt else 0) + 10
    dl = panel(C, x, y, x + w, y + h)
    icon, txt = sit
    col = C.c('state.error') if icon == 'error' else C.c('text.secondary')
    dl.append(D.image(x + 14, y + 14 + 7, x + 34, y + 14 + 27, C.icons[icon], tint=col))
    dl.append(D.text(x + 42, y + 14 + 17, txt, 17 * FONT, C.c('text.primary'), 'medium', field='hud.situation'))
    if nxt:
        label, key = nxt
        yy = y + 14 + 34 + 15
        dl.append(D.text(x + 42, yy, label, 16 * FONT, C.c('accent.teal'), 'medium', field='hud.next'))   # ART-UI-03: installed NextLine is 16 pt
        if key:
            tw = D.text_w(label, 'medium', 16 * FONT)
            dl += keycap(C, x + 42 + tw + 10, yy - 12, 24, key, 18)
    return dl, h


def alert(C, cx, y, a, w=560, h=48):
    style, txt, key, act = a
    x = cx - w / 2
    dl = panel(C, x, y, x + w, y + h)
    col = C.c('state.error') if style == 'fault' else C.c('state.warn')
    dl.append(D.rect(x + 8, y + 8, x + 20, y + h - 8, fill=C.c('bg.panel')))
    dl.append(D.hatch(x + 8, y + 8, x + 20, y + h - 8, col, period=7, width=2.5))
    dl.append(D.image(x + 30, y + 12, x + 54, y + 36, C.icons['error' if style == 'fault' else 'warning'], tint=col))
    dl.append(D.text(x + 64, y + h / 2, txt, 17 * FONT, C.c('text.primary'), 'medium', field='hud.alert'))
    if key:
        aw = D.text_w(act, 'medium', 15 * FONT)
        kx = x + w - 16 - aw - 34
        dl += keycap(C, kx, y + 13, 22, key, 13 * FONT * 0.8)
        dl.append(D.text(kx + 30, y + h / 2, act, 15 * FONT, C.c('text.primary'), 'medium'))
    return dl


def strip(C, cx, ybot, s, keys, external):
    """Bottom strip: flight data in the external pilot view, then context keys."""
    segs = []
    if external and s.get('mode') and s.get('mode') not in ('save',):
        from ui_screens import MODES, bearing_words
        lab, sty = MODES[s['mode']]
        segs.append(('chip', lab, sty))
        if s.get('eta') is not None:                                     # ART-UI-03 G6: every navigation-flown stellar phase
            segs.append(('val', '至进近点 约 %d 秒' % s['eta'], 'pfd.quantum_eta'))
        elif s.get('bigOffset'):                                         # ART-UI-03 G6: returning to the route
            segs.append(('val', '偏离 %s' % s['bigOffset'], 'nd.offset'))
        else:
            segs.append(('val', '— m/s' if s.get('speed', 0) is None else '%d m/s' % s.get('speed', 0), 'pfd.speed'))
        if s.get('guide'):
            k, d, r, u = s['guide']
            h_, v_ = bearing_words(r, u)
            segs.append(('val', '%s %s' % (k, d), 'pfd.guide'))
            segs.append(('dim', '%s · %s' % (h_, v_), 'pfd.guide.bearing'))
        if s.get('brake'):
            segs.append(('dim', '制动 %s' % s['brake'], 'pfd.approach.brake'))
    h = 44
    parts, w = [], 16
    for kind, t, *f in segs:
        if kind == 'chip':
            ww = D.text_w(t, 'medium', 15 * FONT) + 22
        else:
            ww = D.text_w(t, 'medium' if kind == 'val' else 'regular', 15 * FONT)
        parts.append((kind, t, f, ww)); w += ww + 18
    if segs:
        w += 10
    for k, t in keys:
        w += max(22, D.text_w(k, 'medium', 13 * FONT * 0.8) + 11) + 6 + D.text_w(t, 'regular', 15 * FONT) + 16
    w += 4
    x = cx - w / 2; y = ybot - h
    dl = panel(C, x, y, x + w, y + h)
    xx = x + 16
    for kind, t, f, ww in parts:
        if kind == 'chip':
            ch, cw = chip(C, xx, y + 9, 26, t, f[0] if f else 'normal', 15 * FONT * 0.82)
            dl += ch; xx += cw + 18
        else:
            dl.append(D.text(xx, y + h / 2, t, 15 * FONT, C.c('text.primary') if kind == 'val' else C.c('text.secondary'), 'medium' if kind == 'val' else 'regular', field=f[0] if f else None))
            xx += ww + 18
    if segs:
        dl.append(D.line(xx - 6, y + 10, xx - 6, y + h - 10, C.c('stroke'), 1)); xx += 10
    for k, t in keys:
        dl += keycap(C, xx, y + 11, 22, k, 13 * FONT * 0.8)
        kw = max(22, D.text_w(k, 'medium', 13 * FONT * 0.8) + 11)
        dl.append(D.text(xx + kw + 6, y + h / 2, t, 15 * FONT, C.c('text.secondary'), 'regular'))
        xx += kw + 6 + D.text_w(t, 'regular', 15 * FONT) + 16
    return dl, [x, y, x + w, y + h]


def toast(C, cx, ybot, txt):
    h = 44
    w = 16 + 22 + 10 + D.text_w(txt, 'medium', 17 * FONT) + 16 + 44 + 24              # ART-UI-03: +10 so 日志 stays inside the panel
    x = cx - w / 2; y = ybot - h
    dl = panel(C, x, y, x + w, y + h)
    dl.append(D.image(x + 16, y + 11, x + 38, y + 33, C.icons['info'], tint=C.c('text.secondary')))
    dl.append(D.text(x + 48, y + h / 2, txt, 17 * FONT, C.c('text.primary'), 'medium', field='hud.toast'))
    dl += keycap(C, x + w - 58, y + 11, 22, 'J', 13 * FONT * 0.8)
    dl.append(D.text(x + w - 30, y + h / 2, '日志', 13 * FONT, C.c('text.secondary'), 'regular'))
    return dl, [x, y, x + w, y + h]


def prompt(C, cx, cy, txt):
    key, label = txt.split(' ', 1)
    h = 40
    w = 12 + 26 + 10 + D.text_w(label, 'medium', 18 * FONT) + 16
    x = cx - w / 2; y = cy
    dl = panel(C, x, y, x + w, y + h, cut=6)
    dl.append(D.rect(x, y + 6, x + 3, y + h - 6, fill=C.c('accent.teal')))
    dl += keycap(C, x + 12, y + 8, 24, key, 13 * FONT * 0.85)
    dl.append(D.text(x + 12 + 26 + 10, y + h / 2, label, 18 * FONT, C.c('text.primary'), 'medium', field='hud.prompt'))
    return dl, [x, y, x + w, y + h]


TABS = [('route', '航行'), ('orders', '委托'), ('market', '贸易'), ('upgrades', '升级'), ('crew', '船员'), ('ledger', '账本')]
TAB_ICON = {'route': 'route', 'orders': 'journal', 'market': 'cargo', 'upgrades': 'repair', 'crew': 'seat', 'ledger': 'journal'}


def button(C, x, y, w, h, label, key=None, primary=False, disabled=False):
    dl = []
    if disabled:
        dl.append(D.rect(x, y, x + w, y + h, stroke=C.c('text.disabled'), width=1, dash=[6, 4], cut=6))
        col = C.c('text.disabled')
    elif primary:
        dl.append(D.rect(x, y, x + w, y + h, fill=C.c('accent.teal'), cut=6)); col = C.c('text.onAccent')
    else:
        dl.append(D.rect(x, y, x + w, y + h, fill=C.c('bg.raised'), stroke=C.c('stroke'), width=1, cut=6)); col = C.c('text.primary')
    tw = D.text_w(label, 'medium', 17 * FONT)
    kw = 0 if not key else max(24, D.text_w(key, 'medium', 13 * FONT * 0.8) + 12) + 10
    tx = x + (w - tw - kw) / 2
    dl.append(D.text(tx, y + h / 2, label, 17 * FONT, col, 'medium'))
    if key:
        dl += keycap(C, tx + tw + 10, y + (h - 24) / 2, 24, key, 13 * FONT * 0.8, dark=primary and not disabled)
    return dl


def page_route(C, x, y, s, copy):
    w = 380; pad = 14
    items = []
    yy = y + pad
    tw = (w - 2 * pad - 2 * 4) / 3
    for i, (tid, name) in enumerate(TABS):
        tx = x + pad + (i % 3) * (tw + 4); ty = yy + (i // 3) * 44
        sel = tid == 'route'
        items.append(D.rect(tx, ty, tx + tw, ty + 40, fill=C.c('bg.raised') if not sel else '#22414A', stroke=C.c('stroke.soft'), width=1, cut=4))
        if sel:
            items.append(D.rect(tx + 6, ty + 36, tx + tw - 6, ty + 39, fill=C.c('accent.teal')))
        ix = tx + (tw - 18 - 6 - D.text_w(name, 'medium', 15 * FONT)) / 2
        items.append(D.image(ix, ty + 11, ix + 18, ty + 29, C.icons[TAB_ICON[tid]], tint=C.c('text.primary') if sel else C.c('text.secondary')))
        items.append(D.text(ix + 24, ty + 20, name, 15 * FONT, C.c('text.primary') if sel else C.c('text.secondary'), 'medium'))
    yy += 88 + 14
    mode = s.get('mode')
    docked = mode is None
    items.append(D.text(x + pad, yy + 8, copy['page.route.dest_header'], 13 * FONT, C.c('text.secondary'), 'regular'))
    yy += 20
    dest = s.get('destination', '')
    items.append(D.text(x + pad, yy + 16, dest, 22 * FONT, C.c('text.primary'), 'medium', field='nd.destination'))
    yy += 40
    if docked and s.get('routes'):
        for name, typ, secs, dist, flag in s['routes']:
            r = [x + pad, yy, x + w - pad, yy + 42]
            if flag == 'here':
                items.append(D.rect(*r, stroke=C.c('stroke.soft'), width=1, dash=[5, 4], cut=4))
                items.append(D.text(r[0] + 14, yy + 21, name, 17 * FONT, C.c('text.disabled'), 'medium'))
                items.append(D.text(r[2] - 12, yy + 21, copy['page.route.here'], 13 * FONT, C.c('text.disabled'), 'regular', anchor='r'))
            else:
                sel = flag == 'selected'
                items.append(D.rect(*r, fill='#1F3A42' if sel else C.c('bg.raised'), stroke=C.c('accent.teal') if sel else C.c('stroke.soft'), width=1.5 if sel else 1, cut=4))
                if sel:
                    items.append(D.rect(r[0], yy + 6, r[0] + 3, yy + 36, fill=C.c('accent.teal')))
                items.append(D.text(r[0] + 14, yy + 21, name, 17 * FONT, C.c('text.primary'), 'medium'))
                items.append(D.text(r[2] - 12, yy + 21, copy['page.route.row'].format(type=typ, seconds=secs), 13 * FONT, C.c('text.secondary'), 'regular', anchor='r', field='page.route.list'))
            yy += 46
        yy += 6
        risk = s.get('risk') or {}
        txt = copy['page.route.risk_chip'].format(chance=risk.get('chance')) if risk.get('cold') else copy['page.route.risk_normal']
        ch, cw = chip(C, x + pad, yy, 30, txt, 'normal' if risk.get('cold') else 'plain', 13 * FONT, icon='warning' if risk.get('cold') else 'ok')
        items += ch
        items += [D.rect(x + w - pad - 30, yy, x + w - pad, yy + 30, stroke=C.c('stroke'), width=1, cut=4), D.text(x + w - pad - 15, yy + 15, 'i', 15 * FONT, C.c('text.secondary'), 'medium', anchor='m')]
        yy += 44
    block = None
    if s.get('cargoBusy'):
        block = copy['page.route.block.cargo']
    # save failure: no chip, the primary button already names the remedy and the alert names the cause
    if block:
        ch, cw = chip(C, x + pad, yy, 30, block, 'caution', 13 * FONT, icon='warning')
        items += ch
        items += [D.rect(x + w - pad - 30, yy, x + w - pad, yy + 30, stroke=C.c('stroke'), width=1, cut=4), D.text(x + w - pad - 15, yy + 15, 'i', 15 * FONT, C.c('text.secondary'), 'medium', anchor='m')]
        yy += 44
    bw = w - 2 * pad
    if docked:
        items += button(C, x + pad, yy, bw, 46, copy['page.route.btn_depart'], 'C', primary=True, disabled=bool(s.get('cargoBusy')))
        yy += 54
        items += button(C, x + pad, yy, bw, 40, copy['page.route.btn_interior'], 'E')
        yy += 48
    else:
        if mode == 'save':
            items += button(C, x + pad, yy, bw, 46, copy['page.route.btn_retry'], 'C', primary=True)
        elif mode in ('quantum', 'charge', 'exit'):
            items += button(C, x + pad, yy, bw, 46, copy['page.route.btn_cruise'], None, disabled=True)
        elif mode == 'docking':
            items += button(C, x + pad, yy, bw, 46, copy['page.route.btn_docking'], None, disabled=True)
        elif s.get('berth'):
            items += button(C, x + pad, yy, bw, 46, copy['page.route.btn_autodock'], 'C', primary=True)
        else:
            items += button(C, x + pad, yy, bw, 46, copy['page.route.btn_takeover'], 'C', primary=True)
        yy += 54
        half = (bw - 8) / 2
        items += button(C, x + pad, yy, half, 40, copy['page.route.btn_stop'], 'X', disabled=mode == 'save')
        items += button(C, x + pad + half + 8, yy, half, 40, copy['page.route.btn_interior'] if s['view'] == 'pilot_external' else copy['page.route.btn_leave_seat'], 'E')
        yy += 48
    h = yy - y + pad - 8
    return panel(C, x, y, x + w, y + h) + items, [x, y, x + w, y + h]


def pause_menu(C, cx, cy, s, copy, last):
    w = 560
    items, yy = [], 0
    items.append(D.text(cx, 40, copy['menu.title'], 26 * FONT, C.c('text.primary'), 'bold', anchor='m'))
    items.append(D.text(cx, 84, copy['menu.last'].format(situation=last), 15 * FONT, C.c('text.secondary'), 'regular', anchor='m', field='menu.last'))
    yy = 112
    items += button(C, cx - 200, yy, 400, 48, copy['menu.enter'], None, primary=True); yy += 58
    items += button(C, cx - 200, yy, 400, 44, copy['menu.save_quit']); yy += 52
    items += button(C, cx - 200, yy, 400, 44, copy['menu.report'], 'F8'); yy += 62
    for i, ln in enumerate(copy['menu.font'].split('\n')):
        items.append(D.text(cx, yy + i * 20, ln, 11 * FONT, C.c('text.disabled'), 'regular', anchor='m'))
    yy += 40
    h = yy + 10
    y = cy - h / 2
    dl = [D.rect(cx - w / 2, y, cx + w / 2, y + h, fill='#13222A', alpha=0.97, stroke=C.c('stroke.soft'), width=1, cut=10)]
    dl += D.shift(items, 0, y)
    return dl, [cx - w / 2, y, cx + w / 2, y + h]


def crosshair(C, cx, cy):
    return [D.rect(cx - 2.5, cy - 2.5, cx + 2.5, cy + 2.5, fill=C.c('text.primary'), alpha=0.85)]
