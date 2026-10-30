# ART-UI-04-P0 (Claude): first self-defence encounter guidance plan. From enc_spec.json / enc_copy.json through enc_model.py it writes
# the state / ownership / copy / interface tables, the per-path SHA reuse table of GP007 / GP008 / GP009, the UI-04 layout.json, synthetic
# fixtures, the flow spec and diagram, editable SVGs and five CPU boards. Backgrounds are Codex's 1280x720 Shipping captures (read only):
# the 720p frame keeps the installed HUD as captured and draws the plan at 2/3; the 1080p frame is the same capture upscaled x1.5 (installed
# HUD soft, plan crisp). Installed elements the plan moves are filled from surrounding pixels and redrawn at their new place. GP009 parts
# are drawn with the frozen GP009 textures (nine-slice), icons are the frozen GP007 / v132 PNGs, effects the frozen GP008 flip-books, the
# target the frozen GP007-P2 preview render keyed off its flat background. Nothing here is a runtime asset.
# Usage: python enc_build.py <source dir> <out dir> <游戏 root>
import sys, os, json, csv, math, hashlib, copy as _copy
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
import ui_dl as D, ui_common as U, ui_screens as S, ui_hud as Hd, enc_model as M

FONT = Hd.FONT
CAPTION = 'CPU 合成设计图（非实机验收）'
GA = 'Starship-Interior/artifacts/gameplay-art/'
PKG = {'GP007 concept r1': GA + 'ART-GP-007-interceptor-concept/staging', 'GP007 concept r2': GA + 'ART-GP-007-interceptor-concept-r2/staging',
       'GP007 concept r3': GA + 'ART-GP-007-interceptor-concept-r3/staging', 'GP007-P1 staging-p1': GA + 'ART-GP-007-interceptor-grey-v1/staging-p1',
       'GP007-P1 staging-p1-notes': GA + 'ART-GP-007-interceptor-grey-v1/staging-p1-notes', 'GP007-P2 staging-p2': GA + 'ART-GP-007-interceptor-visual-v1/staging-p2',
       'GP008-P1 staging-p1': GA + 'ART-GP-008-combat-feedback-v1/staging-p1', 'GP009-P1 staging-p1': GA + 'ART-GP-009-encounter-hud-v1/staging-p1'}
GP009 = PKG['GP009-P1 staging-p1'] + '/'
GP008 = PKG['GP008-P1 staging-p1'] + '/'
V132 = 'Starship-Interior/artifacts/freight-art-v132/staging/hud/'
EV = 'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/'
CAP = {'ext_manual': EV + '20261030-114218-bf9a1864/flight-28-04-on.png', 'ext_idle': EV + '20261030-114218-bf9a1864/flight-28-06-on.png',
       'seat_q1': EV + '20261030-114218-bf9a1864/flight-28-01-on.png', 'seat_q2': EV + '20261030-114218-bf9a1864/flight-28-02-on.png',
       'pause': EV + '20261030-114218-bf9a1864/flight-28-05-on.png', 'walk_tab': EV + '20261029-222758-00f0acf4/repair-26-01.png',
       'walk': EV + '20261029-222758-00f0acf4/repair-26-07.png', 'terminal': EV + '20261029-222758-00f0acf4/repair-26-12.png'}
PREVIEW = PKG['GP007-P2 staging-p2'] + '/previews/GP007-P2-distance-lods.png'
GP009_TEX = ['T_GP009_TargetFrame_Clear', 'T_GP009_TargetFrame_Weak', 'T_GP009_TargetFrame_Lost', 'T_GP009_OffscreenArrow_Clear', 'T_GP009_OffscreenArrow_Weak',
             'T_GP009_OffscreenArrow_Lost', 'T_GP009_Plate', 'T_GP009_TagPlate', 'T_GP009_ComponentSlot', 'T_GP009_ThreatHatch', 'T_GP009_LostDash', 'T_GP009_FillHatch']
FX = {'muzzle': (GP008 + 'textures/standard/T_GP008_muzzle.png', 3), 'tracer': (GP008 + 'textures/standard/T_GP008_tracer.png', None),
      'fault_spark': (GP008 + 'textures/standard/T_GP008_fault_spark.png', 5), 'metal_hit': (GP008 + 'textures/standard/T_GP008_metal_hit.png', 4),
      'thrust': (GP008 + 'textures/standard/T_GP008_thrust.png', 6)}
CTINT = {'normal': 'text.secondary', 'degraded': 'state.warn', 'failed': 'state.error', 'isolated': 'accent.teal'}
FRAME = {'clear': 'T_GP009_TargetFrame_Clear', 'weak': 'T_GP009_TargetFrame_Weak', 'lost': 'T_GP009_TargetFrame_Lost'}
ARROW = {'clear': 'T_GP009_OffscreenArrow_Clear', 'weak': 'T_GP009_OffscreenArrow_Weak', 'lost': 'T_GP009_OffscreenArrow_Lost'}
SC = 1.5                                                                 # 720p capture px -> 1080 Slate


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


# ------------------------------------------------------------------ assets
def assets(root, work):
    A = {n: os.path.join(root, GP009, 'textures', n + '.png') for n in GP009_TEX}
    for n in ('accent_bar', 'bar_bg', 'bar_fill', 'panel', 'toast', 'keycap'):
        A[n] = os.path.join(root, V132, 'assets', 'brushes', n + '.png')
    for k, (p, _) in FX.items():
        A['fx_' + k] = os.path.join(root, p)
    A['interceptor'] = interceptor_sprite(root, work)
    return A


def interceptor_sprite(root, work):
    """GP007-P2 LOD0 600 px render from the frozen preview, keyed off its flat background by a border flood fill (CPU, read only)."""
    out = os.path.join(work, 'prep', 'gp007_p2_lod0_sprite.png')
    if os.path.isfile(out):
        return out
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im = np.asarray(Image.open(os.path.join(root, PREVIEW)).convert('RGB')).astype(np.int16)[150:520, 200:900]
    bg = im[2, 2].copy()
    d = np.abs(im - bg).max(-1)
    cand = d < 7
    seed = np.zeros_like(cand); seed[0, :] = seed[-1, :] = True; seed[:, 0] = seed[:, -1] = True; seed &= cand
    while True:
        g = seed.copy()
        g[1:] |= seed[:-1]; g[:-1] |= seed[1:]; g[:, 1:] |= seed[:, :-1]; g[:, :-1] |= seed[:, 1:]
        g &= cand
        if (g == seed).all():
            break
        seed = g
    a = (~seed).astype(np.float32)
    edge = a.copy(); edge[1:-1, 1:-1] = (a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:] + a[1:-1, 1:-1] * 4) / 8
    a = np.minimum(a, edge * 1.0 + 0.0)
    ys, xs = np.where(a > 0.02)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgba = np.dstack([im[y0:y1, x0:x1].astype(np.uint8), (a[y0:y1, x0:x1] * 255).astype(np.uint8)])
    Image.fromarray(rgba, 'RGBA').save(out)
    return out


