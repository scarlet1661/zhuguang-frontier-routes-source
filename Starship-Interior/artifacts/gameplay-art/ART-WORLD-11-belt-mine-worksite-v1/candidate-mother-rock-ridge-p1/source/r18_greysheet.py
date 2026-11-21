# stack the r7 grey before|after pairs into one labelled sheet. Usage: python r18_greysheet.py <grey prefix> <out png>
import sys
from PIL import Image, ImageDraw, ImageFont
V = [('approach-near', '734 m 进港原机位'), ('rear-full', '工程整岩背面机位'), ('shoulder', '斜上方岩肩机位'), ('top-oblique', '南侧斜上方（补充）'), ('under', '北侧底腹（补充）')]
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18); FB = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22)
ims = [Image.open('%s_%s.png' % (sys.argv[1], k)) for k, _ in V]; W, H = ims[0].size
S = Image.new('RGB', (W, 46 + len(V) * (H + 28)), (24, 24, 24)); d = ImageDraw.Draw(S)
TITLE = sys.argv[3] if len(sys.argv) > 3 else '模型预览 · CPU 灰模同机位对照：左 = 721 阶段件（stage-station-side-p0），右 = 整岩 721W；单一灰色 + 星光朗伯 + 环境光，无材质、无阴影'
d.text((10, 10), TITLE, font=FB, fill=(255, 200, 90))
for i, ((k, lab), im) in enumerate(zip(V, ims)):
    y = 46 + i * (H + 28); d.text((10, y + 3), lab, font=F, fill=(230, 230, 230)); S.paste(im, (0, y + 26))
S.save(sys.argv[2]); print('ok')
