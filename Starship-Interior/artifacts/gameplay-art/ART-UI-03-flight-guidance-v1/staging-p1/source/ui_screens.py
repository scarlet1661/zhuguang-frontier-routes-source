# ART-UI-01 batch 1: cockpit screen layouts (1024x512 widget px) built as display lists from a state.
# instrument0 = primary flight (left) + navigation (right); instrument1 = ship status; instrument2 = cargo.
# Only quantities the runtime has are drawn (see ui_data_b1.json); nothing decorative, no invented readings.
import ui_dl as D

W, H = 1024, 512
MODES = {  # mode id -> (label, style)
    'manual': ('手动', 'normal'), 'idle': ('待命', 'normal'), 'braking': ('制动', 'normal'),
    'cruise': ('导航巡航', 'active'), 'depart': ('自动离站', 'active'), 'arrive': ('进港', 'active'),
    'quantum': ('量子航行', 'active'), 'charge': ('量子充能', 'active'), 'exit': ('量子退出', 'active'),
    'docking': ('自动停靠', 'active'), 'landing': ('自动着陆', 'active'), 'takeoff': ('自动起飞', 'active'),
    'paused': ('暂停', 'paused'), 'save': ('保存暂停', 'fault'), 'readonly': ('只读', 'disabled'),
    'docked': ('已停靠', 'plain'), 'landed': ('已着陆', 'plain'),
    # ART-UI-03 kit copy: runtime fallback names (WayfarerInterface225.cpp) the B1 table did not list
    'orbital_depart': ('离港爬升', 'active'), 'orbital_approach': ('轨道进近', 'active'), 'rejoin': ('返回航路', 'active'),
    'manual_idle': ('手动待命', 'normal'), 'local_ready': ('当地进近', 'active'), 'terminal_hold': ('终端暂缓', 'paused'),
}


class Ctx:
    def __init__(self, tok, icons):
        self.t = {k: v[0] for k, v in tok.items() if isinstance(v, list)}
        self.icons = icons

    def c(self, k):
        return self.t[k]


def chip(C, x, y, h, label, style, size, icon=None, key=None, minw=0):
    """Status chip: shape carries the state (plain / outline / solid / hatched / dashed), colour reinforces it."""
    dl = []
    pad = h * 0.32
    tw = D.text_w(label, 'medium', size)
    iw = h * 0.62 if icon else 0
    kw = 0
    if key:
        kw = max(h * 0.62, D.text_w(key, 'medium', size * 0.78) + h * 0.3) + h * 0.18
    w = max(minw, pad * 2 + tw + (iw + h * 0.16 if icon else 0) + kw)
    r = [x, y, x + w, y + h]
    tint = {'normal': 'text.primary', 'plain': 'text.secondary', 'active': 'accent.teal', 'caution': 'state.warn', 'fault': 'state.error',
            'paused': 'state.warn', 'disabled': 'text.disabled', 'ok': 'state.ok'}[style]
    col = C.c(tint)
    fg = col
    if style == 'active' or style == 'fault':
        dl.append(D.rect(*r, fill=col, cut=h * 0.18))
        fg = C.c('text.onAccent')
    elif style == 'paused':
        dl.append(D.rect(*r, fill=C.c('screen.bg'), cut=h * 0.18))
        dl.append(D.hatch(*r, col, period=h * 0.28, width=h * 0.07, alpha=0.55))
        dl.append(D.rect(*r, stroke=col, width=max(2, h * 0.05), cut=h * 0.18))
    elif style in ('normal', 'caution'):
        dl.append(D.rect(*r, stroke=col, width=max(2, h * 0.05), cut=h * 0.18))
    elif style == 'disabled':
        dl.append(D.rect(*r, stroke=col, width=max(2, h * 0.05), dash=[h * 0.18, h * 0.12], cut=h * 0.18))
    cx = x + pad
    if style == 'plain':
        cx = x
    if icon:
        dl.append(D.image(cx, y + (h - iw) / 2, cx + iw, y + (h + iw) / 2, C.icons[icon], tint=fg))
        cx += iw + h * 0.16
    dl.append(D.text(cx, y + h / 2, label, size, fg, 'medium'))
    if key:
        kx = cx + tw + h * 0.18
        dl += keycap(C, kx, y + h * 0.19, h * 0.62, key, size * 0.78, dark=style in ('active', 'fault'))
    return dl, w


