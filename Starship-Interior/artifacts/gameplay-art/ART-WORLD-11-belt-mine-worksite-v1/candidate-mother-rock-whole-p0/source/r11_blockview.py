# grey render with the faces of each added / cut block tinted (BK // 1000 for adds, cut planes in red), full size, to locate shapes.
# Usage: python r11_blockview.py <out npz> <out prefix> <cam,cam,...>
import os, sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import r1_cams as R
class G: pass
G.S = R.scene(); G.names = list(G.S); G.KR = G.names.index('foundation574/rock00'); G.SD = np.array([0.925, -0.163, 0.342]); G.SD /= np.linalg.norm(G.SD)
def lookat(eye, tgt):
    f = np.array(tgt, float) - eye; f /= np.linalg.norm(f); rt = np.cross([0, 0, 1.0], f); rt /= np.linalg.norm(rt); return dict(eye=np.array(eye, float), basis=np.array([f, rt, np.cross(f, rt)]), fov=52.0)
G.C = R.cameras(); G.C['top-oblique'] = lookat([300, -1100, 900], [0, 0, 0]); G.C['under'] = lookat([150, 900, -1100], [0, 0, 0])
G.C['north'] = lookat([0, 1300, 200], [0, 0, 0]); G.C['south'] = lookat([0, -1300, 200], [0, 0, 0]); G.C['top'] = lookat([1, 0, 1400], [0, 0, 0]) if False else lookat([-60, -10, 1400], [0, 0, 0])
O = np.load(sys.argv[1]); T = O['V'][O['F']]; BK = O['BK']; grp = np.where(BK >= 1000, BK // 1000, np.where(BK > 0, 99, 0))
import json
BL = json.load(open(sys.argv[1].replace('_out.npz', '.json')))['blocks']; CYC = [(90, 160, 230), (90, 210, 140), (220, 200, 80), (200, 110, 220), (240, 150, 60), (80, 220, 220), (160, 230, 90), (250, 120, 170)]
PAL = {0: (190, 190, 186), 99: (230, 90, 80)}; LEG = []
for i, g in enumerate(sorted(set(int(v) for v in np.unique(grp)) - {0, 99})): PAL[g] = CYC[i % len(CYC)]; LEG.append((BL[g - 1]['name'], PAL[g]))
S = G.S; names = G.names; KR = G.KR
for nm in sys.argv[3].split(','):
    cam = G.C[nm]; S2 = dict(S); S2['foundation574/rock00'] = T; depth, oid, tri = R.raster(cam, [S2[k] for k in names]); img = np.full((720, 1280, 3), 12, np.uint8)
    m = oid == KR; TT = T[tri[m]]; n = np.cross(TT[:, 1] - TT[:, 0], TT[:, 2] - TT[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]
    n *= np.sign(((cam['eye'] - TT.mean(1)) * n).sum(1))[:, None]; l = 0.3 + 0.7 * np.maximum(0, n @ G.SD)
    col = np.array([PAL.get(int(g), (255, 255, 255)) for g in grp[tri[m]]]); img[m] = (l[:, None] * col).clip(0, 255).astype(np.uint8)
    om = (oid >= 0) & ~m; img[om] = (200, 160, 90)
    im = Image.fromarray(img); dr = ImageDraw.Draw(im); f = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 16)
    dr.text((10, 10), 'grey = 721 base   red = cut faces', font=f, fill=(255, 255, 255))
    for j, (nm2, c2) in enumerate(LEG): dr.text((10 + 210 * (j % 6), 32 + 20 * (j // 6)), nm2, font=f, fill=c2)
    im.save(sys.argv[2] + '_%s.png' % nm)
print('ok')
