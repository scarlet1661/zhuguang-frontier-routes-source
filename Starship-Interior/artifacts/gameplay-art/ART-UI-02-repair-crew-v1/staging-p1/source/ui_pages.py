# ART-UI-01 batch 2: operation pages (orders, market, upgrades, crew, ledger) and modals (journal, report, startup error).
# Slate units; same 380-wide right column as batch 1. Each page leads with the current choice, its key cost and result,
# then the main action; explanations sit behind ⓘ or a folded section instead of pushing buttons down.
import ui_dl as D
from ui_screens import chip, keycap
from ui_hud import panel, button, TABS, TAB_ICON, FONT

PW, PAD = 380, 14


def tabs(C, x, y, sel):
    dl = []
    tw = (PW - 2 * PAD - 8) / 3
    for i, (tid, name) in enumerate(TABS):
        tx = x + PAD + (i % 3) * (tw + 4); ty = y + PAD + (i // 3) * 44
        on = tid == sel
        dl.append(D.rect(tx, ty, tx + tw, ty + 40, fill='#22414A' if on else C.c('bg.raised'), stroke=C.c('stroke.soft'), width=1, cut=4))
        if on:
            dl.append(D.rect(tx + 6, ty + 36, tx + tw - 6, ty + 39, fill=C.c('accent.teal')))
        ix = tx + (tw - 18 - 6 - D.text_w(name, 'medium', 15 * FONT)) / 2
        col = C.c('text.primary') if on else C.c('text.secondary')
        dl += [D.image(ix, ty + 11, ix + 18, ty + 29, C.icons[TAB_ICON[tid]], tint=col), D.text(ix + 24, ty + 20, name, 15 * FONT, col, 'medium')]
    return dl, y + PAD + 88 + 12


def caption(C, x, y, t):
    return [D.text(x, y + 9, t, 13 * FONT, C.c('text.secondary'), 'regular')], y + 22


def info_btn(C, x, y, s=26):
    return [D.rect(x, y, x + s, y + s, stroke=C.c('stroke'), width=1, cut=4), D.text(x + s / 2, y + s / 2, 'i', 14 * FONT, C.c('text.secondary'), 'medium', anchor='m')]


def fold(C, x, y, w, title, opened=False):
    dl = [D.rect(x, y, x + w, y + 36, fill=C.c('bg.raised'), stroke=C.c('stroke.soft'), width=1, cut=4),
          D.text(x + 12, y + 18, title, 15 * FONT, C.c('text.primary'), 'medium'),
          D.text(x + w - 14, y + 18, '▾' if opened else '▸', 15 * FONT, C.c('text.secondary'), 'medium', anchor='r')]
    return dl, y + 42


def orders(C, x, y0, p, copy):
    dl, y = tabs(C, x, y0, 'orders')
    w = PW - 2 * PAD; xi = x + PAD
    t, y = caption(C, xi, y, copy['page.orders.current']); dl += t
    c = p['current']
    h = 132
    dl.append(D.rect(xi, y, xi + w, y + h, fill='#1F3A42', stroke=C.c('accent.teal'), width=1.5, cut=6))
    dl.append(D.text(xi + 12, y + 20, c['name'], 17 * FONT, C.c('text.primary'), 'medium', field='orders.card'))
    ch, cw = chip(C, 0, 0, 24, '冷藏 2–8 °C' if c['cold'] else '常温', 'plain' if not c['cold'] else 'normal', 13 * FONT)
    dl += D.shift(ch, xi + w - 12 - cw, y + 8)
    dl.append(D.text(xi + 12, y + 46, '%s → %s · %d U' % (c['route'][0], c['route'][1], c['units']), 15 * FONT, C.c('text.secondary'), 'regular'))
    dl.append(D.text(xi + 12, y + 76, copy['page.orders.net_upper'].format(net=c['net']), 17 * FONT, C.c('accent.teal'), 'medium', field='orders.card'))
    dl.append(D.text(xi + 12, y + 100, copy['page.orders.gross_service'].format(gross=c['gross'], service=c['service']), 13 * FONT, C.c('text.secondary'), 'regular'))
    dl.append(D.text(xi + 12, y + 120, copy['page.orders.free_after'].format(free=c['free']), 13 * FONT, C.c('text.secondary'), 'regular'))
    y += h + 8
    for label, ok in p['actions']:
        dl += button(C, xi, y, w, 44, label, None, primary=ok, disabled=not ok); y += 50
    dl.append(D.text(xi, y + 8, copy['page.orders.footnote'], 13 * FONT, C.c('text.secondary'), 'regular')); y += 26
    dl.append(D.image(xi, y + 4, xi + 18, y + 22, C.icons['info'], tint=C.c('text.secondary')))
    dl.append(D.text(xi + 26, y + 13, p['suggestion'], 15 * FONT, C.c('text.primary'), 'regular', field='orders.suggestion'))
    dl += info_btn(C, xi + w - 26, y); y += 32
    dl.append(D.image(xi, y + 4, xi + 18, y + 22, C.icons['location'], tint=C.c('text.secondary')))
    dl.append(D.text(xi + 26, y + 13, p['region'], 15 * FONT, C.c('text.primary'), 'regular', field='orders.region'))
    dl += info_btn(C, xi + w - 26, y); y += 38
    t, y = caption(C, xi, y, copy['page.orders.list_header']); dl += t
    for name, dest, units, cold, net, flag, reason in p['list']:
        hh = 52
        sel = flag == 'current'
        blocked = flag == 'blocked'
        dl.append(D.rect(xi, y, xi + w, y + hh, fill='#1F3A42' if sel else C.c('bg.raised'), stroke=C.c('accent.teal') if sel else C.c('stroke.soft'), width=1.5 if sel else 1, cut=4,
                         dash=None))
        dl.append(D.text(xi + 12, y + 16, name, 15 * FONT, C.c('text.disabled') if blocked else C.c('text.primary'), 'medium'))
        dl.append(D.text(xi + 12, y + 38, '→ %s · %d U · %s · 上限 %d CR' % (dest, units, '冷藏' if cold else '常温', net), 13 * FONT, C.c('text.disabled') if blocked else C.c('text.secondary'), 'regular'))
        if sel:
            ch, cw = chip(C, 0, 0, 22, copy['page.orders.mark_current'], 'active', 12 * FONT)
            dl += D.shift(ch, xi + w - 10 - cw, y + 6)
        elif blocked:
            ch, cw = chip(C, 0, 0, 22, reason, 'disabled', 12 * FONT)
            dl += D.shift(ch, xi + w - 10 - cw, y + 6)
        y += hh + 6
    f, y = fold(C, xi, y + 4, w, copy['page.orders.transport.toggle_open'].format(n=p['transport'])); dl += f
    h = y - y0 + PAD - 6
    return panel(C, x, y0, x + PW, y0 + h) + dl, [x, y0, x + PW, y0 + h]


def market(C, x, y0, p, copy):
    dl, y = tabs(C, x, y0, 'market')
    w = PW - 2 * PAD; xi = x + PAD
    dl.append(D.text(xi, y + 18, copy['page.market.qty'], 15 * FONT, C.c('text.secondary'), 'regular'))
    dl += button(C, xi + 120, y, 44, 36, '−'); dl += button(C, xi + w - 44, y, 44, 36, '+')
    dl.append(D.rect(xi + 170, y, xi + w - 50, y + 36, fill=C.c('bg.raised'), stroke=C.c('stroke.soft'), width=1, cut=4))
    dl.append(D.text((xi + 170 + xi + w - 50) / 2, y + 18, '%d U' % p['qty'], 17 * FONT, C.c('text.primary'), 'medium', anchor='m'))
    y += 48
    dl.append(D.text(xi, y + 8, copy['page.market.col_good'], 12 * FONT, C.c('text.secondary'), 'regular'))
    dl.append(D.text(xi + 104, y + 8, copy['page.market.col_price'], 12 * FONT, C.c('text.secondary'), 'regular'))
    dl.append(D.text(xi + w, y + 8, copy['page.market.col_margin'].format(destination=p['destination']), 12 * FONT, C.c('text.secondary'), 'regular', anchor='r'))
    y += 20
    other = [r for r in p['rows'] if not r[7]]
    for name, buy, sell, stock, held, avail, margin, ok in [r for r in p['rows'] if r[7]]:
        sel = name == p['selected']
        hh = 84
        dl.append(D.rect(xi, y, xi + w, y + hh, fill='#1F3A42' if sel else C.c('bg.raised'), stroke=C.c('accent.teal') if sel else C.c('stroke.soft'), width=1.5 if sel else 1, cut=4))
        dl.append(D.text(xi + 10, y + 18, name, 16 * FONT, C.c('text.primary'), 'medium', field='market.row'))
        dl.append(D.text(xi + 104, y + 18, '%d · %d' % (buy, sell), 15 * FONT, C.c('text.primary'), 'regular'))
        up = margin >= 0
        dl.append(D.text(xi + w - 10, y + 18, '%s %+d' % ('▲' if up else '▼', margin), 15 * FONT, C.c('state.ok') if up else C.c('state.warn'), 'medium', anchor='r'))
        dl.append(D.text(xi + 10, y + 44, '库存 %d · 持货 %d' % (stock, held), 13 * FONT, C.c('text.secondary'), 'regular'))
        ch, cw = chip(C, 0, 0, 22, avail, 'caution' if avail == '紧缺' else 'plain', 12 * FONT)
        dl += D.shift(ch, xi + 150, y + 33)
        dl += button(C, xi + w - 160, y + 52, 74, 26, copy['page.market.btn_buy']); dl += button(C, xi + w - 80, y + 52, 74, 26, copy['page.market.btn_sell'])
        y += hh + 4
        if sel:
            q = p['quote']
            qh = 126
            dl.append(D.rect(xi + 10, y, xi + w, y + qh, fill=C.c('bg.panel'), stroke=C.c('accent.teal'), width=1, cut=4))
            dl.append(D.text(xi + 22, y + 18, copy['page.market.quote'].format(good=q['good'], qty=q['qty'], payOrGet='应付' if q['buying'] else '应收', total=q['total']), 16 * FONT, C.c('text.primary'), 'medium', field='market.quote'))
            dl.append(D.text(xi + 22, y + 42, copy['page.market.quote_profit'].format(kind='整批预计差价', profit='%+d' % q['profit']), 15 * FONT, C.c('state.ok'), 'regular'))
            dl.append(D.text(xi + 22, y + 64, copy['page.market.quote_after'].format(credits=q['credits'], free=q['free']), 13 * FONT, C.c('text.secondary'), 'regular', field='market.after'))
            dl.append(D.text(xi + 22, y + 84, copy['page.market.quote_breakeven'].format(quality=q['breakeven']), 13 * FONT, C.c('state.warn'), 'regular'))
            dl += button(C, xi + 22, y + 94, w - 34, 28, copy['page.market.confirm'], None, primary=True)
            y += qh + 6
    if other:
        t, y = caption(C, xi, y + 4, copy['page.market.not_traded']); dl += t
        for r in other:
            dl.append(D.text(xi + 10, y + 12, '%s · 持货 %d U' % (r[0], r[4]), 15 * FONT, C.c('text.disabled'), 'regular')); y += 26
    dl += info_btn(C, xi + w - 26, y + 2)
    dl.append(D.text(xi, y + 15, copy['page.market.rules'], 13 * FONT, C.c('text.secondary'), 'regular'))
    y += 34
    h = y - y0 + PAD - 6
    return panel(C, x, y0, x + PW, y0 + h) + dl, [x, y0, x + PW, y0 + h]


def upgrades(C, x, y0, p, copy):
    dl, y = tabs(C, x, y0, 'upgrades')
    w = PW - 2 * PAD; xi = x + PAD
    dl.append(D.text(xi, y + 12, copy['page.upgrades.credits'].format(credits=p['credits']), 15 * FONT, C.c('text.secondary'), 'regular', field='ledger.summary')); y += 30
    for key, name, level, gain, sub, price in p['cards']:
        maxed = level >= 2
        sel = key == p['quoteFor']
        hh = 118 if not sel else 158
        dl.append(D.rect(xi, y, xi + w, y + hh, fill='#1F3A42' if sel else C.c('bg.raised'), stroke=C.c('accent.teal') if sel else C.c('stroke.soft'), width=1.5 if sel else 1, cut=4))
        dl.append(D.text(xi + 12, y + 20, name, 17 * FONT, C.c('text.primary'), 'medium', field='upgrades.card'))
        ch, cw = chip(C, 0, 0, 24, copy['page.upgrades.level'].format(level=level), 'plain', 13 * FONT)
        dl += D.shift(ch, xi + w - 12 - cw, y + 8)
        dl.append(D.text(xi + 12, y + 48, gain, 15 * FONT, C.c('text.primary'), 'regular'))
        dl.append(D.text(xi + 12, y + 72, sub, 13 * FONT, C.c('text.secondary'), 'regular'))
        if maxed:
            dl += button(C, xi + 12, y + 84, w - 24, 28, copy['page.upgrades.maxed'], None, disabled=True)
        elif sel:
            # the quote replaces 查看价格: price and balance after on one line, then the confirm button on its own row
            dl.append(D.text(xi + 12, y + 98, copy['page.upgrades.price'].format(price=price, after=p['credits'] - price), 15 * FONT, C.c('text.primary'), 'medium', field='upgrades.quote'))
            dl += button(C, xi + 12, y + 114, w - 24, 34, copy['page.upgrades.confirm'], None, primary=True)
        else:
            dl += button(C, xi + 12, y + 84, w - 24, 28, copy['page.upgrades.preview'])
        y += hh + 8
    h = y - y0 + PAD - 6
    return panel(C, x, y0, x + PW, y0 + h) + dl, [x, y0, x + PW, y0 + h]


def crew(C, x, y0, p, copy):
    dl, y = tabs(C, x, y0, 'crew')
    w = PW - 2 * PAD; xi = x + PAD
    hh = 116
    dl.append(D.rect(xi, y, xi + w, y + hh, fill=C.c('bg.raised'), stroke=C.c('stroke.soft'), width=1, cut=6))
    dl.append(D.image(xi + 12, y + 10, xi + 34, y + 32, C.icons['seat'], tint=C.c('text.secondary')))
    dl.append(D.text(xi + 42, y + 21, copy['page.crew.brief_unhired'], 17 * FONT, C.c('text.primary'), 'medium', field='crew.card'))
    ch, cw = chip(C, 0, 0, 24, p['status'], 'plain', 13 * FONT)
    dl += D.shift(ch, xi + w - 12 - cw, y + 9)
    dl.append(D.text(xi + 12, y + 56, copy['page.crew.wage'].format(reserved=p['reserved']), 15 * FONT, C.c('text.primary'), 'regular', field='crew.card'))
    dl.append(D.text(xi + 12, y + 86, copy['page.crew.parts'].format(state='已授权' if p['parts'] else '未授权', limit=p['limit']), 15 * FONT, C.c('text.secondary'), 'regular'))
    y += hh + 10
    half = (w - 8) / 2
    dl += button(C, xi, y, half, 40, copy['page.crew.assist'], None, primary=False)
    dl += button(C, xi + half + 8, y, half, 40, copy['page.crew.standby'], None, primary=False); y += 48
    dl += button(C, xi, y, w, 40, copy['page.crew.revoke'] if p['parts'] else copy['page.crew.authorize']); y += 48
    dl += button(C, xi, y, w, 40, copy['page.crew.dismiss']); y += 46
    h = y - y0 + PAD - 6
    return panel(C, x, y0, x + PW, y0 + h) + dl, [x, y0, x + PW, y0 + h]


def ledger(C, x, y0, p, copy):
    dl, y = tabs(C, x, y0, 'ledger')
    w = PW - 2 * PAD; xi = x + PAD
    dl.append(D.text(xi, y + 10, copy['page.ledger.balance_label'], 13 * FONT, C.c('text.secondary'), 'regular'))
    dl.append(D.text(xi, y + 40, '%d CR' % p['credits'], 26 * FONT, C.c('text.primary'), 'bold', field='ledger.summary'))
    y += 66
    dl.append(D.text(xi, y + 8, copy['page.ledger.inventory_cost'].format(cost=p['inventoryCost']), 13 * FONT, C.c('text.secondary'), 'regular')); y += 26
    hh = 64
    dl.append(D.rect(xi, y, xi + w, y + hh, fill=C.c('bg.raised'), stroke=C.c('stroke.soft'), width=1, cut=4))
    dl.append(D.text(xi + 12, y + 20, copy['page.ledger.latest'].format(id=p['latest'][0], net=p['latest'][1]), 15 * FONT, C.c('text.primary'), 'medium'))
    dl.append(D.text(xi + 12, y + 44, copy['page.ledger.window'].format(cash='%+d' % p['window'][0], realized='%+d' % p['window'][1]), 13 * FONT, C.c('text.secondary'), 'regular'))
    y += hh + 10
    f, y = fold(C, xi, y, w, copy['page.ledger.business']); dl += f
    f, y = fold(C, xi, y, w, copy['page.ledger.manifest']); dl += f
    f, y = fold(C, xi, y, w, copy['page.ledger.history'], opened=True); dl += f
    for text, amt in p['history']:
        dl.append(D.text(xi + 10, y + 12, text, 13 * FONT, C.c('text.primary'), 'regular', field='ledger.history'))
        if amt is not None:
            dl.append(D.text(xi + w - 6, y + 12, '%+d' % amt, 13 * FONT, C.c('state.ok') if amt > 0 else C.c('text.secondary'), 'medium', anchor='r'))
        y += 24
    h = y - y0 + PAD
    return panel(C, x, y0, x + PW, y0 + h) + dl, [x, y0, x + PW, y0 + h]


PAGES = {'orders': orders, 'market': market, 'upgrades': upgrades, 'crew': crew, 'ledger': ledger}


def journal(C, W, H, copy):
    w, h = 980, 620
    x, y = (W - w) / 2, (H - h) / 2
    dl = [D.rect(0, 0, W, H, fill='#05090B', alpha=0.55), D.rect(x, y, x + w, y + h, fill='#13222A', alpha=0.97, stroke=C.c('stroke.soft'), width=1, cut=10)]
    dl.append(D.text(x + 28, y + 36, copy['modal.journal.title'], 26 * FONT, C.c('text.primary'), 'bold'))
    dl += keycap(C, x + w - 120, y + 22, 26, 'Esc', 13 * FONT * 0.8)
    dl.append(D.text(x + w - 80, y + 35, copy['modal.journal.close'], 15 * FONT, C.c('text.secondary'), 'regular'))
    cx = x + 28; cy = y + 76
    dl.append(D.text(cx, cy, copy['modal.journal.session'], 15 * FONT, C.c('text.secondary'), 'regular'))
    notes = [('冷却恢复 · 开始降温', '14:02'), ('泵芯已换 · 回诊断台复测', '13:58'), ('回路已隔离 · 可换泵芯', '13:55'), ('泵芯卡滞 · 先隔离回路', '13:54'), ('冷链警报 · 冷却泵异常', '13:52'), ('已启航 · 到站自动停靠', '13:40')]
    for i, (t, ts) in enumerate(notes):
        yy = cy + 32 + i * 34
        dl.append(D.text(cx, yy, ts, 13 * FONT, C.c('text.disabled'), 'regular'))
        dl.append(D.text(cx + 62, yy, t, 15 * FONT, C.c('text.primary'), 'regular'))
    rx = x + w / 2 + 10
    dl.append(D.text(rx, cy, '最近结算 · R-0418', 15 * FONT, C.c('text.secondary'), 'regular'))
    rows = [('报酬', '+1250'), ('服务费', '−70'), ('泵芯', '−120'), ('货损', '0'), ('品质', '98%'), ('净收入', '1060 CR')]
    for i, (k, v) in enumerate(rows):
        yy = cy + 32 + i * 30
        dl.append(D.text(rx, yy, k, 15 * FONT, C.c('text.secondary'), 'regular'))
        dl.append(D.text(x + w - 30, yy, v, 15 * FONT, C.c('text.primary'), 'medium', anchor='r'))
    yy = cy + 32 + 6 * 30 + 20
    dl.append(D.text(rx, yy, '货舱 8 / 24 U · 预留 8 U', 15 * FONT, C.c('text.secondary'), 'regular'))
    return dl, [x, y, x + w, y + h]


def report(C, W, H, copy):
    w, h = 720, 400
    x, y = (W - w) / 2, (H - h) / 2
    dl = [D.rect(0, 0, W, H, fill='#05090B', alpha=0.55), D.rect(x, y, x + w, y + h, fill='#13222A', alpha=0.97, stroke=C.c('stroke.soft'), width=1, cut=10)]
    dl.append(D.text(x + 28, y + 36, '报告问题', 26 * FONT, C.c('text.primary'), 'bold'))
    dl.append(D.text(x + 28, y + 76, copy['modal.report.intro'], 15 * FONT, C.c('text.secondary'), 'regular'))
    dl.append(D.rect(x + 28, y + 100, x + w - 28, y + 270, fill=C.c('bg.raised'), stroke=C.c('stroke'), width=1, cut=4))
    dl.append(D.text(x + 44, y + 124, '描述你遇到的问题，例如：左侧货箱边缘闪烁', 17 * FONT, C.c('text.disabled'), 'regular'))
    dl += button(C, x + 28, y + 290, 300, 46, '保存报告', None, primary=True)
    dl += button(C, x + w - 228, y + 290, 200, 46, copy['modal.report.close'], 'Esc')
    return dl, [x, y, x + w, y + h]


def startup(C, W, H, copy):
    dl = [D.rect(0, 0, W, H, fill='#08141A')]
    cx, cy = W / 2, H / 2
    dl.append(D.image(cx - 24, cy - 120, cx + 24, cy - 72, C.icons['error'], tint=C.c('state.error')))
    dl.append(D.text(cx, cy - 36, copy['modal.startup.title'], 26 * FONT, C.c('text.primary'), 'bold', anchor='m'))
    dl.append(D.text(cx, cy + 10, copy['modal.startup.generic'].format(code='CABIN-BIND'), 17 * FONT, C.c('text.secondary'), 'regular', anchor='m', field='modal.startup'))
    dl.append(D.text(cx, cy + 46, copy['modal.startup.keep_save'], 17 * FONT, C.c('state.ok'), 'medium', anchor='m'))
    dl.append(D.text(cx, cy + 96, copy['modal.startup.log'], 13 * FONT, C.c('text.disabled'), 'regular', anchor='m'))
    return dl, [cx - 300, cy - 130, cx + 300, cy + 110]
