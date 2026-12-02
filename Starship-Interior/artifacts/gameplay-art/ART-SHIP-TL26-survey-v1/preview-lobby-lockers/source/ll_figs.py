# TL26 lobby lockers study (Claude): figures, now | A | B with the same camera / exposure / frame per sheet.
#   LL_full_now_A_B.png    the standing frames, stacked at native 1280 x 720 (no resampling)
#   LL_close_now_A_B.png   the oblique side close-up, stacked at native 1280 x 720
#   LL_walk_now_A_B.png    supporting: the forward walk view just inside the rest door, three columns
# Usage: python ll_figs.py <raw dir> <shots json> <work dir (layout.json, check.json)> <out dir>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
RAW, SHJ, W, OUT = sys.argv[1:5]; SH = {s['name']: s for s in json.load(open(SHJ, encoding='utf-8'))['shots']}
CK = json.load(open(os.path.join(W, 'check.json'), encoding='utf-8')); MA = CK['A']['measured']; NB = CK['B']['measured']['niche']; WL = CK['A']['wall']
F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
SRC = '图像来源：Blender CPU 设计预览（Claude），不是客户端实拍 · P0 预览灯组 · 曝光 0 · 现状 = 当前累计装配（Interior_Crew f96af800，含长凳 B、餐桌 / 备餐台 A、上下铺 A）'
LAB = {'now': '现状（灰模方盒 130×44×150）', 'A': 'A 连续齐平柜门，门边折出藏指拉口', 'B': 'B 门口侧一格开放快取龛 + 值班用品袋，其余齐平'}
DIM = ('两版同一柜体：地面占地 x 190–320、前面 y −402 不变，顶盖前沿外凸 0.2；顶盖 z 148–150.5 背面压进舷壁 %.1f（现状顶部离墙 %.1f、背面最大离墙 %.0f）；端板背面沿舷壁弧线'
       % (-WL['topBackGapCm'], WL['nowTopGapCm'], WL['nowBackGapMaxCm']))
DIM2 = ('踢脚凹 %.1f 深 × %.1f 高；拉口 2.6 宽、石墨翻边，深 %.0f 到石墨衬板，A 三扇在 z 82–128；门缝 0.8，后面是石墨隔板' % (MA['toeRecessDepthCm'], MA['toeRecessHeightCm'], MA['pullSlotDepthToBackerCm']))
NICHE = ('B：龛净宽 %.0f × 净高 %.0f（挡边顶 z %.0f 到 148），3 cm 合金挡边；值班袋 32 × 30.5 × 32.6，抬过挡边 %.2f、上方余 %.1f、两侧余 %.0f / %.0f，提手前沿在门面后 %.1f；龛下柜门拉口 z 50–88'
         % (NB['clearWidthCm'], NB['clearHeightCm'], NB['lipTop'], NB['liftOverLipCm'], NB['headroomCm'], NB['sideClearCm'][0], NB['sideClearCm'][1], -402.0 - NB['loopFrontY']))
FLAGS = '只是选稿预览：未装船、未进 Unreal、未做 GPU 验证（installed / unrealVerified / gpuVerified = false）'
def cam(s): return '机位：眼点 (%s) → 目标 (%s)，hfov %s，16:9' % (', '.join('%g' % v for v in s['eye']), ', '.join('%g' % v for v in s['target']), s['hfov'])
def stack(shot, title, note, fn):
    W1, H1, G, LH = 1280, 720, 12, 40; foot = [cam(SH[shot]), note, DIM, DIM2, NICHE, SRC, FLAGS]
    im = Image.new('RGB', (W1 + 2 * G, 56 + 3 * (LH + H1 + G) + 32 * len(foot) + 12), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(24), fill=INK)
    for k, tag in enumerate(('now', 'A', 'B')):
        y = 56 + k * (LH + H1 + G); d.text((G + 4, y + 4), LAB[tag], font=F(22), fill=YEL if k else INK)
        src = Image.open(os.path.join(RAW, 'M1_%s_look_%s.png' % (shot, tag))).convert('RGB'); assert src.size == (W1, H1), src.size; im.paste(src, (G, y + LH))
    y = 56 + 3 * (LH + H1 + G)
    for i, t in enumerate(foot): d.text((G, y + 32 * i), t, font=F(15), fill=SUB)
    im.save(os.path.join(OUT, fn)); print(fn, im.size)
def cols(shot, title, note, fn, W1=840):
    H1 = W1 * 9 // 16; G = 12; foot = [cam(SH[shot]) + ' · ' + note, SRC, FLAGS]
    im = Image.new('RGB', (3 * W1 + 4 * G, 56 + 44 + H1 + 12 + 32 * len(foot)), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, tag in enumerate(('now', 'A', 'B')):
        x = G + k * (W1 + G); d.text((x + 4, 62), LAB[tag], font=F(22), fill=YEL if k else INK)
        im.paste(Image.open(os.path.join(RAW, 'M1_%s_look_%s.png' % (shot, tag))).convert('RGB').resize((W1, H1), Image.LANCZOS), (x, 100))
    for i, t in enumerate(foot): d.text((G, 100 + H1 + 12 + 32 * i), t, font=F(18), fill=SUB)
    im.save(os.path.join(OUT, fn)); print(fn, im.size)
os.makedirs(OUT, exist_ok=True)
stack('full', '听澜 TL-26 · 休息舱 / 值班室交界储物柜选稿 · 站姿全幅（同机位、同曝光、原尺寸 1280×720）',
      'R3 通道值班室一侧站姿眼高 162 回望：看得到柜门正面和前端侧板。从休息舱门向前走时，柜子后端板藏在隔墙后 17.5 cm 的缝里，走向值班台的任何站点都看不到侧板', 'LL_full_now_A_B.png')
stack('close', '听澜 TL-26 · 休息舱 / 值班室交界储物柜选稿 · 前端斜侧近景（同机位、同尺度、原尺寸 1280×720）', '眼高 160 从柜前端外侧斜看：顶盖接墙、前端侧板、三道拉口与快取龛（画面约 z 60–152，踢脚凹看站姿全幅）', 'LL_close_now_A_B.png')
cols('walk', '听澜 TL-26 · 储物柜选稿 · 补充：出休息舱门向前走的站姿（同机位）', '进门后第一眼，柜门正面斜看、看不到侧板（仅作参考，不是交付机位）', 'LL_walk_now_A_B.png')
