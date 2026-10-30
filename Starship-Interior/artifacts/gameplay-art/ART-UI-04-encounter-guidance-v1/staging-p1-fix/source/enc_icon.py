# ART-UI-04-P1 (Claude): the one new graphic - the assisted self-defence intent icon (MAIN241 formalDelivery.newGraphics).
# Meaning: the defend response the captain chose and the backend accepted. Shape: a shield outline with its left half filled - not a
# weapon or turret (the GP007 dmg_weapon_* icons mean the own ship's weapon component state), no crosshair, lock bracket or impact mark.
# Source of truth is the SVG (64-unit grid, same 4.2 stroke as the GP007 r3 icons); PNGs are rasterised from the SVG text itself:
# 16x supersampled polygon / round-joined stroke coverage, box-averaged to linear alpha. Single colour (white, tinted at runtime),
# RGBA8 straight alpha, RGB 255 everywhere (transparent texels carry the visible colour, so there is no dark fringe), outer 2 px alpha 0.
# Usage: python enc_icon.py <out dir>    (writes svg/enc_intent_defend.svg, icons/64/..., icons/48/...)
import sys, os, re, math
import numpy as np
from PIL import Image, ImageDraw

NAME = 'enc_intent_defend'
STROKE = 4.2
OUTER = 'M 15.5 15 L 18.5 12 L 45.5 12 L 48.5 15 L 48.5 30 Q 48.5 45 32 54 Q 15.5 45 15.5 30 Z'
INNER = 'M 21.5 18 L 32 18 L 32 46.5 Q 21.5 40.5 21.5 30 Z'
SIZES = (64, 48)


def svg_text():
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!-- ART-UI-04-P1 assisted self-defence intent icon: shield outline + left half filled. 64-unit grid; white, tinted at runtime (Slate ColorAndOpacity). -->\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">\n'
            '  <path id="outline" d="%s" fill="none" stroke="#FFFFFF" stroke-width="%g" stroke-linejoin="round" stroke-linecap="round"/>\n'
            '  <path id="half" d="%s" fill="#FFFFFF" stroke="none"/>\n'
            '</svg>\n') % (OUTER, STROKE, INNER)


def flatten(d, seg=24):
    """M / L / Q / Z path data -> closed point list."""
    tok = re.findall(r'[MLQZ]|-?\d+(?:\.\d+)?', d)
    pts, i, cur = [], 0, None
    while i < len(tok):
        t = tok[i]
        if t in ('M', 'L'):
            cur = (float(tok[i + 1]), float(tok[i + 2])); pts.append(cur); i += 3
        elif t == 'Q':
            c = (float(tok[i + 1]), float(tok[i + 2])); e = (float(tok[i + 3]), float(tok[i + 4]))
            for k in range(1, seg + 1):
                u = k / seg
                pts.append(((1 - u) ** 2 * cur[0] + 2 * (1 - u) * u * c[0] + u * u * e[0], (1 - u) ** 2 * cur[1] + 2 * (1 - u) * u * c[1] + u * u * e[1]))
            cur = e; i += 5
        elif t == 'Z':
            i += 1
        else:
            raise ValueError('unsupported path token ' + t)
    return pts


def raster(svg, size, ss=16):
    """Rasterise the SVG paths (fill or round-joined stroke) to an RGBA8 straight-alpha image of size x size."""
    k = size / 64.0 * ss
    m = Image.new('L', (size * ss, size * ss), 0); d = ImageDraw.Draw(m)
    for attrs in re.findall(r'<path ([^>]*)/>', svg):
        dd = re.search(r'\bd="([^"]+)"', attrs).group(1)
        pts = [(x * k, y * k) for x, y in flatten(dd)]
        fill = re.search(r'fill="([^"]+)"', attrs).group(1)
        sw = re.search(r'stroke-width="([^"]+)"', attrs)
        if fill != 'none':
            d.polygon(pts, fill=255)
        if sw:
            w = float(sw.group(1)) * k; r = w / 2
            ring = pts + [pts[0]]
            for a, b in zip(ring[:-1], ring[1:]):
                d.line([a, b], fill=255, width=int(round(w)))
            for x, y in pts:
                d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    a = np.asarray(m, np.float64).reshape(size, ss, size, ss).mean((1, 3))
    alpha = np.round(a).astype(np.uint8)
    rgba = np.dstack([np.full((size, size), 255, np.uint8)] * 3 + [alpha])
    return Image.fromarray(rgba, 'RGBA')


def main(out):
    os.makedirs(os.path.join(out, 'svg'), exist_ok=True)
    svg = svg_text()
    p = os.path.join(out, 'svg', NAME + '.svg')
    open(p, 'w', encoding='utf-8', newline='\n').write(svg)
    for n in SIZES:
        os.makedirs(os.path.join(out, 'icons', str(n)), exist_ok=True)
        raster(open(p, encoding='utf-8').read(), n).save(os.path.join(out, 'icons', str(n), NAME + '.png'), optimize=True)
    print('ENC_ICON_OK', p)


if __name__ == '__main__':
    main(sys.argv[1])
