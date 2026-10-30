# ART-UI-04-P1 (Claude): first self-defence encounter - formal UI resources (MAIN241). From enc_spec.json / enc_copy.json through the
# single reference model enc_model.py this writes: state / ownership / copy tables, bindings.json (all 43 MAIN241 fields + the two IF-32
# additions, planned, installedSource = null), contract-reference.json, the per-path SHA reuse table of GP007 / GP008 / GP009, layout.json,
# fixtures (states / expected, Codex's six counterexamples, event sequences), the flow spec and diagram, editable SVGs, the one new icon
# (enc_icon.py) and 7 CPU flow boards + an icon sheet. Backgrounds are Codex's 1280x720 Shipping captures (read only; seated boards use
# non-quantum captures): the 720p frame keeps the installed HUD as captured and draws the plan at 2/3; the 1080p frame is the same capture
# upscaled x1.5. Installed elements the plan moves are filled from surrounding pixels and redrawn at their new place. Nothing here is a
# runtime asset except the two icon PNGs.
# P1-fix (MAIN244): `--fix` writes only what the logic fix changes - source, fixtures (states / expected, the six MAIN241 and eight MAIN244
# counterexamples, EV1-EV8), state-table.csv, contract-reference.json, reuse-p1.json (every unchanged staging-p1 file by path + SHA) and
# diff-vs-p1.json. Boards, icon, layout, copy and bindings stay those of the frozen staging-p1.
# Usage: python enc_build.py <source dir> <out dir> <游戏 root> [--fix]
import sys, os, json, csv, math, hashlib, re, importlib.util, copy as _copy
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
import ui_dl as D, ui_common as U, ui_screens as S, ui_hud as Hd, enc_model as M, enc_icon as IC

FONT = Hd.FONT
CAPTION = 'CPU 合成设计图（非实机验收）'
GA = 'Starship-Interior/artifacts/gameplay-art/'
PKG = {'GP007 concept r1': GA + 'ART-GP-007-interceptor-concept/staging', 'GP007 concept r2': GA + 'ART-GP-007-interceptor-concept-r2/staging',
       'GP007 concept r3': GA + 'ART-GP-007-interceptor-concept-r3/staging', 'GP007-P1 staging-p1': GA + 'ART-GP-007-interceptor-grey-v1/staging-p1',
       'GP007-P1 staging-p1-notes': GA + 'ART-GP-007-interceptor-grey-v1/staging-p1-notes', 'GP007-P2 staging-p2': GA + 'ART-GP-007-interceptor-visual-v1/staging-p2',
       'GP008-P1 staging-p1': GA + 'ART-GP-008-combat-feedback-v1/staging-p1', 'GP009-P1 staging-p1': GA + 'ART-GP-009-encounter-hud-v1/staging-p1'}
P0 = GA + 'ART-UI-04-encounter-guidance-proposal/staging-p0'
GP009 = PKG['GP009-P1 staging-p1'] + '/'
GP008 = PKG['GP008-P1 staging-p1'] + '/'
V132 = 'Starship-Interior/artifacts/freight-art-v132/staging/hud/'
EV = 'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/'
RTDIR = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
CONTRACT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-04-encounter-guidance-main241.json'
CONTRACT0 = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-04-encounter-guidance-main239.json'
REVIEW = 'Starship-Unreal-Lab/Automation/Evidence/EncounterGuidance241-20261030/independent-review.json'
AUTHOR_CHECK = 'Starship-Unreal-Lab/Automation/Evidence/EncounterGuidance241-20261030/author-check.json'
REQUEST = 'Starship-Unreal-Lab/Docs/ArtRequests.md'
RUNTIME242 = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-04-runtime-main242-review.json'
BOUNDARY = ['Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerEncounterUI.h',
            'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerEncounterUI.cpp']
P0_SUMS = 'e17311eaaae6a70bc1253666ad3433c4d0546a2185e85740c0cde23177739daa'
A23 = EV + '20261029-234120-4cd2dc0c/'
CAP = {'ext_phase': A23 + 'phase-10.png', 'seat_orbit': A23 + 'stellar-11-02.png', 'seat_fail': A23 + 'stellar-10-07.png', 'seat_idle': A23 + 'stellar-10-05.png',
       'seat_pause': A23 + 'stellar-10-06.png', 'ext_manual': EV + '20261030-114218-bf9a1864/flight-28-04-on.png', 'ext_idle': EV + '20261030-114218-bf9a1864/flight-28-06-on.png',
       'walk_tab': EV + '20261029-222758-00f0acf4/repair-26-01.png', 'walk': EV + '20261029-222758-00f0acf4/repair-26-07.png', 'terminal': EV + '20261029-222758-00f0acf4/repair-26-12.png'}
CAP_VIEW = {'ext_phase': 'external', 'seat_orbit': 'seated', 'seat_fail': 'seated', 'seat_idle': 'seated', 'seat_pause': 'seated', 'ext_manual': 'external',
            'ext_idle': 'external', 'walk_tab': 'walking', 'walk': 'walking', 'terminal': 'terminal'}
QUANTUM_FREE = {'seat_orbit': 'orbital approach', 'seat_fail': 'save failure (manual)', 'seat_idle': 'manual idle', 'seat_pause': 'paused (manual)'}
COLD_CARD = (14, 86, 316, 388)                                           # installed WFUI231 cold-chain repair card in repair-26-01 (720p)
PREVIEW = PKG['GP007-P2 staging-p2'] + '/previews/GP007-P2-distance-lods.png'
GP009_TEX = ['T_GP009_TargetFrame_Clear', 'T_GP009_TargetFrame_Weak', 'T_GP009_TargetFrame_Lost', 'T_GP009_OffscreenArrow_Clear', 'T_GP009_OffscreenArrow_Weak',
             'T_GP009_OffscreenArrow_Lost', 'T_GP009_Plate', 'T_GP009_TagPlate', 'T_GP009_ComponentSlot', 'T_GP009_ThreatHatch', 'T_GP009_LostDash', 'T_GP009_FillHatch']
FX = {'muzzle': (GP008 + 'textures/standard/T_GP008_muzzle.png', 3), 'tracer': (GP008 + 'textures/standard/T_GP008_tracer.png', None),
      'fault_spark': (GP008 + 'textures/standard/T_GP008_fault_spark.png', 5)}
CTINT = {'normal': 'text.secondary', 'degraded': 'state.warn', 'failed': 'state.error', 'isolated': 'accent.teal'}
FRAME = {'clear': 'T_GP009_TargetFrame_Clear', 'weak': 'T_GP009_TargetFrame_Weak', 'lost': 'T_GP009_TargetFrame_Lost'}
ARROW = {'clear': 'T_GP009_OffscreenArrow_Clear', 'weak': 'T_GP009_OffscreenArrow_Weak', 'lost': 'T_GP009_OffscreenArrow_Lost'}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


# ------------------------------------------------------------------ assets
def assets(root, work):
    A = {n: os.path.join(root, GP009, 'textures', n + '.png') for n in GP009_TEX}
    for n in ('accent_bar', 'bar_bg', 'bar_fill'):
        A[n] = os.path.join(root, V132, 'assets', 'brushes', n + '.png')
    for k, (p, _) in FX.items():
        A['fx_' + k] = os.path.join(root, p)
    A['interceptor'] = interceptor_sprite(root, work)
    return A


def interceptor_sprite(root, work):
    """GP007-P2 LOD0 600 px render from the frozen preview, keyed off its flat background by a border flood fill (board reference only)."""
    out = os.path.join(work, 'prep', 'gp007_p2_lod0_sprite.png')
    if os.path.isfile(out):
        return out
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im = np.asarray(Image.open(os.path.join(root, PREVIEW)).convert('RGB')).astype(np.int16)[150:520, 200:900]
    bg = im[2, 2].copy(); d = np.abs(im - bg).max(-1); cand = d < 7
    seed = np.zeros_like(cand); seed[0, :] = seed[-1, :] = True; seed[:, 0] = seed[:, -1] = True; seed &= cand
    while True:
        g = seed.copy(); g[1:] |= seed[:-1]; g[:-1] |= seed[1:]; g[:, 1:] |= seed[:, :-1]; g[:, :-1] |= seed[:, 1:]; g &= cand
        if (g == seed).all():
            break
        seed = g
    a = (~seed).astype(np.float32)
    edge = a.copy(); edge[1:-1, 1:-1] = (a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:] + a[1:-1, 1:-1] * 4) / 8
    a = np.minimum(a, edge)
    ys, xs = np.where(a > 0.02)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    Image.fromarray(np.dstack([im[y0:y1, x0:x1].astype(np.uint8), (a[y0:y1, x0:x1] * 255).astype(np.uint8)]), 'RGBA').save(out)
    return out


