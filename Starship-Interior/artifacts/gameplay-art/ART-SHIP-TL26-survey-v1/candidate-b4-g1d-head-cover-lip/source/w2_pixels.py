# ART-SHIP-TL26 TL26-BATCH-04 group 1d (Claude): coverage map from the original head_inside camera, before | after. Every pixel centre is a ray against every
# triangle of the ship (w1_view.raster); flat shading by part and facing only so that the frame can be read. Yellow = the ray leaves the ship.
# This is geometry, not a render and not a capture. Usage: python w2_pixels.py <evidence dir> <work dir> <out dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
from w1_view import Cam, raster
EV, WORK, OUT = sys.argv[1:4]; C = B.Pieces(os.path.join(WORK, 'data', 'pieces.npz')); G = B.jl(os.path.join(WORK, 'data', 'group.json')); P_LIP = G['part']; os.makedirs(OUT, exist_ok=True); F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', n)
TA, OA = C.tris(np.ones(len(C.n), bool)); isl = C.part[OA] == P_LIP; ORI = B.jl(os.path.join(EV, 'originals.json'))
BASE = {'SM_TL26_Hull_Crew': (96, 100, 108), 'SM_TL26_Interior_Crew': (150, 152, 150), 'SM_TL26_BoardingRamp': (70, 110, 160), 'SM_TL26_BoardingRampLower': (96, 140, 190), P_LIP: (214, 110, 60)}
col = np.array([BASE.get(p, (128, 128, 128)) for p in C.part], float); nrm = np.cross(TA[:, 1] - TA[:, 0], TA[:, 2] - TA[:, 0]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
def frame(cam, tri_of):
    img = np.zeros(tri_of.shape + (3,), np.uint8); m = tri_of >= 0; sh = 0.45 + 0.55 * np.abs(nrm[tri_of[m]] @ cam.f); img[m] = np.clip(col[OA[tri_of[m]]] * sh[:, None], 0, 255); img[~m] = (255, 226, 40); return img
c = ORI['720/head_inside.png']['after']; W, H = 1280, 720; cam = Cam(c['eye'], c['target'], c['fov'], W, H); tid = np.arange(len(TA), dtype=np.int32); ib, zb = raster(cam, TA[~isl], tid[~isl]); ia, _ = raster(cam, TA[isl], tid[isl], init=(ib, zb)); panels = []
ys, xs = np.nonzero(ib < 0); k = np.argsort(np.abs(xs - W // 2))[0]; cx, cy = int(xs[k]), int(ys[k]); z = 6; hw, hh = 60, 34
for tri_of, tag in ((ib, '现状 candidate-b4-g1c'), (ia, '加回边后')):
    img = Image.fromarray(frame(cam, tri_of)); n = int((tri_of < 0).sum()); ins = img.crop((cx - hw, cy - hh, cx + hw, cy + hh)).resize((2 * hw * z, 2 * hh * z), Image.NEAREST); d = ImageDraw.Draw(img)
    d.rectangle([cx - hw, cy - hh, cx + hw, cy + hh], outline=(255, 255, 255), width=1); ox, oy = 12, img.height - ins.height - 12; img.paste(ins, (ox, oy)); d.rectangle([ox - 1, oy - 1, ox + ins.width, oy + ins.height], outline=(255, 255, 255), width=2)
    d.text((ox + 6, oy + 4), '白框处放大 6 倍', fill=(255, 255, 255), font=F(16)); bar = Image.new('RGB', (img.width, 44), (24, 26, 30)); ImageDraw.Draw(bar).text((10, 8), '%s · 穿出全船的像素 %d 个' % (tag, n), fill=(235, 235, 235), font=F(21))
    o = Image.new('RGB', (img.width, img.height + 44), (24, 26, 30)); o.paste(bar, (0, 0)); o.paste(img, (0, 44)); panels.append(o)
sheet = Image.new('RGB', (panels[0].width * 2 + 8, panels[0].height + 78), (24, 26, 30)); d = ImageDraw.Draw(sheet); d.text((10, 6), '听澜 TL-26 · 舱内门楣原机位 head_inside · 720p · 几何覆盖图（逐像素求交，非渲染、非客户端实拍）', fill=(240, 240, 240), font=F(22))
d.text((10, 40), '黄色 = 视线不碰任何实体、直接穿出全船的像素（门楣处是一条不足 1 px 宽的断续细线）；蓝 = 坡道，灰 = 船壳与内饰，橙 = 新增回边。明暗只为分面，不代表灯光。', fill=(190, 190, 190), font=F(16)); sheet.paste(panels[0], (0, 78)); sheet.paste(panels[1], (panels[0].width + 8, 78))
fn = os.path.join(OUT, 'B4_coverage_head_inside.png'); sheet.save(fn); print('W2_PIXELS', fn, sheet.size, int((ib < 0).sum()), int((ia < 0).sum()))
