# ART-UI-11 MAIN339 r1 (Claude): exec'd after the kit. Installed tab row and CargoBadge (WayfarerWorkbench298.inl DrawWorkbench / CargoBadge):
#   tabs 「航行   F1」「靠港   F2」「作业   F3」 = BenchButton (Style 19, content padding 14 / 9), slot padding right 5, row at Padding(32, 24);
#   the badge follows the last tab, Style 21, ffb547, vertically centred; 限速 whenever UI.Limited (drive limit < 180) and no delivery retry.
# Also the F2 nav rows (as rw_build.py) so every script draws them the same way.
TABS = ['航行   F1', '靠港   F2', '作业   F3']


def tab_boxes(s):
    f = font('Medium', 19, s); h = line_h(f) / s + 18; x = 32.0; out = []
    for n in TABS:
        w = f.getlength(n) / s + 28; out.append((x, 24.0, x + w, 24.0 + h)); x += w + 5
    return out, x


def tab_check(capA, s):
    """predicted vs captured ink left / right of the three tab labels (px); the prediction places the badge"""
    boxes, _ = tab_boxes(s); f = font('Medium', 19, s); dev = []
    A = np.asarray(capA, float).mean(axis=2)
    for (x0, y0, x1, y1), n in zip(boxes, TABS):
        im = Image.new('L', (int(f.getlength(n)) + 20, 80), 0); ImageDraw.Draw(im).text((10, 10), n, font=f, fill=255)
        xx = np.nonzero((np.asarray(im) > 128).any(axis=0))[0] - 10
        band = A[int(32 * s):int(62 * s), int((x0 - 4) * s):int((x1 + 4) * s)] > 120; cx = np.nonzero(band.any(axis=0))[0] + int((x0 - 4) * s)
        dev.append([int(cx.min() - ((x0 + 14) * s + xx.min())), int(cx.max() - ((x0 + 14) * s + xx.max()))])
    return dev


def badge(cv, text='限速'):
    boxes, x = tab_boxes(cv.s); cy = (boxes[0][1] + boxes[0][3]) / 2
    cv.text(text, 'Medium', 21, C['Amber'], x, cy, tag='badge')


def nav_rows(cv, items, selected):
    """the F2 nav rows from 交易 down; cal['navTop'] = top of row index 5 (px), pitch navH + 6"""
    s = cv.s; x0, x1 = col_x('left'); bh = cv.cal['navH'] / s; top5 = cv.cal['navTop'] / s
    for k, cap in enumerate(items):
        y = top5 - (5 - k) * (bh + 6)
        if cap == selected: cv.rect(x0 - 1, y, x1 + 1, y + bh, C['Chosen']); cv.rect(x0 - 1, y, x0 + 3, y + bh, C['Amber']); ink = C['Text']
        else: ink = C['Secondary']
        cv.text(cap, 'Medium', 19, ink, x0 + 13, y + bh / 2, tag='nav:' + cap.split()[0])