def keycap(C, x, y, h, key, size, dark=False):
    w = max(h, D.text_w(key, 'medium', size) + h * 0.5)
    col = C.c('text.onAccent') if dark else C.c('text.primary')
    return [D.rect(x, y, x + w, y + h, fill=None if dark else C.c('bg.raised'), stroke=col, width=max(1.5, h * 0.06), cut=h * 0.15),
            D.text(x + w / 2, y + h / 2, key, size, col, 'medium', anchor='m')]


def label_value(C, x, y, label, value, lsize, vsize, vcol=None, field=None, anchor='l'):
    return [D.text(x, y, label, lsize, C.c('screen.dim'), 'regular', anchor=anchor),
            D.text(x, y + lsize * 0.6 + vsize * 0.62, value, vsize, vcol or C.c('text.primary'), 'medium', anchor=anchor, field=field)]


def bearing_words(right, up):
    if abs(up) > 88:
        h = '垂直方向'
    elif abs(right) < 2:
        h = '正前方'
    elif abs(right) > 178:
        h = '正后方'
    else:
        h = '%s %d°' % ('右' if right > 0 else '左', round(abs(right)))
    v = '同高度' if abs(up) < 2 else '%s %d°' % ('上' if up > 0 else '下', round(abs(up)))
    return h, v


