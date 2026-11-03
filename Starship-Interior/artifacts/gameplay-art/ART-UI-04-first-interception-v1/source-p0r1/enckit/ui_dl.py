# ART-UI-01: display lists -> editable SVG and PNG from the same primitives (CPU, PIL + numpy).
# Units are design units (screen px for cockpit screens, Slate units for HUD); render(scale) maps them to pixels.
# Primitives (dicts): rect, line, poly, text, image, hatch. Colours are '#RRGGBB' with a separate alpha.
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_FILES = {}
_font_cache = {}


def set_fonts(font_dir, files):
    for k, v in files.items():
        FONT_FILES[k] = os.path.join(font_dir, v)


def font(weight, px):
    key = (weight, max(1, int(round(px))))
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(FONT_FILES[weight], key[1])
    return _font_cache[key]


def text_w(s, weight, size):
    """Advance width in design units for a font size in design units (measured at 4x for precision)."""
    return font(weight, size * 4).getlength(s) / 4.0


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ---------------------------------------------------------------- primitive helpers
def rect(x0, y0, x1, y1, fill=None, stroke=None, width=0, cut=0, dash=None, alpha=1.0, salpha=1.0, id=None):
    return dict(k='rect', r=[x0, y0, x1, y1], fill=fill, stroke=stroke, width=width, cut=cut, dash=dash, alpha=alpha, salpha=salpha, id=id)


def line(x0, y0, x1, y1, color, width=1, alpha=1.0, id=None):
    return dict(k='line', p=[x0, y0, x1, y1], color=color, width=width, alpha=alpha, id=id)


def poly(pts, fill=None, stroke=None, width=0, alpha=1.0, id=None):
    return dict(k='poly', pts=[tuple(p) for p in pts], fill=fill, stroke=stroke, width=width, alpha=alpha, id=id)


def text(x, y, s, size, color, weight='regular', anchor='l', alpha=1.0, field=None, id=None):
    """y is the vertical centre of the line; anchor l / m / r horizontally."""
    return dict(k='text', x=x, y=y, s=s, size=size, color=color, weight=weight, anchor=anchor, alpha=alpha, field=field, id=id)


def image(x0, y0, x1, y1, path, tint=None, alpha=1.0, angle=0.0, id=None, add=False, crop=None):
    # ART-UI-04: add = additive blend (GP008 effect sprites); crop = source box (one flip-book cell)
    return dict(k='image', r=[x0, y0, x1, y1], path=path, tint=tint, alpha=alpha, angle=angle, id=id, add=add, crop=crop)


def nine(x0, y0, x1, y1, path, src_margin, dst_margin, tint=None, alpha=1.0, id=None):
    """ART-UI-04: Slate Box brush (nine-slice) - corners keep dst_margin design units, edges and centre stretch."""
    return dict(k='nine', r=[x0, y0, x1, y1], path=path, sm=src_margin, dm=dst_margin, tint=tint, alpha=alpha, id=id)


def tile(x0, y0, x1, y1, path, tile_w, tint=None, alpha=1.0, id=None):
    """ART-UI-04: horizontally tiled image (GP009 FillHatch), tile_w design units per repeat."""
    return dict(k='tile', r=[x0, y0, x1, y1], path=path, tw=tile_w, tint=tint, alpha=alpha, id=id)


def hatch(x0, y0, x1, y1, color, period=10, width=3, alpha=1.0, id=None):
    return dict(k='hatch', r=[x0, y0, x1, y1], color=color, period=period, width=width, alpha=alpha, id=id)


def shift(dl, dx, dy):
    """Copy of a display list moved by (dx, dy)."""
    out = []
    for p in dl:
        q = dict(p)
        if 'r' in q:
            q['r'] = [q['r'][0] + dx, q['r'][1] + dy, q['r'][2] + dx, q['r'][3] + dy]
        if 'p' in q:
            q['p'] = [q['p'][0] + dx, q['p'][1] + dy, q['p'][2] + dx, q['p'][3] + dy]
        if 'pts' in q:
            q['pts'] = [(x + dx, y + dy) for x, y in q['pts']]
        if q['k'] == 'text':
            q['x'] += dx; q['y'] += dy
        out.append(q)
    return out


