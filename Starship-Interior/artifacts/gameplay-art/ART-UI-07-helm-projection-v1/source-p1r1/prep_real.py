# ART-UI-07-HELM-PROJECTION P1r1 (Claude, MAIN303): backdrops from the real client frames of the two native flights (Helm303/r2
# paired-frames.json: full client at 720p and 1080p, the same instants as the native readings), each checked against the SHA256 the
# evidence lists. The scene is kept as captured - the ship's hull and the station keep their real occlusion:
# - the installed tabs and top-right commands are removed box by box (measured on the 1080p frames), each box filled from its own
#   four edges (the mean of a row-wise and a column-wise interpolation, plus matched grain), so panel lines run on through it;
# - the installed chase readout plate is NOT filled: the sample covers it with its own opaque plate;
# - the cockpit console screen is cleared to its own colour, as in P0, for the sample's instrument.
# Usage: python prep_real.py <游戏 root> <out dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image, ImageDraw
ROOT, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
PAIRED = json.load(open(os.path.join(LAB, 'Automation', 'Evidence', 'Helm303', 'r2', 'paired-frames.json'), encoding='utf-8'))
SCREEN = [(428, 802), (1498, 802), (1522, 1080), (385, 1080)]           # console screen inner edge at 1080p (same seat camera as 29-04)
BOXES = {'seat': [(30, 22, 500, 78), (1420, 22, 1890, 75), (1696, 84, 1890, 137)],    # tabs; commands row 1 and 2
         'chase': [(30, 22, 500, 78), (1370, 22, 1890, 75)]}                           # tabs; commands
PLATE = (578, 920, 1342, 1041)                                                          # installed chase plate, covered by the sample's
TOAST = (852, 24, 1068, 86)          # the installed notice "ⓘ 制动中 J 日志" (Flight.Notice) at the top centre; patched only where it is shown
KEEP = {'yaw': ('offset', ['off_axis', 'corrected', 'resumed']), 'overspeed': ('overspeed', ['brake_advised', 'brake_edge', 'slowing', 'resumed'])}


def patch(img, x0, y0, x1, y1, rng):
    """fill [y0:y1, x0:x1] from its four edges: rows interpolate between the left and right columns, columns between the top and
    bottom rows; the two are averaged and given grain matched to the edges"""
    L, R, T, B = img[y0:y1, x0 - 1], img[y0:y1, x1], img[y0 - 1, x0:x1], img[y1, x0:x1]
    u = ((np.arange(x0, x1) - x0 + 1) / (x1 - x0 + 1))[None, :, None]; t = ((np.arange(y0, y1) - y0 + 1) / (y1 - y0 + 1))[:, None, None]
    H = L[:, None, :] * (1 - u) + R[:, None, :] * u; V = T[None, :, :] * (1 - t) + B[None, :, :] * t
    edge = np.concatenate([L, R, T, B]); grain = rng.normal(0, min(2.5, max(.5, float(np.std(edge - np.median(edge, axis=0))) * .1)), H.shape)
    img[y0:y1, x0:x1] = (H + V) / 2 + grain


report = {}
for name, cap in PAIRED['captures'].items():
    kind, res = ('yaw' if name.startswith('yaw') else 'overspeed'), (1080 if name.endswith('1080') else 720)
    case, events = KEEP[kind]; k = res / 1080
    for im in cap['images']:
        if im['event'] not in events:
            continue
        rel = '%s/%s' % (cap['output'], im['file']); src = os.path.join(LAB, *rel.split('/')); raw = open(src, 'rb').read()
        assert hashlib.sha256(raw).hexdigest() == im['sha256'], 'source differs from paired-frames.json: ' + rel
        img = np.asarray(Image.open(src).convert('RGB'), np.float64); h, w = img.shape[:2]; assert (w, h) == ((1920, 1080) if res == 1080 else (1280, 720))
        rng = np.random.default_rng(7); boxes = [tuple(int(round(v * k)) for v in b) for b in BOXES[im['view']]]
        tx0, ty0, tx1, ty1 = [int(round(v * k)) for v in TOAST]; inner = img[ty0 + round(14 * k):ty1 - round(14 * k), tx0 + round(66 * k):tx1 - round(16 * k)]
        toast = float(np.mean(np.all(np.abs(inner - np.array([24, 36, 42])) < 14, axis=-1))) > .5   # the notice's dark teal fill covers most of it
        if toast:
            boxes.append((tx0, ty0, tx1, ty1))
        for b in boxes:
            patch(img, *b, rng)
        info = {'source': 'Starship-Unreal-Lab/' + rel, 'sourceSha256': im['sha256'], 'size': [w, h], 'patchedBoxes': boxes, 'noticePatched': toast,
                'case': case, 'event': im['event'], 'view': im['view'], 'travelCaption': im['travelCaption'],
                'markers': [{'id': m['id'], 'pixel': m.get('pixel')} for m in im['markers'] if m.get('inFront') and m.get('pixel')]}
        if im['view'] == 'chase':
            info['coveredBySamplePlate'] = [int(round(v * k)) for v in PLATE]
        else:
            poly = Image.new('L', (w, h)); ImageDraw.Draw(poly).polygon([(round(x * k), round(y * k)) for x, y in SCREEN], fill=255); pm = np.asarray(poly) > 0
            col = np.median(img[round(1040 * k):round(1070 * k), round(1300 * k):round(1460 * k)].reshape(-1, 3), axis=0); img[pm] = col
            info['screenPolygon'] = [[round(x * k), round(y * k)] for x, y in SCREEN]; info['screenColour'] = [int(c) for c in col]
        name_out = 'real-%s-%s-%s-%d.jpg' % (case, im['event'], im['view'], res)
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name_out), quality=86, subsampling=0)
        report[name_out] = info
json.dump(report, open(os.path.join(OUT, 'real.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('PREP_REAL', len(report), 'frames')
