# TL26 helm seat, revision 1 (Claude): the side grey view asked for: the assembled seat from the near (port) side with both joints marked, and beside it the two joints enlarged,
# labelled 头枕端 / 椅背端 with the measured depth and contact area. Usage: python s11_sheet.py <raw dir> <check.json> <tag> <out png>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w1_view import Cam
RAW, CK, TAG, OUT = sys.argv[1:5]; ck = json.load(open(CK, encoding='utf-8'))['neck']
def font(sz):
    for f in (r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simhei.ttf'):
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default()
main = Image.open(os.path.join(RAW, 'B5_30_side_grey_%s.png' % TAG)).convert('RGB'); hd = Image.open(os.path.join(RAW, 'B5_31_joint_head_grey_%s.png' % TAG)).convert('RGB'); bk = Image.open(os.path.join(RAW, 'B5_31_joint_back_grey_%s.png' % TAG)).convert('RGB')
cam = Cam([992, -520, 82], [992, -230, 82], 32, 1280, 720); CX0, CX1 = 300, 960; main = main.crop((CX0, 0, CX1, 720)); d0 = ImageDraw.Draw(main)
k = (640 / np.tan(np.radians(16))) / 290.0; hw, hh = 130 * np.tan(np.radians(7)) * k, 130 * np.tan(np.radians(7)) * k * 9 / 16
boxes = {}
for name, p, col in (('头枕端', (976, -230, 117.0), (230, 150, 40)), ('椅背端', (977, -230, 98.0), (40, 120, 220))):
    q = cam.project(np.array([p], float))[0][0]; x, y = q[0] - CX0, q[1]; boxes[name] = col; d0.rectangle([x - hw, y - hh, x + hw, y + hh], outline=col, width=3); d0.text((x + hw + 6, y - hh), name, font=font(24), fill=col)
G, T, CAPH = 12, 60, 96; IW = 640; ih = 360; W = main.width + IW + 3 * G; H = T + 720 + CAPH; im = Image.new('RGB', (W, H), (24, 26, 28)); d = ImageDraw.Draw(im)
d.text((G, 14), '听澜 TL-26 · 驾驶椅 A 返修一 · 颈板两端安装折脚 · 左舷近侧正视（装配状态）· 灰模 · CPU 预览', font=font(26), fill=(240, 240, 236)); im.paste(main, (G, T))
for k_, (name, img, key) in enumerate((('头枕端', hd, 'headrest end'), ('椅背端', bk, 'back shell end'))):
    x0, y0 = main.width + 2 * G, T + k_ * (ih + 0); t = img.resize((IW, ih), Image.LANCZOS); im.paste(t, (x0, y0)); col = boxes[name]; d.rectangle([x0, y0, x0 + IW - 1, y0 + ih - 1], outline=col, width=3)
    v = ck[key]; d.rectangle([x0 + 3, y0 + 3, x0 + 470, y0 + 76], fill=(24, 26, 28)); d.text((x0 + 12, y0 + 6), name, font=font(28), fill=col); d.text((x0 + 12, y0 + 44), '埋入 %.3f–%.3f cm · 接触面 %.1f cm²' % (v['letIntoTheShellCm']['min'], v['letIntoTheShellCm']['max'], v['contactAreaCm2']), font=font(20), fill=(240, 240, 236))
cap = ['左图：整椅从左舷正视（视线沿 +Y），船首 +X 在左。颈板中段与 B7 相同，两端各转一个弯，以 1.2 cm 厚的折脚贴在壳背、沿 +X 埋入壳面。', '右图：同一方向的局部放大。埋入量是从折脚前表面沿 −X 打到壳背面的实测距离（每端 108 个采样点）；B7 时两端离壳 1.10 / 0.92 cm。']
for i, c in enumerate(cap): d.text((G, T + 720 + 12 + i * 32), c, font=font(20), fill=(200, 200, 196))
im.save(OUT); print('sheet', OUT, im.size)