def fx_cell(root, key):
    p, i = FX[key]
    if i is None:
        return None
    w = Image.open(os.path.join(root, p)).size[0] // 4
    return [(i % 4) * w, (i // 4) * w, (i % 4 + 1) * w, (i // 4 + 1) * w]


# ------------------------------------------------------------------ GP009 parts and the plan's elements (Slate units)
def plate(r, A):
    return [D.nine(r[0], r[1], r[2], r[3], A['T_GP009_Plate'], 0.25, 16)]


def strip_dl(C, A, st, r):
    x0, y0 = r[0], r[1]; tint = C.c(st['tint']); dl = plate(r, A)
    if st['stripe'] == 'accent_bar':
        dl.append(D.image(x0 + 10, y0 + 8, x0 + 14, y0 + 40, A['accent_bar'], tint=tint))
    else:
        dl.append(D.image(x0 + 8, y0 + 8, x0 + 20, y0 + 40, A[st['stripe']], tint=tint))
    itint = C.c('text.primary') if st['phrase'] in ('enc.threat.contact', 'enc.threat.unknown') else tint
    dl.append(D.image(x0 + 28, y0 + 8, x0 + 60, y0 + 40, C.icons[st['icon']], tint=itint, alpha=st['iconAlpha']))
    ph = M.COPY[st['phrase']]
    dl.append(D.text(x0 + 70, y0 + 24, ph, 17 * FONT, C.c('text.primary'), 'medium', field='encounter.snapshot.threat'))
    if st['name']:
        dl.append(D.text(x0 + 70 + D.text_w(ph, 'medium', 17 * FONT) + 12, y0 + 24, st['name'], 17 * FONT, C.c('text.secondary'), 'regular', field='encounter.snapshot.targetName'))
    return dl


def target_tint(C, o):
    return C.c('text.secondary') if o['target']['style'] == 'lost' else C.c(o['strip']['tint'])


def target_dl(C, A, o, R):
    tg = o['target']; tint = target_tint(C, o); al = {'clear': 1.0, 'weak': 0.8, 'lost': 0.85}[tg['style']]; dl = []
    if 'target_frame' in R:
        r = R['target_frame']
        dl.append(D.nine(r[0], r[1], r[2], r[3], A[FRAME[tg['style']]], 0.375, 24, tint=tint, alpha=al))
        if 'target_tag' in R:
            t = R['target_tag']
            dl += [D.nine(t[0], t[1], t[2], t[3], A['T_GP009_TagPlate'], 0.25, 8), D.image(t[0] + 6, t[1] + 4, t[0] + 30, t[1] + 28, C.icons[tg['tag']['icon']], tint=tint),
                   D.text(t[0] + 36, (t[1] + t[3]) / 2, tg['tag']['distance'], 14 * FONT, C.c('text.primary'), 'medium', field='encounter.target.distanceText')]
    if 'offscreen_arrow' in R:
        r = R['offscreen_arrow']
        dl.append(D.image(r[0], r[1], r[2], r[3], A[ARROW[tg['style']]], tint=tint, angle=R['arrowAngle'], alpha=al))
        if 'distance_pill' in R:
            t = R['distance_pill']
            dl += [D.nine(t[0], t[1], t[2], t[3], A['T_GP009_TagPlate'], 0.25, 8), D.image(t[0] + 6, t[1] + 4, t[0] + 26, t[1] + 24, C.icons[tg['tag']['icon']], tint=tint),
                   D.text(t[0] + 32, (t[1] + t[3]) / 2, tg['tag']['distance'], 14 * FONT, C.c('text.primary'), 'medium', field='encounter.target.distanceText')]
    return dl


def comp_dl(C, A, states, r):
    x0, y0 = r[0], r[1]; dl = plate(r, A)
    for i, c in enumerate(M.COMPONENTS):
        sx, sy = x0 + 12 + 48 * i, y0 + 8; v = states[c]
        if v is None:                                                    # unknown: empty, dimmed slot - never the normal icon
            dl.append(D.nine(sx, sy, sx + 40, sy + 40, A['T_GP009_ComponentSlot'], 0.25, 10, tint=C.c('text.disabled'), alpha=0.45))
            continue
        t = C.c(CTINT[v])
        dl.append(D.nine(sx, sy, sx + 40, sy + 40, A['T_GP009_ComponentSlot'], 0.25, 10, tint=t))
        dl.append(D.image(sx + 4, sy + 4, sx + 36, sy + 36, C.icons['dmg_%s_%s' % (c, v)], tint=t))
    return dl


def intent_dl(C, A, d, r):
    x0, y0 = r[0], r[1]; t = C.c(d['tint']); dl = plate(r, A)
    if d['icon']:
        dl.append(D.image(x0 + 14, y0 + 14, x0 + 42, y0 + 42, C.icons[d['icon']], tint=t))
    dl.append(D.text(x0 + 52, y0 + 28, M.COPY[d['label']], 17 * FONT, C.c('text.primary'), 'medium', field='encounter.response.intent'))
    if d['track']:
        dl.append(D.image(x0 + 164, y0 + 24, x0 + 424, y0 + 32, A['bar_bg']))
        if d['track'] in ('fill', 'still') and d['progress'] is not None:
            dl.append(D.image(x0 + 164, y0 + 24, x0 + 164 + 260 * d['progress'], y0 + 32, A['bar_fill'], tint=t if d['track'] == 'fill' else C.c('text.disabled')))
        if d['track'] == 'hatch':
            dl.append(D.tile(x0 + 164, y0 + 24, x0 + 424, y0 + 32, A['T_GP009_FillHatch'], 16, tint=t))
    return dl


def panel(C, r, cut=8, solid=False):
    return [D.rect(r[0], r[1], r[2], r[3], fill=C.c('bg.panel'), alpha=0.97 if solid else 0.88, stroke=C.c('stroke.soft'), width=1, cut=cut)]


def card_dl(C, sit, nxt):
    h = 16 + 30 + (30 if nxt else 0) + 12
    dl = panel(C, [32, 32, 392, 32 + h])
    dl.append(D.text(48, 32 + 16 + 14, sit, 17 * FONT, C.c('text.primary'), 'regular', field='hud.situation'))
    if nxt:
        dl.append(D.text(48, 32 + 16 + 44, nxt, 16 * FONT, C.c('text.primary'), 'regular', field='hud.next'))
    return dl, [32, 32, 392, 32 + h]


def wrapped(text, width, pt):
    out, cur = [], ''
    for ch in text:
        if D.text_w(cur + ch, 'regular', pt * FONT) > width and cur:
            out.append(cur); cur = ch
        else:
            cur += ch
    return out + ([cur] if cur else [])


def toast_dl(C, txt, r):
    dl = panel(C, r, cut=6); lh = M.line_h(17)
    lines = wrapped(txt, M.L['measure']['toastTextWidth'], 17)
    dl.append(D.image(r[0] + 16, (r[1] + r[3]) / 2 - 9, r[0] + 34, (r[1] + r[3]) / 2 + 9, C.icons['info'], tint=C.c('text.secondary')))
    for i, ln in enumerate(lines):
        dl.append(D.text(r[0] + 48, r[1] + 10 + lh * (i + 0.5), ln, 17 * FONT, C.c('text.primary'), 'regular', field='hud.toast'))
    dl.append(D.text(r[2] - 16, (r[1] + r[3]) / 2, 'J 日志', 18 * FONT * 0.82, C.c('text.primary'), 'regular', anchor='r'))
    return dl


def alert_dl(C, txt, r):
    dl = panel(C, r, cut=6); lh = M.line_h(17)
    lines = wrapped(txt, M.L['measure']['alertTextWidth'], 17)
    dl.append(D.image(r[0] + 16, r[1] + 12, r[0] + 40, r[1] + 36, C.icons['warning'], tint=C.c('text.primary')))
    for i, ln in enumerate(lines):
        dl.append(D.text(r[0] + 50, r[1] + 10 + lh * (i + 0.5), ln, 17 * FONT, C.c('text.primary'), 'regular', field='hud.alert'))
    return dl


def button(C, x, y, w, h, label, key=None, style='secondary'):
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


PRIMARY_LABEL = {'page.route.btn_cruise': '导航接管中', 'page.route.btn_takeover': '导航接管', 'page.route.btn_retry': '重试保存'}


def page_dl(C, o, seated, status='航行中'):
    """Installed route page as captured (720p x 1.5) with the 应对 group (click only, no keycap) and the gated primary."""
    x, y, w, pad = 1508, 32, 380, 14
    it = []; yy = y + 14
    tabs = [('航行', 'route'), ('委托', 'contract'), ('贸易', 'trade'), ('升级', 'upgrade'), ('船员', 'player'), ('账本', 'ledger')]
    tw = (w - 2 * pad - 2 * 4) / 3
    for i, (n, ic) in enumerate(tabs):
        tx = x + pad + (i % 3) * (tw + 4); ty = yy + (i // 3) * 70
        it.append(D.rect(tx, ty, tx + tw, ty + 64, fill='#22414A' if i == 0 else C.c('bg.raised'), stroke=C.c('stroke.soft'), width=1, cut=4))
        if ic in C.icons:
            it.append(D.image(tx + tw / 2 - 9, ty + 8, tx + tw / 2 + 9, ty + 26, C.icons[ic], tint=C.c('text.primary')))
        it.append(D.text(tx + tw / 2, ty + 42, n, 15 * FONT, C.c('text.primary'), 'regular', anchor='m'))
        if i == 0:
            it.append(D.rect(tx + 8, ty + 58, tx + tw - 8, ty + 61, fill=C.c('accent.teal')))
    yy += 154
    it.append(D.text(x + pad, yy + 12, '常温货物 · 无冷链风险', 16 * FONT, C.c('text.primary'), 'regular')); yy += 34
    it += button(C, x + pad, yy, w - 2 * pad, 42, '展开 冷链风险'); yy += 52
    it.append(D.text(x + pad, yy + 16, '目的地：远望站', 21 * FONT, C.c('text.primary'), 'medium', field='nd.destination')); yy += 42
    if seated:
        it.append(D.text(x + pad, yy + 12, status, 15 * FONT, C.c('text.primary'), 'regular')); yy += 42
    pg = o['page']; boxes = {}
    if pg and pg['group']:
        g0 = yy
        it.append(D.text(x + pad, yy + 10, M.COPY[pg['group']['header']], 14 * FONT, C.c('text.secondary'), 'regular', field='enc.page.header')); yy += 24
        bw = (w - 2 * pad - 8) / 2; reason = None
        for i, b in enumerate(pg['group']['buttons']):
            it += button(C, x + pad + i * (bw + 8), yy, bw, 42, M.COPY[b['id']], None, {'active': 'primary', 'available': 'secondary', 'unavailable': 'unavailable'}[b['state']])
            reason = reason or b['reason']
        yy += 48
        if reason:
            it.append(D.text(x + pad, yy + 10, reason, 14 * FONT, C.c('state.warn'), 'regular', field='encounter.response.options.reasonText')); yy += 26
        boxes['page_group'] = [x + pad, g0, x + w - pad, yy]
        yy += 4
    if pg and pg['reason']:
        it.append(D.text(x + pad, yy + 10, M.COPY[pg['reason']], 14 * FONT, C.c('state.warn'), 'regular', field=pg['reason'])); yy += 28
    prim = pg['primary'] if pg else ('page.route.btn_cruise', 'C', False)
    it += button(C, x + pad, yy, w - 2 * pad, 42, PRIMARY_LABEL[prim[0]], prim[1], 'secondary' if prim[2] else 'disabled'); yy += 50
    it += button(C, x + pad, yy, w - 2 * pad, 42, '制动', 'X'); yy += 50
    it += button(C, x + pad, yy, w - 2 * pad, 42, '离座' if seated else '进入船内', 'E'); yy += 50
    r = [x, y, x + w, yy + 6]; boxes['page'] = r
    return panel(C, r) + it, boxes


def tab_dl(C, rows, y0, x=32, w=480):
    h = 16 + 34 + 30 * (len(rows) - 1) + 14
    dl = panel(C, [x, y0, x + w, y0 + h])
    for i, (cid, f) in enumerate(rows):
        t = M.fmt(cid, **f)
        if i == 0:
            dl.append(D.text(x + 16, y0 + 30, t, 20 * FONT, C.c('text.primary'), 'medium', field=cid))
        else:
            col = C.c('state.warn') if cid in ('enc.card.damage', 'enc.card.damage_at', 'enc.card.reason') or cid.startswith('enc.card.hold') else C.c('text.primary')
            dl.append(D.text(x + 16, y0 + 16 + 34 + 30 * (i - 1) + 8, t, 16 * FONT, col, 'regular', field=cid))
    return dl, [x, y0, x + w, y0 + h]


def journal_dl(C, entries, w=560):
    h = 20 + 36 + 28 * len(entries) + 16
    dl = panel(C, [0, 0, w, h], solid=True)
    dl.append(D.text(20, 34, '日志', 20 * FONT, C.c('text.primary'), 'medium'))
    for i, (t, txt, mark) in enumerate(entries):
        yy = 20 + 36 + 28 * i + 12
        dl.append(D.text(20, yy, t, 15 * FONT, C.c('text.secondary'), 'regular'))
        dl.append(D.text(80, yy, txt, 15 * FONT, C.c('text.primary') if mark else C.c('text.secondary'), 'regular', field='journal'))
    return dl


def lines_dl(C, title, lines, w=640):
    h = 20 + 34 + 26 * len(lines) + 14
    dl = panel(C, [0, 0, w, h], solid=True)
    dl.append(D.text(18, 32, title, 17 * FONT, C.c('text.primary'), 'medium'))
    for i, (t, col) in enumerate(lines):
        dl.append(D.text(18, 20 + 34 + 26 * i + 12, t, 14 * FONT, C.c(col), 'regular'))
    return dl


# ------------------------------------------------------------------ frames
def frame_hud(C, A, s, o, R, place, root, redraw):
    dl, boxes = [], {}
    if place and place.get('sprite'):
        sx, sy, sw = place['sprite']
        im = Image.open(A['interceptor']); sh = sw * im.height / im.width
        dl.append(D.image(sx - sw / 2, sy - sh / 2, sx + sw / 2, sy + sh / 2, A['interceptor'], id='world.target'))
        if 'GP008 muzzle' in o['world']:                                # drawn only for a NEW IF-35 targetFired event
            for fxk, (fx, fy, fs, fang, ftint) in (place.get('fx') or {}).items():
                if fxk == 'tracer':
                    dl.append(D.image(fx - fs / 2, fy - fs / 8, fx + fs / 2, fy + fs / 8, A['fx_tracer'], tint=ftint, angle=fang, add=True, id='world.gp008.tracer'))
                elif fxk == 'muzzle':
                    dl.append(D.image(fx - fs / 2, fy - fs / 2, fx + fs / 2, fy + fs / 2, A['fx_muzzle'], tint=ftint, angle=fang, add=True, crop=fx_cell(root, 'muzzle'), id='world.gp008.muzzle'))
        if 'GP008 fault_spark' in o['world'] and place.get('spark'):
            fx, fy, fs = place['spark']
            dl.append(D.image(fx - fs / 2, fy - fs / 2, fx + fs / 2, fy + fs / 2, A['fx_fault_spark'], tint='#FFB46A', add=True, crop=fx_cell(root, 'fault_spark'), id='world.gp008.fault_spark'))
    if 'card' in redraw:
        cd, b = card_dl(C, *redraw['card']); dl += cd; boxes['card'] = b
    if 'page' in redraw:
        pd, b = page_dl(C, o, s['view'] == 'seated', redraw.get('pageStatus', '航行中')); dl += pd; boxes.update(b)
    if 'tab' in redraw and o['tab'] and o['tab']['rows']:
        td, b = tab_dl(C, o['tab']['rows'], redraw['tab']); dl += td; boxes['tab_card'] = b
    if o['strip'] and 'threat_strip' in R:
        dl += strip_dl(C, A, o['strip'], R['threat_strip']); boxes['threat_strip'] = R['threat_strip']
    if o['alert'] and 'alert' in R and redraw.get('alert', True):
        dl += alert_dl(C, o['alert']['text'], R['alert']); boxes['alert'] = R['alert']
    if o['toast'] and 'toast' in R and redraw.get('toast', True):
        dl += toast_dl(C, o['toast']['text'], R['toast']); boxes['toast'] = R['toast']
    if o['compDock'] and 'component_dock' in R:
        dl += comp_dl(C, A, o['compDock'], R['component_dock']); boxes['component_dock'] = R['component_dock']
    if o['intentDock'] and 'intent_dock' in R:
        dl += intent_dl(C, A, o['intentDock'], R['intent_dock']); boxes['intent_dock'] = R['intent_dock']
    if o['target']:
        dl += target_dl(C, A, o, R)
        boxes.update({k: R[k] for k in ('target_frame', 'target_tag', 'offscreen_arrow', 'distance_pill') if k in R})
    return dl, boxes


def background(root, key, fills, pastes=()):
    im = Image.open(os.path.join(root, CAP[key])).convert('RGB'); src = im.copy()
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
    out = img.copy(); d = ImageDraw.Draw(out); k = 2 / 3; col = (255, 79, 216)
    if s['view'] == 'seated':
        dash = M.L['seat']['dashTopSlate'] * k; band = M.L['seat']['instrumentTopSlate'] * k
        for x in range(0, 1280, 14):
            d.line([(x, dash), (x + 8, dash)], fill=col, width=2); d.line([(x, band), (x + 8, band)], fill=col, width=2)
        for txt, yy in (('仪表台上沿参考 y %d（1080）' % M.L['seat']['dashTopSlate'], dash - 24), ('主仪表保护区参考 y %d–1080（非实机结论）' % M.L['seat']['instrumentTopSlate'], band + 5)):
            w = D.font('regular', 15).getlength(txt)
            d.rectangle((984, yy - 2, 992 + w, yy + 19), fill=(13, 20, 24)); d.text((988, yy), txt, font=D.font('regular', 15), fill=col)
    return out


def wrap(t, weight, size, maxw):
    out, cur = [], ''
    for tok in re.findall(r'[A-Za-z0-9_.\-+/*:%]+|\s+|.', t):
        if D.text_w(cur + tok, weight, size) > maxw and cur.strip():
            out.append(cur.rstrip()); cur = tok.lstrip()
        else:
            cur += tok
    return out + ([cur] if cur else [])


def describe(s, o):
    def nxt(n):
        if n is None:
            return '不显示（终端 / 暂停 / 状态未知）'
        if n[0] == 'installed':
            return '现装规则（冷链维修 / 保存异常 / 导航建议，不加遭遇建议）'
        return M.fmt(n[0], **n[1]) + '（现装 %s）' % n[0]
    st, tg, pg, tb = o['strip'], o['target'], o['page'], o['tab']
    hold = o['hold']; e = s['enc']; rs = e['result']
    if not e['available']:
        gate = '后端未接入，整套遭遇呈现不显示，现装导航不变'
    elif e['snapshot']['active'] and not M.hud_on(s):
        gate = 'HUD 随现装折叠；hold = %s' % ('pause' if s['paused'] else 'modal') + ('；恢复点 = %s' % e['holds']['restoreOnLoad'] if e['holds'].get('restoreOnLoad') else '') + \
               ('；重试 = %s' % e['holds']['retryCommandId'] if e['holds'].get('retryCommandId') else '')
    elif hold:
        gate = 'hold = %s' % hold + ('；重试 = %s' % (e['holds'].get('retryCommandId') or '无') if hold != 'none' else '')
    elif rs['ended']:
        gate = '已结束：outcome = %s，navResume = %s' % (rs['outcome'] or 'null（按未确认）', rs['navResume'] or 'null')
    else:
        gate = '无遭遇'
    word = lambda v: '正常' if v == 'normal' else M.COPY[M.CSTATE[v]]
    rows = [('遭遇门禁', gate),
            ('威胁条', (M.COPY[st['phrase']] + (' ' + st['name'] if st['name'] else '')) if st else '隐藏'),
            ('目标框 / 箭头', ('%s · %s' % ({'frame': '目标框', 'arrow': '屏外箭头'}[tg['kind']], {'clear': '清楚', 'weak': '弱化', 'lost': '丢失（最后世界点按当前相机投影）'}[tg['style']]) +
                           (' · %s' % tg['tag']['distance'] if tg['tag'] else ' · 距离为空，不画标签')) if tg else '不画'),
            ('组件面板', ('、'.join('%s%s' % (M.COPY['enc.comp.' + c], word(v)) for c, v in o['compDock'].items() if v) + '；%d 项未知留空' % sum(1 for v in o['compDock'].values() if v is None))
             if o['compDock'] else '隐藏'),
            ('应对面板', (M.COPY[o['intentDock']['label']] + {'fill': '（进度来自运行时）', 'still': '（进度静止）'}.get(o['intentDock']['track'], '')) if o['intentDock'] else '隐藏'),
            ('状态卡下一步', nxt(o['cardNext'])),
            ('警示', ('%s（y %d，高 %d）' % (o['alert']['text'], o['alert']['y'], o['alert']['h'])) if o['alert'] else '无'),
            ('通知', o['toast']['text'] if o['toast'] else '无'),
            ('导航页', (('应对：' + '、'.join('%s%s' % (M.COPY[b['id']], {'active': '（已接受）', 'available': '', 'unavailable': '（不可用）'}[b['state']]) for b in pg['group']['buttons']) + '；只点选，无键位；')
                       if pg['group'] else '') + '主按钮 %s%s%s' % (PRIMARY_LABEL[pg['primary'][0]], ' · ' + pg['primary'][1] if pg['primary'][1] else '', '' if pg['primary'][2] else '（不可执行）') +
             ('；' + M.COPY[pg['reason']] if pg['reason'] else '') if pg else '不显示'),
            ('Tab 详情', (' / '.join(M.fmt(c, **f) for c, f in tb['rows']) if tb['rows'] else '遭遇卡无') + ('；下接现装冷链维修卡' if tb['coldCard'] else '') if tb else '未打开'),
            ('日志', o['journal'] or '—'),
            ('世界表现', '、'.join(o['world']) if o['world'] else '—')]
    return rows


def board(C, A, root, out, b, log):
    s = M.state(b['state'], **b.get('over', {}))
    o = M.surfaces(s); R = M.layout(s)
    bg = background(root, b['bg'], b.get('fills', []), b.get('pastes', ()))
    dl, boxes = frame_hud(C, A, s, o, R, b.get('place'), root, dict(b.get('redraw', {})))
    f1080, f720 = render_pair(bg, dl)
    svd = os.path.join(out, 'source', 'svg', b['id']); os.makedirs(svd, exist_ok=True)
    open(os.path.join(svd, 'frame-1080.svg'), 'w', encoding='utf-8').write(D.to_svg(dl, 1920, 1080, b['id'] + ' frame', rel=svd))
    os.makedirs(os.path.join(out, 'reports', 'layout-720p'), exist_ok=True)
    f720.save(os.path.join(out, 'reports', 'layout-720p', b['id'] + '-720p.png'), optimize=True)
    ins = []
    for n, inset in enumerate(b['insets']):
        im, idl, size = inset_image(C, A, root, inset)
        if idl is not None:
            open(os.path.join(svd, 'inset-%d-%s.svg' % (n + 1, inset.get('state', 'panel'))), 'w', encoding='utf-8').write(D.to_svg(idl, size[0], size[1], '%s inset %d' % (b['id'], n + 1), rel=svd))
        ins.append((inset['title'], im))
    W = 1920; band_top = 1080
    a720 = annotate720(f720, s); rows = describe(s, o)
    tx, tw = 1328, W - 1328 - 24
    th = 40 + sum(26 * len(wrap(v, 'regular', 17, tw - 128)) + 6 for _, v in rows)
    x, rowh, place = 24, 0, []
    y_ins = band_top + 60 + max(720, th) + 40
    for title, im in ins:
        cw = max(im.width, int(math.ceil(D.text_w(title, 'regular', 18))) + 4)
        if x + cw > W - 24:
            x = 24; y_ins += rowh + 46; rowh = 0
        place.append((title, im, x, y_ins)); x += cw + 28; rowh = max(rowh, im.height)
    foot = [(t, 'medium', 22, (232, 239, 236)) for t in wrap(CAPTION + '　' + b['title'], 'medium', 22, W - 48)]
    foot += [(t, 'regular', 16, (169, 188, 186)) for t in wrap('背景只读：%s（Codex Shipping 1280×720 截图%s）；1080p 是同一截图放大 1.5 倍，现装 HUD 发虚、方案元素清晰。%s' %
                                                         (CAP[b['bg']], '，非量子段：' + QUANTUM_FREE[b['bg']] if b['bg'] in QUANTUM_FREE else '', b.get('bgNote', '')), 'regular', 16, W - 48)]
    foot += [(t, 'regular', 16, (169, 188, 186)) for t in wrap('目标名、距离、进度、原因、事件为演示的运行时值；显示、隐藏、门禁与事件去重由 enc_model.py 按 MAIN241 契约算出。'
                                                         '座舱仪表保护区只是布局参考，不是实机可见带结论。GP007 / GP008 / GP009 按 SHA 复用，新图只有自卫意图图标。', 'regular', 16, W - 48)]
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
    log.append({'sheet': name, 'board': b['id'], 'state': s['id'], 'view': s['view'], 'background': CAP[b['bg']], 'bgKey': b['bg'], 'size': [W, H],
                'boxes1080': {k: [round(v, 1) for v in r] for k, r in boxes.items()}, 'boxes720': {k: [round(v * 2 / 3, 1) for v in r] for k, r in boxes.items()},
                'layout': {k: ([round(v, 1) for v in r] if isinstance(r, list) else r) for k, r in R.items()}, 'insets': [i['title'] for i in b['insets']],
                'fills720': b.get('fills', []), 'hold': o['hold'], 'world': o['world']})


def inset_image(C, A, root, inset):
    kind = inset['kind']
    if kind == 'capture':
        im = Image.open(os.path.join(root, CAP[inset['bg']])).convert('RGB')
        return im.resize((int(im.width * inset['scale']), int(im.height * inset['scale'])), Image.LANCZOS), None, None
    if kind == 'lines':
        dl = lines_dl(C, inset['heading'], inset['lines'], inset.get('w', 640))
        h = 20 + 34 + 26 * len(inset['lines']) + 14
        return D.render(dl, inset.get('w', 640), h, inset.get('scale', 1.0)), dl, (inset.get('w', 640), h)
    if kind == 'journal':
        dl = journal_dl(C, inset['entries']); h = 20 + 36 + 28 * len(inset['entries']) + 16
        return D.render(dl, 560, h, inset.get('scale', 1.0)), dl, (560, h)
    s = M.state(inset['state'], **inset.get('over', {})); o = M.surfaces(s); R = M.layout(s)
    if kind == 'frame':
        bg = background(root, inset['bg'], inset.get('fills', []), inset.get('pastes', ()))
        dl, _ = frame_hud(C, A, s, o, R, inset.get('place'), root, dict(inset.get('redraw', {})))
        if inset.get('res') == 720:
            f = bg.convert('RGBA'); f.alpha_composite(D.render(dl, 1920, 1080, 2 / 3)); f = f.convert('RGB'); box = [int(v * 2 / 3) for v in inset['crop']]
        else:
            f, _ = render_pair(bg, dl); box = inset['crop']
        im = f.crop(box)
        if inset.get('scale'):
            im = im.resize((int(im.width * inset['scale']), int(im.height * inset['scale'])), Image.LANCZOS)
        return im, dl, (1920, 1080)
    parts = []; W_, H_ = 520, 0
    for p in inset['parts']:
        if p == 'strip' and o['strip']:
            parts += strip_dl(C, A, o['strip'], [0, H_, 520, H_ + 48]); H_ += 60
        elif p == 'docks' and (o['compDock'] or o['intentDock']):
            if o['compDock']:
                parts += comp_dl(C, A, o['compDock'], [0, H_, 256, H_ + 56])
            if o['intentDock']:
                parts += intent_dl(C, A, o['intentDock'], [268, H_, 708, H_ + 56])
            W_ = max(W_, 712); H_ += 68
        elif p == 'intent' and o['intentDock']:
            parts += intent_dl(C, A, o['intentDock'], [0, H_, 440, H_ + 56]); H_ += 68
        elif p == 'comp' and o['compDock']:
            parts += comp_dl(C, A, o['compDock'], [0, H_, 256, H_ + 56]); H_ += 68
        elif p == 'tab' and o['tab'] and o['tab']['rows']:
            td, b = tab_dl(C, o['tab']['rows'], H_, 0); parts += td; H_ = b[3] + 12; W_ = max(W_, 482)
        elif p == 'page':
            pd, b = page_dl(C, o, s['view'] == 'seated', inset.get('pageStatus', '航行中')); parts += D.shift(pd, -1508, -32 + H_); H_ += b['page'][3] - 32 + 12; W_ = max(W_, 384)
        elif p == 'card':
            n = o['cardNext']; nt = M.fmt(n[0], **n[1]) if n and n[0] != 'installed' else inset.get('installedNext')
            cd, b = card_dl(C, inset['situation'], nt); parts += D.shift(cd, -32, -32 + H_); H_ += b[3] - 32 + 12
        elif p == 'toast' and o['toast']:
            tw_ = M.toast_w(o['toast']['text'])
            parts += toast_dl(C, o['toast']['text'], [0, H_, tw_, H_ + o['toast']['h']]); H_ += o['toast']['h'] + 12; W_ = max(W_, tw_ + 4)
        elif p == 'report':
            rows = M.report(s) or []
            h = 20 + 36 + 30 * len(rows) + 16
            parts += panel(C, [0, H_, 520, H_ + h], solid=True) + [D.text(20, H_ + 34, '抵港报告（现装）· 新增一行', 18 * FONT, C.c('text.secondary'), 'regular')]
            parts += [D.text(20, H_ + 20 + 36 + 30 * i + 14, t, 16 * FONT, C.c('text.primary'), 'regular', field='enc.report.encounter') for i, t in enumerate(rows)]
            H_ += h + 12
    sc = inset.get('scale', 1.0)
    im = D.render(parts, W_, max(H_, 8), sc)
    if inset.get('coldCard'):                                            # installed cold-chain card from the capture, stacked below
        cap = Image.open(os.path.join(root, CAP['walk_tab'])).convert('RGB').crop(COLD_CARD)
        cap = cap.resize((int(cap.width * 1.5 * sc), int(cap.height * 1.5 * sc)), Image.LANCZOS)
        out = Image.new('RGBA', (max(im.width, cap.width), im.height + cap.height), (0, 0, 0, 0))
        out.alpha_composite(im, (0, 0)); out.paste(cap, (0, im.height)); im = out
    return im, parts, (W_, max(H_, 8))


ON_SEAT_SPRITE = {'sprite': (700, 300, 170)}
FIRE_EXT = {'sprite': (1180, 175, 190), 'fx': {'muzzle': (1290, 222, 120, 25, '#FFC27A'), 'tracer': (1340, 300, 300, 40, '#FFD49A')}}


def seq_entries(seq_id):
    r = M.run_sequence(next(q for q in M.SPEC['eventSequences'] if q['id'] == seq_id))
    times = ['14:02', '14:02', '14:03', '14:03', '14:04', '14:04', '14:05', '14:05', '14:06']
    return [(times[i % len(times)], t, True) for i, t in enumerate(r['journal'])] + [('14:06', '导航接管（现装通知）', False)]


def seq_lines():
    L_ = []
    for q in M.SPEC['eventSequences']:
        r = M.run_sequence(q)
        if q['id'] in ('EV1', 'EV8', 'EV9'):                             # EV8 / EV9 (fixes) live in fixtures/events; the frozen board 7 is not redrawn
            continue
        msg = {'EV2': '日志 %s（两种字典顺序结果相同）' % ' / '.join(r['journal']),
               'EV3': '%d 个空或缺参事件 → 日志 %d 条、诊断 %d 条、无异常' % (len(r['diagnostics']), len(r['journal']), len(r['diagnostics'])),
               'EV4': '重复 / 旧批次 / 切视图 / 读档后再送达 → 结束通知 %d 次，跳过 %d 个' % (len(r['toasts']), r['diagnostics'].count('duplicate')),
               'EV5': '新 epoch 合法事件 → %s；旧 ID 跳过' % ' / '.join(r['journal']),
               'EV6': '开火事件 → 炮口 / 曳光 %d 次；hold 期间 %d 个丢弃；恢复不补播' % (r['fx'].count('GP008 muzzle'), r['diagnostics'].count('fx-held')),
               'EV7': 'hold 期间遭遇事件 %d 个只消费不呈现；恢复后不补播，新结束事件通知 %d 次' % (r['diagnostics'].count('held'), len(r['toasts']))}[q['id']]
        L_.append(('%s %s' % (q['id'], msg), 'text.primary'))
    return L_


def boards():
    return [
 {'id': 'UI4P1-1-threat-identify', 'state': 'A5', 'bg': 'ext_phase', 'over': {'flight': {'mode': 'manual_idle', 'navRunning': False, 'canTravel': True}},
  'place': {'sprite': (1180, 175, 190)},
  'title': '威胁与识别：威胁条说“谁、多危险”，目标框只给身份图标和距离；跟踪、身份、距离未知都保持未知（E241-01），长名只截断显示',
  'bgNote': '现装状态卡、导航页、底部条为原截图。',
  'insets': [{'kind': 'dl', 'state': 'N1', 'parts': ['strip'], 'title': 'N1 逐字段未知：只有威胁条，无目标框与应对'},
             {'kind': 'dl', 'state': 'S5', 'parts': ['strip', 'page'], 'scale': 0.8, 'pageStatus': '航行中', 'title': 'S5 状态未知：只说情况未明，导航页不可航行'},
             {'kind': 'dl', 'state': 'N11', 'parts': ['strip', 'tab'], 'scale': 0.9, 'title': 'N11 长名：威胁条截断，Tab 标题保留原值'},
             {'kind': 'frame', 'state': 'A2', 'bg': 'ext_phase', 'over': {'flight': {'mode': 'manual_idle', 'navRunning': False, 'canTravel': True}}, 'crop': [396, 80, 900, 330], 'title': 'A2 屏外：箭头 + 距离小牌'},
             {'kind': 'frame', 'state': 'A6', 'bg': 'ext_manual', 'over': {'flight': {'mode': 'manual', 'navRunning': False, 'canTravel': True}}, 'place': FIRE_EXT,
              'crop': [1000, 60, 1500, 420], 'scale': 0.8, 'title': 'A6 新 targetFired 事件才画炮口与曳光'}]},
 {'id': 'UI4P1-2-respond-execute', 'state': 'B2', 'bg': 'seat_orbit', 'fills': [(998, 12, 1266, 380)], 'redraw': {'page': True}, 'place': ON_SEAT_SPRITE,
  'title': '应对选择与执行：导航页“应对”组只点选（键位为空）；后端接受后才显示执行中；X 沿用现装撤销，手动输入接回运动控制',
  'bgNote': '原截图（轨道进近，非量子段）的导航页已填补并按方案重画；主仪表、状态卡、按键条为原截图。',
  'insets': [{'kind': 'dl', 'state': 'A8', 'parts': ['page'], 'scale': 0.8, 'title': 'A8 刚受威胁：两项可选'},
             {'kind': 'dl', 'state': 'B3', 'parts': ['page', 'intent'], 'scale': 0.8, 'title': 'B3 无法脱离：原因只来自后端'},
             {'kind': 'dl', 'state': 'B4', 'parts': ['intent', 'page'], 'scale': 0.8, 'title': 'B4 自卫中（新自卫意图图标）'},
             {'kind': 'dl', 'state': 'B1', 'parts': ['tab'], 'title': 'B1 Tab 遭遇卡'},
             {'kind': 'dl', 'state': 'B5', 'parts': ['intent', 'tab'], 'scale': 0.8, 'title': 'B5 离席：导航继续执行（仅当后端给出）'}]},
 {'id': 'UI4P1-3-hold-gates', 'state': 'S3', 'bg': 'seat_fail', 'fills': [(448, 12, 832, 60)],
  'over': {'view': 'seated', 'alert': '保存失败 · 已停在最后确认位置', 'enc': {'target': {'projectedCentre': {'x': 700, 'y': 300}}}},
  'place': ON_SEAT_SPRITE,
  'title': '执行门禁（E241-02）：脱离中遇到保存失败 → 应对暂缓、进度静止、不新播开火；只给实际失败上下文的重试（导航保存失败才是 C）',
  'bgNote': '原截图（真实导航保存失败，非量子段）的警示已填补并下移到威胁条下；导航页“重试保存 · C”与主仪表“保存暂停”为原截图。',
  'insets': [{'kind': 'dl', 'state': 'N3', 'parts': ['intent', 'page'], 'scale': 0.75, 'title': 'N3 轮机员保存失败：船员页重试，导航页不给 C'},
             {'kind': 'dl', 'state': 'N4', 'parts': ['intent', 'page'], 'scale': 0.75, 'pageStatus': '只读存档', 'title': 'N4 只读存档：没有重试'},
             {'kind': 'frame', 'state': 'N5', 'bg': 'terminal', 'res': 720, 'over': {'alert': '保存失败 · 航行已暂停'}, 'fills': [(448, 12, 832, 60)],
              'crop': [0, 0, 1920, 1080], 'scale': 0.6, 'title': 'N5 终端：冻结双方，只留威胁条与警示'},
             {'kind': 'capture', 'bg': 'seat_pause', 'scale': 0.4, 'title': 'S1 / N6 暂停：遭遇 HUD 全部折叠（截图即结果）'},
             {'kind': 'frame', 'state': 'N10', 'bg': 'seat_idle', 'fills': [(540, 12, 740, 76)], 'crop': [560, 0, 1360, 360], 'scale': 0.8,
              'title': 'N10 两行警示 + 两行通知：按实测高度排，不硬塞'}]},
 {'id': 'UI4P1-4-damage-coldchain', 'state': 'N9', 'bg': 'walk_tab', 'fills': [(12, 12, 270, 88), (448, 12, 832, 60), (12, 84, 320, 392)],
  'pastes': [(COLD_CARD, (14, 222))], 'redraw': {'card': ('导航接管 · 远望站', '轮机员负责 · 诊断'), 'tab': 132},
  'title': '组件受损与独立冷链：战斗冷却默认不映射冷链泵芯，只写“冷却失效”；现装冷链维修卡和下一步照常显示，不被遭遇卡挤掉',
  'bgNote': '原截图的状态卡与警示已填补；现装冷链维修卡原样下移到遭遇卡下方；状态卡下一步“轮机员负责 · 诊断”是现装冷链文案。',
  'insets': [{'kind': 'dl', 'state': 'C1', 'parts': ['comp'], 'title': 'C1 只知推进：其余 4 项留空，不画正常'},
             {'kind': 'dl', 'state': 'C4', 'parts': ['tab'], 'scale': 0.85, 'title': 'C4 没有冷链故障时：只写状态，无地点'},
             {'kind': 'dl', 'state': 'C7', 'parts': ['card'], 'situation': '导航接管 · 远望站', 'installedNext': '轮机员维修中 · 诊断', 'title': 'C7 轮机员维修中只来自现装作业快照'},
             {'kind': 'frame', 'state': 'N2', 'bg': 'ext_phase', 'over': {'flight': {'mode': 'manual_idle', 'navRunning': False, 'canTravel': True}}, 'place': {'sprite': (1180, 175, 190)},
              'crop': [560, 20, 1500, 900], 'scale': 0.45, 'title': 'N2 只知传感失效：目标框弱化'},
             {'kind': 'dl', 'state': 'N8', 'parts': ['comp', 'tab'], 'coldCard': True, 'scale': 0.8, 'title': 'N8 结束后：损伤与冷链卡都留着'}]},
 {'id': 'UI4P1-5-lost-unconfirmed', 'state': 'D2', 'bg': 'seat_orbit',
  'title': '目标丢失与结果未确认：箭头按最后已知世界点在当前相机下投影，距离写“—”；丢失不是结束；结束但结果未知只说“结果未确认”',
  'bgNote': '原截图（轨道进近、导航运行中，非量子段）的状态卡、导航页、主仪表、按键条为原截图。',
  'insets': [{'kind': 'frame', 'state': 'D1', 'bg': 'ext_phase', 'over': {'flight': {'mode': 'manual_idle', 'navRunning': False, 'canTravel': True}}, 'place': {'sprite': (1180, 175, 190)},
              'crop': [1000, 60, 1400, 320], 'title': 'D1 屏内丢失：虚线框、距离 —'},
             {'kind': 'dl', 'state': 'D5', 'parts': ['toast'], 'title': 'D5 结束且结果未确认：一条通知'},
             {'kind': 'dl', 'state': 'D5', 'over': {'tab': True}, 'parts': ['tab'], 'title': 'D5 Tab：结果未确认'},
             {'kind': 'dl', 'state': 'R1', 'parts': ['strip', 'docks'], 'title': 'R1 已脱离：只由威胁条说，应对面板收起'}]},
 {'id': 'UI4P1-6-recover-cargo', 'state': 'R2', 'bg': 'ext_idle', 'fills': [(548, 596, 732, 660)],
  'title': '玩家 C 接回货运：结束后不自动恢复航路；导航页“导航接管 · C”是现装操作；剩余损伤留在组件面板与 Tab',
  'bgNote': '原截图的通知已填补并换成结束通知；状态卡“手动待命”、导航页“导航接管 · C”、按键条为原截图。',
  'insets': [{'kind': 'frame', 'state': 'R3', 'bg': 'seat_orbit', 'crop': [0, 0, 1920, 760], 'scale': 0.42, 'title': 'R3 玩家 C 成功接管：现装“导航接管”通知，不再发结束通知'},
             {'kind': 'dl', 'state': 'N12', 'parts': ['page'], 'scale': 0.8, 'title': 'N12 恢复受阻：C 不可执行'},
             {'kind': 'dl', 'state': 'R2', 'over': {'tab': True}, 'parts': ['tab'], 'title': 'R2 Tab：结果与剩余损伤'},
             {'kind': 'dl', 'state': 'R4', 'parts': ['report'], 'title': 'R4 抵港报告：一行结果'}]},
 {'id': 'UI4P1-7-reload-events', 'state': 'R5', 'bg': 'seat_pause',
  'title': '读档恢复与事件：读档先进暂停菜单，遭遇 HUD 全部折叠；继续后从最后成功检查点恢复，事件按 epoch / sequence 去重，不补播发现、开火或结束通知',
  'bgNote': '原截图是现装暂停菜单（非量子段），方案在这一刻不画任何遭遇元素。',
  'insets': [{'kind': 'frame', 'state': 'A5', 'bg': 'seat_idle', 'fills': [(540, 12, 740, 76)],
              'over': {'view': 'seated', 'flight': {'mode': 'manual_idle', 'navRunning': False, 'canTravel': True}, 'watermark': {'E1': 1},
                       'enc': {'target': {'projectedCentre': {'x': 700, 'y': 300}}}},
              'place': ON_SEAT_SPRITE, 'crop': [0, 0, 1920, 760], 'scale': 0.42, 'title': '继续后：状态恢复，已记录的识别事件不重播'},
             {'kind': 'journal', 'entries': seq_entries('EV1'), 'scale': 0.9, 'title': 'EV1 日志：每个合法新事件各一条'},
             {'kind': 'lines', 'heading': '事件与表现门禁（fixtures/events 实测）', 'lines': seq_lines(), 'w': 760, 'title': 'EV2–EV7 去重、旧批次、缺参、hold'}]},
    ]


# ------------------------------------------------------------------ tables, bindings, fixtures
def write_csv(path, rows, cols):
    with open(path, 'w', encoding='utf-8-sig', newline='') as fh:
        wr = csv.writer(fh); wr.writerow(cols)
        for r in rows:
            wr.writerow([' '.join(map(str, r[c])) if isinstance(r.get(c), list) else '' if r.get(c) is None else r.get(c) for c in cols])


STATE_COLS = ['stateId', 'scope', 'name', 'view', 'p0Change', 'trigger', 'end', 'suppress', 'gate', 'hudThreat', 'hudTarget', 'hudComponents', 'hudIntent', 'cardNext',
              'alert', 'toast', 'routePage', 'tab', 'journal', 'world', 'keys', 'installed', 'candidate', 'missingInterface', 'fixture']
P0_CHANGE = {'C1': '只知一项组件，其余留空（E241-01）', 'C4': '战斗冷却默认不映射冷链（IF-30）', 'C6': '终端冻结双方（IF-32）', 'C7': '改为独立冷链由轮机员处理（crewEligible ≠ 维修中）',
             'R3': '语义变更：玩家 C 成功接管，不再自动继续（IF-33）', 'R5': '先进暂停菜单，按检查点水位不补播（IF-32 / IF-31）', 'S3': '改为脱离途中保存失败，按失败上下文重试（E241-02）',
             'S5': '未知时导航页不可执行（E241-01）', 'A6': '炮口 / 曳光只跟新 targetFired 事件（IF-35）', 'D4': '故障火花只跟新 targetDisabled 事件（IF-35）',
             'D2': '方向来自最后已知世界点按当前相机投影（IF-26）', 'D1': '同 D2'}


def ifs_of(s):
    e = s['enc']; out = set()
    if not e['available']:
        return ['WFEncounterUI 不可用']
    if e['snapshot']['active'] or e['result']['ended']:
        out |= {'IF-25', 'IF-31', 'IF-34'}
    if e['target']['screen'] is not None or e['target']['distanceText'] is not None:
        out.add('IF-26')
    if e['response']['intent'] is not None or e['response']['options'] is not None or e['response']['continuesWhenAway'] is not None:
        out.add('IF-27')
    if e['escape']['escapeState'] is not None:
        out.add('IF-28')
    if e['components'] is not None:
        out.add('IF-29')
    if e['repair'] is not None:
        out.add('IF-30')
    if e['holds'].get('holdReason') not in (None, 'none') or e['holds'].get('restoreOnLoad'):
        out.add('IF-32')
    if e['result']['ended']:
        out.add('IF-33')
    if any((e.get('fx') or {}).get(k) for k in ('targetFired', 'ownHit', 'targetDisabled')):
        out.add('IF-35')
    return sorted(out)


def state_rows():
    rows = []
    for st in M.SPEC['states']:
        s = M.state(st['id']); o = M.surfaces(s); d = dict(describe(s, o))
        inst = ['状态卡情况行', '按键条', '主仪表'] + (['警示'] if o['alert'] else []) + (['现装下一步'] if o['cardNext'] and o['cardNext'][0] in ('installed', 'hud.next.sit') else []) + \
               (['现装导航页主按钮'] if o['page'] else []) + (['现装冷链维修卡'] if o['tab'] and o['tab']['coldCard'] else []) + (['暂停菜单'] if s['paused'] else [])
        cand = [n for n, v in (('威胁条', o['strip']), ('目标框', o['target']), ('组件面板', o['compDock']), ('应对面板', o['intentDock']), ('导航页应对组', o['page'] and o['page']['group']),
                               ('Tab 遭遇卡', o['tab'] and o['tab']['rows']), ('结束通知', o['toast'] and '遭遇结束' in o['toast']['text']), ('日志条目', o['journal'])) if v]
        rows.append({'stateId': st['id'], 'scope': M.SPEC['scope'][st['scope']], 'name': st['name'], 'view': s['view'],
                     'p0Change': 'P1 新增' if st['id'][0] in 'NU' else P0_CHANGE.get(st['id'], '保留'), 'trigger': st['trigger'], 'end': st['end'], 'suppress': st['suppress'],
                     'gate': d['遭遇门禁'], 'hudThreat': d['威胁条'], 'hudTarget': d['目标框 / 箭头'], 'hudComponents': d['组件面板'], 'hudIntent': d['应对面板'], 'cardNext': d['状态卡下一步'],
                     'alert': d['警示'], 'toast': d['通知'], 'routePage': d['导航页'], 'tab': d['Tab 详情'], 'journal': d['日志'], 'world': d['世界表现'], 'keys': '现装不变（不加键）',
                     'installed': '、'.join(inst), 'candidate': '、'.join(cand) or '—', 'missingInterface': ' '.join(ifs_of(s)) or '—', 'fixture': 'fixtures/states/%s.json' % st['id']})
    return rows


OWN = [
 ('威胁状态与身份', 'HUD 威胁条（短句 + GP007 身份图标）', '目标框标签只用同一身份图标；Tab“身份”行', '通知', 'encounter.snapshot.threat / identity', 'IF-25', '候选'),
 ('目标名', 'HUD 威胁条（显示截断 8 字）', 'Tab 遭遇卡标题（原值）、日志', '目标框标签、距离牌', 'encounter.snapshot.targetName', 'IF-25', '候选'),
 ('目标方向 / 屏上位置', '目标框或屏外箭头（只驾驶视图）', '—', '步行、终端；跟踪或投影未知时', 'encounter.target.*', 'IF-26', '候选'),
 ('目标距离', '目标框标签 / 距离小牌', '—', '为空时不画；丢失写“—”', 'encounter.target.distanceText', 'IF-26', '候选'),
 ('跟踪质量', '目标框样式（清楚 / 弱化 / 丢失）', '威胁条（丢失时短句）', 'track = null 时不画框', 'encounter.snapshot.track, components.sensor', 'IF-25 / IF-29', '候选'),
 ('当前应对与进度', '底部应对面板（后端已接受且无 hold 才“执行中”）', 'Tab“应对”行（文字）', '状态卡、通知', 'encounter.response.intent, encounter.escape.*', 'IF-27 / IF-28', '候选'),
 ('应对命令', '导航页“应对”组（只点选，键位为空）', '—', 'HUD、步行视图', 'encounter.response.options / binding', 'IF-27', '候选'),
 ('不能执行的原因', '导航页按钮下一行（后端短原因）', 'Tab“原因”行', 'HUD 应对面板（只写“无法脱离”）', 'options.*.reasonText', 'IF-27', '候选'),
 ('暂缓（hold）', '应对面板“应对暂缓”（进度静止）', 'Tab 暂缓行（保存失败 / 只读 / 原因未知）', '暂停、模态、终端时整块不画', 'encounter.holds.holdReason', 'IF-32', '候选'),
 ('重试入口', '现装：导航页 C（导航保存失败）/ 船员页（轮机员）/ 暂停菜单（退出保存）', '导航页一行指向实际入口', '只读存档没有重试', 'encounter.holds.retryCommandId', 'IF-32', '现装入口 + 候选指向'),
 ('本船组件状态', '底部组件面板（已知异常才出现；未知留空）', 'Tab 受损行、日志（事件）', '主仪表', 'encounter.components.*', 'IF-29', '候选'),
 ('战斗受损的维修', 'IF-30 首版全部未映射：只写状态', '—', '冷链泵芯维修（名字相似不是同一系统）', 'encounter.repair.*', 'IF-30', '缺接口'),
 ('独立冷链维修', '现装 WFUI231 冷链卡与下一步', 'Tab 中位于遭遇卡之下（不被挤掉）', '遭遇元素不重复', 'WFUI231 / IF-16', '现装', '现装'),
 ('离席后谁在执行', 'Tab“离席后导航继续执行”（后端给出且无 hold）', '—', 'HUD', 'encounter.response.continuesWhenAway', 'IF-27', '候选'),
 ('结果', '威胁条（结束前）→ 新 ended 事件的结束通知（一次）→ 日志', 'Tab“结果”行、抵港报告一行', '不写“安全”；丢失不是结束', 'encounter.result.*', 'IF-33', '候选'),
 ('货物 / 合同影响', 'Tab“货物 / 合同”行', '抵港报告', '为空时不写', 'encounter.result.cargoImpactText / contractImpactText', 'IF-33', '缺接口'),
 ('恢复货运', '导航页“导航接管 · C”（现装，玩家操作）', '接管成功沿用现装“导航接管”通知与日志', '自动恢复航路', 'encounter.result.navResume', 'IF-33', '现装操作'),
 ('历史', '日志（J，现装历史带时间）← IF-31 事件载荷', '—', '从当前组件字典推事件', 'encounter.events.*', 'IF-31', '候选'),
 ('航行状态（谁在飞、去哪）', '状态卡情况行（现装）', '主仪表（现装）', '遭遇元素不重复', 'flight', '现装', '现装'),
 ('世界表现', 'GP007-P2 模型、GP008 炮口 / 曳光 / 命中 / 故障火花 / 尾焰（只跟新事件，hold 冻结）', '—', 'HUD', 'encounter.fx.*', 'IF-35', '候选（Enabled 默认 false）'),
]
OWN_COLS = ['item', 'owner', 'alsoShown', 'notShown', 'fields', 'interface', 'status']


COPY_COLS = ['id', 'status', 'p0Status', 'replacedBy', 'surface', 'scene', 'new', 'fields', 'key', 'source', 'interface', 'maxChars', 'note']


def copy_rows():
    rows = [dict(r, key='null') for r in M.COPYD['rows']]
    rows += [{'id': r['id'], 'status': 'installed', 'surface': '现装', 'scene': r['scene'], 'new': r['text'], 'fields': [], 'key': '', 'source': r['codeSource'],
              'interface': [], 'maxChars': '', 'note': r['use']} for r in M.COPYD['installed']]
    return rows


ELEMENTS = [
 ('encounter.threat_strip', ['encounter.snapshot.active', 'encounter.snapshot.threat', 'encounter.snapshot.identity', 'encounter.snapshot.targetName', 'encounter.presentation.hudVisible'],
  'live and threat != none (null -> 情况未明); hidden while paused / modal', 'GP009 threat_strip'),
 ('encounter.target_frame / target_tag', ['encounter.snapshot.track', 'encounter.target.screen', 'encounter.target.projectedCentre', 'encounter.target.projectedSize', 'encounter.target.distanceText', 'encounter.components.sensor'],
  'pilot views, not terminal, threat known and not none / escaped, track known, finite projection', 'GP009 target_frame / target_tag'),
 ('encounter.offscreen_arrow / distance_pill', ['encounter.target.screen', 'encounter.target.behind', 'encounter.target.projectedCentre', 'encounter.target.distanceText'], 'as the frame, when it does not fit the field', 'GP009 offscreen_arrow / distance_pill'),
 ('encounter.component_dock', ['encounter.components.propulsion', 'encounter.components.sensor', 'encounter.components.power', 'encounter.components.cooling', 'encounter.components.weapon', 'encounter.result.ended'],
  'any KNOWN abnormal component; unknown = empty slot; stays after the end while damage remains; not terminal', 'GP009 component_status'),
 ('encounter.intent_dock', ['encounter.response.intent', 'encounter.escape.escapeState', 'encounter.escape.escapeProgress', 'encounter.holds.holdReason'],
  'threat hostile / threatening / lost; executing only when accepted and holdReason = none; hold -> 应对暂缓 + still progress', 'GP009 escape_status + enc_intent_defend icon'),
 ('route_page.response_group', ['encounter.response.options', 'encounter.response.intent', 'encounter.response.binding', 'encounter.holds.holdReason'],
  'pilot views, threat known and engaged, holdReason = none, option available != null; click only, keys null', 'installed route page'),
 ('route_page.primary', ['flight.navRunning', 'flight.canTravel', 'save.*', 'encounter.snapshot.threat', 'encounter.result.navResume', 'encounter.holds.retryCommandId'],
  'installed travel / retry; not executable while the encounter is unknown, blocked or awaiting an unknown resume state', 'installed route page'),
 ('tab.encounter_card', ['encounter.snapshot.*', 'encounter.response.*', 'encounter.holds.holdReason', 'encounter.components.*', 'encounter.repair.*', 'encounter.result.*'],
  'Tab open, not terminal, active or ended; above the independent WFUI231 card', 'installed detail panel'),
 ('journal.entries / hud.toast', ['encounter.events.id', 'encounter.events.kind', 'encounter.events.args', 'encounter.events.time'],
  'new event ids only (watermark per epoch); malformed skipped with a diagnostic; ended -> one notice', 'installed MessageHistory / Notification'),
 ('world.gp008_cues', ['encounter.fx.targetFired', 'encounter.fx.ownHit', 'encounter.fx.targetDisabled', 'encounter.holds.holdReason'], 'new fx event ids only; none while held; no replay', 'GP008 (Enabled = false)'),
]
INSTALLED_BINDINGS = [
 ('view', 'WayfarerClientHUD.cpp#const bool Cockpit=G.Seated&&!G.External;'), ('paused', 'WayfarerClientHUD.cpp#Visibility(G.Paused?EVisibility::Collapsed:EVisibility::SelfHitTestInvisible)'),
 ('terminal', 'WayfarerClientHUD.cpp#if(!G.Paused&&WFView::IsScreen(Panel))'), ('tab', 'WayfarerClientHUD.cpp#SNew(SBox).WidthOverride(480).MaxDesiredHeight(650)'),
 ('save.flight', 'WayfarerClientHUD.cpp#G.Flight.SaveFailed'), ('save.engineer', 'WayfarerClientHUD.cpp#if(G.EngineerSaveFailed)Cmd(Body,WFUI226::Copy(TEXT("page.crew.retry")),TEXT("crew:retry")'),
 ('save.exit', 'WayfarerClientHUD.cpp#if(G.ExitSaveFailed)Line(Body,WFUI225::Copy(TEXT("hud.alert.exit_save_failed")));'), ('save.readOnly', 'WayfarerClientHUD.cpp#G.Session.ReadOnly'),
 ('alert', 'WayfarerClientHUD.cpp#UI.Alert=RepairUI.Alert;'), ('toast', 'WayfarerClientHUD.cpp#FString ToastText()const'), ('flight', 'WayfarerClientHUD.cpp#FlightUI=WFFlightGuidance::Read(G);'),
 ('coldChain', 'WayfarerClientHUD.cpp#RepairUI=WFUI231::Read(G);')]
COMMANDS = [('encounter:escape', None, 'route page 应对 group (planned)'), ('encounter:defend', None, 'route page 应对 group (planned)'),
            ('travel', 'WayfarerClientHUD.cpp#Cmd(Body,UI.TravelCaption+TEXT(" · C"),TEXT("travel")', 'installed: takeover after the end; retry of a flight save failure'),
            ('stop', 'WayfarerClientHUD.cpp#Cmd(Body,TEXT("制动 · X"),TEXT("stop")', 'installed X; future backend cancels a running intent here (IF-27 cancel)'),
            ('crew:retry', 'WayfarerClientHUD.cpp#TEXT("crew:retry")', 'installed engineer save-failure retry (crew page)'),
            ('quit', 'WayfarerClientHUD.cpp#Cmd(Body,TEXT("保存并退出"),TEXT("quit"));', 'installed exit-save retry (pause menu)')]


def bindings(root):
    c = json.load(open(os.path.join(root, CONTRACT), encoding='utf-8'))
    fields = []
    for itf in c['interfaces']:
        for k, t in list(itf['fields'].items()) + list(itf.get('additionalFields', {}).items()):
            path = itf['bindingPrefix'] + '.' + k
            fields.append({'path': path, 'interface': itf['id'], 'type': t, 'added': k in itf.get('additionalFields', {}), 'planned': True, 'installedSource': None,
                           'nullMeans': 'unknown - hidden / not executable / not normal (common.availability)', 'refresh': itf['refresh'], 'rules': itf['rules'],
                           'consumers': [e for e, binds, _, _ in ELEMENTS if any(b == path or (b.endswith('.*') and path.startswith(b[:-2])) for b in binds)]})
    return {'id': 'ART-UI-04-P1 bindings', 'contract': CONTRACT, 'contractSha256': sha(os.path.join(root, CONTRACT)), 'plannedApi': c['common']['plannedApi'],
            'runtimeBoundary': {'review': RUNTIME242, 'files': {p: sha(os.path.join(root, p)) for p in BOUNDARY},
                                'note': 'MAIN242: WFEncounterUI::Read(FSource, FContext) is a read-only nullable boundary; the live Read(Game) returns unavailable until an '
                                        'authoritative encounter backend exists, so every installedSource stays null (MAIN242). FSnapshot.Held / AllowEvents / AllowFX / '
                                        'SuppressOrdinaryFlight / TargetVisible / IntentVisible match this model\'s hold, event, fx, unknown-state and visibility gates; '
                                        'FCursor consumes held events without catch-up (EV7).'},
            'note': 'Every encounter field is planned (no live source yet); installedSource = null. The fixture schema groups fields by these binding prefixes.',
            'fields': fields, 'installed': [{'path': p, 'installedSource': n, 'planned': False} for p, n in INSTALLED_BINDINGS],
            'elements': [{'element': e, 'binds': b, 'shownWhen': w, 'asset': a} for e, b, w, a in ELEMENTS],
            'commands': [{'id': i, 'key': None if i.startswith('encounter:') else ('C' if i == 'travel' else 'X' if i == 'stop' else None), 'installedSource': n, 'planned': n is None, 'use': u}
                         for i, n, u in COMMANDS],
            'binding': {'mode': 'navigation_page', 'commands': {'escape': 'encounter:escape', 'defend': 'encounter:defend'}, 'keys': None}}


def resolve(root, n):
    f, lit = n.split('#', 1)
    p = os.path.join(root, RTDIR + f)
    return os.path.isfile(p) and lit in open(p, encoding='utf-8', errors='replace').read()


ROLE = [
 ('/icons/48/tgt_', 'GP007 身份图标 48 px：威胁条、目标框标签、距离小牌', '复用'), ('/icons/48/dmg_', 'GP007 组件图标 48 px：组件面板', '复用'),
 ('/icons/', 'GP007 图标其他尺寸 / 未用变体', '参考，不用'), ('textures/T_GP009_', 'GP009 纹理：威胁条、目标框、箭头、小牌、面板、斜纹', '复用'),
 ('source/svg/T_GP009_', 'GP009 纹理的矢量源', '参考'), ('layout.json', 'GP009 布局：本包改动以它为基线', '复用为基线'),
 ('source/gp009_spec.json', 'GP009 设计源：状态映射与短句', '复用（短句加稳定 ID）'), ('source/gp009_place.py', 'GP009 放置规则', '复用（规则不变）'),
 ('textures/standard/T_GP008_', 'GP008 标准档特效序列', '复用（世界表现，只跟新事件）'), ('textures/low/T_GP008_', 'GP008 低档特效序列', '复用（同上）'),
 ('effects.json', 'GP008 运行时接口（Enabled 默认 false）', '复用'), ('fbx/SM_GP008_ThrustCone', 'GP008 尾焰锥面', '复用'),
 ('fbx/SM_GP007_', 'GP007 拦截艇分件 FBX', '复用（目标模型）'), ('textures/T_GP007_', 'GP007-P2 贴图', '复用（目标模型）'),
 ('previews/GP007-P2-distance-lods.png', 'GP007-P2 预览：拼板里目标的样子', '拼板参考'), ('assembly.json', 'GP007-P1 装配：挂点与机构', '参考（特效挂点，MAIN221 轴向）'),
 ('markers.json', 'GP007-P1 挂点', '参考（特效挂点）'), ('data/icon-composite-r3.json', 'GP007 图标索引', '复用（索引）')]


def classify(rel):
    for needle, role, status in ROLE:
        if needle in rel:
            return role, status
    return '冻结包附属文件（说明、报告、源、清单）', '列出，不用'


def reuse_table(root):
    rows, pk = [], {}
    used = set(M.IDENTITY_ICON.values()) | {'dmg_%s_%s' % (c, v) for c in M.COMPONENTS for v in CTINT}
    idx = json.load(open(os.path.join(root, PKG['GP007 concept r3'], 'data', 'icon-composite-r3.json'), encoding='utf-8'))
    layer_of = {'r1': 'GP007 concept r1', 'r2': 'GP007 concept r2', 'r3': 'GP007 concept r3'}
    for name, rel in PKG.items():
        d = os.path.join(root, rel); sums = os.path.join(d, 'SHA256SUMS.txt')
        lines = [l for l in open(sums, encoding='utf-8-sig').read().splitlines() if l.strip()]
        pk[name] = {'path': rel, 'sha256sums': sha(sums), 'entries': len(lines)}
        for l in lines:
            h, f = l.split(None, 1); f = f.strip().lstrip('*').replace('\\', '/')
            if name.startswith('GP007 concept'):
                stem = os.path.splitext(os.path.basename(f))[0]; ent = idx['files'].get('icons/48/%s.png' % stem)
                if not (f.startswith('icons/48/') and stem in used and ent and layer_of[ent['layer']] == name) and f != 'data/icon-composite-r3.json':
                    continue
            p = os.path.join(d, f); role, status = classify('/' + f)
            if name == 'GP007-P1 staging-p1' and f.startswith('fbx/'):
                role, status = 'GP007-P1 灰模分件（外观以 P2 为准）', '参考'
            rows.append({'package': name, 'path': rel + '/' + f, 'sha256': h, 'bytes': os.path.getsize(p) if os.path.isfile(p) else None,
                         'shaVerified': os.path.isfile(p) and sha(p) == h, 'role': role, 'status': status})
    extra = []
    for n in ('accent_bar', 'bar_bg', 'bar_fill'):
        rel = V132 + 'assets/brushes/%s.png' % n
        extra.append({'package': 'freight-art-v132 staging', 'path': rel, 'sha256': sha(os.path.join(root, rel)), 'role': '现装 HUD 笔刷（GP009 已用）', 'status': '复用'})
    for n in U.HUD_ICONS:
        rel = V132 + 'assets/icons/48/%s.png' % n
        if os.path.isfile(os.path.join(root, rel)):
            extra.append({'package': 'freight-art-v132 staging', 'path': rel, 'sha256': sha(os.path.join(root, rel)), 'role': '现装 HUD 图标', 'status': '复用'})
    return rows, extra, pk


def rect_sets(r):
    return {'slate': [round(v, 1) for v in r], 'px1080': [round(v) for v in r], 'px720': [round(v * 2 / 3, 1) for v in r],
            'normalized': [round(r[0] / 1920, 4), round(r[1] / 1080, 4), round(r[2] / 1920, 4), round(r[3] / 1080, 4)]}


FONT_ITEMS = [('threat_strip.phrase', 17, 'primary'), ('threat_strip.name', 17, 'primary'), ('intent_dock.label', 17, 'primary'), ('target_tag.distance', 14, 'support'),
              ('distance_pill.distance', 14, 'support'), ('page_group.button', 17, 'primary'), ('page_group.header', 14, 'caption'), ('page_group.reason', 14, 'support'),
              ('page.reason', 14, 'support'), ('tab_card.title', 20, 'primary'), ('tab_card.row', 16, 'primary'), ('alert / toast (installed, measured)', 17, 'primary'),
              ('GP009 target_tag.name（不显示）', 15, 'retired'), ('GP009 distance（改 14）', 13, 'retired')]


def font_table():
    fl = M.L['font720Floor']; out = []
    for name, pt, cls in FONT_ITEMS:
        px = pt * 4 / 3 * 2 / 3
        floor = fl['primaryPx'] if cls == 'primary' else fl['supportPx'] if cls in ('support', 'caption') else None
        out.append({'element': name, 'pt': pt, 'px720': round(px, 2), 'class': cls, 'floorPx': floor, 'ok': None if floor is None else px >= floor - 1e-9})
    return out


def layout_json():
    V = [('external', 'A5'), ('seated', 'B3'), ('walking', 'C4'), ('terminal', 'C6'), ('seated-long', 'N10'), ('seated-hold', 'S3')]
    views = {}
    for v, sid in V:
        for tabo in (False, True):
            over = {'tab': tabo}
            if v == 'seated-hold':
                over.update(view='seated', alert='保存失败 · 已停在最后确认位置')
            s = M.state(sid, **over)
            views['%s%s' % (v, '+tab' if tabo else '')] = {k: rect_sets(r) for k, r in M.layout(s).items() if isinstance(r, list)}
    prot = {k: dict(rect_sets(v['rect']), source=v['source'], views=v.get('views', ['external', 'seated', 'walking', 'terminal']), measured=v.get('measured'))
            for k, v in M.INST.items() if 'rect' in v}
    heights = {t: {'alertH': round(M.alert_h(t), 1), 'toastH': round(M.toast_h(t), 1), 'alertLines': M.text_lines(t, M.L['measure']['alertTextWidth'], 17),
                   'toastLines': M.text_lines(t, M.L['measure']['toastTextWidth'], 17)}
               for t in ('保存失败 · 航行已暂停', '保存失败 · 已停在最后确认位置，可在导航页重试保存', '已切回手动 · C 接管 · 继续前往远望站并检查冷链', '遭遇结束 · 结果未确认')}
    deltas = [
     {'item': '顶部排列', 'p0': '威胁条 32 → 警示 92 → 座舱通知 92 / 152（定高）', 'p1': '同序；警示与通知按实测行高（两行约 %d），座舱通知 = 警示下沿 + 12' % round(M.alert_h('保存失败 · 已停在最后确认位置，可在导航页重试保存')),
      'why': 'MAIN241 layoutDecision.top'},
     {'item': '目标标签', 'p0': '固定放框下', 'p1': '框下放不下放框上，仍放不下就不画；框放不进可用区改箭头', 'why': 'layoutDecision.targetField'},
     {'item': '组件面板', 'p0': '缺项补 normal', 'p1': '缺项留空槽（暗淡空框，不画图标）；结束后仍有损伤时继续显示', 'why': 'E241-01 / IF-29 / IF-33'},
     {'item': '应对面板', 'p0': '保存失败时仍可能“自卫中”', 'p1': 'hold 时“应对暂缓”+ 静止进度；自卫中用新图标', 'why': 'E241-02 / IF-32 / newGraphics'},
     {'item': 'Tab', 'p0': '遭遇卡 + 映射维修卡', 'p1': '遭遇卡在上，独立现装冷链卡在下，各自实测高度，不吞', 'why': 'IF-30 coexistence / layoutDecision.tab'}]
    return {'id': 'ART-UI-04-P1 layout', 'units': 'Slate units on a 1920 x 1080 reference; px720 = Slate x 2/3; normalized = / (1920, 1080)',
            'candidateOnly': True, 'prototypeOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False,
            'baseline': ['ART-GP-009-encounter-hud-v1/staging-p1/layout.json (frozen)', 'ART-UI-04-encounter-guidance-proposal/staging-p0/layout.json (frozen, accepted as P1 base)'],
            'viewGate': 'CPU rectangles only; real Slate fonts, glow, dynamic targets, 720p and the cockpit visible band need in-game Shipping checks after implementation',
            'resolutions': [[1920, 1080], [1280, 720]], 'seat': M.L['seat'], 'measure': M.L['measure'], 'measuredHeights': heights, 'installedProtected': prot,
            'proposal': M.L['proposal'], 'p1Deltas': deltas, 'fonts720': font_table(), 'views': views,
            'icons': {'enc_intent_defend': {'paths': ['textures/icons/64/enc_intent_defend.png', 'textures/icons/48/enc_intent_defend.png'], 'svg': 'source/svg/icons/enc_intent_defend.svg',
                                            'use': 'intent_dock icon rect [14,14,42,42] while defend is accepted and holdReason = none', 'tint': 'accent.teal'}}}


FLOW = [('发现 · 识别', ['A1', 'A2', 'A3', 'A4', 'A5', 'N1', 'N11'], 40, 110), ('受到威胁', ['A6', 'A7', 'A8'], 330, 110), ('应对选择 · 执行', ['B1', 'B2', 'B3', 'B4', 'B5', 'B6'], 600, 110),
        ('受损 · 冷链共存', ['C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'N2', 'N9'], 600, 420), ('丢失 / 撤离 / 失能', ['D1', 'D2', 'D3', 'D4'], 900, 110),
        ('已脱离', ['R1'], 900, 420), ('结束 · 结果', ['D5', 'R2', 'N8', 'N12', 'N13'], 1190, 110), ('玩家 C 接回 · 抵港', ['R3', 'R4'], 1190, 420),
        ('门禁 hold', ['S1', 'S2', 'S3', 'N3', 'N4', 'N5', 'N6', 'N7', 'C6', 'S6'], 1460, 110), ('读档 · 其他', ['R5', 'S4', 'S5', 'N10', 'A0', 'U0'], 1460, 470)]
EDGES = [(0, 1), (1, 2), (2, 3), (3, 2), (2, 4), (2, 5), (4, 6), (5, 6), (6, 7)]


def flow_dl(C):
    dl = [D.rect(0, 0, 1760, 860, fill='#0D1418')]
    dl.append(D.text(40, 44, 'ART-UI-04-P1 首次自卫遭遇 · 状态流程（MAIN241；触发全部来自 IF-25..IF-35，运行时尚未实现）', 22 * FONT * 0.9, C.c('text.primary'), 'medium'))
    names = {x['id']: x['name'] for x in M.SPEC['states']}; box = {}
    for i, (t, ids, x, y) in enumerate(FLOW):
        h = 44 + 24 * len(ids)
        dl.append(D.rect(x, y, x + 270, y + h, fill=C.c('bg.panel'), stroke=C.c('state.warn') if t.startswith('门禁') else C.c('accent.teal') if i < 3 else C.c('stroke'), width=1.5, cut=6))
        dl.append(D.text(x + 14, y + 22, t, 17 * FONT * 0.9, C.c('text.primary'), 'medium'))
        for j, sid in enumerate(ids):
            dl.append(D.text(x + 14, y + 48 + 24 * j, ('%s %s' % (sid, names[sid]))[:18], 12.5 * FONT * 0.9, C.c('text.secondary'), 'regular'))
        box[i] = (x, y, x + 270, y + h)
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
    dl.append(D.rect(40, 770, 1720, 840, fill=C.c('bg.panel'), stroke=C.c('state.warn'), width=1.5, cut=6))
    dl.append(D.text(60, 792, '一个 hold 管住 HUD、命令和世界表现：暂停 / 模态 / 终端冻结双方；保存失败与只读停止推进，只给实际失败上下文的重试；未知字段保持未知',
                     14 * FONT * 0.9, C.c('text.primary'), 'regular'))
    dl.append(D.text(60, 822, '事件按 epoch / sequence 去重，读档 / 切视图 / 恢复不重播；结束后由玩家按现装 C 接管，不自动恢复航路', 14 * FONT * 0.9, C.c('text.secondary'), 'regular'))
    return dl


def flow_spec():
    return {'id': 'ART-UI-04-P1 flow', 'scope': M.SPEC['scope'], 'main241Coverage': M.SPEC['main241Coverage'],
            'coverage': {k: [x['id'] for x in M.SPEC['states'] if x['scope'] == k] for k in M.SPEC['scope']},
            'groups': [{'title': t, 'states': ids} for t, ids, _, _ in FLOW], 'edges': [[FLOW[a][0], FLOW[b][0]] for a, b in EDGES],
            'states': [dict(x, interfaces=ifs_of(M.state(x['id']))) for x in M.SPEC['states']], 'eventSequences': [q['id'] for q in M.SPEC['eventSequences']],
            'retired': {'R3 自动继续': '退役（MAIN241 IF-33）：R3 改为玩家 C 成功接管'},
            'notCovered': ['出发情报、交涉、求援（总体策划阶段 4；不在本契约范围）', '多个目标', '音效', '真实存档事务与命令实现（Codex）']}


def counterexamples(root):
    """Codex's six MAIN241 counterexamples: original input, the P0 model's old output, the P1 adapted input and output."""
    rv = json.load(open(os.path.join(root, REVIEW), encoding='utf-8'))
    spec = importlib.util.spec_from_file_location('enc_model_p0', os.path.join(root, P0, 'source', 'enc_model.py'))
    P0M = importlib.util.module_from_spec(spec); spec.loader.exec_module(P0M)
    out = []
    for f in rv['findings']:
        try:
            o0 = P0M.surfaces(f['input'])
            old = {'compDock': o0['compDock'], 'target': o0['target'], 'page': o0['page'], 'intentDock': o0['intentDock'], 'world': o0['world'], 'journal': o0['journal']}
        except Exception as ex:
            old = {'exception': type(ex).__name__}
        s = M.from_p0(f['input']); o = M.surfaces(s)
        out.append({'name': f['name'], 'issue': f['issue'], 'source': {'path': REVIEW, 'sha256': sha(os.path.join(root, REVIEW))}, 'required': f['required'],
                    'codexObserved': f['observed'], 'inputP0': f['input'], 'p0Output': old, 'inputP1': s,
                    'p1Output': {k: o[k] for k in ('compDock', 'target', 'page', 'intentDock', 'cardNext', 'world', 'journal', 'diagnostics', 'hold')}})
    return out


# ------------------------------------------------------------------ icon sheet
def icon_sheet(C, root, out, icons_dir):
    W, H = 1920, 900
    img = Image.new('RGB', (W, H), (13, 20, 24)); dr = ImageDraw.Draw(img)
    dr.text((32, 24), 'ART-UI-04-P1 新图标 enc_intent_defend · 辅助自卫意图（已被后端接受的自卫应对）', font=D.font('medium', 26), fill=(232, 239, 236))
    dr.text((32, 64), '盾牌轮廓 + 左半实心；单色可着色、直通 alpha、外圈 2 px 全透明；不是武器 / 炮塔，不暗示锁定、开火或命中确认。SVG 是源，PNG 由 SVG 栅格化。',
            font=D.font('regular', 18), fill=(169, 188, 186))
    x = 32
    for n in (64, 48):
        im = Image.open(os.path.join(icons_dir, str(n), 'enc_intent_defend.png'))
        big = im.resize((n * 4, n * 4), Image.NEAREST)
        chk = Image.new('RGB', big.size, (90, 90, 90)); cd = ImageDraw.Draw(chk)
        for yy in range(0, big.height, 16):
            for xx in range(0, big.width, 16):
                if (xx // 16 + yy // 16) % 2:
                    cd.rectangle([xx, yy, xx + 15, yy + 15], fill=(140, 140, 140))
        chk.paste(big, (0, 0), big); img.paste(chk, (x, 120))
        a = np.asarray(im)[..., 3]
        dr.text((x, 120 + n * 4 + 8), '%d px · alpha 外圈 2 px 最大 %d · 全部 RGB = 255' % (n, max(a[:2].max(), a[-2:].max(), a[:, :2].max(), a[:, -2:].max())), font=D.font('regular', 16), fill=(169, 188, 186))
        x += n * 4 + 60
    bgs = [((19, 34, 42), '面板'), ((230, 230, 225), '亮'), ((128, 128, 128), '灰'), ((0, 0, 0), '暗')]
    tints = [('accent.teal', '执行中'), ('text.disabled', '—'), ('text.primary', '白')]
    y = 120; x0 = 760
    for i, (bg, nm) in enumerate(bgs):
        for j, (tk, tn) in enumerate(tints):
            bx, by = x0 + j * 120, y + i * 100
            dr.rectangle([bx, by, bx + 100, by + 80], fill=bg)
            for n, off in ((48, 8), (32, 64)):
                im = Image.open(os.path.join(icons_dir, '48', 'enc_intent_defend.png')).resize((n, n), Image.LANCZOS)
                t = np.asarray(im).astype(np.float32); t[..., :3] *= np.array(D.rgb(C.c(tk)), np.float32) / 255
                ti = Image.fromarray(np.clip(t, 0, 255).astype(np.uint8), 'RGBA'); img.paste(ti, (bx + off - (8 if n == 48 else 0), by + (16 if n == 48 else 24)), ti)
        dr.text((x0 - 40, y + i * 100 + 30), nm, font=D.font('regular', 16), fill=(169, 188, 186))
    dr.text((x0, y + 410), '着色：teal / disabled / primary；尺寸 48 与 32（应对面板实际 28 Slate）。HUD 里图标总画在暗色底板上，亮底一行只作对比。', font=D.font('regular', 16), fill=(169, 188, 186))
    # comparison with the meanings it must not be confused with
    cmp_ = ['dmg_weapon_normal', 'dmg_weapon_failed', 'tgt_hostile_armed', 'tgt_neutral', 'route', 'progress', 'error', 'pause']
    dr.text((32, 560), '同处出现的图标对照（不同形，IoU 见 reports/icon-check.json）', font=D.font('medium', 20), fill=(232, 239, 236))
    x = 32
    for k in ['enc_intent_defend'] + cmp_:
        p = C.icons[k]; im = Image.open(p).convert('RGBA').resize((96, 96), Image.LANCZOS)
        t = np.asarray(im).astype(np.float32); t[..., :3] *= np.array(D.rgb(C.c('accent.teal' if k == 'enc_intent_defend' else 'text.primary')), np.float32) / 255
        ti = Image.fromarray(np.clip(t, 0, 255).astype(np.uint8), 'RGBA')
        dr.rectangle([x, 600, x + 120, 720], fill=(19, 34, 42)); img.paste(ti, (x + 12, 612), ti)
        dr.text((x, 728), k[:18], font=D.font('regular', 14), fill=(169, 188, 186)); x += 140
    dr.text((32, 800), CAPTION + '　图标总览：标准尺寸、alpha 边界、着色与对照', font=D.font('medium', 20), fill=(232, 239, 236))
    img.save(os.path.join(out, 'previews', 'UI4P1-icon-intent-defend.png'), optimize=True)


# ------------------------------------------------------------------ main
def main(src, out, root):
    for d in ('previews', 'reports', 'copy', 'flow', 'fixtures/states', 'fixtures/expected', 'fixtures/counter', 'fixtures/events', 'source/svg/icons', 'textures/icons'):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    for f in os.listdir(src):
        if f.endswith(('.py', '.json')):
            open(os.path.join(out, 'source', f), 'wb').write(open(os.path.join(src, f), 'rb').read())
    if os.path.isfile(os.path.join(src, 'README.md')):
        open(os.path.join(out, 'README.md'), 'wb').write(open(os.path.join(src, 'README.md'), 'rb').read())
    # the one new graphic: SVG source -> PNG 64 / 48
    IC.main(os.path.join(out, 'prep', 'icon'))
    for n in IC.SIZES:
        os.makedirs(os.path.join(out, 'textures', 'icons', str(n)), exist_ok=True)
        open(os.path.join(out, 'textures', 'icons', str(n), IC.NAME + '.png'), 'wb').write(open(os.path.join(out, 'prep', 'icon', 'icons', str(n), IC.NAME + '.png'), 'rb').read())
    open(os.path.join(out, 'source', 'svg', 'icons', IC.NAME + '.svg'), 'wb').write(open(os.path.join(out, 'prep', 'icon', 'svg', IC.NAME + '.svg'), 'rb').read())
    spec_ui, icons, reused_ui, idx = U.load(src, root)
    icons['enc_intent_defend'] = os.path.join(out, 'textures', 'icons', '48', IC.NAME + '.png')
    C = S.Ctx(spec_ui['tokens'], icons)
    A = assets(root, out)
    # tables
    write_csv(os.path.join(out, 'state-table.csv'), state_rows(), STATE_COLS)
    write_csv(os.path.join(out, 'ownership.csv'), [dict(zip(OWN_COLS, r)) for r in OWN], OWN_COLS)
    write_csv(os.path.join(out, 'copy-table.csv'), copy_rows(), COPY_COLS)
    json.dump({'id': 'ART-UI-04-P1 copy table', 'rows': M.COPYD['rows'], 'installed': M.COPYD['installed']}, open(os.path.join(out, 'copy', 'copy-table-enc-p1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(bindings(root), open(os.path.join(out, 'bindings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'id': 'ART-UI-04-P1 contract reference',
               'contract': {'path': CONTRACT, 'sha256': sha(os.path.join(root, CONTRACT))}, 'originalContract': {'path': CONTRACT0, 'sha256': sha(os.path.join(root, CONTRACT0))},
               'p0Package': {'path': P0, 'sha256sums': sha(os.path.join(root, P0, 'SHA256SUMS.txt')), 'pinned': P0_SUMS, 'files': 148, 'frozen': True},
               'request': {'path': REQUEST, 'sha256': sha(os.path.join(root, REQUEST)), 'section': 'MAIN241：UI-04 P0可作正式包起点；三组小修后立即制作完整P1（2026-10-30）'},
               'review': {'path': REVIEW, 'sha256': sha(os.path.join(root, REVIEW))}, 'authorCheck': {'path': AUTHOR_CHECK, 'sha256': sha(os.path.join(root, AUTHOR_CHECK))},
               'main242': {'review': {'path': RUNTIME242, 'sha256': sha(os.path.join(root, RUNTIME242))}, 'boundary': {p: sha(os.path.join(root, p)) for p in BOUNDARY},
                           'note': 'MAIN242 keeps MAIN241 and its SHA; no new author blocker; installedSource stays null (live encounter data unavailable).'},
               'corrections': {'E241-01': 'enc_model.py comp_dock / target / page / card_next; check counterexamples + rules E4', 'E241-02': 'enc_model.py hold / intent_dock / page / world / consume; rules E5',
                               'E241-03': 'enc_model.py consume / entry / journal / toast; fixtures/events; check eventSequences'}},
              open(os.path.join(out, 'contract-reference.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    rows, extra, pk = reuse_table(root)
    write_csv(os.path.join(out, 'reuse-table.csv'), rows + extra, ['package', 'path', 'sha256', 'bytes', 'shaVerified', 'role', 'status'])
    shots = sorted(set(CAP.values()))
    json.dump({'note': 'GP007 / GP008 / GP009 per path and SHA-256 (from each frozen package SHA256SUMS.txt, re-hashed now); GP007 concept packages list only the icons GP009 '
                       'resolved through the r3 index. Nothing is redrawn or copied; the only new graphic is enc_intent_defend.',
               'packages': pk, 'assets': rows, 'installedHud': extra, 'screenshots': [{'path': p, 'sha256': sha(os.path.join(root, p))} for p in shots],
               'gp007Index': idx['gp007Index'], 'p0Source': {'from': P0 + '/source', 'files': {f: sha(os.path.join(root, P0, 'source', f)) for f in sorted(os.listdir(os.path.join(root, P0, 'source'))) if f.endswith(('.py', '.json'))}}},
              open(os.path.join(out, 'reused-assets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(layout_json(), open(os.path.join(out, 'layout.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(flow_spec(), open(os.path.join(out, 'flow', 'enc_flow.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    fdl = flow_dl(C)
    open(os.path.join(out, 'flow', 'flow-diagram.svg'), 'w', encoding='utf-8').write(D.to_svg(fdl, 1760, 860, 'ART-UI-04-P1 flow'))
    D.render(fdl, 1760, 860, 1.0).convert('RGB').save(os.path.join(out, 'flow', 'flow-diagram.png'), optimize=True)
    # fixtures: states / expected (same input across every surface), counterexamples, event sequences
    for st in M.SPEC['states']:
        s = M.state(st['id'])
        json.dump(s, open(os.path.join(out, 'fixtures', 'states', st['id'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        json.dump({'surfaces': M.surfaces(s), 'layout': M.layout(s)}, open(os.path.join(out, 'fixtures', 'expected', st['id'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=list)
    for cx in counterexamples(root):
        json.dump(cx, open(os.path.join(out, 'fixtures', 'counter', cx['name'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    for q in M.SPEC['eventSequences']:
        json.dump(dict(q, actual=M.run_sequence(q)), open(os.path.join(out, 'fixtures', 'events', q['id'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # boards
    log = []
    for b in boards():
        board(C, A, root, out, b, log)
        print('board', b['id'], flush=True)
    icon_sheet(C, root, out, os.path.join(out, 'textures', 'icons'))
    json.dump({'note': CAPTION, 'sheets': log, 'iconSheet': 'UI4P1-icon-intent-defend.png'}, open(os.path.join(out, 'reports', 'sheets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ENC_P1_BUILD_OK', len(log), flush=True)


P1 = GA + 'ART-UI-04-encounter-guidance-v1/staging-p1'
REVIEW244 = 'Starship-Unreal-Lab/Automation/Evidence/EncounterUI244-20261030/independent-review.json'
FIX_FILES = ('README.md', 'manifest.json', 'FILELIST.txt', 'SHA256SUMS.txt', 'state-table.csv', 'contract-reference.json')


def fix_owned(f):
    """staging-p1 paths the fix package carries itself (regenerated or replaced); every other staging-p1 file is reused by SHA."""
    return f.startswith(('fixtures/', 'reports/check', 'reports/logs/')) or f in FIX_FILES or re.fullmatch(r'source/[^/]+', f) is not None


def p1_model(root):
    spec = importlib.util.spec_from_file_location('enc_model_p1', os.path.join(root, P1, 'source', 'enc_model.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def run_finding(Mx, c):
    """One MAIN244 finding on a model: the call the review made (consume / holds + page / place_target)."""
    n, inp = c['name'], json.loads(json.dumps(c['input']))
    if n.startswith('zero projected'):
        return Mx.place_target(c['placementInput']['target'], c['placementInput']['field'])
    if n.startswith('failure retry'):
        inp['enc']['holds'] = {k: None for k in inp['enc']['holds']}
        s = Mx.finish(inp)
        return {'holds': s['enc']['holds'], 'page': Mx.page(s)}
    return Mx.consume(inp)


def counterexamples244(root):
    rv = json.load(open(os.path.join(root, REVIEW244), encoding='utf-8'))
    P1M = p1_model(root); out = []
    for c in rv['checks']:
        if c['passed']:
            continue
        try:
            old = run_finding(P1M, c)
        except Exception as ex:
            old = {'exception': type(ex).__name__}
        new = run_finding(M, c)
        out.append({'name': c['name'], 'source': {'path': REVIEW244, 'sha256': sha(os.path.join(root, REVIEW244))}, 'required': c['required'], 'codexObserved': c['observed'],
                    'input': c['input'], 'placementInput': c.get('placementInput'), 'p1Output': old, 'fixOutput': new})
    return out


FIX1 = GA + 'ART-UI-04-encounter-guidance-v1/staging-p1-fix'
REVIEW246 = 'Starship-Unreal-Lab/Automation/Evidence/EncounterUI246-20261030/independent-review.json'
RECEIPT246 = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-04-encounter-guidance-main246-review.json'


def fix1_model(root):
    spec = importlib.util.spec_from_file_location('enc_model_fix1', os.path.join(root, FIX1, 'source', 'enc_model.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def recovered(inp, first):
    """P1-fix2: the same delivery once the source / snapshot is known again (available, active false, epoch E1, hold none),
    continuing from the first call's cursor - must not replay"""
    r = json.loads(json.dumps(inp))
    r['enc']['available'] = True; r['enc']['snapshot'].update(active=False, epoch='E1'); r['enc']['holds']['holdReason'] = 'none'
    r['watermark'], r['fxWatermark'], r['cursorReady'] = first['watermark'], first['fxWatermark'], first.get('cursorReady', True)
    return r


def counterexamples246(root):
    """the four MAIN246 probes: frozen fix1 output (reproduces Codex), fix2 output, and fix2 after recovery (no replay)"""
    rv = json.load(open(os.path.join(root, REVIEW246), encoding='utf-8'))
    F1 = fix1_model(root); out = []
    for c in rv['checks']:
        if c['passed']:
            continue
        old = F1.consume(json.loads(json.dumps(c['input']))); new = M.consume(json.loads(json.dumps(c['input'])))
        out.append({'name': c['name'], 'source': {'path': REVIEW246, 'sha256': sha(os.path.join(root, REVIEW246))}, 'required': c.get('required'),
                    'codexObserved': c.get('observed'), 'input': c['input'], 'fix1Output': old, 'fix2Output': new,
                    'fix2AfterRecovery': M.consume(recovered(c['input'], new))})
    return out


def slug(n):
    return re.sub(r'[^a-z0-9]+', '-', n.lower()).strip('-')


def main_fix(src, out, root):
    for d in ('fixtures/states', 'fixtures/expected', 'fixtures/counter', 'fixtures/counter244', 'fixtures/counter246', 'fixtures/events', 'reports', 'source'):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    for f in os.listdir(src):
        if f.endswith(('.py', '.json')):
            open(os.path.join(out, 'source', f), 'wb').write(open(os.path.join(src, f), 'rb').read())
    if os.path.isfile(os.path.join(src, 'README.md')):
        open(os.path.join(out, 'README.md'), 'wb').write(open(os.path.join(src, 'README.md'), 'rb').read())
    U.load(src, root)                                                    # real fonts: measured heights identical to staging-p1
    write_csv(os.path.join(out, 'state-table.csv'), state_rows(), STATE_COLS)
    for st in M.SPEC['states']:
        s = M.state(st['id'])
        json.dump(s, open(os.path.join(out, 'fixtures', 'states', st['id'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        json.dump({'surfaces': M.surfaces(s), 'layout': M.layout(s)}, open(os.path.join(out, 'fixtures', 'expected', st['id'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=list)
    for cx in counterexamples(root):
        json.dump(cx, open(os.path.join(out, 'fixtures', 'counter', cx['name'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    for cx in counterexamples244(root):
        json.dump(cx, open(os.path.join(out, 'fixtures', 'counter244', slug(cx['name']) + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    for cx in counterexamples246(root):
        json.dump(cx, open(os.path.join(out, 'fixtures', 'counter246', slug(cx['name']) + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    for q in M.SPEC['eventSequences']:
        json.dump(dict(q, actual=M.run_sequence(q)), open(os.path.join(out, 'fixtures', 'events', q['id'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # reuse-p1.json: every staging-p1 file this fix does not replace, by path + SHA (re-hashed now)
    p1d = os.path.join(root, P1)
    listed = {l[66:]: l[:64] for l in open(os.path.join(p1d, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if l.strip()}
    reused = [{'path': P1 + '/' + f, 'sha256': h, 'verified': sha(os.path.join(p1d, f)) == h} for f, h in sorted(listed.items()) if not fix_owned(f)]
    json.dump({'note': 'Files of the frozen staging-p1 that this logic fix reuses unchanged (boards, 720p frames, icon, layout, copy, bindings, flow, ownership, reuse '
                       'tables). The fix checker re-hashes each one and re-runs the board states on the fixed model.',
               'package': P1, 'sha256sums': sha(os.path.join(p1d, 'SHA256SUMS.txt')), 'files': reused}, open(os.path.join(out, 'reuse-p1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # diff-vs-p1.json: which fixtures / tables differ from staging-p1 and why
    diff = {'changed': [], 'added': [], 'unchanged': 0}
    for a, _, fs in os.walk(os.path.join(out, 'fixtures')):
        for f in fs:
            rel = os.path.relpath(os.path.join(a, f), out).replace('\\', '/')
            old = os.path.join(p1d, rel)
            if not os.path.isfile(old):
                diff['added'].append(rel)
            elif json.load(open(old, encoding='utf-8')) != json.load(open(os.path.join(out, rel), encoding='utf-8')):
                diff['changed'].append(rel)
            else:
                diff['unchanged'] += 1
    st_old = open(os.path.join(p1d, 'state-table.csv'), encoding='utf-8-sig').read(); st_new = open(os.path.join(out, 'state-table.csv'), encoding='utf-8-sig').read()
    diff['stateTableChanged'] = st_old != st_new
    diff['why'] = {'fixtures/states/A6, S3 and their expected': 'IF-35 fire fixtures now carry directionUE (a cue needs actor / effect / position / direction)',
                   'fixtures/events/EV5': 'runs on the new encounter epoch E2; the old E1 event is rejected as a foreign epoch',
                   'fixtures/events/EV6': 'fire fixtures carry directionUE',
                   'fixtures/states/N7': 'paused + exit-save failure: holdReason save_failed (MAIN242 order read_only > save_failed > pause > modal > terminal); '
                                         'expected surfaces unchanged',
'fixtures/events/EV8, fixtures/counter244': 'new: MAIN244 counterexamples',
                   'fixtures/counter': 'same six MAIN241 counterexamples re-run on the fixed model'}
    diff['why']['fixtures/events/EV9, fixtures/counter246'] = 'new (P1-fix2): MAIN246 unavailable / unknown source probes and the recovery sequence'
    diff['why']['fixtures/states of ended encounters'] = 'P1-fix2: the fixture adapter fills IF-32 holds for ended states too (runtime output); surfaces unchanged'
    json.dump(diff, open(os.path.join(out, 'diff-vs-p1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # diff-vs-fix1.json: what this second fix changes against the frozen staging-p1-fix
    f1d = os.path.join(root, FIX1); d1 = {'changed': [], 'added': [], 'unchanged': 0}
    for a, _, fs in os.walk(os.path.join(out, 'fixtures')):
        for f in fs:
            rel = os.path.relpath(os.path.join(a, f), out).replace('\\', '/'); old = os.path.join(f1d, rel)
            if not os.path.isfile(old):
                d1['added'].append(rel)
            elif json.load(open(old, encoding='utf-8')) != json.load(open(os.path.join(out, rel), encoding='utf-8')):
                d1['changed'].append(rel)
            else:
                d1['unchanged'] += 1
    d1['stateTableChanged'] = open(os.path.join(f1d, 'state-table.csv'), encoding='utf-8-sig').read() != open(os.path.join(out, 'state-table.csv'), encoding='utf-8-sig').read()
    d1['why'] = {'fixtures/states (ended encounters)': 'holds filled by the fixture adapter for ended states (active false is a boolean); surfaces unchanged',
                 'fixtures/expected/S5 + state table S5': 'threat null on an active encounter is not Known (MAIN242 Read): hold reads unknown; drawn surfaces unchanged',
                 'fixtures/events/*': 'run_sequence now also returns the final watermark / fxWatermark; EV9 added',
                 'fixtures/counter246': 'new: the four MAIN246 probes (fix1 output, fix2 output, fix2 after recovery)',
                 'fixtures/counter (unknown encounter), fixtures/counter244': 're-run on the fix2 model: consume output also carries cursorReady, the unknown '
                                                                               'encounter reads hold unknown; every required result unchanged'}
    json.dump(d1, open(os.path.join(out, 'diff-vs-fix1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    cref = json.load(open(os.path.join(p1d, 'contract-reference.json'), encoding='utf-8'))
    cref['id'] = 'ART-UI-04-P1-fix2 contract reference'
    cref['fix1Package'] = {'path': FIX1, 'sha256sums': sha(os.path.join(f1d, 'SHA256SUMS.txt')), 'frozen': True}
    cref['main246'] = {'receipt': {'path': RECEIPT246, 'sha256': sha(os.path.join(root, RECEIPT246))}, 'review': {'path': REVIEW246, 'sha256': sha(os.path.join(root, REVIEW246))},
                       'fixes': {'E246-01 unknown / unavailable source': 'enc_model.known / current_epoch / presentation_held / consume (no consumption without a current epoch, '
                                                                          'explicit baseline on recovery)', 'sequence carry': 'enc_model.run_sequence (cursorReady, hold after finish)'}}
    cref['p1Package'] = {'path': P1, 'sha256sums': sha(os.path.join(p1d, 'SHA256SUMS.txt')), 'frozen': True}
    cref['main244'] = {'review': {'path': REVIEW244, 'sha256': sha(os.path.join(root, REVIEW244))},
                       'fixes': {'event gate after the end': 'enc_model.presentation_held / consume', 'foreign epoch': 'enc_model.consume (snapshot epoch)',
                                 'fx payload': 'enc_model._valid_fx (sourceActorId, effectId, positionCm, directionUE / normalUE)',
                                 'zero direction': 'enc_model.place_target -> directionUnknown', 'retry priority': 'enc_model.failure_context / derive_holds / retry_of / page'}}
    json.dump(cref, open(os.path.join(out, 'contract-reference.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ENC_P1_FIX_BUILD_OK changed', len(diff['changed']), 'added', len(diff['added']), 'reused', len(reused), flush=True)


if __name__ == '__main__':
    if '--fix' in sys.argv:
        main_fix(*sys.argv[1:4])
    else:
        main(*sys.argv[1:4])
