# TL26 duty console study (Claude): the three review sheets, native 1280 x 720 tiles side by side.
#   DT_approach_now_A_B.png  original camera B2_08_duty_approach: now | A | B
#   DT_seated_now_A_B.png    original camera B2_08_duty_seated:   now | A | B
#   DT_obl_grey.png          author grey oblique from the lobby corner: now | A | B
# Usage: python -B dt_figs.py <work dir (now/ DTA/ DTB/ check.json)>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
CK = json.load(open(j(W, 'check.json'), encoding='utf-8')); OUT = j(W, 'views'); os.makedirs(OUT, exist_ok=True)
SRC = '作者预览：Blender Cycles CPU 渲染（Claude），64 采样 · AgX · P0 预览灯组 · 汐原现有色板，不是客户端实拍'
FLAGS = '选稿预览，没有 FBX；未装船、未进 Unreal、未做 GPU 验证（installed / unrealVerified / gpuVerified = false）'
def sheet(tiles, title, foot, fn):
    W1, H1, G, LH = 1280, 720, 12, 40
    im = Image.new('RGB', (3 * W1 + 4 * G, 56 + LH + H1 + G + 30 * len(foot) + 12), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, (p, lab) in enumerate(tiles):
        x = G + k * (W1 + G); d.text((x + 4, 60), lab, font=F(22), fill=YEL if k else INK)
        src = Image.open(p).convert('RGB'); assert src.size == (W1, H1), src.size; im.paste(src, (x, 56 + LH))
    y = 56 + LH + H1 + G
    for i, t in enumerate(foot): d.text((G, y + 30 * i), t, font=F(16), fill=SUB)
    im.save(j(OUT, fn)); print(fn, im.size)
r = lambda tag, nm: j(W, tag, 'views', 'raw', 'M1_%s_%s.png' % (nm, tag))
RT = lambda tag: CK[tag]['routes']['R3_rest_to_watch'] if tag != 'now' else CK['now']['routes']['R3_rest_to_watch']
CHK = '核对（check.json）：A / B 新件都不多挡坐姿看窗和看屏的射线（窗 %d / %d 条被挡，与现状相同；屏 0 / %d），屏幕原样保留，座位不动，膝部空间无新面；R3 余量 现状 %.1f → A %.1f / B %.1f cm；无共面、无退化面' % (
    CK['now']['sight']['window']['blocked'], CK['now']['sight']['window']['rays'], CK['now']['sight']['screen']['rays'], RT('now'), RT('DTA'), RT('DTB'))
sheet([(r('now', 'dt_approach_look'), '现状：封闭箱体台、孤立黄柱'), (r('DTA', 'dt_approach_look'), 'A 靠窗悬臂台：窗下梁 + 三片折板肋，黄色握持段绕台角'), (r('DTB', 'dt_approach_look'), 'B 侧骨架台：通道端一片折弯骨架，台脚连到扶握孔')],
      '听澜 TL-26 · 副船员值班台 · 走近（原机位 B2_08_duty_approach，同光照、原尺寸 1280×720）',
      ['机位：B2_08_duty_approach（P0 duty_room_watch）(300, −300, 162) → (560, −150, 100)，hfov 80，各门打开，与 B2 相同', '动作：从连接厅过来扶住台角 —— A 扶绕台角的黄色管，B 扶骨架顶上的黄套握杆（手从扶握孔穿过）',
       CHK, SRC + ' · 现状 = 当前累计装配（Interior_Crew ff982ee0）', FLAGS], 'DT_approach_now_A_B.png')
sheet([(r('now', 'dt_seated_look'), '现状'), (r('DTA', 'dt_seated_look'), 'A：记录夹嵌在右手侧浅槽里，左缘露出指槽'), (r('DTB', 'dt_seated_look'), 'B：记录夹在两条浅导边之间，前端黄色压扣')],
      '听澜 TL-26 · 副船员值班台 · 坐姿（原机位 B2_08_duty_seated，同光照、原尺寸 1280×720）',
      ['机位：B2_08_duty_seated (520, −206, 118) → (505, −112, 92)，hfov 76；人面向 +y（窗），右手在 −x（通道 / 屏幕）一侧', '动作：坐下看屏幕和窗外，伸手取走交接记录夹 —— A 手指伸进左缘指槽抬起；B 按下前端黄色压扣（23 × 4 cm，戴手套可按），向自己抽出',
       '屏幕：保留原屏的面和位置（有效面积不变）；A 屏后加后盖、背板、俯仰铰和两节短臂，线束沿臂进台面；B 屏由通道端骨架从侧边托起（侧轴 + 侧夹 + 底托），线束沿骨架下地', SRC, FLAGS], 'DT_seated_now_A_B.png')
sheet([(r('now', 'dt_obl_grey'), '现状灰模'), (r('DTA', 'dt_obl_grey'), 'A：肋板、窗下梁端板、绕角握持段两端落点、浅槽和指槽、屏下夹座'), (r('DTB', 'dt_obl_grey'), 'B：折弯骨架（台脚—上腹板—扶握孔—屏塔）、导边唇口、压扣')],
      '听澜 TL-26 · 副船员值班台 · 支承与夹扣（斜侧灰模，同机位）',
      ['机位：作者机位，站在通道一侧台角前 (400, −225, 118) → (505, −128, 66)，hfov 60，曝光 −1.0，玻璃隐藏', '前臂靠垫：两版相同，圆鼻 r 3.5、高出台面 1 cm，背面离台边 0.3 cm，舌板收进台面底下',
       '承力：A 台面 → 三片肋 → 窗下梁 → 端板入内衬；B 台面 → 骨架搁板 / 后纵梁 → 骨架落地（远端后角由斜撑落到窗下内衬），前沿翻边加强', SRC, FLAGS], 'DT_obl_grey.png')
print('DT_FIGS ok')
