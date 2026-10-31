# ART-COMBAT-01-P1 (Claude, MAIN251 ART-COMBAT-01-visual-integration-main251.json): the P1 HUD rules as pure functions (Slate units =
# 1920 x 1080 pixels).
#   C01-I01 navigation: while a known encounter is active in a seated / external view (no terminal / modal) the always-open route-page body
#     is replaced by the six existing navigation entries [1508,32,1888,200] and the existing C / X / E actions [1508,212,1888,260];
#     encounter:escape / defend move into the existing intent dock (seated [874,635,1314,691], external [874,834,1314,890]) - same commands
#     and conditions, one click, no new panel or key. A player-opened page stays; after the end the ordinary page returns, no auto travel.
#     Text stays at the UI type floor; what does not fit inside a bound is reported as a conflict, never shrunk.
#   C01-I02 target: frustum classification (on / off / behind); an on-screen frame keeps the true centre and size, its open-corner strokes are
#     clipped against the viewport (15 px edge) and the actual opaque UI / instrument rectangles (1 px margin), pieces under 2 px dropped;
#     the label tries below / above / right / left and is omitted when none fits. Arrows only for true off / behind with a known bearing,
#     placed on the viewport edge track minus opaque UI. present() is line-for-line equivalent to Codex's reference
#     Starship-Unreal-Lab/Tools/Combat251Policy.py target_layout (pinned SHA in the contract).
#   C01-I05 own hull hiding the target: no precise frame / tag; tracking and threat state unchanged.
import math

NAV_ENTRIES = [1508, 32, 1888, 200]
EXISTING_ACTIONS = [1508, 212, 1888, 260]
RESPONSE_DOCK = {'seated': [874, 635, 1314, 691], 'external': [874, 834, 1314, 890]}
FULL_PAGE = [1508, 32, 1888, 980]
VIEW_EDGE = 15.0
ARROW_HALF, ARROW_TRACK = 24.0, 28.0


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def clip_line(line, rects):
    pieces = [list(line)]
    for r in rects:
        nxt = []
        for x0, y0, x1, y1 in pieces:
            if y0 == y1:
                if not r[1] - 1 <= y0 <= r[3] + 1:
                    nxt.append([x0, y0, x1, y1]); continue
                if x0 < r[0] - 1:
                    nxt.append([x0, y0, min(x1, r[0] - 1), y1])
                if x1 > r[2] + 1:
                    nxt.append([max(x0, r[2] + 1), y0, x1, y1])
            else:
                if not r[0] - 1 <= x0 <= r[2] + 1:
                    nxt.append([x0, y0, x1, y1]); continue
                if y0 < r[1] - 1:
                    nxt.append([x0, y0, x1, min(y1, r[1] - 1)])
                if y1 > r[3] + 1:
                    nxt.append([x0, max(y0, r[3] + 1), x1, y1])
        pieces = [p for p in nxt if math.hypot(p[2] - p[0], p[3] - p[1]) >= 2]
    return pieces


OUTSIDE = [[-10000, -10000, 10000, VIEW_EDGE], [-10000, 1080 - VIEW_EDGE, 10000, 10000], [-10000, -10000, VIEW_EDGE, 10000], [1920 - VIEW_EDGE, -10000, 10000, 10000]]


