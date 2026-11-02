# ART-UI-07-REFIT-VOYAGE (Claude): the helm player images, from Shipping originals.
# - departed: Departure310 'departed' (远望 -> 启明港, the route of this run), unchanged - a normal departure shows the window only.
# - arrived: Departure310 'arrived' at 启明港; only the plate's hold count is redrawn for this run (12 / 24 U instead of 24 / 24 U).
# - fault / over8: the independent fault sample's route (启明港 -> 远望站, RepairResume312's BR-003) in quantum cruise, from the MAIN314
#   seated front frame (Flight314 flight-28-02-on); the installed fault badge ⚠ after the tabs and the engine's note in the notice strip.
# Drawn with the game's own font (Starship-Interior/Assets/fonts/NotoSansSC.ttf), calibrated on the original plate text.
# Usage: python rv_helm.py <游戏 root> <work dir>
import sys, os, json, hashlib
from PIL import Image, ImageDraw, ImageFont, ImageChops
ROOT, W = sys.argv[1:3]
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); SA = os.path.join(LAB, 'Automation', 'Evidence', 'ShippingAcceptance')
FONT = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts', 'NotoSansSC.ttf')
SYM = r'C:\Windows\Fonts\seguisym.ttf'
ROBOTO = r'C:\Program Files\Epic Games\Launcher\Engine\Content\Slate\Fonts\Roboto-Bold.ttf'     # the Slate default font, local copy
D = json.load(open(os.path.join(W, 'voyage.json'), encoding='utf-8'))
d310 = json.load(open(os.path.join(LAB, *D['departure310'].split('/')), encoding='utf-8'))
f314 = json.load(open(os.path.join(LAB, 'Automation', 'Evidence', 'Flight314', 'quantum-review.json'), encoding='utf-8'))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def font(px, weight='Regular'):
    f = ImageFont.truetype(FONT, px); f.set_variation_by_name(weight); return f
def has(f, ch):
    return f.getmask(ch).getbbox() is not None and f.getmask(ch).size != font(40).getmask('\uffff').size
