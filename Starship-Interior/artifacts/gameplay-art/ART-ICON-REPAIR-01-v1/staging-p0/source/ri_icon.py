# ART-ICON-REPAIR-01 (Claude, MAIN398): three repair-action icons - 复位 / 换件 / 港修 - in the ART-UI-04 enc_intent_defend stroke
# language: 64-unit grid, one white outline path (stroke 4.2, round joins and caps, 3-unit chamfers on frame corners) plus one filled
# sub-shape. Action categories only (not damage levels):
#   repair_reset    open circular arrow (outline) + arrowhead (fill). No coin, card, part or box: reset costs nothing and uses no part.
#   repair_replace  open-top bay (outline) with the module inside (fill), one arrow out and one arrow in above it. No coin or cash mark.
#   repair_yard     dock crane: ground line, mast, jib, brace and hoist line (outline) over a freighter hull (fill). No price tag, tick, clock
#                   or open sign: it names the place, it does not promise a priced or open service.
# The three outlines differ in silhouette (round / square bay / crane), so they read without colour.
# PNGs are rasterised from the SVG text itself (paths parsed from the written file; M / L / Q / A / Z, open and closed subpaths):
# 16 x 16 exact-geometry samples per pixel (fill = even-odd inside test, stroke = distance to the outline polyline <= 2.1, which is the
# round join / cap stroke), averaged to linear alpha. ART-UI-04 enc_icon.py drew the same shapes with PIL polygons, whose inclusive edges
# add about 1/16 px; sampling has no such bias. RGBA8 straight alpha, RGB 255 everywhere (no dark fringe when tinted), outermost 2 px
# alpha 0 at every size (all ink inside 5..59 units; 32 px = 2 units per pixel).
# Usage: python ri_icon.py <out dir>    writes svg/*.svg, png/{64,48,32}/*.png, data/icons.json
import sys, os, re, math, json
import numpy as np
from PIL import Image, ImageDraw

STROKE = 4.2
SIZES = (64, 48, 32)
ICONS = {
    'repair_reset': {
        'label': '复位', 'meaning': 'reset / re-arm a tripped system in place; no cost, no part',
        'outline': 'M 47.455 29.859 A 16 16 0 1 1 30.605 18.061',
        'fill': 'M 38.575 17.364 L 30.082 12.084 L 31.128 24.038 Z',
        'parts': 'open 280-degree arc, centre (32, 34) r 16, gap at the upper right; arrowhead at the top pointing clockwise'},
    'repair_replace': {
        'label': '换件', 'meaning': 'swap a module: old part out, new part in; no cash mark',
        'outline': 'M 12 27 L 12 48 L 15 51 L 49 51 L 52 48 L 52 27 M 24 23 L 24 9 M 19 14 L 24 9 L 29 14 M 40 9 L 40 23 M 35 18 L 40 23 L 45 18',
        'fill': 'M 24 29 L 40 29 L 43 32 L 43 42 L 40 45 L 24 45 L 21 42 L 21 32 Z',
        'parts': 'open-top bay with chamfered floor corners; module (3-unit chamfers) inside; up arrow (out) left, down arrow (in) right'},
    'repair_yard': {
        'label': '港修', 'meaning': 'the dock / yard as the place of repair; no price, no tick, no open sign',
        'outline': 'M 54 55 L 14 55 L 14 15 L 17 12 L 50 12 M 14 26 L 28 12 M 44 12 L 44 27',
        'fill': 'M 21 37 L 30 37 L 30 32 L 38 32 L 38 37 L 56 37 L 51 48 L 25 48 Z',
        'parts': 'ground line, mast and jib (3-unit chamfer) with a brace and a hoist line; a freighter hull in side view (raked ends, aft bridge block) '
                 'under the jib - no single pointed end, so it does not read as a price tag'},
}


def svg_text(name, ic):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!-- ART-ICON-REPAIR-01 %s (%s): %s. 64-unit grid, stroke 4.2 like ART-UI-04 enc_intent_defend; white, tinted at runtime. -->\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">\n'
            '  <path id="outline" d="%s" fill="none" stroke="#FFFFFF" stroke-width="%g" stroke-linejoin="round" stroke-linecap="round"/>\n'
            '  <path id="fill" d="%s" fill="#FFFFFF" stroke="none"/>\n'
            '</svg>\n') % (name, ic['label'], ic['parts'], ic['outline'], STROKE, ic['fill'])


