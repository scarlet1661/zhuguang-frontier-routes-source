# ART-UI-01 batch 2: cabin device screens (1024x512 widget px on the 31.4x16.1 cm terminal planes).
# Each screen answers: what state is this device in, why (if abnormal), what can I do here.
# Status, cause and actions are separate blocks; costs sit in a tag beside the action, never inside its name.
import ui_dl as D
from ui_screens import chip, keycap, W, H

TITLES = {'cargo': '装卸与冷藏', 'life': '生命保障', 'equipment': '备件柜', 'engineering': '系统诊断台', 'pump': '冷却泵组 C-02'}
COLD_STYLE = {'无冷货': 'plain', '站点供冷': 'plain', '应急保冷': 'caution', '旁路保冷 · 限速': 'caution', '冷却泵异常': 'fault', '风机停转': 'fault', '冷却正常': 'normal'}


def header(C, key, label, style, icon=None):
    dl = [D.rect(0, 0, W, H, fill=C.c('screen.bg'), id='background'), D.text(24, 46, TITLES[key], 46, C.c('text.primary'), 'medium', id='device.title')]
    ch, w = chip(C, 0, 14, 64, label, style, 42, icon=icon)
    dl += D.shift(ch, 1000 - w, 0)
    dl.append(D.line(24, 92, 1000, 92, C.c('screen.rule'), 2))
    return dl


def row(C, y, label, value, vcol=None, field=None, vsize=46):
    return [D.text(24, y, label, 32, C.c('screen.dim'), 'regular'), D.text(250, y, value, vsize, vcol or C.c('text.primary'), 'medium', field=field)]


def actions(C, y0, acts):
    """Numbered actions, stacked up from the bottom edge; each [label, tag, (disabled reason)]. y0 is the highest allowed top."""
    dl = []
    if not acts:
        return dl
    rh = 58
    acts = acts[:3]
    y0 = max(y0 - 22, 496 - len(acts) * rh)
    dl.append(D.line(24, y0 - 10, 1000, y0 - 10, C.c('screen.rule'), 2))
    for i, a in enumerate(acts):
        y = y0 + i * rh
        label, tag = a[0], a[1]
        reason = a[2] if len(a) > 2 else None
        dim = reason is not None
        dl += keycap(C, 24, y + 6, 46, str(i + 1), 32, dark=False) if not dim else [D.rect(24, y + 6, 70, y + 52, stroke=C.c('text.disabled'), width=2, dash=[8, 6], cut=8),
                                                                                     D.text(47, y + 29, str(i + 1), 32, C.c('text.disabled'), 'medium', anchor='m')]
        dl.append(D.text(88, y + 29, label, 42, C.c('text.disabled') if dim else C.c('text.primary'), 'medium', field='device.actions'))
        if reason:
            dl.append(D.text(1000, y + 29, reason, 34, C.c('state.warn'), 'regular', anchor='r', field='device.action_reason'))
        elif tag:
            dl.append(D.text(1000, y + 29, tag, 36, C.c('text.secondary'), 'regular', anchor='r'))
    return dl


def steps(C, y, step, flow):
    names = ['诊断', '隔离', '换泵芯', '复测'] if flow == 'pump' else ['诊断', '复位风机']
    gw = (976 - 8 * (len(names) - 1)) / len(names)
    dl = []
    for i, n in enumerate(names):
        x = 24 + i * (gw + 8); r = [x, y, x + gw, y + 52]
        if i < step:
            dl += [D.rect(*r, fill=C.c('screen.rule'), cut=6), D.text((r[0] + r[2]) / 2, y + 26, n, 32, C.c('screen.dim'), 'regular', anchor='m')]
        elif i == step:
            dl += [D.rect(*r, fill=C.c('state.warn'), cut=6), D.text((r[0] + r[2]) / 2, y + 26, n, 34, C.c('text.onAccent'), 'medium', anchor='m')]
        else:
            dl += [D.rect(*r, stroke=C.c('screen.rule'), width=2, cut=6), D.text((r[0] + r[2]) / 2, y + 26, n, 32, C.c('text.secondary'), 'regular', anchor='m')]
    return dl


def cargo(C, s):
    c = s['cargo']
    st = c['status']
    dl = header(C, 'cargo', st, COLD_STYLE.get(st, 'plain'), icon={'fault': 'error', 'caution': 'warning'}.get(COLD_STYLE.get(st, 'plain')))
    dl += row(C, 140, '货舱', '%d / %d U%s' % (c['units'], c['cap'], ' · 预留 %d U' % c['reserved'] if c.get('reserved') else ''), field='device.cargo')
    cold = c.get('cold')
    if cold:
        over = cold.get('over') or cold['temperature'] > 8
        dl += row(C, 210, '冷链', '%.1f °C' % cold['temperature'], C.c('state.error') if over else None, field='device.cold')
        dl.append(D.text(250 + D.text_w('%.1f °C' % cold['temperature'], 'medium', 46) + 24, 214, '要求 2–8 °C', 32, C.c('screen.dim'), 'regular'))
        dl += row(C, 280, '品质', '%d%%' % cold['quality'], field='device.cold.quality')
        tag = None
        if over:
            tag = ('超温 · 货损中', 'fault', 'error')
        elif cold.get('lossIn') is not None:
            tag = ('约 %d 秒后货损' % cold['lossIn'], 'caution', 'warning')
        elif cold.get('backup'):
            tag = ('应急保冷 %d 秒' % cold['backup'], 'caution', 'warning')
        if tag:
            ch, w = chip(C, 0, 0, 58, tag[0], tag[1], 38, icon=tag[2])
            dl += D.shift(ch, 1000 - w, 252)
    else:
        dl += row(C, 210, '冷链', '无冷货', C.c('screen.dim'))
    dl += actions(C, 344, c['actions'])
    return dl


