# ART-WORLD-03 P1 material sample (Claude): the two CPU boards (PIL only).
#   W03P1MAT-1-neutral.png   neutral-light 1:1 diorama (overview + eye-height close-up) + the six maps + tile / parameter notes
#   W03P1MAT-2-p0-camera.png the fixed P0 cameras A_approach_1st / B_landing_1st under the MAIN257 19 deg sun: P0 flat preview | sample
# Usage: python w03p1_boards.py <source dir> <work dir>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
SRC, WORK = sys.argv[1:3]; PAR = json.load(open(os.path.join(SRC, 'material_params.json'), encoding='utf-8'))
REN = os.path.join(WORK, 'renders'); TEX = os.path.join(WORK, 'sample', 'textures'); OUT = os.path.join(WORK, 'boards'); os.makedirs(OUT, exist_ok=True)
FONT = 'C:/Windows/Fonts/msyh.ttc'; f = lambda s: ImageFont.truetype(FONT, s); BG, FG, DIM, ACC = (14, 16, 20), (232, 236, 240), (160, 168, 178), (240, 200, 120)
TAG = 'CPU Cycles 预览，非实机：不是 Unreal / GPU 画面，不代表原生验收。'
# ---- board 1
W, H = 1960, 1250; im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
d.text((24, 14), 'ART-WORLD-03 P1 材质样板 · 1 中性光材质对照（CPU，非实机）', font=f(26), fill=FG)
d.text((24, 54), '1:1 示意剖面：月壤地面、70° 切岩坑壁与台阶路面（运矿路）、37° 废石场坡面（岩面复用）与碎石顶面、运矿路、尾矿池；前排三条为顶点色遮罩 R 岩面 / G 扬尘 / B 矿粉 0→1；黄黑杆 2 m（0.5 m 一段）。', font=f(15), fill=DIM)
d.text((24, 78), '中性光：灰色均匀天光 + 一盏 45° 斜光，只为看清材质；不是 MAIN257 的 19° 太阳。贴图里没有任何光照或 AO 烘焙。', font=f(15), fill=DIM)
for k, (fn, lab) in enumerate((('neutral.png', '全景（相机高 16 m，距杆约 33 m）'), ('neutral_close.png', '近看（人眼高 1.75 m，距坑壁脚约 6 m）'))):
    x = 24 + k * 964; d.text((x, 108), lab, font=f(16), fill=ACC); im.paste(Image.open(os.path.join(REN, fn)).convert('RGB').resize((944, 531), Image.LANCZOS), (x, 134))
y = 690; x0 = 24
for i, s in enumerate(('Regolith', 'Rock')):
    xs = x0 + i * 964; d.text((xs, y), {'Regolith': '月壤 Regolith（4 m 一块）', 'Rock': '岩面 Rock（4 m 一块；废石场复用）'}[s], font=f(16), fill=ACC)
    for k, c in enumerate(('BC', 'N', 'ORM')):
        im.paste(Image.open(os.path.join(TEX, 'T_W03_%s_%s.png' % (s, c))).convert('RGB').resize((300, 300), Image.LANCZOS), (xs + k * 314, y + 26))
        d.text((xs + k * 314, y + 328), c, font=f(13), fill=DIM)
m = PAR['materials']; lines = ['每张 2048 px，物理尺寸 4 m（约 2 mm/px），BaseColor sRGB / 法线 DirectX / ORM 线性（B 金属度 0）',
                               '月壤：世界 XY 投影，近处 %.0f m 一块，%.0f m 外 %.0f m 内渐变到 %.0f m 一块；远处色调过渡到矿月轨道均值' % (m['MI_W01_MoonRegolith']['tileNearM'], m['MI_W01_MoonRegolith']['farBlendStartM'], m['MI_W01_MoonRegolith']['farBlendLengthM'], m['MI_W01_MoonRegolith']['tileFarM']),
                               '坑壁岩面：三平面 / 盒投影 %.0f m，层理保持水平；废石场：同一岩面贴图 %.0f m，偏浅偏暖' % (m['MI_W01_MinePitRock']['tileNearM'], m['MI_W03_DumpRock']['tileNearM']),
                               '运矿路与台阶路面：月壤贴图压实变体 MI_W03_HaulRoad（色调 = 现装 VHaulRoad，法线 0.45，现装平色作备选）；碎石、尾矿池沿用现装平色；法线强度随距离减弱，避免远处闪烁']
for i, s in enumerate(lines):
    d.text((24, 1066 + 26 * i), s, font=f(15), fill=FG)
d.text((24, 1210), TAG, font=f(14), fill=DIM); im.save(os.path.join(OUT, 'W03P1MAT-1-neutral.png'), optimize=True)
# ---- board 2
TW, TH = 960, 540; W = 2 * TW + 60; H = 120 + 2 * (TH + 46) + 40; im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
d.text((24, 14), 'ART-WORLD-03 P1 材质样板 · 2 固定 P0 机位对照（MAIN257 19° 太阳，CPU，非实机）', font=f(26), fill=FG)
d.text((24, 54), '同一冻结 P0 几何（staging-p0）与合成机位：左 = P0 平色预览，右 = 两套样板贴图。坑位、太阳方向、曝光都没改，没有提亮；废石场坡面用复用岩面的 MI_W03_DumpRock，W03 运矿路用月壤压实 MI_W03_HaulRoad，现装港坪不变。', font=f(15), fill=DIM)
y = 110
for fid, lab in (('A_approach_1st', '进近 · 第一人称（距坪 200 m，高 120 m）'), ('B_landing_1st', '落坪 · 第一人称（离坪约 25 m）')):
    for k, tag in enumerate(('flat', 'sample')):
        x = 20 + k * (TW + 20); im.paste(Image.open(os.path.join(REN, '%s_%s.png' % (fid, tag))).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y + 26))
        d.text((x, y), '%s · %s' % (lab, 'P0 平色预览' if tag == 'flat' else '材质样板'), font=f(16), fill=ACC if tag == 'sample' else FG)
    y += TH + 46
d.text((24, H - 32), TAG, font=f(14), fill=DIM); im.save(os.path.join(OUT, 'W03P1MAT-2-p0-camera.png'), optimize=True)
print('W03P1_BOARDS 2', flush=True)
