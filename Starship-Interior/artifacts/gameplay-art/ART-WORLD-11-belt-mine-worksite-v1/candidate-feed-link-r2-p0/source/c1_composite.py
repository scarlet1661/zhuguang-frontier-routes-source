# MAIN659 sheets from the CPU frames: (1) same-camera 720p pairs (CPU before | CPU after), captions outside the images; (2) CPU geometry composite onto the
# ORIGINAL Shipping 720p frame: where the mask pass says the greybox is visible, the CPU after pixel replaces the photo; the photo's HUD boxes are put back
# on top (the HUD covers the scene in game). Metrics: visible greybox pixels inside the frame / outside the HUD.   Usage: python c1_composite.py <render dir> <out dir>
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
RN, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s); EV = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence'
HUD = {'berth-wide': [(18, 14, 295, 50), (488, 18, 792, 54), (1040, 14, 1262, 50), (414, 614, 866, 694)], 'approach-near': [(18, 14, 295, 50), (955, 14, 1262, 50), (457, 614, 822, 694)]}
TITLE = {'berth-wide': '泊位 berth-wide（原机位，Rim621/comparison.json）', 'approach-near': '734 m 进港 approach-near（原机位）'}
M = {}
for cam in ('berth-wide', 'approach-near'):
    b = Image.open(os.path.join(RN, 'feed_%s_before_720.png' % cam)).convert('RGB'); a = Image.open(os.path.join(RN, 'feed_%s_after_720.png' % cam)).convert('RGB')
    sh = Image.new('RGB', (1280 * 2 + 24, 720 + 92), (18, 24, 28)); d = ImageDraw.Draw(sh); sh.paste(b, (0, 86)); sh.paste(a, (1304, 86))
    d.text((10, 8), TITLE[cam] + ' · 720p 整帧 · CPU 同机位同光照（设计光，非游戏光）', font=F(21), fill=(240, 240, 240)); d.text((6, 52), 'CPU 前：现装（MineMouth.blend 设施 + Rim619 岩体 + MAIN622 北墙）', font=F(18), fill=(220, 220, 220))
    d.text((1310, 52), 'CPU 后：+ R2 运料连接灰模（浅 = MineShell 槽，深 = MineFrame 槽）', font=F(18), fill=(255, 200, 120)); sh.save(os.path.join(OUT, 'pair_%s_720.png' % cam))
    ph = Image.open(os.path.join(EV, 'BerthContact641', 'terminal', 'shipping', '720', cam + '.png')).convert('RGB'); mk = np.asarray(Image.open(os.path.join(RN, 'mask_%s.png' % cam)).convert('RGBA'), float)[:, :, 3] / 255.0
    P = np.asarray(ph, float); A = np.asarray(a, float); C = P * (1 - mk[:, :, None]) + A * mk[:, :, None]; hud = np.zeros(mk.shape, bool)
    for x0, y0, x1, y1 in HUD[cam]: C[y0:y1 + 1, x0:x1 + 1] = P[y0:y1 + 1, x0:x1 + 1]; hud[y0:y1 + 1, x0:x1 + 1] = True
    comp = Image.fromarray(C.clip(0, 255).astype(np.uint8)); sh2 = Image.new('RGB', (1280 * 2 + 24, 720 + 92), (18, 24, 28)); e = ImageDraw.Draw(sh2); sh2.paste(ph, (0, 86)); sh2.paste(comp, (1304, 86))
    e.text((10, 8), TITLE[cam] + ' · 720p 整帧 · 左：Shipping 原图（BerthContact641）；右：CPU 几何合成（灰模像素来自 CPU 渲染，HUD 按原图保留）', font=F(21), fill=(240, 240, 240))
    e.text((6, 52), '原图', font=F(18), fill=(220, 220, 220)); e.text((1310, 52), 'CPU 合成，非实拍：位置、大小与遮挡按几何；明暗不是游戏光', font=F(18), fill=(255, 200, 120)); sh2.save(os.path.join(OUT, 'composite_%s_720.png' % cam)); comp.save(os.path.join(OUT, 'composite_%s_only.png' % cam))
    vis = mk > 0.5; ys, xs = np.where(vis & ~hud)
    M[cam] = {'greyboxPixels': int(vis.sum()), 'underHud': int((vis & hud).sum()), 'visibleOutsideHud': int((vis & ~hud).sum()), 'box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None, 'changedVsBefore': int((np.abs(np.asarray(a, float) - np.asarray(b, float)).sum(2) > 18).sum())}
json.dump(M, open(os.path.join(OUT, 'frame-metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(json.dumps(M))
