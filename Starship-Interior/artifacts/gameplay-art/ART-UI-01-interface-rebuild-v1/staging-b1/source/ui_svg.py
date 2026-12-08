# ART-UI-01 (copied from ART-GP-009-P1 gp009_svg.py; the frozen package is untouched): polygon SVG writer / reader and a
# signed-distance rasteriser (CPU, numpy only).
# The SVG files in source/textures-svg/ are the editable vector source; textures are rasterised from them (not from Python shapes),
# so the PNG and the SVG cannot drift. Supported subset: <g> groups carrying fill / fill-opacity / stroke /
# stroke-opacity / stroke-width, and <path d> made of straight segments (M L H V Z, absolute or relative).
# Strokes use round joins and round caps, which is exactly what a distance field gives.
import re
import numpy as np


def hex_rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def path_d(polys, closed=True):
    out = []
    for p in polys:
        out.append('M %s' % ' L '.join('%g %g' % (round(x, 4), round(y, 4)) for x, y in p) + (' Z' if closed else ''))
    return ' '.join(out)


def to_svg(name, w, h, layers, comment=''):
    """layers: list of dict(id, kind 'fill'|'stroke', paths [(polys, closed)], color, opacity, width)."""
    s = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<!-- %s: ART-GP-009-P1 encounter HUD sprite. %s Units: texture px (2 px per Slate unit). -->' % (name, comment),
         '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (w, h, w, h)]
    for L in layers:
        if L['kind'] == 'fill':
            s.append('  <g id="%s" fill="%s" fill-opacity="%g" stroke="none">' % (L['id'], L['color'], L['opacity']))
        else:
            s.append('  <g id="%s" fill="none" stroke="%s" stroke-opacity="%g" stroke-width="%g" stroke-linejoin="round" stroke-linecap="round">'
                     % (L['id'], L['color'], L['opacity'], L['width']))
        for polys, closed in L['paths']:
            s.append('    <path d="%s"/>' % path_d(polys, closed))
        s.append('  </g>')
    s.append('</svg>')
    return '\n'.join(s) + '\n'


_NUM = r'[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?'


def _parse_d(d):
    toks = re.findall(r'[MLHVZmlhvz]|' + _NUM, d)
    subs, cur, closed, x, y, cmd, i = [], None, [], 0.0, 0.0, None, 0
    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            cmd = t
            i += 1
            if cmd in 'Zz':
                if cur:
                    subs.append((cur, True))
                    x, y = cur[0]
                cur = None
                continue
            continue
        if cmd in 'Mm':
            nx, ny = float(toks[i]), float(toks[i + 1]); i += 2
            if cmd == 'm' and cur is not None:
                nx, ny = x + nx, y + ny
            elif cmd == 'm':
                nx, ny = x + nx, y + ny
            if cur:
                subs.append((cur, False))
            cur = [(nx, ny)]
            x, y = nx, ny
            cmd = 'L' if cmd == 'M' else 'l'
        elif cmd in 'Ll':
            nx, ny = float(toks[i]), float(toks[i + 1]); i += 2
            if cmd == 'l':
                nx, ny = x + nx, y + ny
            cur.append((nx, ny)); x, y = nx, ny
        elif cmd in 'Hh':
            nx = float(toks[i]); i += 1
            x = x + nx if cmd == 'h' else nx
            cur.append((x, y))
        elif cmd in 'Vv':
            ny = float(toks[i]); i += 1
            y = y + ny if cmd == 'v' else ny
            cur.append((x, y))
        else:
            raise ValueError('unsupported path command %r' % cmd)
    if cur:
        subs.append((cur, False))
    return subs


def parse_svg(text):
    m = re.search(r'<svg[^>]*\bwidth="(\d+)"[^>]*\bheight="(\d+)"', text)
    w, h = int(m.group(1)), int(m.group(2))
    layers = []
    for g in re.finditer(r'<g\b([^>]*)>(.*?)</g>', text, re.S):
        attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', g.group(1)))
        paths = [_parse_d(d) for d in re.findall(r'<path\b[^>]*\bd="([^"]*)"', g.group(2))]
        if attrs.get('stroke', 'none') != 'none':
            layers.append(dict(id=attrs.get('id', ''), kind='stroke', color=attrs['stroke'], opacity=float(attrs.get('stroke-opacity', 1)),
                               width=float(attrs.get('stroke-width', 1)), paths=paths))
        if attrs.get('fill', 'none') != 'none':
            layers.append(dict(id=attrs.get('id', ''), kind='fill', color=attrs['fill'], opacity=float(attrs.get('fill-opacity', 1)), paths=paths))
    return w, h, layers


