# ART-UI-11 MAIN343 (Claude): re-lettering helpers on installed captures. A captured string is rebuilt on its own pixels (face, px and pen
# origin +-1 px chosen by the mean residual), then new text is drawn with the same face on the same pen line. Text is erased by vertical
# interpolation between the rows just above and below its box, so the panel background and the scene behind it continue.
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def render(text, f):
    w = int(f.getlength(text)) + 40; a, d = f.getmetrics(); im = Image.new('L', (w, a + d + 40), 0); ImageDraw.Draw(im).text((20, 20), text, font=f, fill=255)
    al = np.asarray(im, float) / 255.0; yy, xx = np.nonzero(al > 0.5); return (xx.min() - 20, yy.min() - 20, xx.max() - 20, yy.max() - 20), al


def put(F, text, f, color, ox, oy):
    """draw text with pen origin (ox, oy) in px on a float array; returns the ink box"""
    bb, al = render(text, f); X0, Y0 = int(round(ox)) - 20, int(round(oy)) - 20; h, w = al.shape
    F[Y0:Y0 + h, X0:X0 + w] = F[Y0:Y0 + h, X0:X0 + w] * (1 - al[..., None]) + np.array(color, float) * al[..., None]
    return (int(round(ox)) + bb[0], int(round(oy)) + bb[1], int(round(ox)) + bb[2], int(round(oy)) + bb[3])


def erase(F, ex, fill=None):
    X0, Y0, X1, Y1 = ex
    if fill is not None: F[Y0:Y1, X0:X1] = fill; return
    top, bot = F[Y0 - 1, X0:X1].copy(), F[Y1, X0:X1].copy(); t = ((np.arange(Y0, Y1) - (Y0 - 1)) / (Y1 - Y0 + 1))[:, None, None]
    F[Y0:Y1, X0:X1] = top[None] * (1 - t) + bot[None] * t


def mask(reg, dark, thr):
    L = reg.astype(float).mean(axis=2); return (L < thr) if dark else (L > thr)


def measure(A, s, win, dark=False, thr=100):
    X0, Y0, X1, Y1 = [int(round(v * s)) for v in win]; m = mask(A[Y0:Y1, X0:X1], dark, thr)
    yy, xx = np.nonzero(m); return (X0 + int(xx.min()), Y0 + int(yy.min()), X0 + int(xx.max()), Y0 + int(yy.max()))


def fit(A, s, win, texts, faces, dark=False, fill=None, thr=100):
    """texts: one string or candidates (e.g. different spacing); faces: {name: ttf path}"""
    A = np.asarray(A, float); cb = measure(A, s, win, dark, thr); ex = (cb[0] - 3, cb[1] - 3, cb[2] + 4, cb[3] + 4); reg = A[ex[1]:ex[3], ex[0]:ex[2]]
    m = mask(reg, dark, thr); col = reg[m].min(axis=0) if dark else reg[m].max(axis=0)
    M = 60; lx, ly = ex[0] - M, ex[1] - M
    Ap = np.pad(A, ((M, M), (M, M), (0, 0)), mode='edge'); bg = Ap[ly + M:ex[3] + 2 * M, lx + M:ex[2] + 2 * M].copy()   # padded: works at the screen edge
    erase(bg, (ex[0] - lx, ex[1] - ly, ex[2] - lx, ex[3] - ly), fill); best = None
    for text in ([texts] if isinstance(texts, str) else texts):
        for face, path in faces.items():
            for px in range(int(10 * s), int(44 * s) + 1):
                f = ImageFont.truetype(path, px); bb, al = render(text, f)
                if abs((bb[2] - bb[0]) - (cb[2] - cb[0])) + abs((bb[3] - bb[1]) - (cb[3] - cb[1])) > 2: continue
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        P = bg.copy(); ox, oy = cb[0] - bb[0] + dx, cb[1] - bb[1] + dy; put(P, text, f, col, ox - lx, oy - ly)
                        res = float(np.abs(P[ex[1] - ly:ex[3] - ly, ex[0] - lx:ex[2] - lx] - reg).mean())
                        if best is None or res < best['res']:
                            best = {'res': res, 'face': face, 'px': px, 'f': f, 'ox': ox, 'oy': oy, 'col': col, 'ex': ex, 'bb': bb, 'text': text, 'ink': cb}
    assert best is not None, ('no fit', texts, win)
    return best


def right_of(o):
    """the right ink edge a right-aligned replacement keeps"""
    return o['ox'] + o['bb'][2]


def erase_glyphs(F, A, box, thr=90, dil=2, gap=6):
    """erase only the glyph pixels inside box (px): the text mask, dilated, is filled column by column by interpolating between the
    nearest unmasked pixels above and below, so scene lines crossing the text continue; returns one box per text line"""
    X0, Y0, X1, Y1 = box; A = np.asarray(A, float); m = mask(A[Y0:Y1, X0:X1], False, thr); d = m.copy()
    for _ in range(dil):
        e = d.copy(); e[1:] |= d[:-1]; e[:-1] |= d[1:]; e[:, 1:] |= d[:, :-1]; e[:, :-1] |= d[:, 1:]; d = e
    sub = F[Y0:Y1, X0:X1]
    for x in range(d.shape[1]):
        col = d[:, x]; y = 0
        while y < len(col):
            if not col[y]: y += 1; continue
            y0 = y
            while y < len(col) and col[y]: y += 1
            a = sub[y0 - 1, x].copy() if y0 > 0 else sub[y, x].copy(); b = sub[y, x].copy() if y < len(col) else a
            t = ((np.arange(y0, y) - (y0 - 1)) / (y - y0 + 1))[:, None]; sub[y0:y, x] = a[None] * (1 - t) + b[None] * t
    out = []; rows = np.nonzero(d.any(axis=1))[0]
    if len(rows):
        groups = [[rows[0], rows[0]]]
        for yy in rows[1:]:
            if yy - groups[-1][1] <= gap: groups[-1][1] = yy
            else: groups.append([yy, yy])
        for g0, g1 in groups:
            cols = np.nonzero(d[g0:g1 + 1].any(axis=0))[0]; out.append((X0 + int(cols.min()), Y0 + g0, X0 + int(cols.max()) + 1, Y0 + g1 + 1))
    return out


def erase_text(F, A, box, thr=90, pad=3, gap=6):
    """erase every text line inside box (px): rows with bright pixels grouped into lines, each line's box erased by interpolation"""
    X0, Y0, X1, Y1 = box; m = mask(np.asarray(A, float)[Y0:Y1, X0:X1], False, thr); rows = np.nonzero(m.any(axis=1))[0]; out = []
    if not len(rows): return out
    groups = [[rows[0], rows[0]]]
    for y in rows[1:]:
        if y - groups[-1][1] <= gap: groups[-1][1] = y
        else: groups.append([y, y])
    for g0, g1 in groups:
        cols = np.nonzero(m[g0:g1 + 1].any(axis=0))[0]; ex = (X0 + int(cols.min()) - pad, Y0 + g0 - pad, X0 + int(cols.max()) + pad + 1, Y0 + g1 + pad + 1)
        erase(F, ex); out.append(ex)
    return out
