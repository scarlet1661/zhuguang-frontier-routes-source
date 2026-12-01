# TL26 helm seat B8 material previews (Claude): the two A | B figures. Each half is the unannotated 1280 x 720 frame of its set (same camera, pose, exposure and size for A and B);
# under each frame, enlargements cut from that same frame (no new render): walk-in = the seam between the pads and the shell that this camera sees; close = headrest edge, cushion front roll, armrest root.
# Usage: python t2_figs.py <raw dir> <out dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
RAW, OUT = sys.argv[1:3]; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
LAB = {'A': 'A · 细织物坐垫 · 哑光复合壳 · 包胶扶手', 'B': 'B · 耐擦洗细纹软垫 · 同一副薄壳 · 掌握处深色胶面'}
NOTE = '作者预览（Claude）· Blender CPU 渲染，非客户端实拍 · B8 灰模几何不变（2da02afb）· 听澜舱内配色，黄色仅在原握持提示带'
def fig(shot, crops, title, out):
    ims = {v: Image.open(os.path.join(RAW, 'T2_%s_mat_cand%s.png' % (shot, v))).convert('RGB') for v in 'AB'}; W, H = ims['A'].size; G = 12; T = 56; L = 40
    ch = 230; rows = []
    for v in 'AB':
        cs = [ims[v].crop(b).resize((round((b[2] - b[0]) * ch / (b[3] - b[1])), ch), Image.LANCZOS) for b, _ in crops]; rows.append(cs)
    im = Image.new('RGB', (2 * W + 3 * G, T + L + H + G + 30 + ch + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, v in enumerate('AB'):
        x = G + k * (W + G); y = T; d.text((x + 4, y + 4), LAB[v], font=F(24), fill=YEL if v == 'B' else INK); im.paste(ims[v], (x, y + L))
        for b, _ in crops: d.rectangle([x + b[0], y + L + b[1], x + b[2], y + L + b[3]], outline=(255, 214, 120), width=2)
        xx = x; yy = y + L + H + G
        for c, (b, lab) in zip(rows[k], crops):
            d.text((xx + 2, yy), lab, font=F(19), fill=SUB); im.paste(c, (xx, yy + 28)); d.rectangle([xx, yy + 28, xx + c.width - 1, yy + 28 + ch - 1], outline=(255, 214, 120), width=2); xx += c.width + G
    d.text((G, im.height - 36), NOTE, font=F(19), fill=SUB); im.save(os.path.join(OUT, out)); print(out, im.size)
fig('walkin', [((640, 500, 1080, 720), '局部放大（同一帧）· 坐垫与薄壳的边界、扶手握持处')], '听澜 TL-26 · 驾驶椅 B8 材质预览 A | B · r2-helm-walk-in 入舱视角（原机位，曝光与画幅一致）', 'T2_pair_walkin_AB.png')
fig('close_front_oblique', [((600, 25, 820, 150), '头枕包边'), ((350, 520, 640, 690), '坐垫前缘下卷'), ((640, 440, 820, 660), '扶手立板与根部')], '听澜 TL-26 · 驾驶椅 B8 材质预览 A | B · 前斜近景（同机位、同曝光、同画幅）', 'T2_pair_close_AB.png')