def life(C, s):
    l = s['life']
    done = l['check'] == 'done'
    dl = header(C, 'life', '检查完成' if done else '待检查', 'plain' if done else 'caution', icon='ok' if done else 'warning')
    dl += row(C, 150, '出航检查', '已完成' if done else '待检查', None if done else C.c('state.warn'), field='device.checks')
    # no pressure / oxygen readings: the game does not simulate them (the old fixed 101 kPa line is removed)
    dl += actions(C, 344, l['actions'])
    return dl


def equipment(C, s):
    e = s['equipment']
    lab = {'cabinet': ('泵芯在柜', 'plain'), 'issued': ('泵芯已领取', 'plain'), 'none': ('无备件', 'plain')}[e['spare']]
    dl = header(C, 'equipment', lab[0], lab[1])
    dl += row(C, 150, '备用泵芯', {'cabinet': '1 件', 'issued': '已领取', 'none': '无'}[e['spare']], field='device.spare')
    dl += row(C, 220, '费用', '领用免费 · 更换 120 CR', C.c('text.secondary'), vsize=40)
    dl += actions(C, 344, e['actions'])
    return dl


def engineering(C, s):
    g = s['engineering']
    lab = {'ok': ('冷却正常', 'normal', 'ok'), 'fault': ('冷却故障', 'fault', 'error'), 'bypass': ('旁路运行', 'caution', 'warning'), 'defer': ('暂缓维修', 'caution', 'warning')}[g['cooling']]
    dl = header(C, 'engineering', lab[0], lab[1], icon=lab[2])
    if s.get('flow') and g['cooling'] != 'ok':
        dl += steps(C, 112, s['step'] if s['flow'] == 'pump' else min(s['step'], 1), s['flow'])
        if g.get('cause'):
            dl += row(C, 210, '原因', g['cause'], field='device.repair_cause')
        if g.get('next'):
            col = C.c('state.warn') if g['cooling'] in ('bypass', 'defer') else C.c('accent.teal')
            dl.append(D.text(24, 276, g['next'], 42, col, 'medium', field='device.repair'))
    else:
        dl += row(C, 150, '冷却', '正常')
        dl += row(C, 220, '供电检查', '已完成' if g.get('power') == 'done' else '待检查', None if g.get('power') == 'done' else C.c('state.warn'), field='device.checks')
    dl += actions(C, 344, g['actions'])
    return dl


def pump(C, s):
    p = s['pump']
    lab = {'ok': ('正常', 'normal', 'ok'), 'fault': ('故障', 'fault', 'error'), 'isolated': ('已隔离', 'caution', 'warning'), 'replaced': ('已更换 · 待复测', 'caution', 'warning')}[p['state']]
    dl = header(C, 'pump', lab[0], lab[1], icon=lab[2])
    dl += row(C, 150, '状态', {'ok': '运行正常', 'fault': '泵芯卡滞' if s.get('step', 0) >= 1 else '异常', 'isolated': '回路已隔离', 'replaced': '待系统诊断台复测'}[p['state']], field='device.header')
    if p['state'] in ('isolated',):
        dl += row(C, 220, '更换', '泵芯 120 CR', C.c('text.secondary'), vsize=40)
    dl += actions(C, 344, p['actions'])
    return dl


BUILDERS = {'cargo': cargo, 'life': life, 'equipment': equipment, 'engineering': engineering, 'pump': pump}


def old_lines(key, s):
    """Today's WFView::Terminal() output for the same state (approximation, 9 rows)."""
    name = {'cargo': '装卸与冷藏', 'life': '生命保障', 'equipment': '备件柜', 'engineering': '系统诊断', 'pump': '冷却泵组'}[key]
    fault = s.get('flow') and s.get('step', 0) < 4
    step = s.get('step', 0)
    repair = '系统诊断台 · 可旁路保冷、暂缓维修，或隔离回路换泵。' if step == 1 and s.get('flow') == 'pump' else '维修区 · 前往系统诊断台。' if step == 0 else '冷却泵组更换泵芯。' if step == 2 else '系统诊断台恢复供电并复测。' if step == 3 else '设备运行正常。'
    status = {'life': '101 kPa · 供氧正常 · 水循环在线', 'equipment': '备用泵芯 · 领用免费，实际更换 120 CR',
              'cargo': '在位 %d / %d U · 委托预留 %d U' % (s['cargo']['units'], s['cargo']['cap'], s['cargo'].get('reserved', 0))}.get(key)
    if status is None:
        status = repair if fault else ('冷却泵组运行正常' if key == 'pump' else '供电 48 V · 储能 92% · 设备正常')
    cold = s['cargo'].get('cold')
    temp = '%.1f°C / 2–8°C · 品质 %.1f%%' % (cold['temperature'], cold['quality']) if cold else ''
    acts = [a[0] for a in s.get(key, {}).get('actions', [])]
    old_names = {'诊断': '诊断设备', '临时旁路': '临时旁路 · 免费 / 限速100', '暂缓维修': '暂缓维修 · 关闭旁路', '更换泵芯': '更换泵芯 · 120 CR', '复测': '恢复供电并复测', '领取泵芯': '领取备用泵芯'}
    lines = [name, status, temp]
    for j in range(5):
        lines.append('%d  %s' % (j + 1, old_names.get(acts[j], acts[j])) if j < len(acts) else ('无待执行操作' if j == 0 else ''))
    lines.append(repair)
    return lines
