# full-rock grey turnaround (模型预览 · CPU grey, single grey + star lambert + ambient, no material, no shadows): 8 azimuths at +20 deg, top, under;
# the station objects stay in (ochre) for scale. Usage: python r15_turn.py <tris npz> <out png> <title>
import os, sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import r1_cams as R
S = R.scene(); names = list(S); KR = names.index('foundation574/rock00'); S['foundation574/rock00'] = np.load(sys.argv[1])['T']; SD = np.array([0.925, -0.163, 0.342]); SD /= np.linalg.norm(SD)
def lookat(eye, tgt=(0, 0, 0)):
    f = np.array(tgt, float) - eye; f /= np.linalg.norm(f); up = np.array([0, 0, 1.0]) if abs(f[2]) < 0.99 else np.array([1.0, 0, 0]); rt = np.cross(up, f); rt /= np.linalg.norm(rt)
    return dict(eye=np.array(eye, float), basis=np.array([f, rt, np.cross(f, rt)]), fov=52.0)
V = []
for az in range(0, 360, 45):
    a = np.radians(az); V.append(('方位 %d°（%s）' % (az, {0: '+X 进港正面', 90: '+Y 北侧', 180: '−X 背面', 270: '−Y 南侧'}.get(az, '斜')), lookat([1550 * np.cos(a) * np.cos(np.radians(20)), 1550 * np.sin(a) * np.cos(np.radians(20)), 1550 * np.sin(np.radians(20))])))
V.append(('顶视', lookat([1, 0, 1600]))); V.append(('底视', lookat([1, 0, -1600])))
def render(cam):
    depth, oid, tri = R.raster(cam, [S[k] for k in names]); img = np.full((720, 1280, 3), 16, np.uint8)
    for k in np.unique(oid[oid >= 0]):
        m = oid == k; TT = S[names[k]][tri[m]]; n = np.cross(TT[:, 1] - TT[:, 0], TT[:, 2] - TT[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]
        n *= np.sign(((cam['eye'] - TT.mean(1)) * n).sum(1))[:, None]; l = 0.25 + 0.6 * np.maximum(0, n @ SD) + 0.15 * np.maximum(0, n @ (cam['eye'] / np.linalg.norm(cam['eye'])))
        base = np.array([196, 196, 192]) if k == KR else np.array([200, 160, 90]); img[m] = (np.clip(l, 0, 1.2)[:, None] * base).clip(0, 255).astype(np.uint8)
    return Image.fromarray(img).resize((640, 360), Image.LANCZOS)
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 20); FB = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 26)
sheet = Image.new('RGB', (640 * 4 + 30, 360 * 3 + 30 + 56), (24, 24, 24)); d = ImageDraw.Draw(sheet); d.text((14, 12), sys.argv[3], font=FB, fill=(255, 200, 90))
for i, (lab, cam) in enumerate(V):
    x, y = 6 + (i % 4) * 646, 56 + (i // 4) * 366; sheet.paste(render(cam), (x, y)); ImageDraw.Draw(sheet).text((x + 8, y + 6), lab, font=F, fill=(235, 235, 235))
sheet.save(sys.argv[2]); print('ok')
