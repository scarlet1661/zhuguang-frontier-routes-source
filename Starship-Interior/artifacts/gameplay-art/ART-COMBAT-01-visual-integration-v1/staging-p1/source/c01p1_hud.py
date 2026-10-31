# ART-COMBAT-01-P1 (Claude, MAIN251): P1 HUD over the CPU keyframes, the layout binding, the font / button audit, the occlusion checks, the
# P0 vs P1 comparison and the deterministic replay record. The frozen UI-04 fix2 model still decides WHAT is shown (strip, intent, alert,
# toast, page state, response group, target presence, world cues); c01p1_layout decides WHERE (C01-I01 compact navigation = the six existing
# entries + the existing C / X / E row, escape / defend in the existing intent dock; C01-I02 target at the true projection with clipped
# corner strokes, arrows only for true off / behind targets with a known bearing, on the viewport minus the actual opaque UI; C01-I05 nothing
# precise through the own hull). Drawing reuses the frozen UI-04 primitives (enc_build / ui_dl) with GP009 / v132 textures.
# ID frames of the 11 P0 cameras are read from the frozen staging-p0 (pixel-identical to this round's re-render, data/render-reuse.json);
# only S3-occ and H-pause have new ID frames. Beauty plates come from renders/ (P0 froze no HUD-free plate).
# Usage: python c01p1_hud.py <source dir> <游戏 root> <work dir> [<output dir> (default: work dir; used by the replay determinism re-run)]
import sys, os, json, hashlib
import numpy as np
from PIL import Image, ImageDraw
SRC, ROOT, WORK = sys.argv[1:4]
OUT = sys.argv[4] if len(sys.argv) > 4 else WORK
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import c01_common as C, c01_ui as CU, c01p1_layout as L
M, UI4 = CU.load_model(ROOT, C.PKG)
import enc_build as EB, ui_dl as Dl, ui_common as U, ui_screens as S
spec_ui, icons, reused_ui, idx = U.load(UI4, ROOT)
icons['enc_intent_defend'] = os.path.join(ROOT, C.PKG['UI04-P1'], 'textures', 'icons', '48', 'enc_intent_defend.png')
CX = S.Ctx(spec_ui['tokens'], icons); FONT = EB.FONT
A = {n: os.path.join(ROOT, EB.GP009, 'textures', n + '.png') for n in EB.GP009_TEX}
for n in ('accent_bar', 'bar_bg', 'bar_fill'):
    A[n] = os.path.join(ROOT, EB.V132, 'assets', 'brushes', n + '.png')
