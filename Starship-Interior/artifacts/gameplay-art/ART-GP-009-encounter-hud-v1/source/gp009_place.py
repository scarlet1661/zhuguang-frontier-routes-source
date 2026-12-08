# ART-GP-009-P1: reference implementation of the layout rules in layout.json (Slate units).
# Used by the sample sheets and by the checks, so both exercise exactly the documented placement.
import math


def slate_size(layout, rid):
    r = next(r for r in layout['resolutions'] if r['id'] == rid)
    return r['slate'][0], r['slate'][1], r['dpi']


def protected_rects(layout, rid, view):
    return {k: v['perResolution'][rid]['slate'] for k, v in layout['protected'].items() if view in v['views']}


def field_rect(layout, rid):
    return layout['field']['perResolution'][rid]['slate']


def fixed_rect(layout, eid, rid, size=None):
    el = layout['elements'][eid]
    W, H, _ = slate_size(layout, rid)
    ax, ay = el['anchor']; px, py = el['alignment']; ox, oy = el['offset']
    w, h = size or el['size']
    x = ax * W + ox - px * w
    y = ay * H + oy - py * h
    return [x, y, x + w, y + h]


def strip_rect(layout, rid, width):
    el = layout['elements']['encounter.threat_strip']
    w = min(max(width, el['minSize'][0]), el['maxSize'][0])
    return fixed_rect(layout, 'encounter.threat_strip', rid, (w, el['size'][1]))


def inter(a, b):
    return [max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])]


def area(r):
    return max(0.0, r[2] - r[0]) * max(0.0, r[3] - r[1])


def overlaps(a, b, eps=1e-6):
    r = inter(a, b)
    return r[2] - r[0] > eps and r[3] - r[1] > eps


def inside(a, b, eps=1e-6):
    return a[0] >= b[0] - eps and a[1] >= b[1] - eps and a[2] <= b[2] + eps and a[3] <= b[3] + eps


def place_target(layout, rid, centre, proj_size, tag_w, behind=False):
    """Return dict(mode='frame', frame, frameClipped, tag) or dict(mode='arrow', ...) per layout.json."""
    P = layout['placement']
    F = field_rect(layout, rid)
    cx, cy = centre
    if behind or not (F[0] <= cx <= F[2] and F[1] <= cy <= F[3]):
        return place_arrow(layout, rid, centre, tag_w, behind)
    s = min(max(proj_size * P['frameScale'], P['frameMin']), P['frameMax'])
    fr = [cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2]
    clipped = inter(fr, F)
    tw = min(max(tag_w, P['tagMinWidth']), P['tagMaxWidth'])
    th, g = P['tagHeight'], P['tagGap']
    tx = min(max(cx - tw / 2, F[0]), F[2] - tw)
    below = clipped[3] + g
    above = clipped[1] - g - th
    if below + th <= F[3]:
        ty, where = below, 'below'
    elif above >= F[1]:
        ty, where = above, 'above'
    else:
        ty, where = max(F[1], min(clipped[3] - th - 4, F[3] - th)), 'inside'
    return {'mode': 'frame', 'frame': fr, 'frameClipped': clipped, 'tag': [tx, ty, tx + tw, ty + th], 'tagWhere': where, 'size': s}


def place_arrow(layout, rid, target, pill_w, behind=False):
    P = layout['placement']
    F = field_rect(layout, rid)
    fcx, fcy = (F[0] + F[2]) / 2, (F[1] + F[3]) / 2
    dx, dy = target[0] - fcx, target[1] - fcy
    if behind:
        dx, dy = -dx, -dy
    n = math.hypot(dx, dy) or 1.0
    dx, dy = dx / n, dy / n
    ins = P['trackInset']
    hw, hh = (F[2] - F[0]) / 2 - ins, (F[3] - F[1]) / 2 - ins
    tx = hw / abs(dx) if abs(dx) > 1e-9 else float('inf')
    ty = hh / abs(dy) if abs(dy) > 1e-9 else float('inf')
    t = min(tx, ty)
    ax, ay = fcx + dx * t, fcy + dy * t
    a = P['arrowSize'] / 2
    arrow = [ax - a, ay - a, ax + a, ay + a]
    pw = min(max(pill_w, P['pillMinWidth']), P['pillMaxWidth'])
    ph = P['pillHeight']
    if tx <= ty:   # left / right edge: pill beside the arrow, inward
        sx = -1 if dx > 0 else 1
        pcx = ax + sx * (a + P['pillGapSide'] + pw / 2)
        pcy = ay
    else:          # top / bottom edge: pill below / above the arrow, inward
        sy = -1 if dy > 0 else 1
        pcx = ax
        pcy = ay + sy * (a + P['pillGapVertical'] + ph / 2)
    px0 = min(max(pcx - pw / 2, F[0]), F[2] - pw)
    py0 = min(max(pcy - ph / 2, F[1]), F[3] - ph)
    pill = [px0, py0, px0 + pw, py0 + ph]
    return {'mode': 'arrow', 'arrow': arrow, 'pill': pill, 'angle': math.degrees(math.atan2(dy, dx)), 'centre': (ax, ay),
            'edge': 'side' if tx <= ty else 'topbottom'}
