# TL26 helm seat B8 formal material A (Claude): figures.
#   T3_pair_walkin.png / T3_pair_close.png  left = the preview A frame the players chose from (procedural material), right = the formal material (baked textures on the new UV0);
#                                           same camera, pose, light, exposure and size; enlargements cut from the same frames
#   T3_textures.png                         BC / ORM / N (DirectX) at reduced size, the UV0 layout by group, and the detail render (cushion roll + port armrest, hfov 16)
# Usage: python t3_figs.py <preview raw dir (T2 frames)> <formal work dir> <out views dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
PRE, W, OUT = sys.argv[1:4]; RAW = os.path.join(W, 'views', 'raw'); F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
LAB = ('预览 A（玩家选定时看的程序材质）', '正式材质 A（2048 贴图 · 新 UV0 · 单槽 MI_TL26_HelmSeat）')
NOTE = '作者图（Claude）· Blender CPU 渲染，非客户端实拍 · B8 灰模几何不变（2da02afb）· 引擎父材质无织物光泽，正式图同样不加'
def fig(shot, crops, title, out):
    ims = [Image.open(os.path.join(PRE, 'T2_%s_mat_candA.png' % shot)).convert('RGB'), Image.open(os.path.join(RAW, 'T3_%s_mat_formal.png' % shot)).convert('RGB')]; Wd, H = ims[0].size; G = 12; T = 56; L = 40; ch = 230
    rows = [[im_.crop(b).resize((round((b[2] - b[0]) * ch / (b[3] - b[1])), ch), Image.LANCZOS) for b, _ in crops] for im_ in ims]
    im = Image.new('RGB', (2 * Wd + 3 * G, T + L + H + G + 30 + ch + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k in range(2):
        x = G + k * (Wd + G); y = T; d.text((x + 4, y + 4), LAB[k], font=F(24), fill=YEL if k else INK); im.paste(ims[k], (x, y + L))
        for b, _ in crops: d.rectangle([x + b[0], y + L + b[1], x + b[2], y + L + b[3]], outline=YEL, width=2)
        xx = x; yy = y + L + H + G
        for c, (b, lab) in zip(rows[k], crops):
            d.text((xx + 2, yy), lab, font=F(19), fill=SUB); im.paste(c, (xx, yy + 28)); d.rectangle([xx, yy + 28, xx + c.width - 1, yy + 28 + ch - 1], outline=YEL, width=2); xx += c.width + G
    d.text((G, im.height - 36), NOTE, font=F(19), fill=SUB); im.save(os.path.join(OUT, out)); print(out, im.size)
fig('walkin', [((640, 500, 1080, 720), '局部放大（同一帧）· 坐垫与薄壳的边界、扶手握持处')], '听澜 TL-26 · 驾驶椅 B8 · 预览 A | 正式材质 A · r2-helm-walk-in 入舱视角（原机位，曝光与画幅一致）', 'T3_pair_walkin.png')
fig('close_front_oblique', [((600, 25, 820, 150), '头枕包边'), ((350, 520, 640, 690), '坐垫前缘下卷'), ((640, 440, 820, 660), '扶手立板与根部')], '听澜 TL-26 · 驾驶椅 B8 · 预览 A | 正式材质 A · 前斜近景（同机位、同曝光、同画幅）', 'T3_pair_close.png')
# texture sheet
G = 12; S = 480; TX = os.path.join(W, 'textures'); tiles = [(Image.open(os.path.join(TX, 'T_TL26_HelmSeat_%s.png' % k)).convert('RGB').resize((S, S), Image.LANCZOS), lab) for k, lab in (('BC', 'T_TL26_HelmSeat_BC（sRGB）'), ('ORM', 'T_TL26_HelmSeat_ORM（R 遮蔽 · G 粗糙度 · B 金属度）'), ('N', 'T_TL26_HelmSeat_N（DirectX 切线空间）'))]
tiles.append((Image.open(os.path.join(W, 'views', 'T3_uv_layout.png')).convert('RGB').resize((S, S), Image.LANCZOS), 'UV0：蓝软垫 米薄壳 深灰扶手 黄握持带 灰金属 黑密封'))
det = Image.open(os.path.join(RAW, 'T3_detail_cushion_arm_mat_formal.png')).convert('RGB'); dw = 2 * S + G; det = det.resize((dw, round(det.height * dw / det.width)), Image.LANCZOS)
im = Image.new('RGB', (G + 2 * (S + G) + dw + G, 56 + 2 * (S + 40 + G) + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), '听澜 TL-26 · 驾驶椅 B8 · 正式材质 A · 2048 × 2048 贴图（缩小显示）与 UV0', font=F(26), fill=INK)
for i, (t, lab) in enumerate(tiles):
    x = G + (i % 2) * (S + G); y = 56 + (i // 2) * (S + 40 + G); d.text((x + 2, y + 6), lab, font=F(17), fill=SUB); im.paste(t, (x, y + 36))
x = G + 2 * (S + G); d.text((x + 2, 62), '细部（贴图驱动，与近景同一眼点和光照，hfov 16）· 坐垫前缘下卷与左扶手', font=F(17), fill=SUB); im.paste(det, (x, 92))
d.text((G, im.height - 36), NOTE, font=F(19), fill=SUB); im.save(os.path.join(OUT, 'T3_textures.png')); print('T3_textures.png', im.size)
