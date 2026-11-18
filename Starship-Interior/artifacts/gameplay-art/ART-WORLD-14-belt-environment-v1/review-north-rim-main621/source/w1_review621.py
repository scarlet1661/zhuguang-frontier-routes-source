# MAIN621 review sheet (Claude): the first visual break from the north rim to the loading equipment, on the engineering's own CPU single-clay
# frames of Automation/Evidence/Rim621 (combined = MAIN619 re-joined mother rock + north-rim fracture + MAIN620 benches). Inputs are read and
# cited by path + SHA; the sheet is a new, annotated review image (not a player image).
# Usage: python w1_review621.py <out dir>
import os, sys, json, hashlib
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; R = os.path.join(GAME, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Rim621')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/'); F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', n)
GREEN, RED, YEL = (70, 200, 120), (240, 80, 60), (250, 210, 60)
P = {'far': os.path.join(R, 'combined', 'approach-far-after.png'), 'near': os.path.join(R, 'combined', 'approach-near-after.png'), 'berth': os.path.join(R, 'combined', 'berth-wide-after.png'),
     'sheetA': os.path.join(R, '进港断口对照.jpg'), 'sheetB': os.path.join(R, '岩壁与装载区-灰模.jpg')}
ITEMS = [
 {'n': 1, 'view': 'approach-far（2.04 km，眼点 site 2035.9, −2.1, 5.1 m）', 'file': 'far', 'box': (568, 148, 650, 196), 'verdict': '通过', 'note': '北侧悬岩前端的斜向退台读得出前后两层断面，中间一道暗楔就是退台。'},
 {'n': 2, 'view': 'approach-near（734 m，眼点 site 734.2, −6.1, 7.2 m）', 'file': 'near', 'box': (60, 10, 360, 330), 'verdict': '通过', 'note': '岩顶出画后，左侧受光岩壁一路把视线往洞里带。'},
 {'n': 3, 'view': 'approach-near（734 m）', 'file': 'near', 'box': (480, 0, 640, 185), 'verdict': '第一个断点', 'note': '岩壁止于两块圆石，石后到井架、输送桥之间约 100 px 是没受光的洞内深处，亮面没有接到设备脚下，引导在这里断开。'},
]
far = Image.open(P['far']).convert('RGB'); near = Image.open(P['near']).convert('RGB'); W = 1280
fc = far.crop((520, 110, 720, 230)); fc = fc.resize((fc.width * 3, fc.height * 3), Image.LANCZOS)
H = 70 + 360 + 20 + 720 + 30 + 3 * 32 + 70; sheet = Image.new('RGB', (W, H), (24, 27, 32)); dr = ImageDraw.Draw(sheet)
dr.text((16, 12), 'MAIN621 北侧洞沿到装载设备 · 第一处视觉断点（工程 CPU 单灰几何图，combined）', font=F(22), fill=(240, 240, 240))
dr.text((16, 44), '上：2.04 km 进港，北侧岩沿局部 (520,110)–(720,230) 放大 3 倍　　下：734 m 进港整帧 1280 × 720', font=F(14), fill=(190, 190, 190))
y0 = 70; sheet.paste(fc, (0, y0))
a, b, c, d = ITEMS[0]['box']; A, B, C, D = (a - 520) * 3, (b - 110) * 3, (c - 520) * 3, (d - 110) * 3; dr.ellipse([A, y0 + B, C, y0 + D], outline=GREEN, width=3); dr.text((C + 6, y0 + B), '1', font=F(24), fill=GREEN)
dr.multiline_text((fc.width + 24, y0 + 20), '圈 1：退台的前后两层断面\n（720p 原尺寸约 10 × 3 px 的暗楔）', font=F(16), fill=GREEN, spacing=6)
y1 = y0 + 360 + 20; sheet.paste(near, (0, y1))
for it in ITEMS[1:]:
    a, b, c, d = it['box']; col = GREEN if it['verdict'] == '通过' else RED
    dr.ellipse([a, y1 + b, c, y1 + d], outline=col, width=4); dr.text((c + 4, y1 + b + 4), str(it['n']), font=F(26), fill=col)
y2 = y1 + 720 + 30
for k, it in enumerate(ITEMS): dr.text((16, y2 + k * 32), '%d【%s】%s　%s' % (it['n'], it['verdict'], it['view'], it['note']), font=F(15), fill=GREEN if it['verdict'] == '通过' else RED)
dr.text((16, y2 + 3 * 32 + 12), '之后（不是第一个断点，工程已记）：泊位回望里门架两柱之间、破碎机背后的切面仍近乎全黑。', font=F(15), fill=YEL)
sheet.save(os.path.join(OUT, 'main621-first-break.png'), optimize=True)
json.dump({'task': 'MAIN621', 'reviewer': 'Claude', 'kind': 'review only: no model, no texture, nothing installed',
           'inputs': {k: {'path': rel(v), 'sha256': sha(v)} for k, v in P.items()},
           'firstVisualBreak': {'view': 'approach-near (734 m)', 'eyeSiteM': [734.247, -6.072, 7.166], 'circle1280x720': list(ITEMS[2]['box']), 'reason': ITEMS[2]['note']},
           'items': [{**it, 'box': list(it['box']), 'image': rel(P[it['file']])} for it in ITEMS],
           'afterTheFirstBreak': 'berth-wide: the cut face behind the crusher, between the gantry columns, is still nearly black (already noted by engineering)',
           'mainSection620': 'superseded by MAIN621 (same review items, the two new comparison sheets)'}, open(os.path.join(OUT, 'review.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('ok')