def chamfer(r, c):
    x0, y0, x1, y1 = r
    if c <= 0:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return [(x0 + c, y0), (x1, y0), (x1, y1 - c), (x1 - c, y1), (x0, y1), (x0, y0 + c)]


# ---------------------------------------------------------------- SVG
def _c(h):
    return h if h.startswith('#') else '#' + h


def to_svg(dl, w, h, title='', rel=''):
    defs, body, n = [], [], 0
    for p in dl:
        k = p['k']
        ida = ' id="%s"' % p['id'] if p.get('id') else ''
        if k == 'rect':
            pts = chamfer(p['r'], p['cut'])
            d = 'M ' + ' L '.join('%g %g' % q for q in pts) + ' Z'
            fill = 'fill="%s" fill-opacity="%g"' % (_c(p['fill']), p['alpha']) if p['fill'] else 'fill="none"'
            st = ''
            if p['stroke']:
                st = ' stroke="%s" stroke-opacity="%g" stroke-width="%g"' % (_c(p['stroke']), p['salpha'], p['width'])
                if p['dash']:
                    st += ' stroke-dasharray="%g %g"' % tuple(p['dash'])
            body.append('<path%s d="%s" %s%s/>' % (ida, d, fill, st))
        elif k == 'line':
            x0, y0, x1, y1 = p['p']
            body.append('<line%s x1="%g" y1="%g" x2="%g" y2="%g" stroke="%s" stroke-opacity="%g" stroke-width="%g"/>' % (ida, x0, y0, x1, y1, _c(p['color']), p['alpha'], p['width']))
        elif k == 'poly':
            d = 'M ' + ' L '.join('%g %g' % q for q in p['pts']) + ' Z'
            fill = 'fill="%s" fill-opacity="%g"' % (_c(p['fill']), p['alpha']) if p['fill'] else 'fill="none"'
            st = ' stroke="%s" stroke-width="%g"' % (_c(p['stroke']), p['width']) if p['stroke'] else ''
            body.append('<path%s d="%s" %s%s/>' % (ida, d, fill, st))
        elif k == 'text':
            anc = {'l': 'start', 'm': 'middle', 'r': 'end'}[p['anchor']]
            wt = {'regular': 400, 'medium': 500, 'bold': 700}[p['weight']]
            s = p['s'].replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            fld = ' data-field="%s"' % p['field'] if p.get('field') else ''
            body.append('<text%s%s x="%g" y="%g" font-family="HarmonyOS Sans SC" font-weight="%d" font-size="%g" fill="%s" fill-opacity="%g" text-anchor="%s" dominant-baseline="central">%s</text>'
                        % (ida, fld, p['x'], p['y'], wt, p['size'], _c(p['color']), p['alpha'], anc, s))
        elif k == 'image':
            x0, y0, x1, y1 = p['r']
            href = os.path.relpath(p['path'], rel).replace('\\', '/') if rel else p['path'].replace('\\', '/')
            tr = ' transform="rotate(%g %g %g)"' % (p['angle'], (x0 + x1) / 2, (y0 + y1) / 2) if p['angle'] else ''
            tint = ' data-tint="%s"' % p['tint'] if p['tint'] else ''
            if p.get('add'):
                tint += ' style="mix-blend-mode:screen"'
            if p.get('crop'):
                tint += ' data-crop="%s"' % ','.join('%g' % v for v in p['crop'])
            body.append('<image%s%s x="%g" y="%g" width="%g" height="%g" href="%s" opacity="%g"%s/>' % (ida, tint, x0, y0, x1 - x0, y1 - y0, href, p['alpha'], tr))
        elif k in ('nine', 'tile'):                                     # ART-UI-04: brush metadata kept for Slate
            x0, y0, x1, y1 = p['r']
            href = os.path.relpath(p['path'], rel).replace('\\', '/') if rel else p['path'].replace('\\', '/')
            meta = ' data-nine-slice="%g" data-margin="%g"' % (p['sm'], p['dm']) if k == 'nine' else ' data-tile-width="%g"' % p['tw']
            tint = ' data-tint="%s"' % p['tint'] if p['tint'] else ''
            body.append('<image%s%s%s x="%g" y="%g" width="%g" height="%g" href="%s" opacity="%g" preserveAspectRatio="none"/>' % (ida, meta, tint, x0, y0, x1 - x0, y1 - y0, href, p['alpha']))
        elif k == 'hatch':
            n += 1
            pid = 'hatch%d' % n
            defs.append('<pattern id="%s" patternUnits="userSpaceOnUse" width="%g" height="%g" patternTransform="rotate(45)"><rect width="%g" height="%g" fill="%s" fill-opacity="%g"/></pattern>'
                        % (pid, p['period'], p['period'], p['width'], p['period'], _c(p['color']), p['alpha']))
            x0, y0, x1, y1 = p['r']
            body.append('<rect%s x="%g" y="%g" width="%g" height="%g" fill="url(#%s)"/>' % (ida, x0, y0, x1 - x0, y1 - y0, pid))
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<!-- ART-UI-01 %s. Text is a live field (data-field) or fixed copy; images are reused icons or kit textures (data-tint = runtime tint). -->' % title,
           '<svg xmlns="http://www.w3.org/2000/svg" width="%g" height="%g" viewBox="0 0 %g %g">' % (w, h, w, h)]
    if defs:
        out.append('<defs>' + ''.join(defs) + '</defs>')
    out += ['  ' + b for b in body]
    out.append('</svg>')
    return '\n'.join(out) + '\n'


