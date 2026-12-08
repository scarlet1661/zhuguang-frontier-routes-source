# ART-GP-009-P1 encounter HUD kit builder (CPU only).
#   1. sprite geometry from gp009_spec.json -> svg/<name>.svg (editable vector source)
#   2. svg/ -> textures/<name>.png, rasterised back from the SVG text (RGBA8, straight alpha, RGB bled)
#   3. reused GP007 icons and existing HUD icons / brushes -> reused-assets.json (exact path + SHA-256, read only)
#   4. layout.json: anchors, offsets, nine-slice margins, min sizes, layers, clip, shownWhen, state mapping,
#      protected HUD areas (measured) and the encounter field, resolved for 1920x1080 / 2560x1440 / 3440x1440
# Usage: python gp009_build.py <spec json> <out dir> <gameplay-art root> <freight-art-v132 staging/hud> <hud-measure.json>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gp009_svg as V


def clip_halfplane(poly, nx, ny, c):
    """Keep the part of a convex polygon with nx*x + ny*y <= c (Sutherland-Hodgman, one plane)."""
    out = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        fp, fq = nx * p[0] + ny * p[1] - c, nx * q[0] + ny * q[1] - c
        if fp <= 0:
            out.append(p)
        if (fp < 0 < fq) or (fq < 0 < fp):
            t = fp / (fp - fq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def inset_convex(pts, d):
    """Offset a convex counter-clockwise-or-clockwise polygon inward by d."""
    P = np.asarray(pts, float)
    n = len(P)
    area = 0.5 * sum(P[i, 0] * P[(i + 1) % n, 1] - P[(i + 1) % n, 0] * P[i, 1] for i in range(n))
    s = 1.0 if area > 0 else -1.0
    lines = []
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        t = (b - a) / np.linalg.norm(b - a)
        nrm = np.array([-t[1], t[0]]) * s           # inward normal
        lines.append((a + nrm * d, t))
    out = []
    for i in range(n):
        (p1, t1), (p2, t2) = lines[i - 1], lines[i]
        A = np.array([t1, -t2]).T
        k = np.linalg.solve(A, p2 - p1)
        out.append(tuple(p1 + t1 * k[0]))
    return out


def mirror(poly, w, h, fx, fy):
    return [((w - x) if fx else x, (h - y) if fy else y) for x, y in poly]


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def sprite_frame(sp, tok):
    w, h = sp['px']
    e = sp['margin'] + sp['outline']
    c, L, ch = sp['core'], sp['arm'], sp['chamfer']
    corner = lambda arm: [(e + ch, e), (e + arm, e), (e + arm, e + c), (e + c, e + c), (e + c, e + arm), (e, e + arm), (e, e + ch)]
    pieces = [corner(L)]
    if sp['dashed']:
        ca, g = sp['cornerArm'], sp['gap']
        pieces = [corner(ca), rect(e + ca + g, e, e + L, e + c), rect(e, e + ca + g, e + c, e + L)]
    polys = []
    for fx, fy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        polys += [mirror(p, w, h, fx, fy) for p in pieces]
    paths = [([p], True) for p in polys]
    oc, oa = tok['outline']
    return [dict(id='outline', kind='stroke', paths=paths, color=oc, opacity=oa, width=2 * sp['outline']),
            dict(id='core', kind='fill', paths=paths, color='#FFFFFF', opacity=1.0)]


def chevron(sp):
    w, h = sp['px']
    cx, cy = w / 2.0, h / 2.0
    return [(cx + sp['tip'], cy), (cx + sp['back'], cy - sp['half']), (cx + sp['notch'], cy), (cx + sp['back'], cy + sp['half'])]


def dash_polyline(pts, dash, gap):
    """Split a closed polyline into open dashes along its arc length."""
    P = [np.array(p, float) for p in pts] + [np.array(pts[0], float)]
    segs = [(P[i], P[i + 1]) for i in range(len(P) - 1)]
    total = sum(np.linalg.norm(b - a) for a, b in segs)
    period = dash + gap
    n = max(1, int(round(total / period)))
    scale = total / (n * period)                      # stretch so the pattern closes evenly
    dash, gap = dash * scale, gap * scale

    def at(s):
        for a, b in segs:
            l = np.linalg.norm(b - a)
            if s <= l:
                return a + (b - a) * (s / l)
            s -= l
        return P[-1]

    def corners_between(s0, s1):
        out, acc = [], 0.0
        for a, b in segs[:-1]:
            acc += np.linalg.norm(b - a)
            if s0 < acc < s1:
                out.append(acc)
        return out

    out = []
    for k in range(n):
        s0 = k * (dash + gap) + gap / 2
        s1 = s0 + dash
        ss = [s0] + corners_between(s0, s1) + [s1]
        out.append([tuple(at(s)) for s in ss])
    return out


def sprite_arrow(sp, tok):
    pts = chevron(sp)
    oc, oa = tok['outline']
    if sp['style'] == 'solid':
        paths = [([pts], True)]
        return [dict(id='outline', kind='stroke', paths=paths, color=oc, opacity=oa, width=2 * sp['outline']),
                dict(id='core', kind='fill', paths=paths, color='#FFFFFF', opacity=1.0)]
    if sp['style'] == 'hollow':
        paths = [([pts], True)]
    else:
        paths = [([d], False) for d in dash_polyline(pts, sp['dash'], sp['gap'])]
    return [dict(id='outline', kind='stroke', paths=paths, color=oc, opacity=oa, width=sp['core'] + 2 * sp['outline']),
            dict(id='core', kind='stroke', paths=paths, color='#FFFFFF', opacity=1.0, width=sp['core'])]


def colour(tok, key):
    return tok[key] if key in tok else [key, 1.0]


def sprite_plate(sp, tok):
    w, h = sp['px']
    i, cut, sw = sp['inset'], sp['cut'], sp['strokeWidth']
    outer = [(i + cut, i), (w - i, i), (w - i, h - i - cut), (w - i - cut, h - i), (i, h - i), (i, i + cut)]
    mid = inset_convex(outer, sw / 2.0)
    fc, fa = colour(tok, sp['fill'])
    scol = colour(tok, sp['stroke'])[0]
    return [dict(id='fill', kind='fill', paths=[([outer], True)], color=fc, opacity=fa),
            dict(id='edge', kind='stroke', paths=[([mid], True)], color=scol, opacity=sp['strokeOpacity'], width=sw)]


def sprite_hatch(sp, tok):
    w, h = sp['px']
    i, P, sw = sp['inset'], sp['period'], sp['stripe']
    box = rect(-P - h, i, w + P + h, h - i) if sp['tile'] else rect(i, i, w - i, h - i)
    polys = []
    for k in range(-((w + h) // P) - 3, (w + h) // P + 4):
        a = k * P
        poly = clip_halfplane(box, -1, -1, -a)          # x + y >= a
        poly = clip_halfplane(poly, 1, 1, a + sw)       # x + y <= a + sw
        if len(poly) >= 3:
            polys.append(poly)
    return [dict(id='hatch', kind='fill', paths=[([p], True) for p in polys], color='#FFFFFF', opacity=1.0)]


def sprite_dash(sp, tok):
    x0, x1 = sp['x']
    polys, y = [], sp['y0']
    while y < sp['y1']:
        polys.append(rect(x0, y, x1, min(y + sp['dash'], sp['y1'])))
        y += sp['dash'] + sp['gap']
    return [dict(id='dash', kind='fill', paths=[([p], True) for p in polys], color='#FFFFFF', opacity=1.0)]


KINDS = {'frame': sprite_frame, 'arrow': sprite_arrow, 'plate': sprite_plate, 'hatch': sprite_hatch, 'dash': sprite_dash}


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def edge_val(e, W, H):
    a, v = e
    return {'L': 0, 'R': W, 'C': W / 2.0, 'T': 0, 'B': H, 'M': H / 2.0}[a] + v


def resolve(edges, W, H):
    (ex0, ex1), (ey0, ey1) = edges['x'], edges['y']
    return [edge_val(ex0, W, H), edge_val(ey0, W, H), edge_val(ex1, W, H), edge_val(ey1, W, H)]


def res_table(rect_slate, W, H, dpi):
    return {'slate': [round(v, 2) for v in rect_slate],
            'px': [round(v * dpi, 1) for v in rect_slate],
            'norm': [round(rect_slate[0] / W, 5), round(rect_slate[1] / H, 5), round(rect_slate[2] / W, 5), round(rect_slate[3] / H, 5)]}


def fixed_rect(el, W, H):
    ax, ay = el['anchor']; px, py = el['alignment']; ox, oy = el['offset']; w, h = el['size']
    x = ax * W + ox - px * w
    y = ay * H + oy - py * h
    return [x, y, x + w, y + h]


def main(spec_path, out, ga_root, hud_root, measure_path):
    spec = json.load(open(spec_path, encoding='utf-8'))
    tok = spec['tokens']
    os.makedirs(os.path.join(out, 'source', 'svg'), exist_ok=True)
    os.makedirs(os.path.join(out, 'textures'), exist_ok=True)
    brushes = {}
    for name, sp in spec['sprites'].items():
        layers = KINDS[sp['kind']](sp, tok)
        w, h = sp['px']
        svg = V.to_svg(name, w, h, layers, comment=sp['brush'].get('tint', ''))
        sp_path = os.path.join(out, 'source', 'svg', name + '.svg')
        open(sp_path, 'w', encoding='utf-8', newline='\n').write(svg)
        W2, H2, parsed = V.parse_svg(open(sp_path, encoding='utf-8').read())
        img = V.rasterize(W2, H2, parsed)
        if sp['kind'] == 'hatch' and sp.get('tile'):
            img = V.bleed(img, tile_x=True)
        Image.fromarray(img, 'RGBA').save(os.path.join(out, 'textures', name + '.png'), optimize=True)
        b = dict(sp['brush'])
        b.update({'file': 'textures/%s.png' % name, 'source': 'source/svg/%s.svg' % name, 'sizePx': [w, h],
                  'imageSize': [w / spec['units']['texturePxPerSlate'], h / spec['units']['texturePxPerSlate']]})
        if b.get('drawAs') == 'Box':
            m = b.pop('margin')
            b['margin'] = {'left': m, 'top': m, 'right': m, 'bottom': m}
            b['marginSlate'] = [m * b['imageSize'][0], m * b['imageSize'][1]]
            b['minSize'] = [2 * m * b['imageSize'][0], 2 * m * b['imageSize'][1]]
        brushes[name] = b
        print('sprite', name, w, h)

    # reused assets: exact path + SHA, verified against the GP007 composite index
    reuse = spec['reuse']
    idx_path = os.path.join(ga_root, reuse['gp007']['index'])
    idx = json.load(open(idx_path, encoding='utf-8'))
    assets = []
    for n in reuse['gp007']['names']:
        key = 'icons/%d/%s.png' % (reuse['gp007']['size'], n)
        ent = idx['files'][key]
        rel = '%s/%s' % (reuse['gp007']['layers'][ent['layer']], key)
        p = os.path.join(ga_root, rel)
        h = sha(p)
        if h != ent['sha256']:
            sys.exit('GP007 icon hash mismatch: %s' % rel)
        im = Image.open(p)
        assets.append({'key': n, 'kind': 'gp007-icon', 'layer': ent['layer'], 'path': 'Starship-Interior/artifacts/gameplay-art/' + rel,
                       'sha256': h, 'sizePx': list(im.size), 'indexEntry': key})
    hud_rel = 'Starship-Interior/artifacts/' + reuse['hud']['root']
    for n in reuse['hud']['icons48']:
        p = os.path.join(hud_root, 'assets', 'icons', '48', n + '.png')
        assets.append({'key': n, 'kind': 'hud-icon', 'path': '%s/icons/48/%s.png' % (hud_rel, n), 'sha256': sha(p),
                       'sizePx': list(Image.open(p).size), 'runtimeBrush': 'icon_%s (%s/Icons/%s)' % (n, reuse['hud']['runtimeRoot'], n)})
    hud_tokens = json.load(open(os.path.join(hud_root, 'tokens.json'), encoding='utf-8'))['components']['brushes']
    for n in reuse['hud']['brushes']:
        p = os.path.join(hud_root, 'assets', 'brushes', n + '.png')
        t = hud_tokens[n]
        assets.append({'key': n, 'kind': 'hud-brush', 'path': '%s/brushes/%s.png' % (hud_rel, n), 'sha256': sha(p), 'sizePx': list(Image.open(p).size),
                       'drawAs': t['drawAs'], 'margin': t['margin'], 'tint': t['tint'], 'runtimeBrush': '%s (%s/Brushes/%s)' % (n, reuse['hud']['runtimeRoot'], n)})
    reused = {'note': 'Every icon / brush this kit uses but does not draw. Paths are relative to the 游戏 folder; all files were read only. GP007 icons are resolved through icon-composite-r3.json (one layer per name).',
              'gp007Index': {'path': 'Starship-Interior/artifacts/gameplay-art/' + reuse['gp007']['index'], 'sha256': sha(idx_path)},
              'gp007Layers': reuse['gp007']['layers'],
              'hudTokens': {'path': hud_rel.rsplit('/assets', 1)[0] + '/tokens.json', 'sha256': sha(os.path.join(hud_root, 'tokens.json'))},
              'assets': assets}
    json.dump(reused, open(os.path.join(out, 'reused-assets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # layout
    meas = json.load(open(measure_path, encoding='utf-8'))
    res_list = []
    for pw, ph in spec['resolutions']:
        dpi = min(pw, ph) / 1080.0
        res_list.append({'id': '%dx%d' % (pw, ph), 'px': [pw, ph], 'dpi': round(dpi, 4), 'slate': [round(pw / dpi, 2), round(ph / dpi, 2)]})
    protected = {}
    for pid, p in spec['protected'].items():
        if pid.startswith('note'):
            continue
        ent = {k: v for k, v in p.items()}
        ent['perResolution'] = {}
        for r in res_list:
            W, H = r['slate']
            ent['perResolution'][r['id']] = res_table(resolve(p, W, H), W, H, r['dpi'])
        protected[pid] = ent
    field = dict(spec['field'])
    field['perResolution'] = {}
    track = {}
    inset = spec['placement']['trackInset']
    for r in res_list:
        W, H = r['slate']
        fr = resolve(spec['field'], W, H)
        field['perResolution'][r['id']] = res_table(fr, W, H, r['dpi'])
        track[r['id']] = res_table([fr[0] + inset, fr[1] + inset, fr[2] - inset, fr[3] - inset], W, H, r['dpi'])
    field['arrowTrackCentres'] = track
    elements = {}
    for eid, el in spec['elements'].items():
        e = dict(el)
        if isinstance(el['anchor'], list):
            e['perResolution'] = {}
            for r in res_list:
                W, H = r['slate']
                e['perResolution'][r['id']] = res_table(fixed_rect(el, W, H), W, H, r['dpi'])
            e['maxRectPerResolution'] = {}
            for r in res_list:
                W, H = r['slate']
                big = dict(el, size=el['maxSize'])
                e['maxRectPerResolution'][r['id']] = [round(v, 2) for v in fixed_rect(big, W, H)]
        elements[eid] = e
    measured = {'source': 'reports/hud-measure.json', 'shots': meas['shots'], 'panels': meas['panels'],
                'note': 'Reference-screenshot coordinates (rectPx, screenshot pixels) and reference-resolution coordinates (rectSlate = 1920x1080 Slate units). Normalised coordinates per resolution are under protected.*.perResolution.*.norm.'}
    layout = {
        'id': spec['id'], 'task': spec['task'], 'kind': 'encounter HUD layout (design candidate)',
        'candidateOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False,
        'units': spec['units'], 'resolutions': res_list,
        'views': {'pilot': 'Seated or External (flight control view): all encounter elements',
                  'walking': 'inside the ship on foot: threat strip, component and escape docks only; no world-projected frame or arrow',
                  'terminal': 'at a ship terminal screen: as walking',
                  'modal': 'pause / map / report / menus: every encounter element hidden'},
        'protected': protected, 'measured': measured, 'field': field,
        'elements': elements, 'placement': spec['placement'], 'brushes': brushes,
        'reusedAssets': 'reused-assets.json', 'states': spec['states'], 'dynamicFields': spec['dynamicFields'],
        'copy': {k: v for k, v in spec['copy'].items() if k != 'sampleOnly'},
        'tokens': spec['tokens'], 'fonts': spec['fonts'],
        'layers': 'Higher draws on top. Existing HUD panels keep their own order; encounter elements never overlap them (field and docks are outside every protected area), so relative order only matters among encounter elements: frame 20 < tag 21 < arrow / pill 22 < strip / docks 30.',
    }
    json.dump(layout, open(os.path.join(out, 'layout.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('layout ok:', len(protected), 'protected,', len(elements), 'elements,', len(assets), 'reused assets')


if __name__ == '__main__':
    main(*sys.argv[1:6])