def present(inp):
    """inp: screen, centre, size, blockers, active (default True), held, terminal, occluded -> the Combat251Policy target_layout result"""
    if inp.get('active') is False or inp.get('held') or inp.get('terminal'):
        return {'mode': 'hidden', 'reason': 'state-gate', 'lines': []}
    centre = inp['centre']
    if len(centre) != 2 or not all(math.isfinite(x) for x in centre):
        return {'mode': 'hidden', 'reason': 'projection-unknown', 'lines': []}
    cx, cy = centre; screen = inp['screen']
    if screen in ('off', 'behind'):
        if math.hypot(cx - 960, cy - 540) < 1e-6:
            return {'mode': 'hidden', 'reason': 'direction-unknown', 'lines': []}
        return {'mode': 'arrow', 'reason': 'actual-frustum-only', 'lines': []}
    if screen != 'on' or not (0 <= cx <= 1920 and 0 <= cy <= 1080):
        return {'mode': 'hidden', 'reason': 'inconsistent-projection', 'lines': []}
    if inp.get('occluded'):
        return {'mode': 'hidden', 'reason': 'own-hull-occlusion', 'lines': []}
    blockers = list(inp.get('blockers') or [])
    side = min(360, max(56, max(inp['size']) * 1.15)); x0, y0, x1, y1 = cx - side / 2, cy - side / 2, cx + side / 2, cy + side / 2
    n = 16.0
    raw_lines = [[x0, y0, x0 + n, y0], [x0, y0, x0, y0 + n], [x1 - n, y0, x1, y0], [x1, y0, x1, y0 + n],
                 [x0, y1, x0 + n, y1], [x0, y1 - n, x0, y1], [x1 - n, y1, x1, y1], [x1, y1 - n, x1, y1]]
    lines = [q for line in raw_lines for q in clip_line(line, blockers + OUTSIDE)]
    label = None
    for r in ([cx - 75, y1 + 6, cx + 75, y1 + 38], [cx - 75, y0 - 38, cx + 75, y0 - 6], [x1 + 6, cy - 16, x1 + 156, cy + 16], [x0 - 156, cy - 16, x0 - 6, cy + 16]):
        if r[0] >= 16 and r[1] >= 16 and r[2] <= 1904 and r[3] <= 1064 and not any(overlap(r, b) for b in blockers):
            label = r; break
    return {'mode': 'frame' if lines else 'hidden', 'reason': 'true-centre-clipped' if lines else 'under-ui', 'centre': list(centre),
            'rawRect': [x0, y0, x1, y1], 'lines': lines, 'label': label if lines else None}


def place_arrow(centre, behind, blockers, pill_w):
    """arrow on the viewport edge track (edge 15 + track 28) along the bearing from the viewport centre (mirrored when behind), walked
    inward until it clears every opaque rectangle; the distance pill beside it, inward, also clear - else omitted"""
    dx, dy = centre[0] - 960.0, centre[1] - 540.0
    if behind:
        dx, dy = -dx, -dy
    n = math.hypot(dx, dy)
    if not math.isfinite(n) or n < 1e-6:
        return None
    dx, dy = dx / n, dy / n
    tx0, ty0, tx1, ty1 = VIEW_EDGE + ARROW_TRACK, VIEW_EDGE + ARROW_TRACK, 1920 - VIEW_EDGE - ARROW_TRACK, 1080 - VIEW_EDGE - ARROW_TRACK
    ts = [t for t in ((tx1 - 960) / dx if dx > 1e-9 else None, (tx0 - 960) / dx if dx < -1e-9 else None,
                      (ty1 - 540) / dy if dy > 1e-9 else None, (ty0 - 540) / dy if dy < -1e-9 else None) if t is not None and t >= 0]
    t = min(ts)
    while t > 0:
        px, py = 960 + dx * t, 540 + dy * t; a = [px - ARROW_HALF, py - ARROW_HALF, px + ARROW_HALF, py + ARROW_HALF]
        if not any(overlap(a, b) for b in blockers):
            break
        t -= 2.0
    else:
        return None
    out = {'arrow': a, 'angle': math.degrees(math.atan2(dy, dx)), 'pill': None}
    cands = [[px - ARROW_HALF - 8 - pill_w, py - 14, px - ARROW_HALF - 8, py + 14], [px + ARROW_HALF + 8, py - 14, px + ARROW_HALF + 8 + pill_w, py + 14],
             [px - pill_w / 2, py + ARROW_HALF + 6, px + pill_w / 2, py + ARROW_HALF + 34], [px - pill_w / 2, py - ARROW_HALF - 34, px + pill_w / 2, py - ARROW_HALF - 6]]
    cands.sort(key=lambda r: math.hypot((r[0] + r[2]) / 2 - 960, (r[1] + r[3]) / 2 - 540))            # inward first
    for r in cands:
        if r[0] >= 16 and r[1] >= 16 and r[2] <= 1904 and r[3] <= 1064 and not overlap(r, a) and not any(overlap(r, b) for b in blockers):
            out['pill'] = r; break
    return out