# ---------------------------------------------------------------- PNG
_img_cache = {}


def _load(path):
    if path not in _img_cache:
        _img_cache[path] = Image.open(path).convert('RGBA')
    return _img_cache[path]


def _tinted(img, tint, alpha):
    a = np.asarray(img).astype(np.float32)
    if tint:
        a[..., :3] *= np.array(rgb(tint), np.float32) / 255.0
    a[..., 3] *= alpha
    return Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8), 'RGBA')


def _blend(canvas, layer, x, y):
    x, y = int(round(x)), int(round(y))
    if x < 0 or y < 0:                                                   # ART-UI-04: clip layers that start off the canvas
        layer = layer.crop((max(0, -x), max(0, -y), layer.width, layer.height)); x, y = max(0, x), max(0, y)
    if layer.width and layer.height and x < canvas.width and y < canvas.height:
        canvas.alpha_composite(layer, dest=(x, y))


def _add(canvas, layer, x, y):
    """ART-UI-04: additive blend of a straight-alpha sprite (RGB x A) onto the canvas, clipped to it."""
    x, y = int(round(x)), int(round(y))
    a = np.asarray(layer).astype(np.float32)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(canvas.width, x + layer.width), min(canvas.height, y + layer.height)
    if x1 <= x0 or y1 <= y0:
        return
    sub = a[y0 - y:y1 - y, x0 - x:x1 - x]
    c = np.asarray(canvas.crop((x0, y0, x1, y1))).astype(np.float32)
    add = sub[..., :3] * (sub[..., 3:4] / 255.0)
    ca = c[..., 3:4] / 255.0
    rgb = c[..., :3] * ca + add                                          # premultiplied sum
    na = np.maximum(ca, np.clip(add.max(-1, keepdims=True) / 255.0, 0, 1))
    out = np.concatenate([np.where(na > 0, rgb / np.maximum(na, 1e-6), 0), na * 255], -1)
    canvas.paste(Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8), 'RGBA'), (x0, y0))