def _seg_dist(px, py, subs):
    d = np.full(px.shape, np.inf)
    for pts, closed in subs:
        P = np.asarray(pts, float)
        A = P if closed else P[:-1]
        B = np.roll(P, -1, 0) if closed else P[1:]
        for (ax, ay), (bx, by) in zip(A, B):
            ex, ey = bx - ax, by - ay
            ll = ex * ex + ey * ey
            t = np.clip(((px - ax) * ex + (py - ay) * ey) / ll, 0, 1) if ll > 0 else 0.0
            d = np.minimum(d, np.hypot(px - ax - t * ex, py - ay - t * ey))
    return d


def _inside(px, py, subs):
    ins = np.zeros(px.shape, bool)
    for pts, closed in subs:
        P = np.asarray(pts, float)
        for (ax, ay), (bx, by) in zip(P, np.roll(P, -1, 0)):
            c = ((ay > py) != (by > py)) & (px < (bx - ax) * (py - ay) / np.where(by == ay, 1e-12, by - ay) + ax)
            ins ^= c
    return ins


def rasterize(w, h, layers, ss=4):
    """Return straight-alpha RGBA uint8 (h, w, 4). Supersample ss x ss, premultiplied box filter, then RGB bleed."""
    W, H = w * ss, h * ss
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    px, py = (xx + 0.5) / ss, (yy + 0.5) / ss          # sample centres in texture px
    acc = np.zeros((H, W, 4))                          # premultiplied rgb + alpha
    for L in layers:
        col = np.array(hex_rgb(L['color']))
        for subs in L['paths']:
            dist = _seg_dist(px, py, subs) * ss        # in supersample px
            if L['kind'] == 'fill':
                closed = [s for s in subs if s[1]] or subs
                sd = np.where(_inside(px, py, closed), -dist, dist)
                a = np.clip(0.5 - sd, 0, 1)
            else:
                a = np.clip(0.5 - (dist - L['width'] * ss / 2.0), 0, 1)
            a = a * L['opacity']
            acc[..., :3] = col * a[..., None] + acc[..., :3] * (1 - a[..., None])
            acc[..., 3] = a + acc[..., 3] * (1 - a)
    pre = acc.reshape(h, ss, w, ss, 4).mean((1, 3))
    alpha = pre[..., 3]
    rgb = np.where(alpha[..., None] > 0, pre[..., :3] / np.maximum(alpha[..., None], 1e-9), 0)
    out = np.zeros((h, w, 4), np.uint8)
    out[..., 3] = np.round(alpha * 255).astype(np.uint8)
    out[..., :3] = np.round(np.clip(rgb, 0, 1) * 255).astype(np.uint8)
    return bleed(out)


def bleed(img, tile_x=False):
    """Fill RGB of alpha-0 texels from visible neighbours (4-neighbour dilation) so filtering never pulls in black."""
    rgb = img[..., :3].astype(float)
    known = img[..., 3] > 0
    if not known.any():
        return img
    for _ in range(img.shape[0] + img.shape[1]):
        if known.all():
            break
        acc = np.zeros_like(rgb); cnt = np.zeros(known.shape)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = np.roll(known, (dy, dx), (0, 1)); c = np.roll(rgb, (dy, dx), (0, 1))
            if not tile_x:
                if dx == 1: k[:, 0] = False
                if dx == -1: k[:, -1] = False
            if dy == 1: k[0, :] = False
            if dy == -1: k[-1, :] = False
            acc += c * k[..., None]; cnt += k
        new = (~known) & (cnt > 0)
        rgb[new] = acc[new] / cnt[new][:, None]
        known = known | new
    out = img.copy()
    out[..., :3] = np.where(img[..., 3:4] > 0, img[..., :3], np.round(rgb).astype(np.uint8))
    return out
