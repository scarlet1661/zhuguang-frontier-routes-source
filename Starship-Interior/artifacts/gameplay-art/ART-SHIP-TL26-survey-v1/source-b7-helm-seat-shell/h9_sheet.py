# TL26 helm seat study (Claude): one captioned overview of the two versions (capture | A | B at the walk-in camera, A | B close). Usage: python h9_sheet.py <out png> <capture> <A walkin> <B walkin> <A close> <B close>
import sys
from PIL import Image, ImageDraw, ImageFont
out, cap, aw, bw, ac, bc = sys.argv[1:7]
def font(sz):
    for f in (r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simhei.ttf'):
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default()
TW = 840; G = 10; T = 56; L = 34; ld = lambda p: (lambda im: im.resize((TW, round(im.height * TW / im.width)), Image.LANCZOS))(Image.open(p).convert('RGB'))
row1 = [(ld(cap), '原片 · 客户端实拍（旧椅、旧驾驶台）'), (ld(aw), 'A 薄壳承托 · 合成在原片上'), (ld(bw), 'B 开背侧梁 · 合成在原片上')]; row2 = [(None, ''), (ld(ac), 'A · 后斜近景：薄壳 → 脊板 → 座盆 → 转盘'), (ld(bc), 'B · 后斜近景：侧梁 → 横管 → 座盆 → 转盘')]
h = row1[0][0].height; W = 3 * TW + 4 * G; H = T + 2 * (L + h + G) + G; im = Image.new('RGB', (W, H), (24, 26, 28)); d = ImageDraw.Draw(im)
d.text((G + 4, 14), '听澜 TL-26 · 驾驶员旋转观察椅 · A / B 预览 · 通道机位 r2-helm-walk-in 与后斜近景 · CPU 预览（非客户端实拍）', font=font(26), fill=(240, 240, 236)); y = T
for row in (row1, row2):
    for k, (t, lab) in enumerate(row):
        x = G + k * (TW + G); d.text((x + 6, y + 4), lab, font=font(21), fill=(255, 214, 110) if k else (220, 220, 216))
        if t is not None: im.paste(t, (x, y + L))
    y += L + h + G
d.text((G + 6, T + L + h + G + L + 10), '近景用作者预览灯（材质预览），\n上一行用按原片反推的舱内灯，\n未改动的像素就是原片。', font=font(21), fill=(190, 190, 186))
im.save(out); print('sheet', out, im.size)