def _nine(img, w, h, sm, dm):
    """ART-UI-04: nine-slice an RGBA brush (source margin sm as a fraction of the source size) to w x h px with dm px corners."""
    W, H = img.size; mx, my = int(round(sm * W)), int(round(sm * H)); d = min(dm, w // 2, h // 2)
    out = Image.new('RGBA', (max(1, w), max(1, h)), (0, 0, 0, 0))
    xs = [(0, mx, 0, d), (mx, W - mx, d, w - d), (W - mx, W, w - d, w)]
    ys = [(0, my, 0, d), (my, H - my, d, h - d), (H - my, H, h - d, h)]
    for sx0, sx1, dx0, dx1 in xs:
        for sy0, sy1, dy0, dy1 in ys:
            if dx1 > dx0 and dy1 > dy0:
                out.paste(img.crop((sx0, sy0, sx1, sy1)).convert('RGBa').resize((dx1 - dx0, dy1 - dy0), Image.LANCZOS).convert('RGBA'), (dx0, dy0))
    return out


def render(dl, w, h, scale=1.0, ss=2, bg=None):
    """Render a display list to an RGBA image of size (w*scale, h*scale); shapes and text are drawn at ss x then reduced."""
    S = scale * ss
    W, H = int(round(w * scale)), int(round(h * scale))
    canvas = Image.new('RGBA', (W * ss, H * ss), bg or (0, 0, 0, 0))
    for p in dl:
        k = p['k']
        if k in ('rect', 'poly', 'line', 'hatch'):
            if k == 'rect':
                pts = [(x * S, y * S) for x, y in chamfer(p['r'], p['cut'])]
            elif k == 'poly':
                pts = [(x * S, y * S) for x, y in p['pts']]
            elif k == 'line':
                pts = [(p['p'][0] * S, p['p'][1] * S), (p['p'][2] * S, p['p'][3] * S)]
            else:
                x0, y0, x1, y1 = [v * S for v in p['r']]
                pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            pad = int(max(p.get('width', 0), 1) * S) + 2
            bx0, by0 = int(min(q[0] for q in pts)) - pad, int(min(q[1] for q in pts)) - pad
            bx1, by1 = int(max(q[0] for q in pts)) + pad + 1, int(max(q[1] for q in pts)) + pad + 1
            if bx1 <= bx0 or by1 <= by0:
                continue
            layer = Image.new('RGBA', (bx1 - bx0, by1 - by0), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)
            loc = [(x - bx0, y - by0) for x, y in pts]
            if k == 'rect' or k == 'poly':
                if p['fill']:
                    d.polygon(loc, fill=rgb(p['fill']) + (int(round(255 * p['alpha'])),))
                if p['stroke'] and p['width'] > 0:
                    sw = max(1, int(round(p['width'] * S)))
                    col = rgb(p['stroke']) + (int(round(255 * p.get('salpha', 1.0))),)
                    ring = loc + [loc[0]]
                    if p.get('dash'):
                        dl_, gp = [v * S for v in p['dash']]
                        for a, b in zip(ring[:-1], ring[1:]):
                            L = math.hypot(b[0] - a[0], b[1] - a[1]); t = 0.0
                            while t < L:
                                e = min(t + dl_, L)
                                d.line([(a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L), (a[0] + (b[0] - a[0]) * e / L, a[1] + (b[1] - a[1]) * e / L)], fill=col, width=sw)
                                t += dl_ + gp
                    else:
                        d.line(ring, fill=col, width=sw, joint='curve')
            elif k == 'line':
                d.line(loc, fill=rgb(p['color']) + (int(round(255 * p['alpha'])),), width=max(1, int(round(p['width'] * S))))
            else:
                per, sw = p['period'] * S, p['width'] * S
                Wl, Hl = layer.size
                col = rgb(p['color']) + (int(round(255 * p['alpha'])),)
                k0 = -int(Hl / per) - 2
                x = k0 * per
                while x < Wl + Hl:
                    d.polygon([(x, Hl), (x + sw * 1.414, Hl), (x + sw * 1.414 + Hl, 0), (x + Hl, 0)], fill=col)
                    x += per * 1.414
                m = Image.new('L', layer.size, 0)
                ImageDraw.Draw(m).polygon(loc, fill=255)
                a = np.asarray(layer).copy(); a[..., 3] = (a[..., 3].astype(np.uint16) * np.asarray(m) // 255).astype(np.uint8)
                layer = Image.fromarray(a, 'RGBA')
            _blend(canvas, layer, bx0, by0)
        elif k == 'text':
            f = font(p['weight'], p['size'] * S)
            tw = f.getlength(p['s'])
            asc, desc = f.getmetrics()
            x = p['x'] * S - {'l': 0, 'm': tw / 2, 'r': tw}[p['anchor']]
            y = p['y'] * S
            lw, lh = int(tw) + 8, asc + desc + 8
            layer = Image.new('RGBA', (lw, lh), (0, 0, 0, 0))
            ImageDraw.Draw(layer).text((4, 4), p['s'], font=f, fill=rgb(p['color']) + (int(round(255 * p['alpha'])),), anchor='la')
            # vertical centre: CJK glyphs sit about 0.40 em above the baseline
            base = 4 + asc
            vis_c = base - 0.40 * p['size'] * S
            _blend(canvas, layer, x - 4, y - vis_c)
        elif k == 'image':
            x0, y0, x1, y1 = [v * S for v in p['r']]
            src = _load(p['path'])
            if p.get('crop'):
                src = src.crop(tuple(int(v) for v in p['crop']))
            im = src.convert('RGBa').resize((max(1, int(round(x1 - x0))), max(1, int(round(y1 - y0)))), Image.LANCZOS)
            if p['angle']:
                im = im.rotate(-p['angle'], resample=Image.BICUBIC, expand=bool(p.get('add')))
            im = _tinted(im.convert('RGBA'), p['tint'], p['alpha'])
            if p.get('add'):                                             # ART-UI-04: additive (RGB x A added), centred on the box
                cx, cy = (x0 + x1) / 2 - im.width / 2, (y0 + y1) / 2 - im.height / 2
                _add(canvas, im, cx, cy)
            else:
                _blend(canvas, im, x0, y0)
        elif k == 'nine':
            x0, y0, x1, y1 = [v * S for v in p['r']]
            im = _nine(_load(p['path']), int(round(x1 - x0)), int(round(y1 - y0)), p['sm'], max(1, int(round(p['dm'] * S))))
            _blend(canvas, _tinted(im, p['tint'], p['alpha']), x0, y0)
        elif k == 'tile':
            x0, y0, x1, y1 = [v * S for v in p['r']]
            src = _load(p['path']); th = max(1, int(round(y1 - y0))); tw = max(1, int(round(p['tw'] * S)))
            cell = src.convert('RGBa').resize((tw, th), Image.LANCZOS).convert('RGBA')
            strip_ = Image.new('RGBA', (max(1, int(round(x1 - x0))), th), (0, 0, 0, 0))
            for xx in range(0, strip_.width, tw):
                strip_.paste(cell, (xx, 0))
            _blend(canvas, _tinted(strip_, p['tint'], p['alpha']), x0, y0)
    if ss > 1:
        canvas = canvas.convert('RGBa').resize((W, H), Image.LANCZOS).convert('RGBA')
    return canvas


def inpaint(img, mask, iters=60):
    """Fill masked pixels by multi-scale diffusion from the surrounding image (used only to remove the old HUD from captures)."""
    a = np.asarray(img.convert('RGB')).astype(np.float32)
    m = np.asarray(mask).astype(bool)
    levels = []
    A, M = a, m
    while min(A.shape[:2]) > 16:
        levels.append((A, M))
        h2, w2 = A.shape[0] // 2, A.shape[1] // 2
        Ak = (~M).astype(np.float32)[:h2 * 2, :w2 * 2]
        Aa = A[:h2 * 2, :w2 * 2] * Ak[..., None]
        s = Aa.reshape(h2, 2, w2, 2, 3).sum((1, 3)); c = Ak.reshape(h2, 2, w2, 2).sum((1, 3))
        A = np.where(c[..., None] > 0, s / np.maximum(c[..., None], 1), 0)
        M = c == 0
    levels.append((A, M))
    cur = None
    for A, M in reversed(levels):
        X = A.copy()
        if cur is not None:
            up = np.repeat(np.repeat(cur, 2, 0), 2, 1)
            up = np.pad(up, ((0, max(0, X.shape[0] - up.shape[0])), (0, max(0, X.shape[1] - up.shape[1])), (0, 0)), mode='edge')[:X.shape[0], :X.shape[1]]
            X[M] = up[M]
        elif M.any():
            X[M] = A[~M].mean(0) if (~M).any() else 0
        for _ in range(iters):
            P = np.pad(X, ((1, 1), (1, 1), (0, 0)), mode='edge')
            avg = (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]) / 4
            X[M] = avg[M]
        cur = X
    return Image.fromarray(np.clip(cur, 0, 255).astype(np.uint8), 'RGB')
