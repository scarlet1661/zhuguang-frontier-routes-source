# ART-UI-07 (Claude): review images for direction C, fourth version (unloading), from the shots of shots_c.js (source-c4).
#   c4-01-卸货三态.png      empty run to fetch, loaded run into storage, final empty return, then ready; blocked; the helm at 远望站
#   c4-02-卸货时间轴.png    the same batch over the whole queue: remaining units and the departure button frame by frame (timeline.json)
#   c4-03-720p检查.png      real 720p pixels at 1:1, including the long place name
# The third-version images (c3-01..06) stay as they are; the rest of the sample did not change.
# Usage: python compose_c.py <ART-UI-07 work dir>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
WORK = sys.argv[1]; S = os.path.join(WORK, 'c4', 'shots'); OUT = os.path.join(WORK, 'c4')
F = {s: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', s) for s in (20, 22, 24, 34)}; FB = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 26)
BG, T1, T2, AM, TE = (9, 12, 14), (236, 240, 238), (170, 184, 186), (255, 181, 71), (95, 211, 195)
s = lambda n, r='1080': os.path.join(S, r, n + '.png')


def grid(name, title, cells, cols=3, cw=864, ch=486):
    lab, gap, top = 50, 14, 74; rows = (len(cells) + cols - 1) // cols
    im = Image.new('RGB', (cols * cw + (cols + 1) * gap, top + rows * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
    d.text((gap, 18), title, font=F[34], fill=T1)
    for i, (shot, head, note) in enumerate(cells):
        x = gap + (i % cols) * (cw + gap); y = top + (i // cols) * (lab + ch + gap)
        d.text((x + 2, y + 10), head, font=FB, fill=AM); d.text((x + 14 + d.textlength(head, font=FB), y + 12), note, font=F[22], fill=T2)
        im.paste(Image.open(shot).convert('RGB').resize((cw, ch), Image.LANCZOS), (x, y + lab))
    im.save(os.path.join(OUT, name)); print('C4', name, im.size)


grid('c4-01-卸货三态.png', '远望站卸货：同一批工程物资 20 U，用货位、搬运车和收货区表达；只有受阻时写原因', [
    (s('unload-approach'), '1 空车取货', '空车开进货舱，要取的货位描琥珀虚线；还要卸 20 U'), (s('unload-carry'), '2 载货入库', '第二车 8 U 出舱，货位 2 已空；收货区 8 U，还要卸 12 U'),
    (s('unload-final'), '3 最后空车归位', '20 U 全入库；车从收货区回归位点，页签换搬运车图标'),
    (s('unload-done'), '可以启航', '车已归位，启航变成琥珀主按钮，页签图标消失'), (s('unload-blocked'), '通道受阻', '车停在原地，换暂停符号；唯一一句"请离开货梯和搬运通道"'),
    (s('helm-relay'), '航行台', '最后归位时启航栏挂同一个搬运车图标；目的地未选，写"—"'),
])
frames = json.load(open(os.path.join(S, 'timeline.json'), encoding='utf-8'))
WORD = {'approach': '空车取货', 'grip': '空车取货', 'carry': '载货入库', 'return': '空车返回', 'done': '卸货完成'}
cells = []
for i, f in enumerate(frames):
    word = '最后空车归位' if f['ph'] == 'returning' else WORD[f['sub']]
    car = '' if f['sub'] == 'done' else '第 %d 车 · ' % (min(i // 3, 2) + 1)
    cells.append((os.path.join(S, 'timeline', f['file']), car + word, f['t'], f['left'], f['departReady']))
cols, cw, ch, gap, lab, top = 5, 520, 324, 14, 64, 74; rows = (len(cells) + cols - 1) // cols
im = Image.new('RGB', (cols * cw + (cols + 1) * gap, top + rows * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 18), '同一批货的卸货时间轴：还要卸 20 → 12 → 4 → 0 U，每车进了收货区才扣；启航只在车归位后可用', font=F[34], fill=T1)
for i, (p, head, t, left, ready) in enumerate(cells):
    x = gap + (i % cols) * (cw + gap); y = top + (i // cols) * (lab + ch + gap)
    d.text((x + 2, y + 4), head, font=F[24], fill=AM)
    d.text((x + 2, y + 34), '%.1f s · 还要卸 %d U · ' % (t, left), font=F[20], fill=T2)
    d.text((x + 2 + d.textlength('%.1f s · 还要卸 %d U · ' % (t, left), font=F[20]), y + 34), '启航可用' if ready else '启航不可用', font=F[20], fill=TE if ready else T2)
    im.paste(Image.open(p).convert('RGB').crop((350, 96, 1890, 1056)).resize((cw, ch), Image.LANCZOS), (x, y + lab))
im.save(os.path.join(OUT, 'c4-02-卸货时间轴.png')); print('C4 c4-02', im.size)
CROPS = [(s('unload-approach', '720'), (440, 60, 1280, 700), '720p 空车取货'), (s('unload-carry', '720'), (440, 60, 1280, 700), '720p 载货入库'),
         (s('unload-final', '720'), (440, 60, 1280, 700), '720p 最后空车归位'), (s('unload-blocked', '720'), (440, 60, 1280, 700), '720p 通道受阻'),
         (s('helm-relay', '720-long'), (300, 520, 1100, 720), '720p 长地名：停靠青禾地表港，最后归位')]
W = 20 + 2 * (840 + 20); im = Image.new('RGB', (W, 100 + 2 * (640 + 50) + 260), BG); d = ImageDraw.Draw(im); d.text((20, 14), '720p 原始像素（1:1，未放大）', font=F[34], fill=T1)
for i, (p, box, cap) in enumerate(CROPS):
    c = Image.open(p).convert('RGB').crop(box)
    x, y = (20 + (i % 2) * 860, 70 + (i // 2) * 690) if i < 4 else (20, 70 + 2 * 690)
    d.text((x, y), cap, font=F[24], fill=AM); im.paste(c, (x, y + 34))
im.save(os.path.join(OUT, 'c4-03-720p检查.png')); print('C4 c4-03', im.size)