def inside_len(line, r):
    """length of an axis-aligned stroke inside the closed rectangle r (0 for every drawn stroke: clip_line leaves a 1 px gap)"""
    x0, y0, x1, y1 = line
    if y0 == y1:
        return max(0.0, min(x1, r[2]) - max(x0, r[0])) if r[1] <= y0 <= r[3] else 0.0
    return max(0.0, min(y1, r[3]) - max(y0, r[1])) if r[0] <= x0 <= r[2] else 0.0


# ---------------------------------------------------------------- C01-I01 measured layout (text widths come from the frozen UI-04 fonts)
TYPE_STEPS = (17.0, 16.5, 16.0, 15.75)                  # the existing 17 pt button type first, never below the 720p primary floor (14 px = 15.75 pt)
SUPPORT_PT = 14.0                                       # UI-04 reason / caption size (12.44 px at 720p, floor 12)
ROW_PAD, ROW_GAP, ROW_INSET = 10.0, 6.0, 4.0            # label padding each side, gap between buttons, row inset inside its bound
BTN_H = 42.0                                            # the UI-04 / installed button height (28 px at 720p)
DOCK_ICON_X, DOCK_BTN_W, DOCK_GAP, DOCK_EDGE = 52.0, 88.0, 8.0, 8.0


def px720(pt):
    return pt * 4.0 / 3.0 * 2.0 / 3.0


def fit_row(labels, width, text_w):
    """the largest type step at which the centred labels (ROW_PAD each side, ROW_GAP between) fit width; (None, needs) when none does"""
    need = {pt: sum(text_w(t, pt) + 2 * ROW_PAD for t in labels) + ROW_GAP * (len(labels) - 1) for pt in TYPE_STEPS}
    return next((pt for pt in TYPE_STEPS if need[pt] <= width + 1e-9), None), need


def actions_layout(labels_worst, labels, text_w):
    """C / X / E in EXISTING_ACTIONS. The type step is fitted on the view's worst-case labels (longest primary) so it does not change between
    states. No fit at the floor -> conflict: the needs are reported and the drawn fallback widens the row to the LEFT by the overflow at the
    seated step (the S2-sea target lies directly below y 260, so the row never grows downward)"""
    inner = EXISTING_ACTIONS[2] - EXISTING_ACTIONS[0] - 2 * ROW_INSET
    pt, need = fit_row(labels_worst, inner, text_w)
    out = {'bound': list(EXISTING_ACTIONS), 'innerWidth': inner, 'needByPt': {'%g' % k: round(v, 1) for k, v in need.items()}, 'conflict': pt is None}
    if pt is None:
        pt = 16.0
        width = need[pt] + 2 * ROW_INSET
        out.update(rect=[EXISTING_ACTIONS[2] - width, EXISTING_ACTIONS[1], EXISTING_ACTIONS[2], EXISTING_ACTIONS[3]], overflowPx=round(need[pt] - inner, 1))
    else:
        out.update(rect=list(EXISTING_ACTIONS), overflowPx=0.0)
    r = out['rect']; ws = [text_w(t, pt) + 2 * ROW_PAD for t in labels]
    extra = (r[2] - r[0] - 2 * ROW_INSET - sum(ws) - ROW_GAP * (len(ws) - 1)) / len(ws); x = r[0] + ROW_INSET; btns = []
    for t, w in zip(labels, ws):
        btns.append({'label': t, 'rect': [x, r[1] + 3, x + w + extra, r[1] + 3 + BTN_H], 'textW': text_w(t, pt)}); x += w + extra + ROW_GAP
    out.update(pt=pt, px720=round(px720(pt), 2), buttons=btns)
    return out