def fx_cell(root, key):
    p, i = FX[key]
    if i is None:
        return None
    w = Image.open(os.path.join(root, p)).size[0] // 4
    return [(i % 4) * w, (i // 4) * w, (i % 4 + 1) * w, (i // 4 + 1) * w]


# ------------------------------------------------------------------ GP009 parts (Slate units)
def plate(r, A, tex='T_GP009_Plate', m=16):
    return [D.nine(r[0], r[1], r[2], r[3], A[tex], 0.25, m)]


def strip_dl(C, A, st, r):
    x0, y0 = r[0], r[1]; tint = C.c(st['tint'])
    dl = plate(r, A)
    if st['stripe'] == 'accent_bar':
        dl.append(D.image(x0 + 10, y0 + 8, x0 + 14, y0 + 40, A['accent_bar'], tint=tint))
    else:
        dl.append(D.image(x0 + 8, y0 + 8, x0 + 20, y0 + 40, A[st['stripe']], tint=tint))
    itint = C.c('text.primary') if st['phrase'] == 'enc.threat.contact' else tint
    dl.append(D.image(x0 + 28, y0 + 8, x0 + 60, y0 + 40, C.icons[st['icon']], tint=itint, alpha=st['iconAlpha']))
    ph = M.COPY[st['phrase']]
    dl.append(D.text(x0 + 70, y0 + 24, ph, 17 * FONT, C.c('text.primary'), 'medium', field='enc.threat'))
    if st['name']:
        dl.append(D.text(x0 + 70 + D.text_w(ph, 'medium', 17 * FONT) + 12, y0 + 24, st['name'], 17 * FONT, C.c('text.secondary'), 'regular', field='enc.targetName'))
    return dl


def target_tint(C, o):
    if o['target']['style'] == 'lost':
        return C.c('text.secondary')
    return C.c(o['strip']['tint'])


def tag_dl(C, A, tag, cx, y, tint, h=32):
    w = max(120, 36 + D.text_w(tag['distance'], 'medium', 14 * FONT) + 12)
    x = cx - w / 2
    return [D.nine(x, y, x + w, y + h, A['T_GP009_TagPlate'], 0.25, 8), D.image(x + 6, y + 4, x + 30, y + 28, C.icons[tag['icon']], tint=tint),
            D.text(x + 36, y + h / 2, tag['distance'], 14 * FONT, C.c('text.primary'), 'medium', field='enc.distanceText')], [x, y, x + w, y + h]


def frame_dl(C, A, o, cx, cy, size):
    tg = o['target']; tint = target_tint(C, o); h = size / 2
    al = {'clear': 1.0, 'weak': 0.8, 'lost': 0.85}[tg['style']]
    dl = [D.nine(cx - h, cy - h, cx + h, cy + h, A[FRAME[tg['style']]], 0.375, 24, tint=tint, alpha=al)]
    boxes = {'target_frame': [cx - h, cy - h, cx + h, cy + h]}
    if tg['tag']:
        t, b = tag_dl(C, A, tg['tag'], cx, cy + h + 6, tint)
        dl += t; boxes['target_tag'] = b
    return dl, boxes


def arrow_dl(C, A, o, field, ang):
    """Arrow on the track (field inset 28) along the ray from the field centre (GP009 placement); the pill sits inward."""
    tg = o['target']; tint = target_tint(C, o)
    fx0, fy0, fx1, fy1 = field; tx0, ty0, tx1, ty1 = fx0 + 28, fy0 + 28, fx1 - 28, fy1 - 28
    cx, cy = (fx0 + fx1) / 2, (fy0 + fy1) / 2; dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ts = [t for t in ((tx1 - cx) / dx if dx > 1e-9 else None, (tx0 - cx) / dx if dx < -1e-9 else None,
                      (ty1 - cy) / dy if dy > 1e-9 else None, (ty0 - cy) / dy if dy < -1e-9 else None) if t is not None]
    t = min(ts); px, py = cx + dx * t, cy + dy * t
    al = {'clear': 1.0, 'weak': 0.8, 'lost': 0.85}[tg['style']]
    dl = [D.image(px - 24, py - 24, px + 24, py + 24, A[ARROW[tg['style']]], tint=tint, angle=ang, alpha=al)]
    boxes = {'offscreen_arrow': [px - 24, py - 24, px + 24, py + 24]}
    if tg['tag']:
        w = max(72, 32 + D.text_w(tg['tag']['distance'], 'medium', 14 * FONT) + 10); h = 28
        side = abs(px - tx0) < 1 or abs(px - tx1) < 1
        if side:
            x = px - 24 - 8 - w if px > cx else px + 24 + 8; y = py - h / 2
        else:
            x = px - w / 2; y = py + 24 + 6 if py < cy else py - 24 - 6 - h
        x = min(max(x, fx0), fx1 - w); y = min(max(y, fy0), fy1 - h)
        dl += [D.nine(x, y, x + w, y + h, A['T_GP009_TagPlate'], 0.25, 8), D.image(x + 6, y + 4, x + 26, y + 24, C.icons[tg['tag']['icon']], tint=tint),
               D.text(x + 32, y + h / 2, tg['tag']['distance'], 14 * FONT, C.c('text.primary'), 'medium', field='enc.distanceText')]
        boxes['distance_pill'] = [x, y, x + w, y + h]
    return dl, boxes


def comp_dl(C, A, states, r):
    x0, y0 = r[0], r[1]; dl = plate(r, A)
    for i, c in enumerate(M.COMPONENTS):
        sx, sy = x0 + 12 + 48 * i, y0 + 8; v = states[c]; t = C.c(CTINT[v])
        dl.append(D.nine(sx, sy, sx + 40, sy + 40, A['T_GP009_ComponentSlot'], 0.25, 10, tint=t))
        dl.append(D.image(sx + 4, sy + 4, sx + 36, sy + 36, C.icons['dmg_%s_%s' % (c, v)], tint=t))
    return dl


def intent_dl(C, A, d, r):
    x0, y0 = r[0], r[1]; t = C.c(d['tint']); dl = plate(r, A)
    if d['icon']:
        dl.append(D.image(x0 + 14, y0 + 14, x0 + 42, y0 + 42, C.icons[d['icon']], tint=t))
    dl.append(D.text(x0 + 52, y0 + 28, M.COPY[d['label']], 17 * FONT, C.c('text.primary'), 'medium', field='enc.intent'))
    if d['track']:
        dl.append(D.image(x0 + 164, y0 + 24, x0 + 424, y0 + 32, A['bar_bg']))
        if d['track'] == 'fill' and d['progress'] is not None:
            dl.append(D.image(x0 + 164, y0 + 24, x0 + 164 + 260 * d['progress'], y0 + 32, A['bar_fill'], tint=t))
        if d['track'] == 'hatch':
            dl.append(D.tile(x0 + 164, y0 + 24, x0 + 424, y0 + 32, A['T_GP009_FillHatch'], 16, tint=t))
    return dl


# ------------------------------------------------------------------ installed elements redrawn where the plan moves them
def panel(C, r, cut=8, solid=False):
    return [D.rect(r[0], r[1], r[2], r[3], fill=C.c('bg.panel'), alpha=0.97 if solid else 0.88, stroke=C.c('stroke.soft'), width=1, cut=cut)]


def card_dl(C, sit, nxt):
    """Installed status card (post-B1, 720p captures): situation 17 pt, next line 16 pt, width 360."""
    h = 16 + 30 + (30 if nxt else 0) + 12
    dl = panel(C, [32, 32, 392, 32 + h])
    dl.append(D.text(48, 32 + 16 + 14, sit, 17 * FONT, C.c('text.primary'), 'regular', field='hud.situation'))
    if nxt:
        dl.append(D.text(48, 32 + 16 + 44, nxt, 16 * FONT, C.c('text.primary'), 'regular', field='hud.next'))
    return dl, [32, 32, 392, 32 + h]


def toast_dl(C, txt, r):
    dl = panel(C, r, cut=6)
    dl.append(D.image(r[0] + 16, r[1] + 15, r[0] + 34, r[1] + 33, C.icons['info'], tint=C.c('text.secondary')))
    dl.append(D.text(r[0] + 44, (r[1] + r[3]) / 2, txt, 17 * FONT, C.c('text.primary'), 'regular', field='hud.toast'))
    dl.append(D.text(r[2] - 16, (r[1] + r[3]) / 2, 'J 日志', 18 * FONT * 0.82, C.c('text.primary'), 'regular', anchor='r'))
    return dl


def alert_dl(C, txt, r):
    dl = panel(C, r, cut=6)
    dl.append(D.image(r[0] + 16, r[1] + 12, r[0] + 40, r[1] + 36, C.icons['warning'], tint=C.c('text.primary')))
    dl.append(D.text(r[0] + 52, (r[1] + r[3]) / 2, txt, 17 * FONT, C.c('text.primary'), 'regular', field='hud.alert'))
    return dl


def button(C, x, y, w, h, label, key=None, style='secondary', reason=None):
    dl = []
    if style == 'primary':
        dl.append(D.rect(x, y, x + w, y + h, fill=C.c('accent.teal'), cut=5)); col = C.c('text.onAccent')
    elif style == 'unavailable':
        dl.append(D.rect(x, y, x + w, y + h, stroke=C.c('text.disabled'), width=1.5, dash=[6, 4], cut=5)); col = C.c('text.disabled')
    elif style == 'disabled':
        dl.append(D.rect(x, y, x + w, y + h, fill=C.c('bg.raised'), alpha=0.6, cut=5)); col = C.c('text.disabled')
    else:
        dl.append(D.rect(x, y, x + w, y + h, fill=C.c('bg.raised'), stroke=C.c('stroke'), width=1, cut=5)); col = C.c('text.primary')
    dl.append(D.text(x + 16, y + h / 2, label + (' · ' + key if key else ''), 17 * FONT, col, 'regular'))
    return dl


def page_dl(C, o, seated, nav_label):
    """Installed route page as captured (720p x 1.5), with the proposed 应对 group between the destination and the installed buttons."""
    x, y, w, pad = 1508, 32, 380, 14
    it = []; yy = y + 14
    tabs = [('航行', 'route'), ('委托', 'contract'), ('贸易', 'trade'), ('升级', 'upgrade'), ('船员', 'player'), ('账本', 'ledger')]
    tw = (w - 2 * pad - 2 * 4) / 3
    icons = {k: v for k, v in C.icons.items()}
    for i, (n, ic) in enumerate(tabs):
        tx = x + pad + (i % 3) * (tw + 4); ty = yy + (i // 3) * 70
        it.append(D.rect(tx, ty, tx + tw, ty + 64, fill='#22414A' if i == 0 else C.c('bg.raised'), stroke=C.c('stroke.soft'), width=1, cut=4))
        if ic in icons:
            it.append(D.image(tx + tw / 2 - 9, ty + 8, tx + tw / 2 + 9, ty + 26, icons[ic], tint=C.c('text.primary')))
        it.append(D.text(tx + tw / 2, ty + 42, n, 15 * FONT, C.c('text.primary'), 'regular', anchor='m'))
        if i == 0:
            it.append(D.rect(tx + 8, ty + 58, tx + tw - 8, ty + 61, fill=C.c('accent.teal')))
    yy += 140 + 14
    it.append(D.text(x + pad, yy + 12, '常温货物 · 无冷链风险', 16 * FONT, C.c('text.primary'), 'regular')); yy += 34
    it += button(C, x + pad, yy, w - 2 * pad, 42, '展开 冷链风险'); yy += 52
    it.append(D.text(x + pad, yy + 16, '目的地：远望站', 21 * FONT, C.c('text.primary'), 'medium', field='nd.destination')); yy += 42
    if seated:
        it.append(D.text(x + pad, yy + 12, '航行中', 15 * FONT, C.c('text.primary'), 'regular')); yy += 42
    pg = o['page']; boxes = {}
    if pg and pg['group']:
        g0 = yy
        it.append(D.text(x + pad, yy + 10, M.COPY[pg['group']['header']], 14 * FONT, C.c('text.secondary'), 'regular', field='enc.page.header')); yy += 24
        bw = (w - 2 * pad - 8) / 2
        reason = None
        for i, b in enumerate(pg['group']['buttons']):
            st = {'active': 'primary', 'available': 'secondary', 'unavailable': 'unavailable'}[b['state']]
            it += button(C, x + pad + i * (bw + 8), yy, bw, 42, M.COPY[b['id']], None, st)
            reason = reason or b['reason']
        yy += 48
        if reason:
            it.append(D.text(x + pad, yy + 10, reason, 14 * FONT, C.c('state.warn'), 'regular', field='enc.page.reason')); yy += 26
        boxes['page_group'] = [x + pad, g0, x + w - pad, yy]
        yy += 4
    prim = pg['primary'] if pg else ('page.route.btn_cruise', None, False)
    lab = {'page.route.btn_cruise': '导航接管中', 'page.route.btn_takeover': '导航接管', 'page.route.btn_retry': '重试保存'}[prim[0]]
    it += button(C, x + pad, yy, w - 2 * pad, 42, lab, prim[1] or ('C' if prim[0] == 'page.route.btn_cruise' else None), 'secondary' if prim[2] else 'disabled'); yy += 50
    it += button(C, x + pad, yy, w - 2 * pad, 42, '制动', 'X'); yy += 50
    it += button(C, x + pad, yy, w - 2 * pad, 42, '离座' if seated else '进入船内', 'E'); yy += 50
    r = [x, y, x + w, yy + 6]
    boxes['page'] = r
    return panel(C, r) + it, boxes


def tab_dl(C, rows, y0, x=32, w=480):
    h = 16 + 34 + 30 * (len(rows) - 1) + 14
    dl = panel(C, [x, y0, x + w, y0 + h])
    for i, (cid, f) in enumerate(rows):
        t = M.fmt(cid, **f)
        if i == 0:
            dl.append(D.text(x + 16, y0 + 16 + 14, t, 20 * FONT, C.c('text.primary'), 'medium', field=cid))
        else:
            col = C.c('state.warn') if cid in ('enc.card.damage', 'enc.card.damage_at', 'enc.card.reason') else C.c('text.primary')
            dl.append(D.text(x + 16, y0 + 16 + 34 + 30 * (i - 1) + 6, t, 16 * FONT, col, 'regular', field=cid))
    return dl, [x, y0, x + w, y0 + h]


def journal_dl(C, entries, x=0, y=0, w=560):
    h = 20 + 36 + 28 * len(entries) + 16
    dl = panel(C, [x, y, x + w, y + h], solid=True)
    dl.append(D.text(x + 20, y + 20 + 14, '日志', 20 * FONT, C.c('text.primary'), 'medium'))
    for i, (t, txt, mark) in enumerate(entries):
        yy = y + 20 + 36 + 28 * i + 12
        dl.append(D.text(x + 20, yy, t, 15 * FONT, C.c('text.secondary'), 'regular'))
        dl.append(D.text(x + 80, yy, txt, 15 * FONT, C.c('text.primary') if mark else C.c('text.secondary'), 'regular', field='journal'))
    return dl, [x, y, x + w, y + h]


# ------------------------------------------------------------------ one frame: the plan's HUD for a state over a capture
def frame_hud(C, A, s, o, R, place, root, redraw):
    """Display list (Slate) of world sprites + plan elements + installed elements the plan moves. place = target screen data."""
    dl, boxes = [], {}
    if place and place.get('sprite'):
        sx, sy, sw = place['sprite']
        im = Image.open(A['interceptor']); sh = sw * im.height / im.width
        dl.append(D.image(sx - sw / 2, sy - sh / 2, sx + sw / 2, sy + sh / 2, A['interceptor'], id='world.target'))
        for fxk, (fx, fy, fs, fang, ftint) in (place.get('fx') or {}).items():
            cell = fx_cell(root, fxk)
            if fxk == 'tracer':
                dl.append(D.image(fx - fs / 2, fy - fs / 8, fx + fs / 2, fy + fs / 8, A['fx_tracer'], tint=ftint, angle=fang, add=True, id='world.gp008.tracer'))
            else:
                dl.append(D.image(fx - fs / 2, fy - fs / 2, fx + fs / 2, fy + fs / 2, A['fx_' + fxk], tint=ftint, angle=fang, add=True, crop=cell, id='world.gp008.' + fxk))
    if 'card' in redraw:
        cd, b = card_dl(C, *redraw['card']); dl += cd; boxes['card'] = b
    if 'page' in redraw:
        pd, b = page_dl(C, o, s['view'] == 'seated', None); dl += pd; boxes.update(b)
    if 'tab' in redraw and o['tab'] and o['tab']['rows']:
        td, b = tab_dl(C, o['tab']['rows'], redraw['tab']); dl += td; boxes['tab_card'] = b
    if o['strip'] and 'threat_strip' in R:
        dl += strip_dl(C, A, o['strip'], R['threat_strip']); boxes['threat_strip'] = R['threat_strip']
    if o['alert'] and 'alert' in R:
        dl += alert_dl(C, o['alert']['text'], R['alert']); boxes['alert'] = R['alert']
    if o['toast'] and 'toast' in R and redraw.get('toast', True):
        r = list(R['toast']); tw = D.text_w(o['toast']['text'], 'regular', 17 * FONT) + 44 + 16 + 70
        r[0], r[2] = 960 - tw / 2, 960 + tw / 2
        dl += toast_dl(C, o['toast']['text'], r); boxes['toast'] = r
    if o['compDock'] and 'component_dock' in R:
        dl += comp_dl(C, A, o['compDock'], R['component_dock']); boxes['component_dock'] = R['component_dock']
    if o['intentDock'] and 'intent_dock' in R:
        dl += intent_dl(C, A, o['intentDock'], R['intent_dock']); boxes['intent_dock'] = R['intent_dock']
    if o['target'] and place:
        if o['target']['kind'] == 'frame':
            fd, b = frame_dl(C, A, o, place['frame'][0], place['frame'][1], place['frame'][2])
        else:
            fd, b = arrow_dl(C, A, o, R['field'], place['arrow'])
        dl += fd; boxes.update(b)
    return dl, boxes


def background(root, key, fills, pastes=()):
    """720p capture with listed installed regions filled from surrounding pixels; pastes = (crop box, dest xy) moved installed panels."""
    im = Image.open(os.path.join(root, CAP[key])).convert('RGB')
    src = im.copy()
    if fills:
        m = Image.new('L', im.size, 0); d = ImageDraw.Draw(m)
        for r in fills:
            d.rectangle(r, fill=255)
        im = D.inpaint(im, m)
    for box, xy in pastes:
        im.paste(src.crop(box), xy)
    return im


def render_pair(bg720, dl):
    f1080 = bg720.resize((1920, 1080), Image.LANCZOS).convert('RGBA'); f1080.alpha_composite(D.render(dl, 1920, 1080, 1.0))
    f720 = bg720.convert('RGBA'); f720.alpha_composite(D.render(dl, 1920, 1080, 2.0 / 3.0))
    return f1080.convert('RGB'), f720.convert('RGB')


def annotate720(img, s):
    """Design annotation on the 720p copy only (magenta dashes): seated instrument band and dashboard top."""
    out = img.copy(); d = ImageDraw.Draw(out); k = 2 / 3; col = (255, 79, 216)
    if s['view'] == 'seated':
        dash = M.L['seat']['dashTopSlate'] * k; band = M.L['seat']['instrumentTopSlate'] * k
        for x in range(0, 1280, 14):
            d.line([(x, dash), (x + 8, dash)], fill=col, width=2); d.line([(x, band), (x + 8, band)], fill=col, width=2)
        for txt, yy in (('仪表台上沿 y %d（1080）' % M.L['seat']['dashTopSlate'], dash - 24), ('主仪表可见带 y %d–1080' % M.L['seat']['instrumentTopSlate'], band + 5)):
            w = D.font('regular', 15).getlength(txt)
            d.rectangle((1004, yy - 2, 1012 + w, yy + 19), fill=(13, 20, 24)); d.text((1008, yy), txt, font=D.font('regular', 15), fill=col)
    return out


def wrap(t, weight, size, maxw):
    """Break between Han characters or at spaces; Latin words and numbers stay whole."""
    import re
    out, cur = [], ''
    for tok in re.findall(r'[A-Za-z0-9_.\-+/*]+|\s+|.', t):
        if D.text_w(cur + tok, weight, size) > maxw and cur.strip():
            out.append(cur.rstrip()); cur = tok.lstrip()
        else:
            cur += tok
    return out + ([cur] if cur else [])


def describe(s, o):
    """'what every surface shows' rows for a board's side table."""
    def nxt(n):
        if n is None:
            return '隐藏（现装：终端 / 暂停时不显示）'
        if n[0] == 'installed':
            return '现装规则（不加遭遇建议）'
        return M.fmt(n[0], **n[1]) + '（现装文案 %s）' % n[0]
    st, tg, pg, tb = o['strip'], o['target'], o['page'], o['tab']
    rows = [('威胁条', (M.COPY[st['phrase']] + (' ' + st['name'] if st['name'] else '')) if st else '隐藏'),
            ('目标框 / 箭头', ('%s · %s' % ({'frame': '目标框', 'arrow': '屏外箭头'}[tg['kind']], {'clear': '清楚', 'weak': '弱化', 'lost': '丢失（停在最后位置）'}[tg['style']]) +
                           (' · 距离 %s' % tg['tag']['distance'] if tg['tag'] else ' · 距离为空，不画标签')) if tg else '不画（%s）' % ('非驾驶视图' if s['view'] not in M.PILOT else '无目标')),
            ('组件面板', '、'.join('%s%s' % (M.COPY['enc.comp.' + c], M.COPY[M.CSTATE[v]]) for c, v in o['compDock'].items() if v != 'normal') if o['compDock'] else '隐藏（全部正常或无数据）'),
            ('应对面板', (M.COPY[o['intentDock']['label']] + ('（进度由运行时给出）' if o['intentDock']['progress'] is not None else '')) if o['intentDock'] else '隐藏'),
            ('状态卡下一步', nxt(o['cardNext'])),
            ('警示', ('%s（y %d，威胁条下方）' % (o['alert']['text'], o['alert']['y'])) if o['alert'] else '无'),
            ('通知', o['toast']['text'] if o['toast'] else '无（遭遇中不发）'),
            ('导航页', ('应对：' + '、'.join('%s%s' % (M.COPY[b['id']], {'active': '（执行中）', 'available': '', 'unavailable': '（不可用）'}[b['state']]) for b in pg['group']['buttons']) + '；键位待 Codex 定义') if pg and pg['group'] else '现装不变' if pg else '不显示'),
            ('Tab 详情', ' / '.join(M.fmt(c, **f) for c, f in tb['rows']) + ('；下接现装维修步骤卡' if tb['repairCard'] else '') if tb and tb['rows'] else '未打开'),
            ('日志', o['journal'] or '—'),
            ('主仪表', '现装不改；HUD 不压可见带'),
            ('世界表现', '、'.join(o['world']) if o['world'] else '—')]
    return rows


# ------------------------------------------------------------------ boards
def board(C, A, root, out, b, log):
    s = M.state(b['state'], **b.get('over', {}))
    o = M.surfaces(s); R = M.layout(s)
    bg = background(root, b['bg'], b.get('fills', []), b.get('pastes', ()))
    redraw = dict(b.get('redraw', {}))
    dl, boxes = frame_hud(C, A, s, o, R, b.get('place'), root, redraw)
    f1080, f720 = render_pair(bg, dl)
    svd = os.path.join(out, 'source', 'svg', b['id']); os.makedirs(svd, exist_ok=True)
    open(os.path.join(svd, 'frame-1080.svg'), 'w', encoding='utf-8').write(D.to_svg(dl, 1920, 1080, b['id'] + ' frame', rel=svd))
    os.makedirs(os.path.join(out, 'reports', 'layout-720p'), exist_ok=True)
    f720.save(os.path.join(out, 'reports', 'layout-720p', b['id'] + '-720p.png'), optimize=True)
    ins = []
    for n, inset in enumerate(b['insets']):
        im, idl, size = inset_image(C, A, root, inset)
        if idl is not None:
            open(os.path.join(svd, 'inset-%d-%s.svg' % (n + 1, inset.get('state', 'img'))), 'w', encoding='utf-8').write(D.to_svg(idl, size[0], size[1], '%s inset %d' % (b['id'], n + 1), rel=svd))
        ins.append((inset['title'], im))
    W = 1920; band_top = 1080
    a720 = annotate720(f720, s)
    rows = describe(s, o)
    tx, tw = 1328, W - 1328 - 24
    th = 40 + sum(26 * len(wrap(v, 'regular', 17, tw - 128)) + 6 for _, v in rows)
    y = band_top + 60; x, rowh = 24, 0; place = []
    y_ins = band_top + 60 + max(720, th) + 40
    for title, im in ins:
        cw = max(im.width, int(math.ceil(D.text_w(title, 'regular', 18))) + 4)
        if x + cw > W - 24:
            x = 24; y_ins += rowh + 46; rowh = 0
        place.append((title, im, x, y_ins)); x += cw + 28; rowh = max(rowh, im.height)
    foot = [(t, 'medium', 22, (232, 239, 236)) for t in wrap(CAPTION + '　' + b['title'], 'medium', 22, W - 48)]
    foot += [(t, 'regular', 16, (169, 188, 186)) for t in wrap('背景只读：%s（Codex Shipping 1280×720 截图）；1080p 是同一截图放大 1.5 倍，现装 HUD 发虚、方案元素清晰。%s' % (CAP[b['bg']], b.get('bgNote', '')), 'regular', 16, W - 48)]
    foot += [(t, 'regular', 16, (169, 188, 186)) for t in wrap('目标名、距离、进度、原因为演示的运行时字符串；状态、显示位置与隐藏规则由 enc_model.py 按方案规则算出。GP007 / GP008 / GP009 资源逐个按 SHA 复用，未重画。', 'regular', 16, W - 48)]
    fh = sum(34 if w_ == 'medium' else 26 for _, w_, _, _ in foot)
    H = y_ins + rowh + 46 + fh + 24
    img = Image.new('RGB', (W, H), (13, 20, 24)); img.paste(f1080, (0, 0)); dr = ImageDraw.Draw(img)
    dr.text((24, band_top + 14), '同一时刻 · 720p：原 1280×720 截图（现装 HUD 原样）+ 方案元素按 2/3 绘制；洋红虚线是设计标注', font=D.font('medium', 20), fill=(232, 239, 236))
    img.paste(a720, (24, band_top + 60))
    dr.text((tx, band_top + 60), '这一刻各处显示什么（%s %s）' % (s['id'], next(x['name'] for x in M.SPEC['states'] if x['id'] == s['id'])), font=D.font('medium', 19), fill=(232, 239, 236))
    yy = band_top + 60 + 38
    for k, v in rows:
        dr.text((tx, yy), k, font=D.font('regular', 17), fill=(169, 188, 186))
        for ln in wrap(v, 'regular', 17, tw - 128):
            dr.text((tx + 124, yy), ln, font=D.font('regular', 17), fill=(232, 239, 236)); yy += 26
        yy += 6
    for title, im, ix, iy in place:
        dr.text((ix, iy - 30), title, font=D.font('regular', 18), fill=(169, 188, 186))
        img.paste(im.convert('RGB'), (ix, iy), im if im.mode == 'RGBA' else None)
    yy = H - fh - 16
    for t, w_, sz, col in foot:
        dr.text((24, yy), t, font=D.font(w_, sz), fill=col); yy += 34 if w_ == 'medium' else 26
    name = b['id'] + '.png'; img.save(os.path.join(out, 'previews', name), optimize=True)
    log.append({'sheet': name, 'board': b['id'], 'state': s['id'], 'view': s['view'], 'background': CAP[b['bg']], 'size': [W, H],
                'boxes1080': {k: [round(v, 1) for v in r] for k, r in boxes.items()}, 'boxes720': {k: [round(v * 2 / 3, 1) for v in r] for k, r in boxes.items()},
                'layout': {k: [round(v, 1) for v in r] for k, r in R.items()}, 'insets': [i['title'] for i in b['insets']], 'fills720': b.get('fills', [])})


def inset_image(C, A, root, inset):
    kind = inset['kind']
    if kind == 'capture':                                                 # a real capture, shown as is (scaled)
        im = Image.open(os.path.join(root, CAP[inset['bg']])).convert('RGB')
        return im.resize((int(im.width * inset['scale']), int(im.height * inset['scale'])), Image.LANCZOS), None, None
    s = M.state(inset['state'], **inset.get('over', {})); o = M.surfaces(s); R = M.layout(s)
    if kind == 'frame':                                                   # a crop of the full plan frame over a capture
        bg = background(root, inset['bg'], inset.get('fills', []), inset.get('pastes', ()))
        dl, _ = frame_hud(C, A, s, o, R, inset.get('place'), root, dict(inset.get('redraw', {})))
        if inset.get('res') == 720:
            f = bg.convert('RGBA'); f.alpha_composite(D.render(dl, 1920, 1080, 2 / 3)); f = f.convert('RGB')
            box = [int(v * 2 / 3) for v in inset['crop']]
        else:
            f, _ = render_pair(bg, dl); box = inset['crop']
        im = f.crop(box)
        if inset.get('scale'):
            im = im.resize((int(im.width * inset['scale']), int(im.height * inset['scale'])), Image.LANCZOS)
        return im, dl, (1920, 1080)
    # 'dl': standalone plan elements on transparent
    parts = []
    for p in inset['parts']:
        if p == 'strip' and o['strip']:
            parts += strip_dl(C, A, o['strip'], [0, 0, 520, 48])
        elif p == 'docks':
            if o['compDock']:
                parts += comp_dl(C, A, o['compDock'], [0, 64, 256, 120])
            if o['intentDock']:
                parts += intent_dl(C, A, o['intentDock'], [268, 64, 708, 120])
        elif p == 'intent' and o['intentDock']:
            parts += intent_dl(C, A, o['intentDock'], [0, 0, 440, 56])
        elif p == 'tab' and o['tab'] and o['tab']['rows']:
            parts += tab_dl(C, o['tab']['rows'], 0, 0)[0]
        elif p == 'page':
            pd, _ = page_dl(C, o, s['view'] == 'seated', None); parts += D.shift(pd, -1508, -32)
        elif p == 'card':
            n = o['cardNext']
            nt = M.fmt(n[0], **n[1]) if n and n[0] != 'installed' else None
            parts += D.shift(card_dl(C, inset['situation'], nt)[0], -32, -32)
        elif p == 'toast' and o['toast']:
            tw = D.text_w(o['toast']['text'], 'regular', 17 * FONT) + 44 + 16 + 70
            parts += toast_dl(C, o['toast']['text'], [0, 0, tw, 48])
        elif p == 'journal':
            parts += journal_dl(C, inset['entries'])[0]
        elif p == 'report':
            rows = M.report(s) or []
            h = 20 + 36 + 30 * len(rows) + 16
            parts += panel(C, [0, 0, 520, h], solid=True) + [D.text(20, 34, '抵港报告（现装）· 新增一行', 18 * FONT, C.c('text.secondary'), 'regular')]
            parts += [D.text(20, 20 + 36 + 30 * i + 14, t, 16 * FONT, C.c('text.primary'), 'regular', field='enc.report.encounter') for i, t in enumerate(rows)]
    xs = [v for p in parts for v in (p['r'][0::2] if 'r' in p else [p['x']] if 'x' in p else [])]
    w = int(max([520] + [v + 8 for v in xs])); h = int(max(p['r'][3] if 'r' in p else p.get('y', 0) + 20 for p in parts)) + 4
    if p == 'tab' or 'tab' in inset['parts']:
        w = max(w, 482)
    sc = inset.get('scale', 1.0)
    im = D.render(parts, w, h, sc)
    return im, parts, (w, h)


BOARDS = [
 {'id': 'UI4-A-detect-identify', 'state': 'A5', 'bg': 'ext_manual', 'fills': [],
  'over': {'flight': {'mode': 'manual', 'navRunning': False}},
  'place': {'sprite': (1180, 175, 190), 'frame': (1180, 175, 150)},
  'title': '发现与识别：威胁条说“谁、多危险”（名字只在这里），目标框标签只给身份图标和距离；屏外改箭头；距离为空就不画小牌',
  'bgNote': '现装状态卡、导航页、通知、按键条均为原截图。',
  'insets': [{'kind': 'dl', 'state': 'A1', 'parts': ['strip'], 'title': 'A1 发现 · 未识别（无名字）'},
             {'kind': 'dl', 'state': 'A4', 'parts': ['strip'], 'title': 'A4 识别为中立'},
             {'kind': 'frame', 'state': 'A2', 'bg': 'ext_manual', 'over': {'flight': {'mode': 'manual', 'navRunning': False}}, 'place': {'arrow': -158},
              'crop': [396, 90, 900, 330], 'title': 'A2 屏外：箭头 + 距离小牌'},
             {'kind': 'frame', 'state': 'A3', 'bg': 'ext_manual', 'over': {'flight': {'mode': 'manual', 'navRunning': False}}, 'place': {'arrow': -158},
              'crop': [396, 90, 900, 330], 'title': 'A3 距离为空：只画箭头'},
             {'kind': 'dl', 'state': 'A7', 'parts': ['strip', 'docks'], 'title': 'A7 步行：只留威胁条与底部面板'}]},
 {'id': 'UI4-B-threat-intent', 'state': 'B2', 'bg': 'seat_q1', 'fills': [(505, 12, 775, 60), (998, 12, 1266, 380)],
  'over': {'toast': '已启航 · 到站自动停靠'},
  'redraw': {'page': True},
  'place': {'sprite': (700, 300, 170), 'frame': (700, 300, 150), 'fx': {'muzzle': (830, 351, 120, 25, '#FFC27A'), 'tracer': (930, 430, 300, 32, '#FFD49A')}},
  'title': '受到威胁 · 下令脱离：命令在导航页“应对”组（键位待定义）；应对面板只说状态和进度；座舱里底部面板移到仪表台上方，通知排到威胁条下',
  'bgNote': '原截图的座舱通知（y 32）与导航页已填补，按方案位置重画；主仪表和按键条为原截图。',
  'insets': [{'kind': 'dl', 'state': 'A8', 'parts': ['page'], 'scale': 0.8, 'title': 'A8 刚受威胁：两项都可选'},
             {'kind': 'dl', 'state': 'B3', 'parts': ['page'], 'scale': 0.8, 'title': 'B3 无法脱离：原因只在导航页'},
             {'kind': 'dl', 'state': 'B3', 'parts': ['intent'], 'title': 'B3 应对面板：斜纹表示受阻，不是进度'},
             {'kind': 'dl', 'state': 'B4', 'parts': ['intent'], 'title': 'B4 自卫中：无进度条（图标位留空，见缺口）'},
             {'kind': 'dl', 'state': 'B1', 'parts': ['tab'], 'title': 'B1 Tab 遭遇卡（详情只在这里）'}]},
 {'id': 'UI4-C-damage-repair', 'state': 'C4', 'bg': 'walk_tab', 'fills': [(12, 12, 270, 88), (448, 12, 832, 60), (12, 84, 320, 392)],
  'pastes': [((14, 86, 316, 388), (14, 222))],
  'redraw': {'card': ('导航接管 · 远望站', '诊断 · 系统诊断台'), 'tab': 132},
  'title': '设备受损 · 接到现装维修：组件面板说哪件坏了，状态卡下一步说去哪做什么（现装文案），Tab 先遭遇卡再现装维修步骤；离席后导航继续执行已下的命令',
  'bgNote': '原截图的状态卡与警示已填补；现装维修步骤卡原样下移到遭遇卡下方；通知与按键条为原截图。冷却映射到现装冷链维修只是候选（IF-30）。',
  'insets': [{'kind': 'frame', 'state': 'C6', 'bg': 'terminal', 'res': 720, 'over': {'alert': '保存失败 · 航行已暂停'}, 'fills': [(448, 12, 832, 60)],
              'crop': [0, 0, 1920, 1080], 'scale': 0.42 * 1.5, 'title': 'C6 终端：只留威胁条，警示下移；面板和下一步隐藏'},
             {'kind': 'dl', 'state': 'C5', 'parts': ['tab'], 'scale': 0.8, 'title': 'C5 推进失效但没有维修映射：只写状态'},
             {'kind': 'dl', 'state': 'C7', 'parts': ['card'], 'situation': '手动待命 · 远望站', 'title': 'C7 轮机员接手（现装文案）'},
             {'kind': 'dl', 'state': 'A7', 'parts': ['card'], 'situation': '导航接管 · 远望站', 'title': 'A7 未下令时步行：入座驾驶（现装文案）'}]},
 {'id': 'UI4-D-lost-suppress', 'state': 'D2', 'bg': 'seat_q2', 'fills': [(505, 12, 775, 60)],
  'place': {'arrow': 200},
  'title': '目标丢失：虚线箭头停在最后方向、距离写“—”，不自动改成已脱离；暂停、保存失败、状态未知时明确压住普通建议',
  'bgNote': '原截图的座舱通知已填补；导航页、主仪表、按键条为原截图。',
  'insets': [{'kind': 'frame', 'state': 'D1', 'bg': 'ext_manual', 'over': {'flight': {'mode': 'manual', 'navRunning': False}}, 'place': {'sprite': (1180, 175, 190), 'frame': (1180, 175, 150)},
              'crop': [1000, 60, 1400, 320], 'title': 'D1 屏内丢失：框停在原处'},
             {'kind': 'capture', 'bg': 'pause', 'scale': 0.42, 'title': 'S1 暂停：遭遇 HUD 随现装 HUD 全部折叠（截图即方案结果）'},
             {'kind': 'frame', 'state': 'S3', 'bg': 'ext_manual', 'over': {'flight': {'mode': 'manual', 'navRunning': False}}, 'redraw': {'page': True},
              'fills': [(998, 12, 1266, 340)], 'place': {'sprite': (1180, 175, 190), 'frame': (1180, 175, 150)}, 'crop': [560, 20, 1920, 600], 'scale': 0.5,
              'title': 'S3 保存失败：警示在威胁条下，导航页只留“重试保存”'},
             {'kind': 'dl', 'state': 'S5', 'parts': ['strip'], 'title': 'S5 状态未知：只说“情况未明”'},
             {'kind': 'dl', 'state': 'D5', 'parts': ['toast'], 'title': 'D5 结束但结果未确认：一条通知'}]},
 {'id': 'UI4-E-recover-cargo', 'state': 'R2', 'bg': 'ext_idle', 'fills': [(548, 596, 732, 660)],
  'title': '脱离后回到货运：遭遇 HUD 收起，一条结束通知；恢复航程用现装“导航接管 C”，不加新操作；结果和受损留在 Tab 与日志',
  'bgNote': '原截图的通知已填补并换成结束通知；状态卡“手动待命”、导航页“导航接管 · C”、按键条为原截图。',
  'insets': [{'kind': 'dl', 'state': 'R1', 'parts': ['strip', 'docks'], 'title': 'R1 已脱离：只由威胁条说一次，应对面板收起'},
             {'kind': 'dl', 'state': 'R2', 'over': {'tab': True}, 'parts': ['tab'], 'title': 'R2 Tab：结果与仍需处理的设备'},
             {'kind': 'dl', 'state': 'R2', 'parts': ['journal'], 'scale': 0.9, 'entries': [
                 ('14:02', '发现目标 · 截击艇', True), ('14:02', '已识别 · 敌对', True), ('14:03', '受到威胁', True), ('14:03', '下令脱离', True),
                 ('14:04', '推进降级', True), ('14:04', '推进已隔离', True), ('14:05', '遭遇结束 · 已脱离', True), ('14:05', '已切回手动 · C 接管', False)],
              'title': 'R2 日志（J）：遭遇全过程，时间由现装历史记录'},
             {'kind': 'frame', 'state': 'R3', 'bg': 'seat_q2', 'fills': [(505, 12, 775, 60)], 'crop': [0, 0, 1300, 240], 'scale': 0.6,
              'title': 'R3 导航自动继续（若运行时这样做）：座舱通知在顶部'},
             {'kind': 'dl', 'state': 'R4', 'parts': ['report'], 'title': 'R4 抵港报告：一行结果，费用沿用现装账本'}]},
]


# ------------------------------------------------------------------ tables
def write_csv(path, rows, cols):
    with open(path, 'w', encoding='utf-8-sig', newline='') as fh:
        wr = csv.writer(fh); wr.writerow(cols)
        for r in rows:
            wr.writerow([' '.join(r[c]) if isinstance(r.get(c), list) else r.get(c, '') for c in cols])


STATE_COLS = ['stateId', 'scope', 'name', 'view', 'trigger', 'end', 'suppress', 'hudThreat', 'hudTarget', 'hudComponents', 'hudIntent', 'cardNext', 'alert', 'toast',
              'routePage', 'tab', 'journal', 'report', 'instrument', 'world', 'keys', 'installed', 'candidate', 'missingInterface', 'fixture']


def ifs_of(s):
    e = s['enc']; out = set()
    if e['active'] or e['ended']:
        out |= {'IF-25', 'IF-31', 'IF-34'}
    if e['screen'] is not None or e['distanceText'] is not None:
        out.add('IF-26')
    if e['intent'] is not None or e['options'] is not None or e['continuesWhenAway'] is not None:
        out.add('IF-27')
    if e['escapeState'] is not None:
        out.add('IF-28')
    if e['components'] is not None:
        out.add('IF-29')
    if e['repair'] is not None:
        out.add('IF-30')
    if s['paused'] or s['terminal'] or s['saveFailed'] or s['id'] == 'R5':
        out.add('IF-32')
    if e['ended'] or e['outcome']:
        out.add('IF-33')
    if M.world(s):
        out.add('IF-35')
    return sorted(out)


def state_rows():
    rows = []
    for st in M.SPEC['states']:
        s = M.state(st['id']); o = M.surfaces(s); d = dict(describe(s, o))
        inst = ['状态卡情况行', '按键条', '主仪表'] + (['警示'] if o['alert'] else []) + (['现装下一步文案'] if o['cardNext'] and o['cardNext'][0].startswith('hud.') else []) + \
               (['现装导航页按钮'] if o['page'] else []) + (['现装维修卡'] if o['tab'] and o['tab']['repairCard'] else []) + (['暂停菜单'] if s['paused'] else [])
        cand = [n for n, v in (('威胁条', o['strip']), ('目标框', o['target']), ('组件面板', o['compDock']), ('应对面板', o['intentDock']), ('导航页应对组', o['page'] and o['page']['group']),
                               ('Tab 遭遇卡', o['tab'] and o['tab']['rows']), ('结束通知', o['toast'] and '遭遇结束' in o['toast']['text']), ('日志条目', o['journal'])) if v]
        rows.append({'stateId': st['id'], 'scope': M.SPEC['scope'][st['scope']], 'name': st['name'], 'view': s['view'], 'trigger': st['trigger'], 'end': st['end'], 'suppress': st['suppress'],
                     'hudThreat': d['威胁条'], 'hudTarget': d['目标框 / 箭头'], 'hudComponents': d['组件面板'], 'hudIntent': d['应对面板'], 'cardNext': d['状态卡下一步'],
                     'alert': d['警示'], 'toast': d['通知'], 'routePage': d['导航页'], 'tab': d['Tab 详情'], 'journal': d['日志'],
                     'report': ' / '.join(M.report(s) or []) or '—', 'instrument': d['主仪表'], 'world': d['世界表现'], 'keys': '现装不变（不加键）',
                     'installed': '、'.join(inst), 'candidate': '、'.join(cand) or '—', 'missingInterface': ' '.join(ifs_of(s)) or '—', 'fixture': 'fixtures/states/%s.json' % st['id']})
    return rows


OWN = [
 ('威胁状态与身份', 'HUD 威胁条（短句 + GP007 身份图标）', '目标框标签只用同一身份图标；Tab 遭遇卡“身份”行', '通知（遭遇中不发）', 'enc.threat, enc.identity', 'IF-25', '候选'),
 ('目标名', 'HUD 威胁条', 'Tab 遭遇卡标题、日志', '目标框标签（GP009 原设计有名字，本方案去掉以免同屏两处）', 'enc.targetName', 'IF-25', '候选'),
 ('目标方向 / 屏上位置', '目标框或屏外箭头（只在驾驶视图）', '—', '步行、终端视图', 'enc.screen', 'IF-26', '候选'),
 ('目标距离', '目标框标签 / 距离小牌', '—', '为空时不画，不写 0；丢失时写“—”', 'enc.distanceText', 'IF-26', '候选'),
 ('跟踪质量', '目标框样式（清楚 / 弱化 / 丢失）', '威胁条（丢失时“目标丢失”）', '—', 'enc.track, components.sensor', 'IF-25 / IF-29', '候选'),
 ('当前应对与进度', '底部应对面板', 'Tab 遭遇卡“应对”行（只有文字）', '状态卡、通知', 'enc.intent, escapeState, escapeProgress', 'IF-27 / IF-28', '候选'),
 ('应对命令', '导航页“应对”组（驾驶视图）', '—', 'HUD（不加键帽）、步行视图', 'enc.options, binding = null', 'IF-27', '候选，键位待定义'),
 ('不能执行的原因', '导航页按钮下一行', 'Tab 遭遇卡“原因”行', 'HUD 应对面板（只写“无法脱离”）', 'options.*.reasonText', 'IF-27', '候选'),
 ('本船组件状态', '底部组件面板（任一非正常时出现）', 'Tab 遭遇卡受损行、日志', '主仪表', 'enc.components', 'IF-29', '候选'),
 ('维修动作与地点', 'HUD 下一步（现装 hud.next.repair）', 'Tab 现装维修步骤卡、舱内终端（现装 ART-UI-02）', '警示（不另加遭遇警示）', 'enc.repair', 'IF-30', '现装文案 + 缺映射'),
 ('离席后谁在执行', 'Tab 遭遇卡“离席后导航继续执行”', '—', 'HUD（不再提示入座）', 'enc.continuesWhenAway', 'IF-27', '候选'),
 ('结果', '威胁条（结束前）→ 结束通知（一次）→ 日志', 'Tab 遭遇卡“结果”行、抵港报告一行', '不写“安全”', 'enc.outcome', 'IF-33', '候选'),
 ('货物 / 合同影响', 'Tab 遭遇卡“货物”行', '抵港报告', '为空时不写', 'enc.cargoImpactText', 'IF-33', '缺接口'),
 ('航行状态（谁在飞、去哪）', '状态卡情况行（现装）', '主仪表（现装）', '遭遇元素不重复', 'flight.mode / destination', '现装', '现装'),
 ('恢复货运', '导航页“导航接管 · C”（现装）', 'HUD 下一步按现装规则', '新按键', 'flight.navRunning', '现装', '现装'),
 ('暂停 / 终端 / 保存失败', '现装暂停菜单 / 终端提示 / 警示', '—', '遭遇建议', 'paused, terminal, saveFailed', 'IF-32', '现装 + 抑制规则'),
 ('历史', '日志（J，现装历史，带时间）', '—', '—', 'enc.events', 'IF-31', '候选条目'),
 ('世界表现', 'GP007-P2 模型、GP008 炮口 / 曳光 / 命中 / 故障火花 / 尾焰', '—', 'HUD', 'enc.fx', 'IF-35', '候选（Enabled 默认 false）'),
]
OWN_COLS = ['item', 'owner', 'alsoShown', 'notShown', 'fields', 'interface', 'status']


def ownership_rows():
    return [dict(zip(OWN_COLS, r)) for r in OWN]


COPY_COLS = ['id', 'status', 'surface', 'scene', 'new', 'fields', 'key', 'source', 'interface', 'maxChars', 'note']


def copy_rows():
    rows = [dict(r, key='') for r in M.COPYD['rows']]
    rows += [{'id': r['id'], 'status': '现装（复用，不改）', 'surface': '现装', 'scene': r['scene'], 'new': r['text'], 'fields': [], 'key': '', 'source': r['codeSource'],
              'interface': [], 'maxChars': '', 'note': r['use']} for r in M.COPYD['installed']]
    return rows


IF_COLS = ['id', 'name', 'field', 'value', 'consumers', 'why', 'doNotInvent']


def interface_rows():
    out = []
    for f in M.SPEC['interfaces']:
        for k in f['fields']:
            out.append({'id': f['id'], 'name': f['name'], 'field': k, 'value': 'null', 'consumers': f['consumers'], 'why': f['why'], 'doNotInvent': f['doNotInvent']})
    return out


# ------------------------------------------------------------------ reuse table (per path SHA)
ROLE = [
 ('/icons/48/tgt_', 'GP007 身份图标 48 px：威胁条、目标框标签、距离小牌', '复用'),
 ('/icons/48/dmg_', 'GP007 组件图标 48 px：组件面板', '复用'),
 ('/icons/', 'GP007 图标其他尺寸 / 未用变体', '参考，不用'),
 ('textures/T_GP009_', 'GP009 纹理：威胁条、目标框、箭头、小牌、面板、斜纹', '复用'),
 ('source/svg/T_GP009_', 'GP009 纹理的矢量源', '参考'),
 ('layout.json', 'GP009 布局：本方案的改动以它为基线（layout.json gp009Deltas）', '复用为基线'),
 ('source/gp009_spec.json', 'GP009 设计源：状态映射与短句', '复用（短句加稳定 ID）'),
 ('source/gp009_place.py', 'GP009 放置规则：目标框 / 箭头 / 小牌', '复用（规则不变）'),
 ('textures/standard/T_GP008_', 'GP008 标准档特效序列：炮口 / 曳光 / 命中 / 故障火花 / 尾焰', '复用（世界表现建议）'),
 ('textures/low/T_GP008_', 'GP008 低档特效序列', '复用（同上，低档）'),
 ('effects.json', 'GP008 运行时接口（Enabled 默认 false）', '复用'),
 ('fbx/SM_GP008_ThrustCone', 'GP008 尾焰锥面', '复用（目标正后方）'),
 ('fbx/SM_GP007_', 'GP007 拦截艇分件 FBX', '复用（目标模型）'),
 ('textures/T_GP007_', 'GP007-P2 贴图', '复用（目标模型）'),
 ('previews/GP007-P2-distance-lods.png', 'GP007-P2 预览：拼板里目标的样子（取 LOD0 600 px，抠背景）', '拼板参考'),
 ('assembly.json', 'GP007-P1 装配：挂点与机构', '参考（特效挂点）'),
 ('markers.json', 'GP007-P1 挂点：炮口 / 推力 / 传感器', '参考（特效挂点）'),
 ('data/icon-composite-r3.json', 'GP007 图标索引：逐个解析层与哈希', '复用（索引）'),
]


def classify(rel):
    for needle, role, status in ROLE:
        if needle in rel:
            return role, status
    return '冻结包附属文件（说明、报告、源、清单）', '列出，不用'


def reuse_table(root):
    rows, pk = [], {}
    used_icons = set(M.IDENTITY_ICON.values()) | {'dmg_%s_%s' % (c, v) for c in M.COMPONENTS for v in CTINT}
    idx = json.load(open(os.path.join(root, PKG['GP007 concept r3'], 'data', 'icon-composite-r3.json'), encoding='utf-8'))
    layer_of = {'r1': 'GP007 concept r1', 'r2': 'GP007 concept r2', 'r3': 'GP007 concept r3'}
    for name, rel in PKG.items():
        d = os.path.join(root, rel); sums = os.path.join(d, 'SHA256SUMS.txt')
        lines = [l for l in open(sums, encoding='utf-8-sig').read().splitlines() if l.strip()]
        pk[name] = {'path': rel, 'sha256sums': sha(sums), 'entries': len(lines)}
        concept = name.startswith('GP007 concept')
        for l in lines:
            h, f = l.split(None, 1); f = f.strip().lstrip('*').replace('\\', '/')
            if concept:
                stem = os.path.splitext(os.path.basename(f))[0]
                key = 'icons/48/%s.png' % stem
                ent = idx['files'].get(key)
                if not (f.startswith('icons/48/') and stem in used_icons and ent and layer_of[ent['layer']] == name) and f != 'data/icon-composite-r3.json':
                    continue                                              # concept packages: only the resolved icons and the index
            p = os.path.join(d, f)
            ok = os.path.isfile(p) and sha(p) == h
            role, status = classify('/' + f)
            if name == 'GP007-P1 staging-p1' and f.startswith('fbx/'):
                role, status = 'GP007-P1 拦截艇灰模分件（外观以 P2 为准；挂点与尺度沿用）', '参考'
            rows.append({'package': name, 'path': rel + '/' + f, 'sha256': h, 'bytes': os.path.getsize(p) if os.path.isfile(p) else None, 'shaVerified': ok, 'role': role, 'status': status})
    extra = []
    for n in ('accent_bar', 'bar_bg', 'bar_fill', 'panel', 'toast', 'keycap'):
        rel = V132 + 'assets/brushes/%s.png' % n
        extra.append({'package': 'freight-art-v132 staging', 'path': rel, 'sha256': sha(os.path.join(root, rel)), 'role': '现装 HUD 笔刷（GP009 已用）', 'status': '复用'})
    for n in U.HUD_ICONS + ['contract', 'trade', 'upgrade', 'player', 'ledger']:
        rel = V132 + 'assets/icons/48/%s.png' % n
        if os.path.isfile(os.path.join(root, rel)):
            extra.append({'package': 'freight-art-v132 staging', 'path': rel, 'sha256': sha(os.path.join(root, rel)), 'role': '现装 HUD 图标（拼板里重画现装元素）', 'status': '复用'})
    return rows, extra, pk


# ------------------------------------------------------------------ layout.json
def rect_sets(r):
    return {'slate': [round(v, 1) for v in r], 'px1080': [round(v) for v in r], 'px720': [round(v * 2 / 3, 1) for v in r],
            'normalized': [round(r[0] / 1920, 4), round(r[1] / 1080, 4), round(r[2] / 1920, 4), round(r[3] / 1080, 4)]}


FONT_ITEMS = [('threat_strip.phrase', 17, 'primary'), ('threat_strip.name', 17, 'primary'), ('intent_dock.label', 17, 'primary'),
              ('target_tag.distance', 14, 'support'), ('distance_pill.distance', 14, 'support'), ('page_group.button', 17, 'primary'),
              ('page_group.header', 14, 'caption'), ('page_group.reason', 14, 'support'), ('tab_card.title', 20, 'primary'), ('tab_card.row', 16, 'primary'),
              ('GP009 target_tag.name（本方案不显示）', 15, 'retired'), ('GP009 distance（本方案改 14）', 13, 'retired')]


def font_table():
    fl = M.L['font720Floor']; out = []
    for name, pt, cls in FONT_ITEMS:
        px = pt * 4 / 3 * 2 / 3
        floor = fl['primaryPx'] if cls == 'primary' else fl['supportPx'] if cls in ('support', 'caption') else None
        out.append({'element': name, 'pt': pt, 'px720': round(px, 2), 'class': cls, 'floorPx': floor, 'ok': None if floor is None else px >= floor - 1e-9})
    return out


def layout_json():
    V = {'external': 'A5', 'seated': 'B3', 'walking': 'C4', 'terminal': 'C6'}
    views = {}
    for v, sid in V.items():
        for tabo in (False, True):
            for al in (None, '保存失败 · 航行已暂停'):
                s = M.state(sid, tab=tabo, alert=al)
                if v == 'seated':
                    s['toast'] = '已启航 · 到站自动停靠'
                R = M.layout(s)
                views['%s%s%s' % (v, '+tab' if tabo else '', '+alert' if al else '')] = {k: rect_sets(r) for k, r in R.items()}
    prot = {k: dict(rect_sets(v['rect']), source=v['source'], views=v.get('views', ['external', 'seated', 'walking', 'terminal']), measured=v.get('measured'))
            for k, v in M.INST.items() if 'rect' in v}
    deltas = [
     {'item': '顶部居中排列', 'gp009': '威胁条 y 32（现装警示也在 32、座舱通知 32 / 92）', 'ui04': '威胁条 32 → 警示 92 → 座舱通知 92 / 152（IF-34）', 'why': '现装警示 Padding(0,32,0,0) 宽 560 与威胁条同位'},
     {'item': '底部两块面板', 'gp009': '底边 156（y 868–924）', 'ui04': '外部 / 步行底边 190（834–890）；座舱底边 = 仪表台上沿 − 12（635–691）；终端隐藏',
      'why': '现装底部通知两行时 906–978；终端提示底边 160；座舱主仪表可见带 802–1080、仪表台上沿 703'},
     {'item': '目标框可用区', 'gp009': 'x 496–1484，y 96–852', 'ui04': '左 416（Tab 关）/ 536（Tab 开）；上 = 顶部排列下沿 + 16；下 = 面板上沿 − 16；座舱不低于仪表台',
      'why': '现装 Tab 详情宽 480，右缘 512 越过 496'},
     {'item': '目标框标签', 'gp009': '身份图标 + 目标名 15 pt + 距离 13 pt', 'ui04': '身份图标 + 距离 14 pt；名字只在威胁条；距离为空时不画', 'why': '同屏不重复目标名；720p 13 pt 只有 11.6 px'},
     {'item': '距离小牌', 'gp009': '距离 13 pt', 'ui04': '14 pt；为空时不画', 'why': '720p 下限 12 px'},
     {'item': '应对面板', 'gp009': '脱离状态：可脱离 / 脱离中 / 无法脱离 / 已脱离', 'ui04': '加“自卫中”（无进度）；已脱离时收起，由威胁条说', 'why': '同一时刻不说两次；自卫没有可量化进度'},
     {'item': '组件面板', 'gp009': '遭遇进行中一直显示', 'ui04': '任一组件非正常才出现', 'why': 'HUD 只给需要决策的信息'}]
    return {'id': 'ART-UI-04-P0 layout', 'units': 'Slate units on a 1920 x 1080 reference; px1080 = Slate; px720 = Slate x 2/3; normalized = / (1920, 1080)',
            'candidateOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False,
            'baseline': 'ART-GP-009-encounter-hud-v1/staging-p1/layout.json (frozen; elements, brushes, placement and state art unchanged)',
            'resolutions': [[1920, 1080], [1280, 720]], 'seat': M.L['seat'], 'installedProtected': prot, 'proposal': M.L['proposal'],
            'gp009Deltas': deltas, 'fonts720': font_table(), 'views': views,
            'shownWhen': {'threat_strip': 'IF-25 active and threat != none (threat null: 情况未明); paused / modal: hidden',
                          'target_frame / arrow': 'pilot views only; not terminal; threat not none / escaped; IF-26 screen given',
                          'component_dock': 'any IF-29 component != normal; not terminal', 'intent_dock': 'threat hostile / threatening / lost and IF-27 / IF-28 given; not terminal',
                          'page_group': 'pilot views, IF-27 options given, no save failure', 'tab_card': 'Tab open, not terminal, encounter active or ended with an outcome'}}


# ------------------------------------------------------------------ flow diagram
FLOW = [('发现', ['A1', 'A2', 'A3', 'A4'], 60, 120), ('识别敌对', ['A5'], 340, 120), ('受到威胁', ['A6', 'A7', 'A8'], 600, 120), ('应对', ['B1', 'B2', 'B3', 'B4', 'B5', 'B6'], 880, 120),
        ('组件受损 · 维修', ['C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7'], 880, 430), ('丢失 / 撤离 / 失能', ['D1', 'D2', 'D3', 'D4'], 1180, 120),
        ('已脱离', ['R1'], 1180, 430), ('遭遇结束', ['D5', 'R2', 'R3'], 1460, 280), ('抵港结算 · 读档', ['R4', 'R5'], 1460, 520)]
EDGES = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 3), (3, 5), (3, 6), (5, 7), (6, 7), (7, 8)]


def flow_dl(C):
    dl = [D.rect(0, 0, 1760, 800, fill='#0D1418')]
    dl.append(D.text(40, 44, 'ART-UI-04-P0 首次自卫遭遇 · 状态流程（方案；触发全部来自 IF-25..IF-35，运行时尚未实现）', 22 * FONT * 0.9, C.c('text.primary'), 'medium'))
    names = {x['id']: x['name'] for x in M.SPEC['states']}
    box = {}
    for i, (t, ids, x, y) in enumerate(FLOW):
        h = 44 + 26 * len(ids)
        dl.append(D.rect(x, y, x + 250, y + h, fill=C.c('bg.panel'), stroke=C.c('accent.teal') if i < 4 else C.c('stroke'), width=1.5, cut=6))
        dl.append(D.text(x + 14, y + 22, t, 17 * FONT * 0.9, C.c('text.primary'), 'medium'))
        for j, sid in enumerate(ids):
            dl.append(D.text(x + 14, y + 50 + 26 * j, '%s %s' % (sid, names[sid])[:17], 13 * FONT * 0.9, C.c('text.secondary'), 'regular'))
        box[i] = (x, y, x + 250, y + h)
    for a, b in EDGES:
        A_, B_ = box[a], box[b]
        if A_[2] <= B_[0]:
            p0, p1 = (A_[2], (A_[1] + A_[3]) / 2), (B_[0], (B_[1] + B_[3]) / 2)
        elif A_[3] <= B_[1]:
            p0, p1 = ((A_[0] + A_[2]) / 2 - 30, A_[3]), ((B_[0] + B_[2]) / 2 - 30, B_[1])
        else:
            p0, p1 = ((A_[0] + A_[2]) / 2 + 30, A_[1]), ((B_[0] + B_[2]) / 2 + 30, B_[3])
        dl.append(D.line(p0[0], p0[1], p1[0], p1[1], C.c('accent.teal'), 2))
        ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        dl.append(D.poly([p1, (p1[0] - 12 * math.cos(ang - 0.4), p1[1] - 12 * math.sin(ang - 0.4)), (p1[0] - 12 * math.cos(ang + 0.4), p1[1] - 12 * math.sin(ang + 0.4))], fill=C.c('accent.teal')))
    dl.append(D.rect(40, 690, 1720, 770, fill=C.c('bg.panel'), stroke=C.c('state.warn'), width=1.5, cut=6))
    dl.append(D.text(60, 714, '任何时刻的抑制：S1 暂停 / S2 模态（全部隐藏） · C6 S6 终端（只留威胁条与警示） · S3 保存失败（应对组让位给重试保存） · S5 状态未知（只说情况未明）',
                     14 * FONT * 0.9, C.c('text.primary'), 'regular'))
    dl.append(D.text(60, 746, 'S4 Tab 打开：目标框可用区左界 536；HUD 只给即时决策，解释在 Tab 遭遇卡和日志，命令在导航页“应对”组（键位待 Codex 定义）',
                     14 * FONT * 0.9, C.c('text.secondary'), 'regular'))
    return dl


def flow_spec():
    return {'id': 'ART-UI-04-P0 flow', 'scope': M.SPEC['scope'],
            'coverage': {k: [x['id'] for x in M.SPEC['states'] if x['scope'] == k] for k in M.SPEC['scope']},
            'groups': [{'title': t, 'states': ids} for t, ids, _, _ in FLOW], 'edges': [[FLOW[a][0], FLOW[b][0]] for a, b in EDGES],
            'states': [dict(x, interfaces=ifs_of(M.state(x['id']))) for x in M.SPEC['states']],
            'notCovered': ['出发情报、交涉、求援（总体策划阶段 4 列出；不在本契约范围，另行约定）', '多个目标（GP009 只按单目标设计）', '音效']}


# ------------------------------------------------------------------ main
def main(src, out, root):
    for d in ('previews', 'reports', 'copy', 'flow', 'fixtures/states', 'fixtures/expected', 'source/svg'):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    for f in os.listdir(src):                                            # the checker runs from <out>/source
        if f.endswith(('.py', '.json')):
            open(os.path.join(out, 'source', f), 'wb').write(open(os.path.join(src, f), 'rb').read())
    if os.path.isfile(os.path.join(src, 'README.md')):
        open(os.path.join(out, 'README.md'), 'wb').write(open(os.path.join(src, 'README.md'), 'rb').read())
    spec_ui, icons, reused_ui, idx = U.load(src, root)
    C = S.Ctx(spec_ui['tokens'], icons)
    A = assets(root, out)
    # tables
    write_csv(os.path.join(out, 'state-table.csv'), state_rows(), STATE_COLS)
    write_csv(os.path.join(out, 'ownership.csv'), ownership_rows(), OWN_COLS)
    write_csv(os.path.join(out, 'copy-table.csv'), copy_rows(), COPY_COLS)
    json.dump({'id': 'ART-UI-04-P0 copy table', 'rows': M.COPYD['rows'], 'installed': M.COPYD['installed']}, open(os.path.join(out, 'copy', 'copy-table-enc.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    write_csv(os.path.join(out, 'interface-gaps.csv'), interface_rows(), IF_COLS)
    json.dump({'id': 'ART-UI-04-P0 interfaces', 'note': 'Every field is null until Codex defines it; no value here is a gameplay number.', 'fields': M.SPEC['fields'], 'interfaces': M.SPEC['interfaces']},
              open(os.path.join(out, 'interfaces.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    rows, extra, pk = reuse_table(root)
    write_csv(os.path.join(out, 'reuse-table.csv'), rows + extra, ['package', 'path', 'sha256', 'bytes', 'shaVerified', 'role', 'status'])
    shots = sorted(set(CAP.values()))
    json.dump({'note': 'GP007 / GP008 / GP009 per path and SHA-256 (from each frozen package SHA256SUMS.txt, re-hashed now); GP007 concept packages list only the icons GP009 resolved through the r3 index. Nothing is redrawn.',
               'packages': pk, 'assets': rows, 'installedHud': extra, 'screenshots': [{'path': p, 'sha256': sha(os.path.join(root, p))} for p in shots],
               'gp007Index': idx['gp007Index'], 'widgetCode': {'from': GA + 'ART-UI-03-flight-guidance-proposal/staging-p0/source', 'files': {f: sha(os.path.join(root, GA, 'ART-UI-03-flight-guidance-proposal/staging-p0/source', f)) for f in ('ui_dl.py', 'ui_common.py', 'ui_screens.py', 'ui_hud.py', 'ui_spec.json')}}},
              open(os.path.join(out, 'reused-assets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(layout_json(), open(os.path.join(out, 'layout.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(flow_spec(), open(os.path.join(out, 'flow', 'enc_flow.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    fdl = flow_dl(C)
    open(os.path.join(out, 'flow', 'flow-diagram.svg'), 'w', encoding='utf-8').write(D.to_svg(fdl, 1760, 800, 'ART-UI-04-P0 flow'))
    D.render(fdl, 1760, 800, 1.0).convert('RGB').save(os.path.join(out, 'flow', 'flow-diagram.png'), optimize=True)
    # fixtures
    for st in M.SPEC['states']:
        s = M.state(st['id'])
        json.dump(s, open(os.path.join(out, 'fixtures', 'states', st['id'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        json.dump({'surfaces': M.surfaces(s), 'layout': M.layout(s)}, open(os.path.join(out, 'fixtures', 'expected', st['id'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=list)
    # measurement record (dashboard top) and boards
    probe = dash_probe(root)
    json.dump(probe, open(os.path.join(out, 'reports', 'hud-measure.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    log = []
    for b in BOARDS:
        board(C, A, root, out, b, log)
        print('board', b['id'], flush=True)
    json.dump({'note': CAPTION, 'sheets': log}, open(os.path.join(out, 'reports', 'sheets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ENC_BUILD_OK', len(log), flush=True)


def dash_probe(root):
    """Re-measure the seated dashboard top in flight-28-01 (luminance step, three columns) - recorded, compared with the spec constant."""
    a = np.asarray(Image.open(os.path.join(root, CAP['seat_q1'])).convert('RGB')).astype(float) @ [0.2126, 0.7152, 0.0722]
    res = {}
    for x in (400, 640, 900):
        col = a[400:560, x]; d = np.diff(col)
        res[x] = {'dashTop720': int(400 + 1 + np.argmax(d[:100] > 25)), 'screenTop720': int(400 + 1 + 100 + np.argmax(d[100:] < -40)) if (d[100:] < -40).any() else None}
    dash = min(v['dashTop720'] for v in res.values())
    return {'capture': CAP['seat_q1'], 'columns': res, 'dashTopSlate': round(dash * SC, 1), 'specDashTopSlate': M.L['seat']['dashTopSlate'],
            'instrumentTopSlate': M.L['seat']['instrumentTopSlate'], 'note': 'dashboard top = first luminance rise > 25 below y 400 (720p); x 1.5 to Slate'}


if __name__ == '__main__':
    main(*sys.argv[1:4])