def instrument0(C, s):
    """Primary flight (x 20..500) + navigation (x 532..1004). Forward seat view sees y < ~205 only."""
    dl = [D.rect(0, 0, W, H, fill=C.c('screen.bg'), id='background'), D.line(516, 20, 516, 492, C.c('screen.rule'), 2, id='divider')]
    mode = s.get('mode') or ('landed' if s.get('landed') else 'docked')
    lab, sty = MODES[mode]
    ch, w = chip(C, 20, 18, 60, lab, sty, 38, icon='error' if sty == 'fault' else None)
    dl += ch
    docked = mode in ('docked', 'landed')
    quantum = s.get('eta') is not None                                    # ART-UI-03: any navigation-flown stellar phase with a real ETA
    # band A: speed (or quantum time to the approach point)
    if quantum:
        dl.append(D.text(20, 104, '至进近点 约', 28, C.c('screen.dim'), 'regular', id='pfd.eta.label'))
        dl.append(D.text(20, 156, str(s['eta']), 96, C.c('text.primary'), 'medium', field='pfd.quantum_eta'))
        ew = D.text_w(str(s['eta']), 'medium', 96)
        dl.append(D.text(28 + ew, 170, '秒', 40, C.c('text.secondary'), 'regular'))
        x0, x1 = 300, 488
        dl.append(D.text(x0, 104, s.get('etaLabel', '量子段'), 28, C.c('screen.dim'), 'regular'))
        dl.append(D.rect(x0, 146, x1, 160, fill=C.c('screen.rule')))
        dl.append(D.rect(x0, 146, x0 + (x1 - x0) * s.get('progress', 0), 160, fill=C.c('accent.teal'), id='pfd.quantum_progress'))
    elif s.get('bigOffset'):                                              # ART-UI-03 G6: returning to the route, the runtime reports Speed 0
        num, unit = s['bigOffset'].split()
        dl.append(D.text(20, 104, '偏离航路', 28, C.c('screen.dim'), 'regular', id='pfd.rejoin.label'))
        dl.append(D.text(20, 156, num, 96, C.c('state.warn'), 'medium', field='nd.offset'))
        dl.append(D.text(28 + D.text_w(num, 'medium', 96), 170, unit, 40, C.c('text.secondary'), 'regular'))
    else:
        unknown = s.get('speed', 0) is None                               # ART-UI-03 G10: navigation holds the ship and there is no real reading
        sp = '—' if docked or unknown else str(s.get('speed', 0))
        dl.append(D.text(20, 150, sp, 104, C.c('screen.dim') if docked or unknown else C.c('text.primary'), 'medium', field='pfd.speed'))
        sw = D.text_w(sp, 'medium', 104)
        dl.append(D.text(30 + sw, 172, 'm/s', 36, C.c('text.secondary'), 'regular'))
        x0, x1 = 300, 488
        lim = s.get('limit', 180)
        if not docked:
            dl.append(D.rect(x0, 98, x1, 110, fill=C.c('screen.rule')))
            if not unknown:
                dl.append(D.rect(x0, 98, x0 + (x1 - x0) * min(1, s.get('speed', 0) / 180.0), 110, fill=C.c('text.primary'), id='pfd.speed_bar'))
            if lim < 180:
                lx = x0 + (x1 - x0) * lim / 180.0
                dl.append(D.line(lx, 88, lx, 120, C.c('state.warn'), 4))
                dl += chip(C, x0, 126, 40, '上限 %d' % lim, 'caution', 26)[0]
            if s.get('brake'):
                dl.append(D.text(x0, 150, '制动', 26, C.c('screen.dim'), 'regular'))
                dl.append(D.text(x0, 184, s['brake'], 40, C.c('text.primary'), 'medium', field='pfd.approach.brake'))
    # band B: guide cue box + guide / bearing / berth
    bx0, by0, bx1, by1 = 20, 232, 210, 492
    cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
    dl.append(D.rect(bx0, by0, bx1, by1, stroke=C.c('screen.rule'), width=2, id='pfd.cue_box'))
    dl.append(D.line(cx - 22, cy, cx - 8, cy, C.c('text.secondary'), 3)); dl.append(D.line(cx + 8, cy, cx + 22, cy, C.c('text.secondary'), 3))
    dl.append(D.line(cx, cy - 22, cx, cy - 8, C.c('text.secondary'), 3)); dl.append(D.line(cx, cy + 8, cx, cy + 22, C.c('text.secondary'), 3))
    g = s.get('guide')
    if g and not docked:
        kind, dist, right, up = g
        hw, hh = (bx1 - bx0) / 2 - 16, (by1 - by0) / 2 - 16
        rx, ry = max(-1, min(1, right / 90.0)), max(-1, min(1, up / 90.0))
        px, py = cx + rx * hw, cy - ry * hh
        col = C.c('accent.teal')
        if abs(right) > 90 or abs(up) > 90:
            # outside +-90: caret on the box edge pointing outward
            import math
            ang = math.atan2(-ry, rx)
            ex, ey = cx + math.cos(ang) * hw, cy + math.sin(ang) * hh
            ex = max(bx0 + 14, min(bx1 - 14, ex)); ey = max(by0 + 14, min(by1 - 14, ey))
            pts = [(ex + 14 * math.cos(ang), ey + 14 * math.sin(ang)), (ex + 12 * math.cos(ang + 2.4), ey + 12 * math.sin(ang + 2.4)), (ex + 12 * math.cos(ang - 2.4), ey + 12 * math.sin(ang - 2.4))]
            dl.append(D.poly(pts, fill=col, id='pfd.cue_caret'))
        else:
            dl.append(D.poly([(px, py - 14), (px + 14, py), (px, py + 14), (px - 14, py)], fill=None, stroke=col, width=4, id='pfd.cue_diamond'))
        hword, vword = bearing_words(right, up)
        dl += label_value(C, 232, 250, kind, dist, 26, 36, field='pfd.guide')
        dl += label_value(C, 232, 338, '方位', '%s · %s' % (hword, vword), 26, 34, field='pfd.guide.bearing')
        if s.get('berth'):
            hgt, lat = s['berth'][0], s['berth'][1]
            dl += label_value(C, 232, 426, '泊位 高差 · 横偏', '%s · %s' % (hgt, lat), 26, 34, field='pfd.approach.berth')
        else:
            dl += label_value(C, 232, 426, '俯仰', '%+d°' % s.get('pitch', 0) if s.get('pitch') else '0°', 26, 36, field='pfd.pitch')
    else:
        dl.append(D.text(232, 362, '无引导点' if not docked else '停靠中', 32, C.c('screen.dim'), 'regular'))
    # navigation pane
    nx = 540
    dest = s.get('destination', '—')
    dl.append(D.text(nx, 50, dest, 56, C.c('text.primary'), 'medium', field='nd.destination'))
    dw = D.text_w(dest, 'medium', 56)
    ttype = s.get('destType') or ('空间站' if dest in ('启明港', '远望站', '麦穗站') else '地表港')
    dl += chip(C, nx + dw + 16, 32, 38, ttype, 'plain', 26)[0]
    if docked:
        dl.append(D.text(nx, 112, '下一程', 30, C.c('screen.dim'), 'regular'))
    else:
        nav_on = sty == 'active'
        if mode == 'save':
            pass  # the PFD mode box already says 保存暂停; no second chip on the same screen
        elif nav_on:
            dl += chip(C, nx, 92, 44, '导航接管', 'active', 28)[0]
        else:
            dl += chip(C, nx, 92, 44, '接管', 'normal', 28, key='C')[0]
    if s.get('distance'):
        dl.append(D.text(nx, 172, s['distance'], 38, C.c('text.secondary'), 'medium', field='nd.distance'))
    # leg strip
    legs = s.get('leg') or []
    li = s.get('legIndex', 0)
    if legs:
        gx, gw = nx, (1004 - nx - 6 * (len(legs) - 1)) / len(legs)
        for i, name in enumerate(legs):
            x = gx + i * (gw + 6)
            r = [x, 240, x + gw, 288]
            if i == li and not docked:
                dl.append(D.rect(*r, fill=C.c('accent.teal'), cut=6)); dl.append(D.text((r[0] + r[2]) / 2, 264, name, 28, C.c('text.onAccent'), 'medium', anchor='m'))
            elif li is not None and i < li and not docked:                # ART-UI-03 IF-22: legIndex None = segment none, nothing lit
                dl.append(D.rect(*r, fill=C.c('screen.rule'), cut=6)); dl.append(D.text((r[0] + r[2]) / 2, 264, name, 28, C.c('screen.dim'), 'regular', anchor='m'))
            else:
                dl.append(D.rect(*r, stroke=C.c('screen.rule'), width=2, cut=6)); dl.append(D.text((r[0] + r[2]) / 2, 264, name, 28, C.c('text.secondary'), 'regular', anchor='m'))
    if s.get('offset'):
        dl += label_value(C, nx, 360, '偏离航路', s['offset'], 26, 40, C.c('state.warn'), field='nd.offset')
    return dl