out = {'images': {}, 'originals': {}, 'fonts': {'NotoSansSC.ttf': sha(FONT), 'Roboto-Bold.ttf': sha(ROBOTO), 'seguisym.ttf': sha(SYM)}}
img = os.path.join(W, 'img'); os.makedirs(img, exist_ok=True)
for r in ('1080', '720'):
    s = int(r) / 1080
    v = d310['views'][r]; base = os.path.join(LAB, *v['directory'].split('\\'))
    dep, arr = os.path.join(base, v['frames']['departed']['file']), os.path.join(base, v['frames']['arrived']['file'])
    q = [p for p in f314['views'][r]['originals'] if p.endswith('flight-28-02-on.png')][0]
    assert sha(q) == f314['views'][r]['originals'][q]
    out['originals'][r] = {'departed': [os.path.relpath(dep, LAB).replace('\\', '/'), sha(dep)], 'arrived': [os.path.relpath(arr, LAB).replace('\\', '/'), sha(arr)],
                           'quantum': [os.path.relpath(q, LAB).replace('\\', '/'), sha(q)]}
    # departed: unchanged
    a = Image.open(dep).convert('RGB'); p = os.path.join(img, 'helm-departed-%s.png' % r); a.save(p)
    # arrived: the plate's hold count. Calibrate: the original "24 / 24 U" redrawn in the game font must sit on the original pixels.
    a = Image.open(arr).convert('RGB'); box = [round(x * s) for x in (856, 974, 1024, 1026)]       # below the 货舱 label, inside the plate
    crop = a.crop(box); bright = crop.convert('L').point(lambda v: 255 if v > 150 else 0); tb = bright.getbbox()
    org = (box[0] + tb[0], box[1] + tb[1])                                  # top-left of the original glyph ink
    def fit(f):
        test = Image.new('L', crop.size, 0); ib = f.getbbox('24 / 24 U'); ImageDraw.Draw(test).text((tb[0] - ib[0], tb[1] - ib[1]), '24 / 24 U', font=f, fill=255)
        tp = test.point(lambda v: 255 if v > 150 else 0); both = ImageChops.multiply(tp, bright)
        return sum(1 for v in both.getdata() if v) / max(1, sum(1 for v in bright.getdata() if v) + sum(1 for v in tp.getdata() if v) - sum(1 for v in both.getdata() if v))
    # Slate draws the plate's Latin digits in its default Roboto Bold (CJK falls back to Noto Sans SC): pick the size whose
    # "24 / 24 U" best covers the original ink (intersection over union of the binarised glyphs; sub-pixel placement keeps it < 1)
    overlap, bold = max(((fit(f), f) for px in range(int(28 * s), int(44 * s)) for f in [ImageFont.truetype(ROBOTO, px)]), key=lambda x: x[0])
    ib = bold.getbbox('24 / 24 U'); out.setdefault('plateFont', {})[r] = bold.size
    assert overlap > .45, ('calibration', overlap)
    bg = a.getpixel((box[0] - 2, box[1] + 4))
    dr = ImageDraw.Draw(a); dr.rectangle(box, fill=bg); dr.text((org[0] - ib[0], org[1] - ib[1]), '%d / %d U' % (D['normal']['loaded'], D['normal']['capacity']), font=bold, fill=(255, 255, 255))
    p = os.path.join(img, 'helm-arrived-%s.png' % r); a.save(p); out.setdefault('calibration', {})[r] = round(overlap, 3)
    # fault / over8 on the MAIN314 cruise frame
    for name, note in (('fault', '冷链警报：冷却泵异常。可离席维修，巡航继续。'), ('over8', '柜温超过 8°C，货物品质开始下降。')):
        a = Image.open(q).convert('RGBA'); ov = Image.new('RGBA', a.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)
        reg = font(round(22 * s)); sym = ImageFont.truetype(SYM, round(21 * s)); sym22 = ImageFont.truetype(SYM, round(20 * s))
        # CargoBadge: right after the tabs (Padding 0,0,5,0), vertically centred on them, 21 px, ff927d
        tx, ty = round(503 * s), round(48.5 * s); bb = sym.getbbox('⚠'); dr.text((tx - bb[0], ty - (bb[1] + bb[3]) / 2), '⚠', font=sym, fill=(255, 146, 125, 255))
        # the notice strip as the installed HUD draws it (icon, latest message, J 日志), centred at the top
        text = note + ' J 日志'; tw = reg.getlength(text); iw = sym22.getlength('⚠') + 10 * s; w = tw + iw + 32 * s; h = 47 * s
        x0, y0 = 960 * s - w / 2, 32 * s; c = 10 * s
        dr.polygon([(x0, y0), (x0 + w, y0), (x0 + w, y0 + h - c), (x0 + w - c, y0 + h), (x0, y0 + h)], fill=(19, 33, 40, 235), outline=(52, 70, 78, 255), width=max(1, round(1.5 * s)))
        ib = sym22.getbbox('⚠'); dr.text((x0 + 16 * s - ib[0], y0 + h / 2 - (ib[1] + ib[3]) / 2), '⚠', font=sym22, fill=(255, 146, 125, 255))
        rb = reg.getbbox(text); dr.text((x0 + 16 * s + iw - rb[0], y0 + h / 2 - (rb[1] + rb[3]) / 2), text, font=reg, fill=(233, 239, 237, 255))
        a = Image.alpha_composite(a, ov).convert('RGB'); p = os.path.join(img, 'helm-%s-%s.png' % (name, r)); a.save(p)
for n in sorted(os.listdir(img)):
    out['images'][n] = {'sha256': sha(os.path.join(img, n)), 'size': Image.open(os.path.join(img, n)).size}
json.dump(out, open(os.path.join(W, 'helm.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RV_HELM', {k: v['size'] for k, v in out['images'].items()}, 'calibration', out['calibration'])
