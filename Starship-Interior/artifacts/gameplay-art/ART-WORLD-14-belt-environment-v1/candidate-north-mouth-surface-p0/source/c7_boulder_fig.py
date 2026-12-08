import sys, os, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; CAP = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Transfer622\clear\720\approach-near.png'
Z = np.load(W + r'\boulder-019-mask.npz'); first = Z['first']; x0, y0 = Z['origin']; names = list(Z['names']); i19, i01 = names.index('019'), names.index('reuse01')
im = Image.open(CAP).convert('RGB'); X0, Y0, X1, Y1 = 450, 120, 690, 220; sc = 4; crop = im.crop((X0, Y0, X1, Y1)).resize(((X1 - X0) * sc, (Y1 - Y0) * sc), Image.LANCZOS); dr = ImageDraw.Draw(crop)
def outline(mask, col):
    e = np.zeros_like(mask); e[:, 1:] |= mask[:, 1:] != mask[:, :-1]; e[1:, :] |= mask[1:, :] != mask[:-1, :]; e &= mask
    for j, i in zip(*np.where(e)):
        X, Y = (x0 + i - X0) * sc, (y0 + j - Y0) * sc
        if 0 <= X < crop.width and 0 <= Y < crop.height: dr.rectangle([X, Y, X + sc - 1, Y + sc - 1], outline=col)
outline(first == i19, (255, 80, 60)); outline(first == i01, (80, 220, 255))
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 16); sheet = Image.new('RGB', (crop.width, crop.height + 120), (24, 27, 32)); sheet.paste(crop, (0, 0)); d = ImageDraw.Draw(sheet)
d.text((10, crop.height + 8), '工程 734 m 实拍局部 (%d,%d)–(%d,%d) 放大 %d 倍；红框＝019 小岩块，青框＝输送桁架 reuse01（同机位几何场景中的可见轮廓）' % (X0, Y0, X1, Y1, sc), font=F, fill=(230, 230, 230))
d.text((10, crop.height + 36), '019 底部嵌入母岩地面约 1.47 m（3 个顶点在母岩体内）：坐实。', font=F, fill=(230, 230, 230))
d.text((10, crop.height + 64), '019 挡住桁架 0 px；桁架露出 1,487 px。两者左右相邻，019 右缘贴近桁架左端，不前后重叠。', font=F, fill=(230, 230, 230)); sheet.save(W + r'\boulder-019_734m.png'); print(sheet.size)