STATE_ICON = {'normal': 'ok', 'caution': 'warning', 'fault': 'error', 'disabled': None, 'plain': None, 'active': None}


def status_row(C, y, h, icon, name, value, style, field):
    dl = [D.image(24, y + (h - 76) / 2, 100, y + (h + 76) / 2, C.icons[icon], tint=C.c({'fault': 'state.error', 'caution': 'state.warn'}.get(style, 'text.secondary')))]
    dl.append(D.text(122, y + h / 2, name, 54, C.c('text.primary'), 'medium'))
    if style in ('fault', 'caution'):
        ch, w = chip(C, 0, 0, 72, value, style, 50, icon=STATE_ICON[style])
        dl += D.shift(ch, 1000 - w, y + (h - 72) / 2)
    else:
        dl.append(D.text(1000, y + h / 2, value, 58, C.c('text.secondary') if style == 'plain' else C.c('text.primary'), 'medium', anchor='r', field=field))
    dl.append(D.line(24, y + h, 1000, y + h, C.c('screen.rule'), 2))
    return dl


def instrument1(C, s):
    """Viewed from the seat at about 177 cm: four rows, large type, nothing decorative."""
    dl = [D.rect(0, 0, W, H, fill=C.c('screen.bg'), id='background')]
    dl.append(D.text(24, 44, '船舶状态', 44, C.c('text.secondary'), 'medium'))
    faults = sum(1 for k in ('cooling', 'pump') if s.get(k) == 'fault')
    limited = s.get('limit', 180) < 180 or s.get('mode') == 'save'
    if faults:
        ch, w = chip(C, 0, 14, 62, '%d 项故障' % faults, 'fault', 44, icon='error')
    elif limited or s.get('lighting') == 'emergency':
        ch, w = chip(C, 0, 14, 62, '有限制', 'caution', 44, icon='warning')
    else:
        ch, w = chip(C, 0, 14, 62, '正常', 'plain', 44, icon='ok')
    dl += D.shift(ch, 1000 - w, 0)
    dl.append(D.line(24, 88, 1000, 88, C.c('screen.rule'), 2))
    rows = []
    lim = s.get('limit', 180)
    if s.get('mode') == 'save':
        rows.append(('dmg_propulsion_isolated', '推进', '停车 · 保存暂停', 'caution', 'sys.propulsion'))
    elif lim < 180:
        rows.append(('dmg_propulsion_degraded', '推进', '上限 %d m/s' % lim, 'caution', 'sys.propulsion'))
    else:
        rows.append(('dmg_propulsion_normal', '推进', '正常', 'normal', 'sys.propulsion'))
    cool = s.get('cooling', 'standby')
    temp = (s.get('cold') or {}).get('temperature')
    cv = {'standby': ('待机', 'plain'), 'normal': ('正常', 'normal'), 'fault': ('故障', 'fault'), 'bypass': ('旁路', 'caution'), 'defer': ('暂缓维修', 'caution')}[cool]
    rows.append(('dmg_cooling_failed' if cool == 'fault' else 'dmg_cooling_degraded' if cv[1] == 'caution' else 'dmg_cooling_normal', '冷却',
                 cv[0] + (' · %.1f °C' % temp if temp is not None else ''), cv[1], 'sys.cooling'))
    pump = s.get('pump', 'online')
    pv = {'online': ('正常', 'normal'), 'fault': ('故障', 'fault'), 'isolated': ('已隔离', 'caution')}[pump]
    rows.append(('repair', '泵 C-02', pv[0], pv[1], 'sys.pump'))
    lt = s.get('lighting', 'normal')
    rows.append(('power', '照明', '应急' if lt == 'emergency' else '正常', 'caution' if lt == 'emergency' else 'normal', 'sys.lighting'))
    y = 94
    for icon, name, val, sty, fld in rows:
        dl += status_row(C, y, 88, icon, name, val, sty, fld)
        y += 90
    lim_txt = '保存暂停 · 位置保留在最后确认点' if s.get('mode') == 'save' else '航行暂缓 · 终端操作中' if s.get('terminal') else '无运行限制'
    dl.append(D.text(24, 482, lim_txt, 40, C.c('state.warn') if lim_txt != '无运行限制' else C.c('screen.dim'), 'regular', field='sys.limits'))
    return dl


