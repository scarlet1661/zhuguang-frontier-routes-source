# TL26-B9 formal A (Claude): figures. Left / top = the preview A frame that was chosen (high mesh, procedural material); right / bottom = the formal asset
# (game mesh, baked texture set); same camera, state, light, exposure and size.
#   K2_near_preview_formal.png      B2_06_archive_near, cassette at its stop, bars open, with same-frame enlargements
#   K2_fracture_preview_formal.png  the two fracture close views (master | control), preview row and formal row
#   K2_textures.png                 BC / ORM / N (DirectX) at reduced size and the UV0 layout
# Usage: python k2_figs.py <preview raw dir (K1 frames)> <formal work dir> <out views dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
PRE, W, OUT = sys.argv[1:4]; RAW = os.path.join(W, 'views', 'raw'); F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
LAB = ('预览 A（选定时看的高模 + 程序材质）', '正式 A（游戏网格 1,560 / 1,490 三角 · 2048 贴图 · MI_TL26_ArchiveCore）')
NOTE = '作者图（Claude）· Blender CPU 渲染，非客户端实拍 · B3 原光照、曝光 0 · 匣到止挡、两条压条打开 · 主样在左、对照样在右'
ld = lambda shot, k: Image.open(os.path.join(PRE, 'K1_%s_mat_A.png' % shot) if k == 0 else os.path.join(RAW, 'K1_%s_mat_F.png' % shot)).convert('RGB')
G = 12; T = 56; L = 38; Wd, H = 1280, 720; CROP = (400, 410, 880, 690); ch = 360; cw = round((CROP[2] - CROP[0]) * ch / (CROP[3] - CROP[1]))
im = Image.new('RGB', (2 * Wd + 3 * G, T + L + H + G + 30 + ch + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), '听澜 TL-26 · 留样匣岩芯 A · 预览 | 正式 · B2_06_archive_near 原机位，正常站姿（同曝光、同画幅）', font=F(26), fill=INK)
for k in range(2):
    x = G + k * (Wd + G); fr = ld('archive_near_open', k); d.text((x + 4, T + 4), LAB[k], font=F(22), fill=YEL if k else INK); im.paste(fr, (x, T + L)); d.rectangle([x + CROP[0], T + L + CROP[1], x + CROP[2], T + L + CROP[3]], outline=YEL, width=2)
    y = T + L + H + G; d.text((x + 2, y), '同帧放大（框内）', font=F(19), fill=SUB); im.paste(fr.crop(CROP).resize((cw, ch), Image.LANCZOS), (x, y + 30)); d.rectangle([x, y + 30, x + cw - 1, y + 30 + ch - 1], outline=YEL, width=2)
d.text((G, im.height - 36), NOTE, font=F(19), fill=SUB); im.save(os.path.join(OUT, 'K2_near_preview_formal.png')); print('K2_near_preview_formal.png', im.size)
w2, h2 = 960, 540; LW = 200
im = Image.new('RGB', (LW + 2 * w2 + 3 * G, T + 34 + 2 * (h2 + G) + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), '听澜 TL-26 · 留样匣岩芯 A · 断口近景 · 预览 | 正式（同机位、同光照、同曝光）', font=F(26), fill=INK)
for c_, t_ in enumerate(('主样断端（顺层理阶梯断开）', '对照样断端（横切层理，两斜面成脊）')): d.text((LW + G + c_ * (w2 + G) + 4, T), t_, font=F(21), fill=INK)
for r in range(2):
    y = T + 34 + r * (h2 + G); d.multiline_text((G, y + 8), ('预览 A\n高模\n程序材质', '正式 A\n游戏网格\n烘焙贴图')[r], font=F(22), fill=YEL if r else SUB, spacing=8)
    for c_, shot in enumerate(('frac_main', 'frac_ctrl')): im.paste(ld(shot, r).resize((w2, h2), Image.LANCZOS), (LW + G + c_ * (w2 + G), y))
d.text((G, im.height - 36), NOTE, font=F(19), fill=SUB); im.save(os.path.join(OUT, 'K2_fracture_preview_formal.png')); print('K2_fracture_preview_formal.png', im.size)
S = 640; TX = os.path.join(W, 'textures'); tiles = [(Image.open(os.path.join(TX, 'T_TL26_ArchiveCore_%s.png' % k)).convert('RGB').resize((S, S), Image.LANCZOS), lab) for k, lab in (('BC', 'T_TL26_ArchiveCore_BC（sRGB）'), ('ORM', 'T_TL26_ArchiveCore_ORM（R 遮蔽 · G 粗糙度 · B 金属度 0）'), ('N', 'T_TL26_ArchiveCore_N（DirectX 切线空间）'))]
tiles.append((Image.open(os.path.join(W, 'views', 'K2_uv_layout.png')).convert('RGB').resize((S, S), Image.LANCZOS), 'UV0：灰 钻取侧面 · 橙 新鲜断口 · 蓝 钻取端'))
im = Image.new('RGB', (G + 4 * (S + G), 56 + 36 + S + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), '听澜 TL-26 · 留样匣岩芯 A · 2048 × 2048 贴图（缩小显示）与 UV0 · 主样与对照样共用一套', font=F(26), fill=INK)
for i, (t_, lab) in enumerate(tiles): x = G + i * (S + G); d.text((x + 2, 60), lab, font=F(17), fill=SUB); im.paste(t_, (x, 92))
d.text((G, im.height - 36), NOTE, font=F(19), fill=SUB); im.save(os.path.join(OUT, 'K2_textures.png')); print('K2_textures.png', im.size)
