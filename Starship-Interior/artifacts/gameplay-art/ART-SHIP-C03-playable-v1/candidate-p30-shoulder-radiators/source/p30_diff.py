# ART-SHIP-C03 candidate-p30-shoulder-radiators (Claude, MAIN751): numbers and sheets from the CPU pairs.
# Per view (front, rear): changed pixels (max channel difference > 8), their box; luminance profile along the port band centre line (ship points
# X -1012..-188 at mid width, 6 cm above the skin, projected with views.json) before and after: p90 - p10 contrast and the number of dark troughs
# (slots between blades / planks); luminance of the frame ring vs the blade field. Sheets: native-size side-by-side with caption bars (CPU 预览) and
# labelled 3x crops (explanation only).
# Usage: python p30_diff.py <work dir> <views.json>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
WORK, VJ = sys.argv[1:3]; V = json.load(open(VJ, encoding='utf-8')); PM = json.load(open(os.path.join(WORK, 'data', 'part-map.json'), encoding='utf-8')); D = os.path.join(WORK, 'views')
FONT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18); LW = np.array([0.2126, 0.7152, 0.0722]); T = np.array(V['shipTranslation'])
st = PM['sidesInfo']['port']['stations']
def P(x, frac, h):
    i = min(6, max(0, int(math.floor((x + 1020) / 120.0 + 1e-9)))); t = (x - st[i]['x']) / 120.0; f = lambda s: np.array(s['outboard']) + frac * (np.array(s['inboard']) - np.array(s['outboard'])) + h * np.array(s['normal'])
    return (1 - t) * f(st[i]) + t * f(st[i + 1])
def proj(p, c):
    P_, Y_ = math.radians(c['pitch']), math.radians(c['yaw']); f = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); r = np.cross([0, 0, 1.0], f); r /= np.linalg.norm(r); u = np.cross(f, r)
    d = np.asarray(p) + T - np.array(c['position']); z = d @ f; F = 640 / math.tan(math.radians(V['horizontalFov'] / 2)); return np.array([640 + F * (d @ r) / z, 360 - F * (d @ u) / z])
def sample(L, xy):
    x, y = xy; x0, y0 = int(math.floor(x)), int(math.floor(y)); fx, fy = x - x0, y - y0; return (L[y0, x0] * (1 - fx) + L[y0, x0 + 1] * fx) * (1 - fy) + (L[y0 + 1, x0] * (1 - fx) + L[y0 + 1, x0 + 1] * fx) * fy
VN = {'front': '船首', 'rear': '船尾'}; REP = {'camera': V, 'views': {}}
def pair(a, b, capl, capr, out, scale=1, box=None):
    if box: a, b = a.crop(box), b.crop(box)
    if scale != 1: a, b = a.resize((a.width * scale, a.height * scale), Image.LANCZOS), b.resize((b.width * scale, b.height * scale), Image.LANCZOS)
    w, h = a.size; o = Image.new('RGB', (w * 2 + 12, h + 40), (24, 26, 30)); o.paste(a, (0, 40)); o.paste(b, (w + 12, 40)); d = ImageDraw.Draw(o); f = FONT if w >= 900 else FS
    d.text((10, 8), capl, fill=(230, 230, 230), font=f); d.text((w + 22, 8), capr, fill=(255, 214, 120), font=f); o.save(out)
for name, c in V['cameras'].items():
    ib = Image.open(os.path.join(D, 'C03P30_%s_before_720.png' % name)).convert('RGB'); ia = Image.open(os.path.join(D, 'C03P30_%s_after_720.png' % name)).convert('RGB'); B, A = np.asarray(ib).astype(float), np.asarray(ia).astype(float)
    dd = np.abs(A - B).max(2); ys, xs = np.nonzero(dd > 8); r = {'changedPx': int((dd > 8).sum()), 'changedBox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None}
    a0, a1 = proj(P(-1012, 0.5, 6), c), proj(P(-188, 0.5, 6), c); n = int(np.linalg.norm(a1 - a0) * 4); r['bandScreenPx'] = round(float(np.linalg.norm(a1 - a0)), 1); r['pxPerCmAlongBand'] = round(float(np.linalg.norm(a1 - a0)) / 824.0, 4)
    for tag, img in (('before', B), ('after', A)):
        L = img @ LW; prof = np.array([np.mean([sample(L, proj(P(x, fr, 6), c)) for fr in (0.3, 0.4, 0.5, 0.6, 0.7)]) for x in np.linspace(-1012, -188, n)])
        sm = np.convolve(prof, np.ones(3) / 3, 'same'); mid = (np.percentile(sm, 90) + np.percentile(sm, 10)) / 2; low = sm < mid - 0.15 * (np.percentile(sm, 90) - np.percentile(sm, 10)); troughs = int(((~low[:-1]) & low[1:]).sum())
        ring = np.mean([sample(L, proj(P(x, fr, 8.6), c)) for x in np.linspace(-1010, -190, 60) for fr in (0.045, 0.955)]); field = float(prof.mean())
        r[tag] = {'profileP10': round(float(np.percentile(prof, 10)), 1), 'profileP90': round(float(np.percentile(prof, 90)), 1), 'contrastP90minusP10': round(float(np.percentile(prof, 90) - np.percentile(prof, 10)), 1), 'darkTroughs': troughs,
                  'longEdgeMeanL': round(float(ring), 1), 'fieldMeanL': round(field, 1), 'edgeVsFieldLevels': round(float(field - ring), 1)}
    REP['views'][name] = r; print(name, json.dumps(r))
    pair(ib, ia, '改前 · 现装 P18r1 船壳 · CPU 预览 · %s机位 720p 原大' % VN[name], '改后 · P30 顶肩百叶 · CPU 预览 · %s机位 720p 原大' % VN[name], os.path.join(D, 'pair-%s-720.png' % name))
    xy = np.array([proj(P(x, fr, 5), c) for x in (-1020, -180) for fr in (0, 1)]); x0, y0 = xy.min(0) - [28, 34]; x1, y1 = xy.max(0) + [28, 26]; box = (int(x0), int(y0), int(x1), int(y1))
    pair(ib, ia, '改前 · CPU 预览 · %s机位局部放大 3 倍（仅示意）' % VN[name], '改后 · CPU 预览 · %s机位局部放大 3 倍（仅示意）' % VN[name], os.path.join(D, 'zoom-%s-3x.png' % name), 3, box)
json.dump(REP, open(os.path.join(WORK, 'data', 'visual-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('P30_DIFF_OK')