def instrument2(C, s):
    dl = [D.rect(0, 0, W, H, fill=C.c('screen.bg'), id='background')]
    dl.append(D.text(24, 44, '货运', 44, C.c('text.secondary'), 'medium'))
    units, cap = s.get('units', 0), s.get('capacity', 24)
    free = cap - units - s.get('reserved', 0) if s.get('reserved') else cap - units
    dl.append(D.text(1000, 44, '货舱 %d / %d U · 可用 %d U' % (units, cap, max(0, free)), 46, C.c('text.primary'), 'medium', anchor='r', field='cargo.total'))
    dl.append(D.line(24, 88, 1000, 88, C.c('screen.rule'), 2))
    bays = s.get('bays')
    if not bays:  # same installed rule as the cabin presentation: bay 3 needs hold level 1, bay 5 level 2 (24 U = level 0)
        left, bays = units, []
        for i, c in enumerate((8, 8, 4, 8, 4)):
            if (i == 2 and cap < 28) or (i == 4 and cap < 32):
                bays.append([0, c, 'absent']); continue
            u = min(c, left); left -= u
            bays.append([u, c, 'in' if u else 'empty'])
    gw = (1000 - 24 - 4 * 10) / 5
    for i, (u, c, st) in enumerate(bays):
        x0 = 24 + i * (gw + 10); r = [x0, 102, x0 + gw, 246]
        if st == 'absent':
            dl.append(D.rect(*r, stroke=C.c('screen.dim'), width=2, dash=[10, 8], cut=8))
            dl.append(D.text(x0 + 14, 134, '货位 %d' % (i + 1), 34, C.c('screen.dim'), 'regular'))
            dl.append(D.text(x0 + 14, 196, '未安装', 40, C.c('screen.dim'), 'regular'))
            continue
        moving = st == 'moving'
        if moving:
            dl.append(D.rect(*r, fill=C.c('screen.bg'), cut=8)); dl.append(D.hatch(*r, C.c('accent.amber'), period=16, width=4, alpha=0.35))
            dl.append(D.rect(*r, stroke=C.c('accent.amber'), width=3, cut=8))
        else:
            dl.append(D.rect(*r, stroke=C.c('screen.rule'), width=2, cut=8))
        dl.append(D.text(x0 + 14, 134, '货位 %d' % (i + 1), 34, C.c('screen.dim'), 'regular'))
        dl.append(D.text(x0 + 14, 192, '%d / %d U' % (u, c) if not moving else '转运中', 44, C.c('accent.amber') if moving else (C.c('text.primary') if u else C.c('screen.dim')), 'medium', field='cargo.bay%d' % (i + 1)))
        if u and not moving:
            dl.append(D.rect(x0 + 14, 224, x0 + 14 + (gw - 28) * u / c, 234, fill=C.c('accent.amber')))
    cold = s.get('cold')
    dl.append(D.text(24, 284, '冷链', 34, C.c('screen.dim'), 'regular'))
    if cold:
        t = cold['temperature']; over = t > 8
        dl.append(D.text(24, 346, '%.1f' % t, 88, C.c('state.error') if over else C.c('text.primary'), 'medium', field='cargo.cold.temperature'))
        tw = D.text_w('%.1f' % t, 'medium', 88)
        dl.append(D.text(34 + tw, 362, '°C', 42, C.c('text.secondary'), 'regular'))
        dl.append(D.text(34 + tw + 70, 362, '要求 2–8 °C', 34, C.c('screen.dim'), 'regular'))
        dl.append(D.text(24, 414, '品质 %d%%' % cold['quality'], 46, C.c('text.primary'), 'medium', field='cargo.cold.quality'))
        if cold.get('lossIn') is not None and not over:
            dl += chip(C, 24, 444, 62, '约 %d 秒后货损' % cold['lossIn'], 'caution', 40, icon='warning')[0]
        elif over:
            dl += chip(C, 24, 444, 62, '超温 · 货损中', 'fault', 40, icon='error')[0]
        if cold.get('backup'):
            dl += chip(C, 24, 444, 62, '应急保冷 %d 秒' % cold['backup'], 'caution', 40)[0]
    else:
        dl.append(D.text(24, 346, '无冷货', 46, C.c('screen.dim'), 'regular'))
    dl.append(D.line(520, 264, 520, 500, C.c('screen.rule'), 2))
    dl.append(D.text(546, 284, '装卸', 34, C.c('screen.dim'), 'regular'))
    ld = s.get('loading')
    if ld == 'active':
        dl += chip(C, 546, 312, 70, '进行中', 'normal', 48, icon='cargo')[0]
    elif ld == 'waiting':
        dl += chip(C, 546, 312, 70, '等待通道', 'caution', 48, icon='warning')[0]
    else:
        dl.append(D.text(546, 346, '空闲', 48, C.c('screen.dim'), 'regular'))
    dl.append(D.text(546, 440, '舷梯', 34, C.c('screen.dim'), 'regular'))
    dl.append(D.text(640, 440, {'open': '展开', 'moving': '收放中', 'stowed': '收拢'}.get(s.get('ramp', 'stowed'), '收拢'), 48, C.c('text.primary'), 'medium', field='cargo.ramp'))
    return dl