def _arc(p0, r, large, sweep, p1, seg_deg=4.0):
    """SVG elliptical-arc endpoint form with rx = ry = r and no rotation -> points after p0 (spec F.6.5)."""
    x1p, y1p = (p0[0] - p1[0]) / 2.0, (p0[1] - p1[1]) / 2.0
    lam = (x1p * x1p + y1p * y1p) / (r * r)
    if lam > 1: r *= math.sqrt(lam)
    num = r * r * r * r - r * r * y1p * y1p - r * r * x1p * x1p; den = r * r * y1p * y1p + r * r * x1p * x1p
    co = math.sqrt(max(0.0, num / den)) * (-1 if large == sweep else 1)
    cxp, cyp = co * y1p, -co * x1p; cx, cy = cxp + (p0[0] + p1[0]) / 2.0, cyp + (p0[1] + p1[1]) / 2.0
    a0 = math.atan2((y1p - cyp) / r, (x1p - cxp) / r); a1 = math.atan2((-y1p - cyp) / r, (-x1p - cxp) / r); da = a1 - a0
    if sweep and da < 0: da += 2 * math.pi
    if not sweep and da > 0: da -= 2 * math.pi
    n = max(2, int(math.ceil(abs(math.degrees(da)) / seg_deg)))
    return [(cx + r * math.cos(a0 + da * k / n), cy + r * math.sin(a0 + da * k / n)) for k in range(1, n + 1)]


def subpaths(d, seg=24):
    """M / L / Q / A / Z path data -> [(points, closed)]"""
    tok = re.findall(r'[MLQAZ]|-?\d+(?:\.\d+)?', d); out, pts, i, cur, closed = [], [], 0, None, False
    def flush():
        if pts: out.append((list(pts), closed))
    while i < len(tok):
        t = tok[i]
        if t == 'M':
            flush(); pts, closed = [], False; cur = (float(tok[i + 1]), float(tok[i + 2])); pts.append(cur); i += 3
        elif t == 'L':
            cur = (float(tok[i + 1]), float(tok[i + 2])); pts.append(cur); i += 3
        elif t == 'Q':
            c = (float(tok[i + 1]), float(tok[i + 2])); e = (float(tok[i + 3]), float(tok[i + 4]))
            for k in range(1, seg + 1):
                u = k / seg; pts.append(((1 - u) ** 2 * cur[0] + 2 * (1 - u) * u * c[0] + u * u * e[0], (1 - u) ** 2 * cur[1] + 2 * (1 - u) * u * c[1] + u * u * e[1]))
            cur = e; i += 5
        elif t == 'A':
            r, rx2, rot, la, sw, x, y = (float(v) for v in tok[i + 1:i + 8]); assert r == rx2 and rot == 0, 'circular arcs only'
            pts += _arc(cur, r, int(la), int(sw), (x, y)); cur = (x, y); i += 8
        elif t == 'Z':
            closed = True; i += 1
        else:
            raise ValueError('unsupported path token ' + t)
    flush(); return out


def raster(svg, size, ss=16):
    """Exact-geometry point sampling: ss x ss samples per pixel at cell centres; a sample is ink when it lies in a fill polygon (even-odd)
    or within stroke-width / 2 of the outline polylines (= round joins and caps). No rasteriser edge bias; alpha = sample mean."""
    g = (np.arange(size * ss) + 0.5) / ss * (64.0 / size); X, Y = np.meshgrid(g, g); px, py = X.ravel(), Y.ravel(); ink = np.zeros(px.shape, bool)
    for attrs in re.findall(r'<path ([^>]*)/>', svg):
        dd = re.search(r'\bd="([^"]+)"', attrs).group(1); fill = re.search(r'fill="([^"]+)"', attrs).group(1); sw = re.search(r'stroke-width="([^"]+)"', attrs)
        for pts, closed in subpaths(dd):
            P = np.array(pts, np.float64)
            if fill != 'none':
                inside = np.zeros(px.shape, bool)
                for (x1, y1), (x2, y2) in zip(P, np.roll(P, -1, 0)):
                    if y1 == y2: continue
                    c = ((y1 > py) != (y2 > py)) & (px < (x2 - x1) * (py - y1) / (y2 - y1) + x1); inside ^= c
                ink |= inside
            if sw:
                h = float(sw.group(1)) / 2.0; R = np.vstack([P, P[:1]]) if closed else P; d2 = np.full(px.shape, np.inf)
                for (x1, y1), (x2, y2) in zip(R[:-1], R[1:]):
                    dx, dy = x2 - x1, y2 - y1; L2 = dx * dx + dy * dy
                    t = np.clip(((px - x1) * dx + (py - y1) * dy) / L2, 0.0, 1.0) if L2 > 0 else 0.0
                    ex, ey = px - (x1 + t * dx), py - (y1 + t * dy); np.minimum(d2, ex * ex + ey * ey, out=d2)
                ink |= d2 <= h * h
    a = ink.reshape(size, ss, size, ss).mean((1, 3)) * 255.0; alpha = np.round(a).astype(np.uint8)
    return Image.fromarray(np.dstack([np.full((size, size), 255, np.uint8)] * 3 + [alpha]), 'RGBA')


