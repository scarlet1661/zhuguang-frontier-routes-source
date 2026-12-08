import json, sys, os
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1] + r'\w\turn'; J = json.load(open(W + r'\turn15.json', encoding='utf-8')); F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 16); F2 = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 14)
NAME = {'reuse00': '值班舱 reuse00', 'reuse03': '机库连廊 reuse03', '000': '装载门架 000', '002': '破碎机 002'}
LAB = {'-15': '泊位视角左转 15°（朝装载机组）', '+15': '泊位视角右转 15°'}
for k, fn in (('-15', 'turn_-15_720.png'), ('+15', 'turn_+15_720.png')):
    im = Image.open(os.path.join(W, fn)).convert('RGB'); sheet = Image.new('RGB', (1280, 720 + 120), (24, 27, 32)); sheet.paste(im, (0, 40)); d = ImageDraw.Draw(sheet); r = J['yaw'][k]; S = r['samples']
    for a, b in zip(S[:-1], S[1:]):
        if not (a['inFrame'] and b['inFrame']): continue
        col = (60, 220, 120) if (a['visible'] and b['visible']) else (240, 80, 60)
        d.line([(a['pixel'][0], a['pixel'][1] + 40), (b['pixel'][0], b['pixel'][1] + 40)], fill=col, width=3)
    first = next((s for s in S if s['visible'] and s['alongM'] > 10), None)
    if first and first['inFrame']:
        x, y = first['pixel'][0], first['pixel'][1] + 40; d.ellipse([x - 12, y - 12, x + 12, y + 12], outline=(255, 230, 60), width=3); d.text((x + 14, y - 30), '首个可见连接点：距采台端 %.1f m' % first['alongM'], font=F2, fill=(255, 230, 60))
    d.text((10, 10), 'MAIN624 备用 · %s · CPU 设计光（非游戏光照）' % LAB[k], font=F, fill=(235, 235, 235))
    d.text((10, 770), '绿＝看得见  红＝被挡  连线：采台东端 (−148.0, 117.8, −3.0) → 破碎机最近面 (−27.5, 112.0, 3.0)，抬高 1 m，实长 %.1f m' % J['segment']['lengthM'], font=F2, fill=(220, 220, 220))
    d.text((10, 796), '被挡段：2–34 m %s；36–62 m %s；64–80 m %s。原地转头只改变取景，不改变遮挡。' % (NAME['reuse00'], NAME['reuse03'], NAME['000']), font=F2, fill=(220, 220, 220))
    sheet.save(os.path.join(W, 'turn_%s_marked_720.png' % ('left15' if k == '-15' else 'right15')), optimize=True)
print('ok')
