# ART-UI-07-HELM-PROJECTION P0r1 (Claude, MAIN302): only the review images the fix touches.
#   projection-02-追尾-1080p.png          the chase keyframes again (p13 now stops on the collision frame)
#   projection-06-反例修正-1080p.png       E302-01..03 at 1080p: trigger frame, 300 ms later, recovery frame (chase plate and HUD, cropped)
#   projection-07-反例修正-720p.png        the same frames as 720p pixels
# Usage: python compose_p0r1.py <work-p0r1 dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; S = os.path.join(W, 'shots')
F = {s: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', s) for s in (20, 34)}; FB = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 24)
BG, T1, T2, AM = (9, 12, 14), (236, 240, 238), (170, 184, 186), (255, 181, 71)
KF = {'p07-chase-auto': ('追尾 · 导航进港', 'ExteriorReadout：远望站 · 进港 / 12 m/s · 距港 296 m'),
      'p08-chase-braking': ('追尾 · 制动', '同一投影，读数板取代主仪表'),
      'p09-chase-idle': ('追尾 · 待命', '0 m/s · 距港 293 m'),
      'p10-chase-resumed': ('追尾 · C 重新接管', '进港，加速'),
      'p11-chase-paused': ('追尾 · 暂停', 'Readout 为 —，距港栏按条件不出现'),
      'p13-chase-collision-stop': ('追尾 · 防撞停车（P0r1 改）', '当帧停船、退出导航：待命 0 m/s，距离不动，不显示可离座；C 恢复')}


def label(d, x, y, head, note):
    d.text((x + 2, y + 8), head, font=FB, fill=AM); d.text((x + 14 + d.textlength(head, font=FB), y + 10), note, font=F[20], fill=T2)


cw, ch, gap, lab, top, cols = 864, 486, 14, 44, 70, 3; keys = list(KF); rows = (len(keys) + cols - 1) // cols
im = Image.new('RGB', (cols * cw + (cols + 1) * gap, top + rows * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '追尾 · 同一趟进港，读数板按 FWayfarerUIPresentation::ExteriorReadout（1080p，缩放；P0r1 只改了防撞停车帧）', font=F[34], fill=T1)
for i, k in enumerate(keys):
    x = gap + (i % cols) * (cw + gap); y = top + (i // cols) * (lab + ch + gap); label(d, x, y, *KF[k])
    im.paste(Image.open(os.path.join(S, 'keyframes', '1080', k + '.png')).convert('RGB').resize((cw, ch), Image.LANCZOS), (x, y + lab))
im.save(os.path.join(W, 'projection-02-追尾-1080p.png')); print('02', im.size)
ROWS = [('E302-01 导航中按 C', [('e01a-c-while-navigating', 'C 当帧：仍进港 12 m/s'), ('e01b-three-c-300ms', '连按 3 次 C，300 ms 后'), ('e01c-c-x-c-frame', 'C/X/C：第二个 C 当帧'), ('e01d-c-x-c-300ms', '300 ms 后，从原速加速')]),
        ('E302-02 防撞停车', [('e02a-collision-frame', '触发当帧：待命 0 m/s（告警 140 ms 淡入中）'), ('e02b-collision-300ms', '300 ms 后：距离不动'), ('e02c-resume-frame', '按 C 当帧：进港 0 m/s，告警清除'), ('e02d-resume-300ms', '300 ms 后：从 0 起步')]),
        ('E302-03 保存失败与重试', [('e03a-save-failed-frame', '失败当帧：保存暂停，读数 —（告警淡入中）'), ('e03b-save-failed-300ms', '300 ms 后：位置不动'), ('e03c-retry-fails-frame', '重试再失败：告警保留'),
                                  ('e03d-retry-fails-300ms', '300 ms 后：仍不动'), ('e03e-retry-ok-frame', '重试成功当帧：0 m/s 恢复导航'), ('e03f-retry-ok-300ms', '300 ms 后：从 0 起步')])]
for r, out, crop, sw in (('1080', 'projection-06-反例修正-1080p.png', (380, 740, 1540, 1080), 580), ('720', 'projection-07-反例修正-720p.png', (253, 493, 1027, 720), 774)):
    sh = round(sw * (crop[3] - crop[1]) / (crop[2] - crop[0])); cols = 6; lab2 = 34
    im = Image.new('RGB', (cols * sw + (cols + 1) * gap, top + len(ROWS) * (lab + lab2 + sh + gap) + gap), BG); d = ImageDraw.Draw(im)
    d.text((gap, 16), 'MAIN302 反例修正 · %sp%s：触发当帧、300 ms 后、恢复当帧（追尾读数板与 HUD 告警，截取下部；整帧见 fixes/%s/）' % (r, '（1:1 像素）' if r == '720' else '（缩放）', r), font=F[34], fill=T1)
    for i, (head, frames) in enumerate(ROWS):
        y = top + i * (lab + lab2 + sh + gap); d.text((gap + 2, y + 8), head, font=FB, fill=AM)
        for j, (k, note) in enumerate(frames):
            x = gap + j * (sw + gap); d.text((x + 2, y + lab), note, font=F[20], fill=T2)
            src = Image.open(os.path.join(S, 'fixes', r, k + '.png')).convert('RGB').crop(crop)
            im.paste(src if src.size[0] == sw else src.resize((sw, sh), Image.LANCZOS), (x, y + lab + lab2))
    im.save(os.path.join(W, out)); print(out, im.size)