def ink_units(ic):
    """ink extent in grid units: outline points grown by half the stroke, fill points as they are"""
    xs, ys = [], []
    for pts, _ in subpaths(ic['outline']): xs += [x - STROKE / 2 for x, _ in pts] + [x + STROKE / 2 for x, _ in pts]; ys += [y - STROKE / 2 for _, y in pts] + [y + STROKE / 2 for _, y in pts]
    for pts, _ in subpaths(ic['fill']): xs += [x for x, _ in pts]; ys += [y for _, y in pts]
    return [round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)]


def main(out):
    for sub in ('svg', 'data'): os.makedirs(os.path.join(out, sub), exist_ok=True)
    rep = {'strokeUnits': STROKE, 'grid': 64, 'sizes': list(SIZES), 'method': '16x supersampled coverage from the SVG text, box average, RGBA8 straight alpha, RGB 255', 'icons': {}}
    masks = {}
    for name, ic in ICONS.items():
        svg = svg_text(name, ic); p = os.path.join(out, 'svg', name + '.svg'); open(p, 'w', encoding='utf-8', newline='\n').write(svg)
        e = {'label': ic['label'], 'meaning': ic['meaning'], 'parts': ic['parts'], 'inkUnits': ink_units(ic), 'png': {}}
        for n in SIZES:
            os.makedirs(os.path.join(out, 'png', str(n)), exist_ok=True); im = raster(open(p, encoding='utf-8').read(), n)
            f = os.path.join(out, 'png', str(n), name + '.png'); im.save(f, optimize=True)
            chk = Image.open(f); arr = np.asarray(chk); al = arr[..., 3]
            border = np.concatenate([al[:2].ravel(), al[-2:].ravel(), al[:, :2].ravel(), al[:, -2:].ravel()])
            ys, xs = np.nonzero(al)
            e['png'][str(n)] = {'mode': chk.mode, 'size': list(chk.size), 'rgbAll255': bool((arr[..., :3] == 255).all()), 'border2pxMaxAlpha': int(border.max()),
                                'inkBoxPx': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], 'opaquePx': int((al == 255).sum()), 'coverage': round(float(al.sum()) / 255.0 / (n * n), 4)}
            masks[(name, n)] = al.astype(np.float64) / 255.0
        rep['icons'][name] = e
    names = list(ICONS); rep['distinct'] = {}
    for n in SIZES:                                               # silhouette difference without colour: soft IoU of alpha masks
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                A, B = masks[(a, n)], masks[(b, n)]; rep['distinct']['%s|%s@%d' % (a, b, n)] = round(float(np.minimum(A, B).sum() / np.maximum(A, B).sum()), 4)
    ok = all(v['rgbAll255'] and v['border2pxMaxAlpha'] == 0 and v['mode'] == 'RGBA' for e in rep['icons'].values() for v in e['png'].values())
    rep['pass'] = ok
    json.dump(rep, open(os.path.join(out, 'data', 'icons.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    print('RI_ICON', 'PASS' if ok else 'FAIL', json.dumps({k: v['inkUnits'] for k, v in rep['icons'].items()}), json.dumps(rep['distinct']))


if __name__ == '__main__':
    main(sys.argv[1])