def dock_layout(rect, label, line2, buttons, text_w):
    """the existing intent dock with the response group: icon, one state label (17 pt) and one short second line (track, or the UI-04 reason
    at 14 pt) on the left, the two click-only buttons on the right. Every text is measured; what does not fit is a conflict, never shrunk"""
    x0, y0, x1, y1 = rect; bw = max([DOCK_BTN_W] + [text_w(b, 17.0) + 2 * 14 for b in buttons]) if buttons else 0.0
    bx0 = x1 - DOCK_EDGE - (2 * bw + DOCK_GAP if buttons else 0.0); lx0, lx1 = x0 + DOCK_ICON_X, (bx0 - DOCK_GAP if buttons else x1 - 16)
    by0 = (y0 + y1) / 2 - BTN_H / 2
    out = {'rect': list(rect), 'labelArea': [lx0, y0, lx1, y1], 'label': {'text': label, 'pt': 17.0, 'w': text_w(label, 17.0), 'fits': text_w(label, 17.0) <= lx1 - lx0},
           'buttons': [{'label': b, 'rect': [bx0 + i * (bw + DOCK_GAP), by0, bx0 + i * (bw + DOCK_GAP) + bw, by0 + BTN_H], 'textW': text_w(b, 17.0),
                        'fits': text_w(b, 17.0) + 2 * 14 <= bw} for i, b in enumerate(buttons)],
           'line2': None, 'height': y1 - y0}
    if line2 and line2[0] == 'reason':
        w = text_w(line2[1], SUPPORT_PT); out['line2'] = {'kind': 'reason', 'text': line2[1], 'pt': SUPPORT_PT, 'w': w, 'fits': w <= lx1 - lx0}
    elif line2:
        out['line2'] = {'kind': 'track', 'rect': [lx0, y0 + 39, lx1 - 4, y0 + 47], 'fits': True}
    out['conflict'] = not (out['label']['fits'] and all(b['fits'] for b in out['buttons']) and (out['line2'] is None or out['line2']['fits']))
    return out


def same(a, b, tol=1e-6):
    """compare a present() result with an expected Codex fixture / reference result"""
    if a.get('mode') != b.get('mode') or a.get('reason') != b.get('reason'):
        return False
    for k in ('centre', 'rawRect', 'label'):
        if (b.get(k) is None) != (a.get(k) is None):
            return False
        if b.get(k) is not None and any(abs(x - y) > tol for x, y in zip(a[k], b[k])):
            return False
    la, lb = a.get('lines') or [], b.get('lines') or []
    return len(la) == len(lb) and all(abs(x - y) <= max(tol, 1e-4) for p, q in zip(la, lb) for x, y in zip(p, q))


def compact_mode(M, s, explicit_page):
    """'compact' for a known active encounter in a seated / external view (no terminal / modal / pause) unless the player opened the page;
    'full' for a player-opened page or ordinary navigation (no / unknown / ended encounter); None where the page is not shown"""
    if s['view'] not in ('external', 'seated') or s['terminal'] or not M.hud_on(s):
        return None
    if explicit_page:
        return 'full'
    known_active = M.live(s) and M.known(s) and s['enc']['snapshot']['active'] is True and not s['enc']['result']['ended']
    return 'compact' if known_active else 'full'


BINDINGS = {
    'nav.entries': {'what': 'the six existing route-page tabs (航行 委托 贸易 升级 船员 账本), unchanged entries', 'bounds1080': NAV_ENTRIES, 'installed': True},
    'nav.primary': {'label': 'page primary (导航接管中 / 导航接管 / 重试保存) · C', 'action': 'installed travel / retry per UI-04 page(s)', 'installed': True},
    'nav.stop': {'label': '制动 · X', 'action': 'installed stop', 'installed': True},
    'nav.seat': {'label': '离座 / 进入船内 · E', 'action': 'installed stand / interior', 'installed': True},
    'dock.escape': {'label': '脱离', 'command': 'encounter:escape', 'keys': None, 'clicks': 1, 'availability': 'UI-04 page(s).group buttons (unchanged)', 'installed': False},
    'dock.defend': {'label': '自卫', 'command': 'encounter:defend', 'keys': None, 'clicks': 1, 'availability': 'UI-04 page(s).group buttons (unchanged)', 'installed': False},
}
