# ART-UI-07-BERTH-HANDOFF (Claude, MAIN305): backdrops from the real client frames of one BR-002 run (Berth305/r2 handoff-frames.json:
# Wayfarer-Preview-305-r2 Shipping at 720p and 1080p, seat view throughout), each checked against the SHA256 the evidence lists. The five
# helm instants become backdrops - approach, stopped 292 m out, auto-align, berthed, the delivery's save refused; the five workbench
# frames carry the installed benches and are kept as references only (the sample draws its own benches on the berthed frame, dimmed).
# The scene is kept as captured:
# - the installed tabs, top-right commands and the top-centre notice / alert are removed box by box (measured on the 1080p frames,
#   x 2/3 at 720p), each box filled from its own four edges (mean of a row-wise and a column-wise interpolation, plus matched grain);
#   docked, the hangar sign half hidden by the notice is removed whole;
# - the cockpit console screen (with the installed instrument and docked plate) is cleared to its own colour for the sample's instrument.
# Usage: python prep_real.py <游戏 root> <out dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image, ImageDraw
ROOT, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
FRAMES = json.load(open(os.path.join(LAB, 'Automation', 'Evidence', 'Berth305', 'r2', 'handoff-frames.json'), encoding='utf-8'))
SCREEN = [(428, 802), (1498, 802), (1522, 1080), (385, 1080)]           # console screen inner edge at 1080p (same seat camera as 29-04)
TABS = (28, 20, 510, 80)
COMMANDS = {'approach': [(1416, 20, 1892, 78)], 'docking': [(1416, 20, 1892, 78)],                       # 航线与船务 · 离座 · 制动 X
            'stopped': [(1416, 20, 1892, 78), (1694, 82, 1892, 140)],                                     # + second row 自动停靠 C
            'berthed': [(1562, 20, 1892, 78)], 'write-failed': [(1562, 20, 1892, 78)]}                    # 航线与船务 · 离座
NOTICE = (600, 24, 1320, 86)          # band searched for the installed notice or alert, centred at the top; patched only where shown
SIGN = (866, 60, 1054, 104)           # docked: the hangar sign the notice half hid, removed whole rather than left cut in half
HELM = ['approach', 'stopped', 'docking', 'berthed', 'write-failed']


def patch(img, x0, y0, x1, y1, rng):
    """fill [y0:y1, x0:x1] from its four edges: rows interpolate between the left and right columns, columns between the top and
    bottom rows; the two are averaged and given grain matched to the edges"""
    L, R, T, B = img[y0:y1, x0 - 1], img[y0:y1, x1], img[y0 - 1, x0:x1], img[y1, x0:x1]
    u = ((np.arange(x0, x1) - x0 + 1) / (x1 - x0 + 1))[None, :, None]; t = ((np.arange(y0, y1) - y0 + 1) / (y1 - y0 + 1))[:, None, None]
    H = L[:, None, :] * (1 - u) + R[:, None, :] * u; V = T[None, :, :] * (1 - t) + B[None, :, :] * t
    edge = np.concatenate([L, R, T, B]); grain = rng.normal(0, min(2.5, max(.5, float(np.std(edge - np.median(edge, axis=0))) * .1)), H.shape)
    img[y0:y1, x0:x1] = (H + V) / 2 + grain


def notice_box(img, k):
    """the installed notice / alert is a dark plate centred on x = 960; find its extent on its middle rows"""
    x0, y0, x1, y1 = [int(round(v * k)) for v in NOTICE]; band = img[int(36 * k):int(74 * k), x0:x1]
    dark = np.all(np.abs(band - np.array([20, 34, 41])) < 7, axis=-1)                  # its fill (sampled 18-23, 33-37, 39-44)
    cols = np.where(dark.mean(axis=0) > .55)[0]
    if len(cols) < 120 * k:
        return None
    a, b = x0 + cols.min(), x0 + cols.max()
    return (int(a - 6 * k), y0, int(b + 7 * k), y1) if abs((a + b) / 2 - 960 * k) < 40 * k else None


report = {}
for res_key, cap in FRAMES.items():
    res = int(res_key); k = res / 1080
    for ev in HELM:
        im = cap['frames'][ev]; rel = '%s/%s' % (cap['directory'], im['file']); src = os.path.join(LAB, *rel.split('/')); raw = open(src, 'rb').read()
        assert hashlib.sha256(raw).hexdigest() == im['sha256'], 'source differs from handoff-frames.json: ' + rel
        img = np.asarray(Image.open(src).convert('RGB'), np.float64); h, w = img.shape[:2]; assert (w, h) == ((1920, 1080) if res == 1080 else (1280, 720))
        rng = np.random.default_rng(7); boxes = [tuple(int(round(v * k)) for v in b) for b in [TABS] + COMMANDS[ev]]
        nb = notice_box(img, k)
        if nb:
            boxes.append(nb)
        if im['dock']:
            boxes.append(tuple(int(round(v * k)) for v in SIGN))
        for b in boxes:
            patch(img, *b, rng)
        poly = Image.new('L', (w, h)); ImageDraw.Draw(poly).polygon([(round(x * k), round(y * k)) for x, y in SCREEN], fill=255); pm = np.asarray(poly) > 0
        col = np.median(img[round(1040 * k):round(1070 * k), round(1300 * k):round(1460 * k)].reshape(-1, 3), axis=0); img[pm] = col
        name_out = 'real-%s-%d.jpg' % (ev, res)
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name_out), quality=86, subsampling=0)
        report[name_out] = {'source': 'Starship-Unreal-Lab/' + rel, 'sourceSha256': im['sha256'], 'size': [w, h], 'patchedBoxes': boxes, 'noticePatched': bool(nb),
                            'event': ev, 'view': 'seat', 'dock': im['dock'], 'screenPolygon': [[round(x * k), round(y * k)] for x, y in SCREEN], 'screenColour': [int(c) for c in col]}
json.dump(report, open(os.path.join(OUT, 'real.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('PREP_REAL', len(report), 'frames', sum(v['noticePatched'] for v in report.values()), 'notices')
