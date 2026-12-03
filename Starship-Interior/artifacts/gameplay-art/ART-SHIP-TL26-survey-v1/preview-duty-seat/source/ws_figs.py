# TL26 duty watch seat study (Claude): the two review sheets, native 1280 x 720 tiles side by side.
#   WS_approach_now_A_B.png  original camera B2_08_duty_approach (as DC_full_before_after): now | A | B, plus a row of 1:1 crops of the seat (pixels not enlarged)
#   WS_rear_grey.png         author grey from the walk behind the seat on the lobby side: now | A | B (back, under-seat support, floor feet)
# Usage: python -B ws_figs.py <work dir (now/ WSA/ WSB/ check.json)>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
CK = json.load(open(j(W, 'check.json'), encoding='utf-8')); OUT = j(W, 'views'); os.makedirs(OUT, exist_ok=True)
SRC = '作者预览：Blender Cycles CPU 渲染（Claude），64 采样 · AgX · P0 预览灯组 · 汐原现有色板，不是客户端实拍'
FLAGS = '选稿预览，没有 FBX；未装船、未进 Unreal、未做 GPU 验证（installed / unrealVerified / gpuVerified = false）'
CROP = (360, 360, 760, 720)                                                         # seat region of the approach frame, same for every tag
def sheet(tiles, title, foot, fn, crop=None):
    W1, H1, G, LH = 1280, 720, 12, 40; cw, chh = (crop[2] - crop[0], crop[3] - crop[1]) if crop else (0, 0); CH = (LH + chh + G) if crop else 0
    im = Image.new('RGB', (3 * W1 + 4 * G, 56 + LH + H1 + G + CH + 30 * len(foot) + 12), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, (p, lab, clab) in enumerate(tiles):
        x = G + k * (W1 + G); d.text((x + 4, 60), lab, font=F(22), fill=YEL if k else INK)
        src = Image.open(p).convert('RGB'); assert src.size == (W1, H1), src.size; im.paste(src, (x, 56 + LH))
        if crop:
            y0 = 56 + LH + H1 + G; d.text((x + 4, y0 + 4), clab, font=F(20), fill=YEL if k else INK)
            im.paste(src.crop(crop), (x, y0 + LH)); d.rectangle([x + crop[0], 56 + LH + crop[1], x + crop[2] - 1, 56 + LH + crop[3] - 1], outline=(255, 214, 120) if k else (200, 200, 200), width=2)
    y = 56 + LH + H1 + G + CH
    for i, t in enumerate(foot): d.text((G, y + 30 * i), t, font=F(16), fill=SUB)
    im.save(j(OUT, fn)); print(fn, im.size)
r = lambda tag, nm: j(W, tag, 'views', 'raw', 'M1_%s_%s.png' % (nm, tag))
RT = lambda t, k: CK[t]['routes'][k]
SE = lambda t, k: CK[t]['seat'][k]
CHK = ('核对（check.json）：两版都在旧座椅 + 椅背盒内（x 496–544、y −238…−182），膝部盒无新面，坐姿看窗 / 看屏被挡射线与现状相同（窗 %d / %d，屏 0 / %d）；R1_analyst / R3 余量 现状 %.1f → A %.1f / B %.1f cm；'
       '坐垫前缘顶 现状 %.1f → A %.1f / B %.1f；肩高（z 90）椅背面 y 现状 %.1f → A %.1f / B %.1f；无共面、无退化面') % (
    CK['now']['sight']['window']['blocked'], CK['now']['sight']['window']['rays'], CK['now']['sight']['screen']['rays'], RT('now', 'R3_rest_to_watch'), RT('WSA', 'R3_rest_to_watch'), RT('WSB', 'R3_rest_to_watch'),
    SE('now', 'cushionTopFront'), SE('WSA', 'cushionTopFront'), SE('WSB', 'cushionTopFront'), SE('now', 'backFaceY_z90'), SE('WSA', 'backFaceY_z90'), SE('WSB', 'backFaceY_z90'))
sheet([(r('now', 'ws_approach_look'), '现状：实心座箱 + 悬空椅背板', '现状 · 原大截取（未放大）'),
       (r('WSA', 'ws_approach_look'), 'A 薄壳固定工作椅：一片浅色壳，侧缘从座盆连到靠背', 'A · 原大截取：壳边、盆内薄垫、立柱与圆底座'),
       (r('WSB', 'ws_approach_look'), 'B 弯管架工作椅：两侧亮色弯管托两片独立软垫', 'B · 原大截取：管架、两片软垫之间的空档、四个脚座')],
      '听澜 TL-26 · 副船员值班椅 · 通道走近（原机位 B2_08_duty_approach，同 DC_full_before_after，同光照、原尺寸 1280×720）',
      ['机位：B2_08_duty_approach（P0 duty_room_watch）(300, −300, 162) → (560, −150, 100)，hfov 80，各门打开；值班台 B 正式件（Interior_Crew d05a4562）、观察窗、舱内配色不变',
       '下排是同一张图里座椅区域的原像素截取（x 360–760, y 360–720），用来确认通道原大下两版能分清：A 读成一整片带厚度的浅色壳 + 单立柱；B 读成亮色管线框 + 两块分开的深色垫 + 四个脚座',
       CHK, SRC + ' · 现状 = candidate-duty-console-b 装配', FLAGS], 'WS_approach_now_A_B.png', crop=CROP)
sheet([(r('now', 'ws_rear_grey'), '现状灰模：座箱落地，椅背板没有支承', ''),
       (r('WSA', 'ws_rear_grey'), 'A：壳背连续翻到座盆，安装板 → 套箍 → 立柱 → 铸座 6 螺栓', ''),
       (r('WSB', 'ws_rear_grey'), 'B：侧管从靠背背面弯到座下再落前腿，焊接后腿，脚座 + 两螺栓', '')],
      '听澜 TL-26 · 副船员值班椅 · 侧后灰模（靠背、座下支撑、地脚，同机位）',
      ['机位：作者机位，站在座椅后方通道靠连接厅一侧 (395, −335, 110) → (520, −210, 50)，hfov 64，曝光 −1.6，玻璃隐藏',
       'A 壳厚 1.2 cm，侧缘在座盆处高 3.2 cm、肩部翼高 6 cm，顶缘向后卷边；坐垫嵌在两侧缘之间，压进盆面 0.15 cm',
       'B 管 r 1.6 cm，座垫托板压在两根座轨上（夹块 4 只），背垫托板压在两根背管前（夹块 4 只），两块软垫之间留约 7 cm 空档；脚板压进地板 0.3 cm', SRC, FLAGS], 'WS_rear_grey.png')
print('WS_FIGS ok')