def old_lines(s, index):
    """Old WFView::Instrument() output for the same state (for the before / after comparison)."""
    mode_old = {'manual': '手动航行', 'quantum': '量子航行 · 至进近点约 %s 秒' % s.get('eta'), 'docking': '自动停靠', 'save': '保存暂停 · C 重试',
                'paused': '航行暂停 · 量子航行', 'landed': '已着陆', 'docked': '已停靠'}
    mode = s.get('mode') or ('landed' if s.get('landed') else 'docked')
    nav = mode_old.get(mode, '手动航行')
    if index == 0:
        speed = '' if mode in ('quantum',) else '%d m/s · ' % s.get('speed', 0)
        where = '目的地 · ' + s.get('destination', '') if s.get('mode') else s.get('port', '')
        return ['航行 / FLIGHT', speed + nav, where, '在位货物 · %d / %d U' % (s.get('units', 0), s.get('capacity', 24)), 'E · 离座']
    if index == 1:
        cold = s.get('cold')
        if cold:
            return ['船务 / SYSTEMS', '冷链故障 · 待诊断' if s.get('cooling') == 'fault' else '冷链运行', '柜温 · %.1f°C' % cold['temperature'], '委托 %d%%' % cold['quality'],
                    '在位货物 · %d U' % s.get('units', 0)]
        return ['船务 / SYSTEMS', '常温货运', '无需主动制冷', '船务自动运行', '在位货物 · %d U' % s.get('units', 0)]
    return ['值班 / CREW', '6060 CR', '当前载货 · %d / %d U' % (s.get('units', 0), s.get('capacity', 24)),
            '冷链设备待处理' if s.get('cooling') == 'fault' else nav, 'V · 委托与站点服务']


def old_screen(lines):
    """Approximation of the current widget: one row per line, each line ScaleToFit into its row; colours by line index (linear → sRGB)."""
    def srgb(l):
        return tuple(int(round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055))) for v in l)
    inks = [srgb((.5, .84, .78)), srgb((.88, .92, .91)), srgb((.55, .7, .72))] + [srgb((.88, .64, .30))] * 5
    dl = [D.rect(0, 0, W, H, fill='#1E5660')]
    rh = H / len(lines)
    for j, s in enumerate(lines):
        ink = '#%02X%02X%02X' % (inks[0] if j == 0 else inks[1] if j == 1 else inks[3] if 3 <= j < 8 else inks[2])
        tw = D.text_w(s, 'regular', 48)
        scale = min((rh - 4) / (48 * 1.17), (W - 8) / max(tw, 1))
        dl.append(D.text(8, rh * j + rh / 2, s, 48 * scale, ink, 'regular'))
    return dl