J = lambda *p: json.load(open(os.path.join(*p), encoding='utf-8'))
SCN = J(WORK, 'data', 'scenario.json'); BEATS = {b['id']: b for b in SCN['beats']}; SHOTS = J(WORK, 'data', 'cameras.json')['shots']
EVM = J(WORK, 'data', 'event-map.json'); SEQ = J(WORK, 'data', 'shot-sequence.json')
P0REL = C.GA + 'ART-COMBAT-01-visual-integration-v1/staging-p0'; P0 = os.path.join(ROOT, P0REL); P0MET = J(P0, 'data', 'metrics.json')
FIX = 'Starship-Unreal-Lab/Automation/Evidence/Deliveries251-20261030/combat-policy-fixtures.json'
KF = os.path.join(OUT, 'keyframes'); os.makedirs(KF, exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
TARGET_KEYS = ('target_frame', 'target_tag', 'offscreen_arrow', 'distance_pill', 'arrowAngle', 'directionUnknown')
TABS = [('航行', 'route'), ('委托', 'contract'), ('贸易', 'trade'), ('升级', 'upgrade'), ('船员', 'player'), ('账本', 'ledger')]   # UI-04 page_dl, unchanged
COMMAND = {'enc.page.btn_escape': 'encounter:escape', 'enc.page.btn_defend': 'encounter:defend'}
FLOOR = M.L['font720Floor']


def TW(t, pt, weight='regular'):
    return Dl.text_w(t, weight, pt * FONT)


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def rect_mask(r, shape):
    m = np.zeros(shape, bool); x0, y0, x1, y1 = [int(round(v)) for v in r]
    m[max(0, y0):max(0, min(shape[0], y1)), max(0, x0):max(0, min(shape[1], x1))] = True
    return m


def font_item(element, text, pt, cls, box_w=None, text_w=None):
    floor = FLOOR['primaryPx'] if cls == 'primary' else FLOOR['supportPx']
    px = L.px720(pt)
    return {'element': element, 'text': text, 'pt': pt, 'px720': round(px, 2), 'class': cls, 'floorPx': floor, 'aboveFloor': px >= floor - 1e-9,
            'textW1080': None if text_w is None else round(text_w, 1), 'boxW1080': None if box_w is None else round(box_w, 1),
            'fits': None if box_w is None else text_w <= box_w + 1e-9}


def cbutton(C_, r, label, pt, style, field=None):
    """the UI-04 button styles with the label centred (measured against the button width by the audit)"""
    x0, y0, x1, y1 = r; dl = []
    if style == 'primary':
        dl.append(Dl.rect(x0, y0, x1, y1, fill=C_.c('accent.teal'), cut=5)); col = C_.c('text.onAccent')
    elif style == 'unavailable':
        dl.append(Dl.rect(x0, y0, x1, y1, stroke=C_.c('text.disabled'), width=1.5, dash=[6, 4], cut=5)); col = C_.c('text.disabled')
    elif style == 'disabled':
        dl.append(Dl.rect(x0, y0, x1, y1, fill=C_.c('bg.raised'), alpha=0.6, cut=5)); col = C_.c('text.disabled')
    else:
        dl.append(Dl.rect(x0, y0, x1, y1, fill=C_.c('bg.raised'), stroke=C_.c('stroke'), width=1, cut=5)); col = C_.c('text.primary')
    dl.append(Dl.text((x0 + x1) / 2, (y0 + y1) / 2, label, pt * FONT, col, 'regular', anchor='m', **({'field': field} if field else {})))
    return dl


def nav_entries_dl(C_):
    """the six existing navigation entries exactly as the UI-04 page_dl draws them (tabs 3 x 2, 15 pt captured size) in NAV_ENTRIES"""
    x, y, w, pad = L.NAV_ENTRIES[0], L.NAV_ENTRIES[1], L.NAV_ENTRIES[2] - L.NAV_ENTRIES[0], 14
    dl = EB.panel(C_, L.NAV_ENTRIES); yy = y + 14; tw = (w - 2 * pad - 2 * 4) / 3; fonts, hits = [], []
    for i, (n, ic) in enumerate(TABS):
        tx = x + pad + (i % 3) * (tw + 4); ty = yy + (i // 3) * 70
        dl.append(Dl.rect(tx, ty, tx + tw, ty + 64, fill='#22414A' if i == 0 else C_.c('bg.raised'), stroke=C_.c('stroke.soft'), width=1, cut=4))
        if ic in C_.icons:
            dl.append(Dl.image(tx + tw / 2 - 9, ty + 8, tx + tw / 2 + 9, ty + 26, C_.icons[ic], tint=C_.c('text.primary')))
        dl.append(Dl.text(tx + tw / 2, ty + 42, n, 15 * FONT, C_.c('text.primary'), 'regular', anchor='m'))
        if i == 0:
            dl.append(Dl.rect(tx + 8, ty + 58, tx + tw - 8, ty + 61, fill=C_.c('accent.teal')))
        fonts.append(font_item('nav.entry.' + ic, n, 15.0, 'support', tw - 8, TW(n, 15.0)))
        hits.append({'id': 'nav.entry.' + ic, 'label': n, 'rect1080': [tx, ty, tx + tw, ty + 64], 'action': 'installed: open the %s page' % n, 'clicks': 1})
    return dl, fonts, hits


def actions_dl(C_, o, seated):
    pg = o['page']; prim = pg['primary'] if pg else ('page.route.btn_cruise', 'C', False)
    e = '离座 · E' if seated else '进入船内 · E'
    worst = [max((EB.PRIMARY_LABEL[k] + ' · C' for k in EB.PRIMARY_LABEL), key=lambda t: TW(t, 17.0)), '制动 · X', e]
    labels = [EB.PRIMARY_LABEL[prim[0]] + (' · ' + prim[1] if prim[1] else ''), '制动 · X', e]
    lay = L.actions_layout(worst, labels, TW); dl = EB.panel(C_, lay['rect']); fonts, hits = [], []
    ids = [('nav.primary', 'installed: %s (%s)' % (prim[0], 'enabled' if prim[2] else 'shown disabled')), ('nav.stop', 'installed: stop'),
           ('nav.seat', 'installed: stand up' if seated else 'installed: enter the interior')]
    for b, st, (bid, act) in zip(lay['buttons'], ['secondary' if prim[2] else 'disabled', 'secondary', 'secondary'], ids):
        dl += cbutton(C_, b['rect'], b['label'], lay['pt'], st)
        w = b['rect'][2] - b['rect'][0]
        fonts.append(font_item(bid, b['label'], lay['pt'], 'primary', w - 2 * 6, b['textW']))
        hits.append({'id': bid, 'label': b['label'], 'rect1080': b['rect'], 'action': act, 'key': b['label'][-1], 'clicks': 1, 'enabled': st != 'disabled'})
    return dl, lay, fonts, hits


def dock_dl(C_, o, rect):
    """escape / defend moved into the existing intent dock (same model buttons, states and reasons; click only, one click)"""
    grp = o['page']['group']; d = o['intentDock']
    label = M.COPY[d['label']] if d else M.COPY[grp['header']]
    reason = next((b['reason'] for b in grp['buttons'] if b['reason']), None)
    line2 = ('reason', reason) if reason else (('track', d['track']) if d and d['track'] else None)
    lay = L.dock_layout(rect, label, line2, [M.COPY[b['id']] for b in grp['buttons']], TW)
    x0, y0, x1, y1 = rect; t = C_.c(d['tint']) if d else C_.c('text.secondary'); cy = (y0 + y1) / 2
    dl = EB.plate(rect, A); lx0 = lay['labelArea'][0]
    if d and d['icon']:
        dl.append(Dl.image(x0 + 14, cy - 14, x0 + 42, cy + 14, C_.icons[d['icon']], tint=t))
    dl.append(Dl.text(lx0, y0 + 21 if line2 else cy, label, 17 * FONT, C_.c('text.primary'), 'medium', field='encounter.response.intent'))
    fonts = [font_item('dock.label', label, 17.0, 'primary', lay['labelArea'][2] - lx0, TW(label, 17.0, 'medium'))]
    l2 = lay['line2']
    if l2 and l2['kind'] == 'track':
        tr = l2['rect']; dl.append(Dl.image(tr[0], tr[1], tr[2], tr[3], A['bar_bg']))
        if d['track'] in ('fill', 'still') and d['progress'] is not None:
            dl.append(Dl.image(tr[0], tr[1], tr[0] + (tr[2] - tr[0]) * d['progress'], tr[3], A['bar_fill'], tint=t if d['track'] == 'fill' else C_.c('text.disabled')))
        if d['track'] == 'hatch':
            dl.append(Dl.tile(tr[0], tr[1], tr[2], tr[3], A['T_GP009_FillHatch'], 16, tint=t))
    elif l2:
        dl.append(Dl.text(lx0, y0 + 43, l2['text'], L.SUPPORT_PT * FONT, C_.c('state.warn'), 'regular', field='encounter.response.options.reasonText'))
        fonts.append(font_item('dock.reason', l2['text'], L.SUPPORT_PT, 'support', lay['labelArea'][2] - lx0, l2['w']))
    hits = []
    for b, mb in zip(lay['buttons'], grp['buttons']):
        style = {'active': 'primary', 'available': 'secondary', 'unavailable': 'unavailable'}[mb['state']]
        dl += cbutton(C_, b['rect'], b['label'], 17.0, style, field=COMMAND[mb['id']])
        fonts.append(font_item('dock.' + COMMAND[mb['id']], b['label'], 17.0, 'primary', b['rect'][2] - b['rect'][0] - 2 * 14, b['textW']))
        hits.append({'id': 'dock.' + COMMAND[mb['id']].split(':')[1], 'label': b['label'], 'rect1080': b['rect'], 'command': COMMAND[mb['id']], 'key': None, 'clicks': 1,
                     'state': mb['state'], 'reason': mb['reason'], 'enabled': mb['state'] != 'unavailable'})
    return dl, lay, fonts, hits


def target_draw(C_, o, res, blockers):
    """the P1 target element: clipped corner strokes + label (present()), or an arrow / pill placed by place_arrow() clear of opaque UI"""
    tg = o['target']; tint = EB.target_tint(C_, o); al = {'clear': 1.0, 'weak': 0.8, 'lost': 0.85}[tg['style']]; dl = []; boxes = {}; fonts = []; arrow = None
    w_ = {'clear': 2.0, 'weak': 1.5, 'lost': 1.5}[tg['style']]
    if res['mode'] == 'frame':
        for (a, b_, c, d) in res['lines']:
            dl.append(Dl.line(a, b_, c, d, '#0B1A1E', width=w_ + 2.5, alpha=0.85))
        for (a, b_, c, d) in res['lines']:
            dl.append(Dl.line(a, b_, c, d, tint, width=w_, alpha=al))
        if res['label'] and tg['tag']:
            t = res['label']
            dl += [Dl.nine(t[0], t[1], t[2], t[3], A['T_GP009_TagPlate'], 0.25, 8), Dl.image(t[0] + 6, t[1] + 4, t[0] + 30, t[1] + 28, C_.icons[tg['tag']['icon']], tint=tint),
                   Dl.text(t[0] + 36, (t[1] + t[3]) / 2, tg['tag']['distance'], 14 * FONT, C_.c('text.primary'), 'medium', field='encounter.target.distanceText')]
            boxes['target_label'] = t
            fonts.append(font_item('target.label', tg['tag']['distance'], 14.0, 'support', t[2] - t[0] - 36 - 6, TW(tg['tag']['distance'], 14.0, 'medium')))
    elif res['mode'] == 'arrow':
        pill_w = (104 if len(tg['tag']['distance']) <= 6 else 130) if tg['tag'] else 0
        arrow = L.place_arrow(o['_centre'], o['_behind'], blockers, pill_w)
        if arrow:
            R_ = {'offscreen_arrow': arrow['arrow'], 'arrowAngle': arrow['angle']}
            if arrow['pill'] and tg['tag']:
                R_['distance_pill'] = arrow['pill']
                fonts.append(font_item('target.pill', tg['tag']['distance'], 14.0, 'support', pill_w - 32 - 6, TW(tg['tag']['distance'], 14.0, 'medium')))
            dl += EB.target_dl(C_, A, dict(o, target=dict(tg, kind='arrow')), R_)
            boxes.update({k: R_[k] for k in ('offscreen_arrow', 'distance_pill') if k in R_})
    return dl, boxes, fonts, arrow


def model_rows(o):
    pg = o['page']
    return {'strip': o['strip'] and M.COPY[o['strip']['phrase']], 'intent': o['intentDock'] and M.COPY[o['intentDock']['label']],
            'alert': o['alert'] and o['alert']['text'], 'toast': o['toast'] and o['toast']['text'], 'hold': o['hold'], 'world': o['world'],
            'pageGroup': [(b_['id'], b_['state'], b_['reason']) for b_ in pg['group']['buttons']] if pg and pg.get('group') else None,
            'pagePrimary': pg['primary'] if pg else None}


MET, LAYOUT, AUDIT, REUSE = {}, {}, {}, {}
old_reuse = J(WORK, 'data', 'render-reuse.json')['shots'] if os.path.isfile(os.path.join(WORK, 'data', 'render-reuse.json')) else {}
for sh in SHOTS:
    b = BEATS[sh['beat']]; beat = C.beat(sh['beat']); p1 = sh['p1']
    s = CU.build_state(M, b, sh['view'], sh['target'], beat['escape'], p1.get('uiState')); o = M.surfaces(s); R = M.layout(s)
    mode = L.compact_mode(M, s, p1.get('explicitPage')); seated = s['view'] == 'seated'
    grp_in_dock = bool(mode == 'compact' and o['page'] and o['page'].get('group'))
    sit = ('手动待命' if s['flight']['mode'] == 'manual_idle' else '航行中') + ' · ' + s['flight']['destination']
    n = o['cardNext']; nt = M.fmt(n[0], **n[1]) if n and n[0] != 'installed' else None
    redraw = {'card': (sit, nt)} if mode else {}
    base_o = dict(o, target=None, intentDock=None if grp_in_dock else o['intentDock']); base_R = {k: v for k, v in R.items() if k not in TARGET_KEYS}
    dl, boxes = EB.frame_hud(CX, A, s, base_o, base_R, None, ROOT, redraw)
    fonts, hits, act_lay, dock_lay = [], [], None, None
    if mode == 'full':
        pd, pb = EB.page_dl(CX, o, seated, '手动待命' if s['flight']['mode'] == 'manual_idle' else '航行中'); dl += pd; boxes.update(pb)
    elif mode == 'compact':
        nd, nf, nh = nav_entries_dl(CX); dl += nd; boxes['nav_entries'] = list(L.NAV_ENTRIES); fonts += nf; hits += nh
        ad, act_lay, af, ah = actions_dl(CX, o, seated); dl += ad; boxes['existing_actions'] = act_lay['rect']; fonts += af; hits += ah
        if grp_in_dock:
            rect = R.get('intent_dock') or L.RESPONSE_DOCK['seated' if seated else 'external']
            dd, dock_lay, df, dh = dock_dl(CX, o, rect); dl += dd; boxes['intent_dock'] = list(rect); fonts += df; hits += dh
    P = {k: v for k, v in M.protected(s).items() if k != 'page'}
    blockers = [list(v) for k, v in boxes.items() if k != 'page_group'] + [list(v) for v in P.values()]
    if seated:
        blockers.append([0, M.L['seat']['dashTopSlate'], 1920, 1080])         # the rendered dash: no frame strokes over the cockpit console
    inp = {'screen': sh['target']['screen'], 'centre': sh['target']['centrePx'], 'size': [sh['target']['bboxPx']['x'], sh['target']['bboxPx']['y']],
           'blockers': blockers, 'active': bool(o['target']), 'held': not M.hud_on(s), 'terminal': s['terminal'], 'occluded': bool(sh['targetCentreOccluded'])}
    # active = the UI-04 model shows a target (none after the end / in a fold); held = the HUD fold (pause / modal); a save failure keeps the
    # tracking frame (UI-04 target()) and only stops cues and the response
    res = L.present(inp)
    tb, arrow = {}, None
    if o['target']:
        tdl, tb, tf, arrow = target_draw(CX, dict(o, _centre=sh['target']['centrePx'], _behind=sh['target']['screen'] == 'behind'), res, blockers); dl += tdl; fonts += tf
    # ---------------------------------------------------------------- background and composites
    if p1.get('background'):
        bg720 = Image.open(os.path.join(ROOT, p1['background'])).convert('RGB'); beauty = bg720.resize((1920, 1080), Image.LANCZOS).convert('RGBA')
    else:
        beauty = Image.open(os.path.join(WORK, 'renders', (p1.get('renderFrom') or sh['id']) + '.png')).convert('RGBA')
    if p1.get('hold') == 'pause':                                         # installed pause menu is not redrawn: dim + a labelled placeholder
        pdl = [Dl.rect(0, 0, 1920, 1080, fill='#000000', alpha=0.45), Dl.rect(760, 470, 1160, 610, fill=CX.c('bg.panel'), alpha=0.95, stroke=CX.c('stroke.soft'), width=1, cut=8),
               Dl.text(960, 520, '暂停', 24 * FONT, CX.c('text.primary'), 'medium', anchor='m'),
               Dl.text(960, 566, '现装暂停菜单（本预演不重画）', 15 * FONT, CX.c('text.secondary'), 'regular', anchor='m')]
        dl = pdl + dl
    f1080 = beauty.copy(); f1080.alpha_composite(Dl.render(dl, 1920, 1080, 1.0)); f1080 = f1080.convert('RGB'); f1080.save(os.path.join(KF, sh['id'] + '_1080.png'), optimize=True)
    base720 = Image.open(os.path.join(ROOT, p1['background'])).convert('RGBA') if p1.get('background') else beauty.resize((1280, 720), Image.LANCZOS)
    f720 = base720.copy(); f720.alpha_composite(Dl.render(dl, 1920, 1080, 2.0 / 3.0)); f720 = f720.convert('RGB'); f720.save(os.path.join(KF, sh['id'] + '_720.png'), optimize=True)
    # ---------------------------------------------------------------- ID frame: frozen P0 when this camera was in P0, else this package
    idsrc = p1.get('renderFrom') or sh['id']; p0id = os.path.join(P0, 'renders', idsrc + '_id.png'); p1id = os.path.join(WORK, 'renders', idsrc + '_id.png')
    idp = p0id if os.path.isfile(p0id) else p1id if os.path.isfile(p1id) else None
    if idp and idsrc not in REUSE:
        rr = {'path': os.path.relpath(idp, ROOT).replace('\\', '/') if idp == p0id else 'renders/%s_id.png' % idsrc, 'sha256': sha(idp), 'source': 'P0 frozen' if idp == p0id else 'P1 new'}
        if idp == p0id and os.path.isfile(p1id):
            a_, b_ = np.asarray(Image.open(p0id).convert('RGB')), np.asarray(Image.open(p1id).convert('RGB'))
            rr['p1RerenderPixelsDiffering'] = int((a_ != b_).any(axis=2).sum()); rr['p1RerenderSha256'] = sha(p1id)
        elif old_reuse.get(idsrc, {}).get('p1RerenderPixelsDiffering') is not None:
            rr['p1RerenderPixelsDiffering'] = old_reuse[idsrc]['p1RerenderPixelsDiffering']; rr['p1RerenderSha256'] = old_reuse[idsrc]['p1RerenderSha256']
        REUSE[idsrc] = rr
    # ---------------------------------------------------------------- metrics
    opaque_boxes = {k: v for k, v in {**boxes, **tb}.items() if k != 'page_group'}
    stroke_in = sum(L.inside_len(tuple(l), bl) for l in res.get('lines') or [] for bl in blockers)
    m_ = {'beat': sh['beat'], 'view': sh['view'], 'camera': sh['camera'], 'uiState': s['id'], 'pageMode': mode, 'explicitPage': bool(p1.get('explicitPage')),
          'hold': p1.get('hold'), 'targetCentreOccluded': sh['targetCentreOccluded'], 'targetHullOcclusionRays': sh['targetHullOcclusion'],
          'policy': {k: res.get(k) for k in ('mode', 'reason', 'rawRect', 'label')}, 'policyLines': len(res.get('lines') or []),
          'arrow': arrow and {k: arrow[k] for k in ('arrow', 'angle', 'pill')}, 'arrowWhileOnScreen': bool(sh['target']['screen'] == 'on' and res['mode'] == 'arrow'),
          'frameStrokeInsideOpaquePx': round(stroke_in, 4), 'blockers1080': blockers, 'hudBoxes1080': opaque_boxes, 'idFrame': idsrc if idp else None}
    if idp:
        idm = np.asarray(Image.open(idp).convert('RGB')) > 127; code = idm[..., 0] * 4 + idm[..., 1] * 2 + idm[..., 2]; tgt = code == 1
        opaque = np.zeros(code.shape, bool); per = {}
        for k, r in opaque_boxes.items():
            mk = rect_mask(r, code.shape); opaque |= mk; per[k] = int((tgt & mk).sum())
        cue = (code == 5) | (code == 6) | (code == 3) | (code == 7)
        m_.update(targetPixels=int(tgt.sum()), hudOverTarget=round(float((tgt & opaque).sum()) / max(1, int(tgt.sum())), 4),
                  targetPixelsUnderElement={k: v for k, v in per.items() if v}, cuePixels={k: int((code == c).sum()) for k, c in (('enemy', 5), ('own', 6), ('hit', 3), ('thrust', 7))},
                  cuesUnderHud=round(float((cue & opaque).sum()) / max(1, int(cue.sum())), 4))
    if sh['id'] in P0MET['shots']:
        m_['p0'] = {'hudOverTarget': P0MET['shots'][sh['id']]['hudOverTarget'], 'targetElement': P0MET['shots'][sh['id']]['targetElement']}
    MET[sh['id']] = m_
    AUDIT[sh['id']] = {'fonts': fonts, 'controls': [dict(h, rect720=[round(v * 2 / 3, 1) for v in h['rect1080']], size720=[round((h['rect1080'][2] - h['rect1080'][0]) * 2 / 3, 1),
                                                                                                              round((h['rect1080'][3] - h['rect1080'][1]) * 2 / 3, 1)]) for h in hits],
                       'actions': act_lay and {k: act_lay[k] for k in ('bound', 'rect', 'innerWidth', 'needByPt', 'conflict', 'overflowPx', 'pt', 'px720')},
                       'dock': dock_lay and {k: dock_lay[k] for k in ('rect', 'labelArea', 'label', 'line2', 'conflict')}}
    LAYOUT[sh['id']] = {'view': sh['view'], 'uiState': s['id'], 'pageMode': mode, 'responseIn': 'intent_dock' if grp_in_dock else 'page' if mode == 'full' and o['page'] and o['page'].get('group') else None,
                        'elements1080': {k: [round(x, 1) for x in v] for k, v in opaque_boxes.items()}, 'elements720': {k: [round(x * 2 / 3, 1) for x in v] for k, v in opaque_boxes.items()},
                        'target': {k: res.get(k) for k in ('mode', 'reason', 'rawRect', 'lines', 'label')}, 'model': model_rows(o),
                        'keyframePixelSha256': {r: hashlib.sha256(np.asarray(im).tobytes()).hexdigest() for r, im in (('1080', f1080), ('720', f720))}}
    # ---------------------------------------------------------------- 720p zones image (magenta = opaque UI / protected, cyan = true frame, red = conflict overflow)
    z = f720.copy(); d = ImageDraw.Draw(z, 'RGBA'); k = 2.0 / 3.0; fnt = Dl.font('regular', 13)
    for r in blockers:
        d.rectangle([r[0] * k, r[1] * k, r[2] * k, r[3] * k], outline=(255, 79, 216, 200), width=1)
    if res.get('rawRect'):
        r = res['rawRect']; d.rectangle([r[0] * k, r[1] * k, r[2] * k, r[3] * k], outline=(96, 220, 230, 160), width=1)
        d.text((r[0] * k + 3, r[3] * k + 2), '真实投影框（未裁切）', font=fnt, fill=(96, 220, 230, 255))
    if act_lay and act_lay['conflict']:
        r = act_lay['rect']; d.rectangle([r[0] * k, r[1] * k, L.EXISTING_ACTIONS[0] * k, r[3] * k], fill=(240, 70, 60, 90), outline=(240, 70, 60, 255), width=2)
        t = '冲突：C / X / E 一行需 %g px，界限 %g px（超出 %g px，向左加宽示意）' % (act_lay['needByPt']['16'], act_lay['innerWidth'], act_lay['overflowPx'])
        bb = d.textbbox((r[2] * k, r[3] * k + 4), t, font=fnt, anchor='ra'); d.rectangle([bb[0] - 4, bb[1] - 2, bb[2] + 4, bb[3] + 2], fill=(13, 20, 24, 235))
        d.text((r[2] * k, r[3] * k + 4), t, font=fnt, fill=(255, 120, 110, 255), anchor='ra')
    d.text((8, 700), '%s · 目标：%s / %s · 导航：%s' % (sh['id'], res['mode'], res['reason'], mode or '不显示'), font=fnt, fill=(255, 220, 60, 255))
    z.save(os.path.join(KF, sh['id'] + '_720_zones.png'), optimize=True)
    print('C01P1_HUD', sh['id'], mode, res['mode'], res['reason'], m_.get('hudOverTarget'), 'actions-conflict' if act_lay and act_lay['conflict'] else '', flush=True)

# ---------------------------------------------------------------- replay: the continuous timeline + model-only boundary examples
G2 = {'interface': 'G2 ownTurretFired (MAIN248)', 'status': 'planned, enabled=false, not installed; every G2 row here is synthetic',
      'turretId': 'k01_t2', 'package': C.PKG['GP010-socket'], 'fbx': {'path': C.PKG['GP010-socket'] + '/fbx/SM_K01Def_barrels_LOD0.fbx',
      'sha256': sha(os.path.join(ROOT, C.PKG['GP010-socket'], 'fbx', 'SM_K01Def_barrels_LOD0.fbx'))},
      'sockets': {'muzzle_l': {'positionCm': [180.0, -9.5, 0.0]}, 'muzzle_r': {'positionCm': [180.0, 9.5, 0.0]}},
      'uses': ['socket position', 'socket forward (+X)'], 'roll': 'not frozen: native up measured -Z (E251-N01), not the +Z predicted in socket-fix; not used by G2',
      'gate': 'no new own cue in a hold (pause / terminal / save failure); not in the UI-04 model'}
rows = {}
for r in EVM['rows']:
    rows.setdefault(r['beat'], []).append({k: r[k] for k in ('kind', 'contract', 'synthetic')} | ({'g2': {'turretId': r['payload']['turretId'], 'muzzleId': r['payload']['muzzleId']}}
                                                                                                  if r['contract'].startswith('G2') else {}))
timeline = []
for c in SEQ['cuts']:
    m_, ly = MET[c['shot']], LAYOUT[c['shot']]; hold = m_['hold']
    timeline.append({'t0': c['t0'], 'duration': c['duration'], 'shot': c['shot'], 'beat': c['beat'], 'view': c['view'], 'uiState': m_['uiState'], 'hold': hold,
                     'events': [] if hold else rows.get(c['beat'], []), 'heldEventsNotReplayed': [e['kind'] for e in rows.get(c['beat'], [])] if hold else [],
                     'pageMode': m_['pageMode'], 'responseIn': ly['responseIn'], 'controls': [h['id'] for h in AUDIT[c['shot']]['controls']],
                     'target': {'mode': m_['policy']['mode'], 'reason': m_['policy']['reason']}, 'worldCues': ly['model']['world']})
examples = []
for sid, why in (('R5', 'load baseline: back into an encounter through the pause menu - HUD folded, no held FX replayed'), ('S5', 'unknown encounter source: ordinary UI, no assumed encounter'),
                 ('A0', 'no encounter: ordinary navigation'), ('R3', 'after the player C takeover: ordinary navigation, travel only on the player request')):
    s = CU.build_state(M, BEATS['S3'], 'external', next(x for x in SHOTS if x['id'] == 'S3-ext')['target'], None, sid); o = M.surfaces(s)
    examples.append({'uiState': sid, 'name': next(x['name'] for x in M.SPEC['states'] if x['id'] == sid), 'why': why, 'hudOn': M.hud_on(s), 'pageMode': L.compact_mode(M, s, False),
                     'worldCues': o['world'], 'target': bool(o['target']), 'pagePrimary': o['page']['primary'] if o['page'] else None, 'keyframe': None})
json.dump({'schema': 'combat01p1-replay/1', 'note': 'deterministic CPU replay: every value is a pure function of the frozen UI-04 fix2 model and this package data; '
           'all events synthetic; seconds are edit lengths, not combat timing', 'g2Identity': G2, 'timeline': timeline, 'modelOnlyExamples': examples},
          open(os.path.join(OUT, 'data', 'replay-p1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# ---------------------------------------------------------------- Codex fixture cross-check (read only, path + SHA)
fx = J(ROOT, FIX); cross = [{'id': x['id'], 'match': L.same(L.present(x['input']), x['expected'])} for x in fx['fixtures']]
json.dump({'schema': 'combat01p1-policy-crosscheck/1', 'reference': {'path': FIX, 'sha256': sha(os.path.join(ROOT, FIX)),
           'note': 'Codex CPU policy fixtures built on the P0 shots (evidence, read only); c01p1_layout.present() reproduces every expected result'},
           'results': cross, 'matched': sum(c['match'] for c in cross), 'total': len(cross)},
          open(os.path.join(OUT, 'data', 'policy-crosscheck.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
conf = sorted({(v['view'], json.dumps(AUDIT[k]['actions']['needByPt'])) for k, v in LAYOUT.items() if AUDIT[k]['actions'] and AUDIT[k]['actions']['conflict']})
json.dump({'schema': 'combat01p1-layout/2', 'units': 'Slate = 1920 x 1080 px; 720p = x 2/3', 'contract': 'MAIN251 C01-I01 / C01-I02',
           'bounds1080': {'navigationEntries': L.NAV_ENTRIES, 'existingActions': L.EXISTING_ACTIONS, 'responseSeated': L.RESPONSE_DOCK['seated'], 'responseExternal': L.RESPONSE_DOCK['external']},
           'typeSteps': L.TYPE_STEPS, 'rowMetrics': {'labelPad': L.ROW_PAD, 'gap': L.ROW_GAP, 'inset': L.ROW_INSET, 'buttonH': L.BTN_H},
           'bindings': L.BINDINGS, 'rules': {'frame': 'Combat251Policy.target_layout: true centre and size (bbox x 1.15, 56..360), 16 px corner strokes clipped against the viewport '
           '(15 px edge) and every opaque rectangle (1 px margin), pieces < 2 px dropped; label 150 x 32 below / above / right / left or omitted',
           'arrow': 'true off / behind with a known bearing only; on the viewport edge track walked inward until clear of every opaque rectangle; pill beside it or omitted',
           'hidden': 'hold / terminal / inactive, own hull on the centre ray, every stroke under UI'},
           'conflicts': [{'element': 'existingActions', 'view': v, 'needByPt': json.loads(n)} for v, n in conf], 'shots': LAYOUT},
          open(os.path.join(OUT, 'data', 'layout-p1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'schema': 'combat01p1-ui-audit/1', 'floor720': FLOOR, 'note': 'P1-owned text and controls (nav entries, C / X / E row, dock, target label / pill); '
           'the strip, intent dock without a group, alert, toast and card are frozen UI-04 elements covered by its font table', 'shots': AUDIT},
          open(os.path.join(OUT, 'data', 'ui-audit-p1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'schema': 'combat01p1-metrics/2', 'p0Metrics': {'path': P0REL + '/data/metrics.json', 'sha256': sha(os.path.join(P0, 'data', 'metrics.json'))},
           'shots': MET}, open(os.path.join(OUT, 'data', 'metrics-p1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'schema': 'combat01p1-render-reuse/1', 'note': 'ID frames of the 11 P0 cameras are used from the frozen staging-p0 by path + SHA: this round re-rendered them '
           'once (P0 froze no HUD-free beauty plate) and every ID pixel matched P0. Only S3-occ (new camera) and H-pause (hold FX) are new renders.',
           'shots': REUSE}, open(os.path.join(OUT, 'data', 'render-reuse.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
AC = 'Starship-Unreal-Lab/Docs/ArtContracts/'; EVD = 'Starship-Unreal-Lab/Automation/Evidence/Deliveries251-20261030/'
CONTRACTS = {'main251': (AC + 'ART-COMBAT-01-visual-integration-main251.json', '9b296c6e0995712ebc15071f7a36fe60134704c391ad1e162d8aa2ffb551be8b'),
             'socketReceipt': (AC + 'ART-GP-010-socket-main251-review.json', '9c729b66679e2b51c03d47f26cf01c3c694422634c03c262a2977c209715d97d'),
             'p0Review': (AC + 'ART-COMBAT-01-P0-main251-review.json', None),
             'referencePolicy': ('Starship-Unreal-Lab/Tools/Combat251Policy.py', '6b9bc03a11efd49141313481e9dd06ff9a68e167a451f02606ec9e09f1d7d3fb'),
             'referenceFixtures': (FIX, '4d5452c35ddfc981b74386333a94652b85731bd7b1d2f685599d58da9c9fc435'),
             'gp008RuntimeCandidate': (EVD + 'GP008-runtime-candidate.json', None)}
json.dump({'schema': 'combat01p1-bindings/1', 'note': 'pinned = the SHA named by the MAIN251 contract / P0 review; sha256 = the file read for this build (read only)',
           'contracts': {k: {'path': p, 'pinned': pin, 'sha256': sha(os.path.join(ROOT, p))} for k, (p, pin) in CONTRACTS.items()},
           'presentationSource': {f: sha(os.path.join(SRC, f)) for f in ('c01p1_layout.py', 'c01p1_hud.py', 'c01_ui.py', 'c01_common.py')},
           'ui04Model': {'path': C.PKG['UI04-fix2'] + '/source/enc_model.py', 'sha256': sha(os.path.join(ROOT, C.PKG['UI04-fix2'], 'source', 'enc_model.py'))},
           'controls': L.BINDINGS, 'g2Identity': G2},
          open(os.path.join(OUT, 'data', 'bindings-p1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
assets = [{'key': r['key'], 'kind': r['kind'], 'path': r['path'], 'sha256': r['sha256']} for r in reused_ui]
assets += [{'key': n, 'kind': 'gp009-texture' if n.startswith('T_GP009') else 'v132-brush', 'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for n, p in sorted(A.items())]
assets.append({'key': 'enc_intent_defend', 'kind': 'ui04-icon', 'path': os.path.relpath(icons['enc_intent_defend'], ROOT).replace('\\', '/'), 'sha256': sha(icons['enc_intent_defend'])})
fd = os.path.join(ROOT, spec_ui['fonts']['dir'])
assets += [{'key': k, 'kind': 'font', 'path': os.path.relpath(os.path.join(fd, spec_ui['fonts'][k]), ROOT).replace('\\', '/'), 'sha256': sha(os.path.join(fd, spec_ui['fonts'][k]))}
           for k in ('regular', 'medium', 'bold')]
json.dump({'schema': 'combat01-hud-assets/1', 'note': 'HUD inputs loaded through the frozen UI-04 fix2 code (ui_common.load + enc_build.GP009 / V132), read only',
           'gp007IconIndex': idx, 'assets': assets}, open(os.path.join(OUT, 'data', 'hud-assets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('C01P1_HUD_OK', len(MET), 'fixtures', sum(c['match'] for c in cross), '/', len(cross), 'conflicts', len(conf), flush=True)
