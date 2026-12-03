# TL26 three-group refinement study (Claude): figures. Native 1280 x 720 tiles (no resampling), same camera / lights / exposure per sheet; schematics drawn to scale with PIL.
#   WD_wardrobe_full.png   row 1 now | A closed | B closed, row 2 plan envelope | A open | B open    (w_full, material preview)
#   WD_wardrobe_obl.png    the same tags from the oblique grey camera (row 2 first tile = joint notes)
#   WD_desk_full.png       now | A | B (d_full)        WD_desk_obl.png   now | A | B (d_obl grey)        WD_desk_section.png   section y 350 + the y 262 end, A | B
#   WD_stool_full.png      row 1 now | A use | B use, row 2 plan + elevation | A parked | B parked (s_full)    WD_stool_obl.png  the same from the oblique grey camera
#   WD_wardrobe_plan.png / WD_stool_plan.png  the schematics alone (1280 x 720)
# Usage: python -B wd_figs.py <raw dir> <work dir (wd_shots.json, var/layout.json, var/check.json)> <out dir>
import sys, os, json, math
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
RAW, W, OUT = sys.argv[1:4]; SH = {s['name']: s for s in json.load(open(os.path.join(W, 'wd_shots.json'), encoding='utf-8'))['shots']}
CK = json.load(open(os.path.join(W, 'var', 'check.json'), encoding='utf-8')); LAY = json.load(open(os.path.join(W, 'var', 'layout.json'), encoding='utf-8'))
F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
SRC = ('图像来源：Blender CPU 设计预览（Claude 作者预览），不是客户端实拍 · Cycles 64 采样 · P0 预览灯组 · 现状 = 当前累计装配（Interior_Crew 05c34182 = candidate-helm-jump-seat-b，'
       'Interior_Sample 91466bf9 = candidate-prep-cold-store-a）')
FLAGS = '只是选稿预览：未装船、未进 Unreal、未做 GPU 验证（installed / unrealVerified / gpuVerified = false）；冻结包只读，桌面发布和原生验收交给工程'
def rm(tag, route): return CK[tag]['routes'][route]['marginToCapsuleCm']
def rmn(g, route): return CK['now'][g][route]['marginToCapsuleCm']
def cam(s): return '机位：眼点 (%s) → 目标 (%s)，hfov %s，16:9 · %s' % (', '.join('%g' % v for v in s['eye']), ', '.join('%g' % v for v in s['target']), s['hfov'], CAMN[s['name']])
CAMN = {'w_full': 'R3_rest_to_watch 起点 = 休息舱入口侧站姿眼高 162，沿用 r3_stand 镜头 hfov 83；现有机位都看不到衣柜，这是该路线上看得最全的站点（作者机位，不是客户端机位）',
        'w_obl': '灰模作者机位（广角）：休息舱门旁地面 (160, −335)，眼高 115，朝船尾右舷看船头端板、铰节 / 枢轴与导轨、顶冠、踢脚和地脚角码、门叶厚度；开门时 A 门叶挡在舱门一侧，B 叠板收在船头端',
        'd_full': 'R1_analyst 颈部出口站姿 (250, 150) 眼高 162；现有机位都看不到记录桌',
        'd_obl': '灰模作者机位：用户一侧、靠 y 262 端头低位 (120, 235) 眼高 110，看前缘截面、膝部空间、承力件和记录板位',
        's_full': 'R1_analyst 颈部出口站姿 (250, 150) 眼高 162；现有 LAB_bench_wide 里凳子只有 83 px 宽，不用',
        's_obl': '灰模作者机位：凳子与记录桌之间低位 (215, 360) 眼高 110，看座壳到下支承的连接、脚圈 / 脚踏和靠台停放'}
def tile_label(d, x, y, t, hi): d.text((x + 4, y + 4), t, font=F(22), fill=YEL if hi else INK)
def sheet(cells, title, notes, fn, cols=3):
    """cells: list of (label, image or None, highlight); rows of `cols`"""
    W1, H1, G, LH = 1280, 720, 12, 40; rows = (len(cells) + cols - 1) // cols; foot = notes + [SRC, FLAGS]
    lines = []
    for t in foot:                                    # wrap long footer lines at ~190 characters
        while len(t) > 190: cut = t.rfind('，', 0, 190); cut = cut + 1 if cut > 100 else 190; lines.append(t[:cut]); t = '    ' + t[cut:]
        lines.append(t)
    im = Image.new('RGB', (cols * W1 + (cols + 1) * G, 56 + rows * (LH + H1 + G) + 30 * len(lines) + 12), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, (lab, src, hi) in enumerate(cells):
        x = G + (k % cols) * (W1 + G); y = 56 + (k // cols) * (LH + H1 + G); tile_label(d, x, y, lab, hi)
        if src is not None: assert src.size == (W1, H1), src.size; im.paste(src, (x, y + LH))
    y = 56 + rows * (LH + H1 + G)
    for i, t in enumerate(lines): d.text((G, y + 30 * i), t, font=F(17), fill=SUB)
    im.save(os.path.join(OUT, fn)); print(fn, im.size)
def raw(shot, kind, tag): return Image.open(os.path.join(RAW, 'M1_%s_%s_%s.png' % (shot, kind, tag))).convert('RGB')
def text_tile(lines, title):
    im = Image.new('RGB', (1280, 720), (36, 38, 42)); d = ImageDraw.Draw(im); d.text((24, 20), title, font=F(28), fill=YEL); y = 72
    for t in lines:
        while t:
            cut = len(t) if len(t) <= 44 else 44; d.text((24, y), t[:cut], font=F(22), fill=INK); t = t[cut:]; y += 32
        y += 10
    return im
# ------------------------------------------------------------------ wardrobe plan (true top view: +x fore to the right, +y starboard downwards, as the UE top viewport)
def plan_wardrobe():
    im = Image.new('RGB', (1280, 720), (250, 250, 247)); d = ImageDraw.Draw(im); s = 1.45; X0, Y0 = 140.0, -490.0
    P = lambda x, y: (X0 + 0 + (x + 170.0) * s, 40 + (y - Y0) * s - 0.0)
    def poly(pts, **k): d.polygon([P(*p) for p in pts], **k)
    def line(pts, **k): d.line([P(*p) for p in pts], **k)
    poly([(-190, -480), (200, -480), (200, -466), (-190, -466)], fill=(205, 205, 200))                                   # port liner (bunk side)
    poly([(-190, -93), (200, -93), (200, -60), (-190, -60)], fill=(205, 205, 200))                                     # starboard liner at the deck (it bulges to y -74 at z 85)
    line([(-190, -74), (200, -74)], fill=(150, 150, 145), width=1); d.text(P(-185, -88), '右舷内衬（z 85 处鼓到 y −74，地面 y −93）', font=F(15), fill=(90, 90, 86))
    poly([(167.5, -480), (172.5, -480), (172.5, -315), (167.5, -315)], fill=(160, 160, 155)); poly([(167.5, -225), (172.5, -225), (172.5, -60), (167.5, -60)], fill=(160, 160, 155))
    poly([(-150, -466), (50, -466), (50, -360), (-150, -360)], fill=(214, 206, 190), outline=(150, 140, 120)); d.text(P(-120, -425), '上下铺 x −150…50', font=F(17), fill=(80, 70, 60))
    poly([(50, -400), (64, -400), (64, -362), (50, -362)], fill=(170, 160, 140)); d.text(P(66, -398), '铺梯', font=F(14), fill=(80, 70, 60))
    line([(20, -78), (120, -78)], fill=(70, 130, 200), width=4); d.text(P(-30, -70), '舷窗 x 20…120（现状柜体已挡住它的前 60 cm）', font=F(14), fill=(50, 100, 170))
    R3 = [(-50, -305), (110, -270), (170, -270), (250, -262)]
    for a, b in zip(R3, R3[1:]):                                                                                         # capsule band r 32
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy); nx, ny = -dy / L * 32, dx / L * 32
        poly([(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], fill=(214, 232, 214))
    for p in R3[:-1]: x, y = P(*p); r = 32 * s; d.ellipse([x - r, y - r, x + r, y + r], fill=(214, 232, 214))
    line(R3, fill=(60, 150, 60), width=3); d.text(P(-45, -335), 'R3 休息舱→值班 路线（胶囊 r 32）', font=F(16), fill=(40, 120, 40))
    d.text(P(178, -352), '休息舱门\n开口 y −315…−225\n（门向 −y 滑入墙内）', font=F(15), fill=(60, 60, 58))
    poly([(60, -152), (162, -152), (162, -110), (60, -110)], fill=(235, 235, 232), outline=(40, 40, 40))
    d.text(P(66, -146), '衣柜 x 60…162（两版同一柜身）', font=F(15), fill=(30, 30, 30))
    hx, hy = 160.05, -152.9; Rr = 97.8; x0, y0 = P(hx - Rr, hy - Rr); x1, y1 = P(hx + Rr, hy + Rr)
    d.pieslice([x0, y0, x1, y1], 180, 270, fill=(250, 214, 200), outline=(200, 90, 60))                                 # A sweep (image angles: y down, so 180..270 = -x .. -y)
    line([(158.25, -153.25), (158.25, -250.65)], fill=(200, 70, 40), width=5); d.text(P(-165, -228), 'A 整扇门开到 90°：门叶伸到 y −250.7\n扫过 1/4 圆 r 98；R3 余量 %.1f（现状 %.1f）' % (rm('WAo', 'R3_rest_to_watch'), rmn('W', 'R3_rest_to_watch')), font=F(16), fill=(170, 60, 30))
    px, py = 158.8, -151.1
    for k in range(0, 91, 15):                                                                                          # B poses every 15 deg
        t = math.radians(k); fx, fy = px + (-47.8) * math.cos(t) - (1.0) * math.sin(t), py + (-47.8) * math.sin(t) + (1.0) * math.cos(t)
        ex, ey = fx - 48.55 * math.cos(t), fy + 48.55 * math.sin(t)
        line([(px, py), (fx, fy), (ex, ey)], fill=(60, 90, 200), width=2 if k < 90 else 5)
    d.text(P(176, -205), 'B 折叠门：两扇背靠背收到铰侧，\n叠板伸出 47 cm（到 y −199）；\nR3 余量 %.1f' % rm('WBo', 'R3_rest_to_watch'), font=F(16), fill=(40, 70, 180))
    d.text((24, 16), '休息舱衣柜 · 俯视包络（UE 顶视：+x 船头向右，+y 右舷向下；1 cm = %.2f px）' % s, font=F(20), fill=(20, 20, 20))
    d.text((24, 690), '红 = A 整扇门扫掠与开门位置；蓝 = B 折叠门每 15° 一档；绿 = R3 胶囊；门开着是临时状态，余量只作空间代价，不当作通过 / 不通过', font=F(15), fill=(60, 60, 60))
    return im
# ------------------------------------------------------------------ desk section
def section_desk():
    im = Image.new('RGB', (1280, 720), (250, 250, 247)); d = ImageDraw.Draw(im); s = 5.0
    for k, ver in enumerate('AB'):
        ox = 40 + k * 620; P = lambda x, z: (ox + (x + 12) * s, 650 - z * s)
        def poly(pts, **kw): d.polygon([P(*p) for p in pts], **kw)
        def line(pts, **kw): d.line([P(*p) for p in pts], **kw)
        poly([(-12, -2), (-5, -2), (-5, 120), (-12, 120)], fill=(190, 190, 186)); poly([(-12, -2), (108, -2), (108, 0), (-12, 0)], fill=(150, 150, 146))
        poly([(-4.6, 73.6), (54, 73.6), (54, 76), (-4.6, 76)], fill=(225, 225, 220), outline=(40, 40, 40))
        prof = [(53.8, 72.6), (56.4, 71.0)] + [(56.4 + 2.2 * math.cos(math.radians(a)), 73.2 + 2.2 * math.sin(math.radians(a))) for a in range(-90, 1, 15)] + \
               [(56.4 + 2.2 * math.cos(math.radians(a)), 74.4 + 2.2 * math.sin(math.radians(a))) for a in range(0, 91, 15)] + [(53.8, 76.6)]
        poly(prof, fill=(120, 140, 170), outline=(40, 40, 40))
        if ver == 'A':
            poly([(-5.1, 54), (-2.6, 54), (-2.6, 71), (-5.1, 71)], fill=(150, 160, 170)); fz = lambda x: 54.5 + (x + 2.7) * 17.0 / 46.7
            poly([(-2.7, 53.6), (44, 70.6), (44, 73.6), (-2.7, 73.6)], fill=(176, 180, 186), outline=(60, 60, 60))
            poly([(-2.5, 66), (6, 66), (6, 73.5), (-2.5, 73.5)], outline=(40, 40, 40))
            for x in (20.0, 30.0, 44.0): z = fz(x); line([(x, 0), (x, z - 0.9)], fill=(200, 80, 50), width=1); d.text(P(x - 2, z - 4), '%.1f' % (z - 0.9), font=F(14), fill=(170, 60, 30))
            hd = 'A 壁挂悬臂（三片折板托架 y 270 / 350 / 430，剖在 y 350）'; nt = ['托架底边从墙根 z 53.6 斜到 x 44 处 z 70.6；地面全空', '记录板座在桌面 y 262 端（另见斜侧灰模）']
        else:
            poly([(-5.1, 60), (-2.6, 60), (-2.6, 71), (-5.1, 71)], fill=(150, 160, 170)); poly([(49.6, 66), (51, 66), (51, 73.6), (49.6, 73.6)], fill=(176, 180, 186), outline=(60, 60, 60))
            poly([(-2.5, 66), (6, 66), (6, 73.5), (-2.5, 73.5)], outline=(40, 40, 40))
            line([(2.05, 0), (2.05, 73.6), (52.95, 73.6), (52.95, 0), (2.05, 0)], fill=(90, 110, 200), width=2)
            line([(16, 30), (50.6, 30), (50.6, 58), (16, 58), (16, 30)], fill=(90, 110, 200), width=1)
            line([(24.5, 31.6), (47.5, 31.6), (47.5, 62.6), (24.5, 62.6), (24.5, 31.6)], fill=(200, 160, 40), width=2)
            line([(50.3, 0), (50.3, 66)], fill=(200, 80, 50), width=1); d.text(P(40, 62), '66.0', font=F(14), fill=(170, 60, 30))
            hd = 'B 落地折板桌脚（蓝线 = y 262 端桌脚轮廓，黄 = 记录板插袋）'; nt = ['中段剖面：前裙板底 z 66，墙轨 z 60–71，地面全空', '桌脚只占 y 262–276 端头，桌脚外侧是记录板插袋']
        knee = [(95, 45), (72, 52), (52, 55), (46, 50), (44, 10), (30, 0)]
        line(knee, fill=(60, 150, 60), width=4); d.text(P(62, 44), '坐姿（座高 45）膝高约 55', font=F(14), fill=(40, 120, 40))
        line([(58.6, 76.6), (80, 95)], fill=(60, 150, 60), width=3); d.text(P(66, 100), '前臂倚在软前缘 z 76.6', font=F(14), fill=(40, 120, 40))
        d.text((ox + 40, 60), hd, font=F(18), fill=(20, 20, 20))
        for i, t in enumerate(nt): d.text((ox + 40, 88 + 24 * i), t, font=F(15), fill=(60, 60, 60))
    d.text((24, 16), '实验室记录桌 · 侧剖面（沿 +y 看，x 向右离墙，1 cm = 5 px）：桌面前缘、倚靠处、膝部空间与承力路径', font=F(20), fill=(20, 20, 20))
    d.text((24, 690), '红数字 = 该处承力件下沿离地高度（cm）；软前缘 seat 色 r 2.2，桌面 2.4 厚 z 73.6–76；两版用同一块记录板 23 × 31 × 1', font=F(15), fill=(60, 60, 60))
    return im
# ------------------------------------------------------------------ stool plan + elevation
def plan_stool():
    im = Image.new('RGB', (1280, 720), (250, 250, 247)); d = ImageDraw.Draw(im); s = 1.9
    P = lambda x, y: (40 + (x - 200) * s, 100 + (y - 110) * s)
    def poly(pts, **k): d.polygon([P(*p) for p in pts], **k)
    def line(pts, **k): d.line([P(*p) for p in pts], **k)
    poly([(334, 121), (393.4, 121), (393.4, 345), (334, 345)], fill=(205, 205, 200), outline=(80, 80, 80)); poly([(350.5, 250.5), (387.5, 250.5), (387.5, 329.5), (350.5, 329.5)], outline=(120, 120, 120))
    d.text(P(338, 140), '分析台 x 334…393\n(封闭箱体，\n无腿 / 无抽匣 /\n无膝凹)', font=F(14), fill=(60, 60, 60)); d.text(P(352, 300), '分析仪', font=F(14), fill=(90, 90, 90))
    for (cx, col, lab) in ((282.0, (60, 150, 60), '使用位'), (312.5, (90, 110, 200), '停放位')):
        x0, y0 = P(cx - 21, 292 - 21); x1, y1 = P(cx + 21, 292 + 21); d.ellipse([x0, y0, x1, y1], outline=col, width=2)
        d.text(P(cx - 14, 316), lab, font=F(15), fill=col)
    line([(330, 262), (330, 322)], fill=(200, 80, 50), width=3); d.text(P(300, 248), '膝前缘 x 330（离台面 4 cm）', font=F(14), fill=(170, 60, 30))
    line([(250, 150), (296, 196)], fill=(60, 150, 60), width=2)
    d.text(P(205, 225), 'R1_analyst 终点 (296, 196)\n余量 现状 %.0f → A %.0f / B %.1f' % (rmn('S', 'R1_analyst'), rm('SAu', 'R1_analyst'), rm('SBu', 'R1_analyst')), font=F(14), fill=(40, 120, 40))
    d.text((40, 52), '俯视（UE 顶视：+x 向右，+y 向下；1 cm = 1.9 px）', font=F(16), fill=(20, 20, 20))
    # elevation
    s2 = 4.2; ox = 690; Q = lambda x, z: (ox + (x - 255) * s2, 660 - z * s2)
    def qpoly(pts, **k): d.polygon([Q(*p) for p in pts], **k)
    def qline(pts, **k): d.line([Q(*p) for p in pts], **k)
    qpoly([(334, 0), (390, 0), (390, 90), (334, 90)], fill=(205, 205, 200), outline=(80, 80, 80)); qpoly([(255, -1.5), (390, -1.5), (390, 0), (255, 0)], fill=(150, 150, 146))
    qpoly([(262, 53), (302, 53), (302, 60), (262, 60)], fill=(120, 140, 170), outline=(40, 40, 40)); d.text(Q(258, 66), '座面 60（台面 90 − 30）', font=F(14), fill=(30, 30, 30))
    for xr in (265.5, 298.5): x, y = Q(xr, 24); d.ellipse([x - 5, y - 5, x + 5, y + 5], outline=(200, 160, 40), width=3)
    x, y = Q(299.2, 16); d.ellipse([x - 7, y - 7, x + 7, y + 7], outline=(90, 110, 200), width=3)
    qline([(270, 60), (282, 61), (322, 59), (330, 56), (303, 27), (297, 25), (306, 23)], fill=(60, 150, 60), width=4)
    d.text(Q(258, 34), 'A 脚圈 z 24（前沿 x 298.5）', font=F(14), fill=(150, 110, 20)); d.text(Q(300, 10), 'B 脚踏 z 16', font=F(14), fill=(60, 80, 180))
    qline([(334, 0), (334, 95)], fill=(200, 80, 50), width=1)
    d.text((ox, 52), '立面（1 cm = 4.2 px）：膝前离台面 4 cm，脚落在脚圈 / 脚踏', font=F(15), fill=(20, 20, 20))
    d.text((24, 16), '分析台工作凳 · 包络（使用位座心 x 282，停放位贴台面）', font=F(20), fill=(20, 20, 20))
    d.text((24, 690), 'R1_sample 是样品输送线，末段在台面上方 z 92–97；停放凳顶 60 与它高差 32，平面胶囊贴到台面是原有情况，单列说明不作走道判定', font=F(15), fill=(60, 60, 60))
    return im
os.makedirs(OUT, exist_ok=True)
PW, SW_, DS_ = plan_wardrobe(), plan_stool(), section_desk()
PW.save(os.path.join(OUT, 'WD_wardrobe_plan.png')); SW_.save(os.path.join(OUT, 'WD_stool_plan.png')); DS_.save(os.path.join(OUT, 'WD_desk_section.png'))
WN = ['A 整扇轻质门：1.8 厚门叶、0.5 圆折边，闭门与柜身齐平（y −152），门缝 0.3；铰侧在船头一侧端板，三只外露铰节 + 铰页；拉手是离自由边 5 cm 的石墨 D 形把手（握持 z 96–124），锁舌在自由边 z 108–112 进船尾端板的扣板',
      'B 联动折叠门：两扇 48.55 宽，船头侧上下枢轴销、背面折叶，顶部铝导轨 + 船尾门叶顶的导销；拉手在船尾门叶靠折缝处；打开后两扇背靠背贴在铰侧端板前',
      '两版共用柜身：船尾端板按舷侧曲线刻形贴到内衬（−0.6，黑色密封条），顶部 45° 顶冠收到内衬，6 cm 退进的石墨踢脚 + 端板外侧铝合金地脚角码；柜内挂衣区 x 62–129：顶隔板下的前吊座 + 背板杯座托住横杆，五件挂衣，衣下黄色约束带两端锚座 + 中间扣；右侧三层隔板带铝挡边']
sheet([('现状（P0 方块 102 × 54 × 190）', raw('w_full', 'look', 'now'), False), ('A 整扇轻质门 · 关', raw('w_full', 'look', 'WA'), True), ('B 联动折叠门 · 关', raw('w_full', 'look', 'WB'), True),
       ('俯视包络（示意，按比例）', PW, False), ('A · 开 90°', raw('w_full', 'look', 'WAo'), True), ('B · 折叠收起', raw('w_full', 'look', 'WBo'), True)],
      '听澜 TL-26 · 休息舱衣柜 wardrobe 选稿 · 休息舱入口侧站姿全幅（同机位、同光照、原尺寸 1280×720）', [cam(SH['w_full'])] + WN +
      ['包络：A 门叶开到 90° 时伸到 y −250.7、扫过 r 98 的 1/4 圆，盖住休息舱门开口 y −225 以内 25 cm，R3 余量 %.1f → %.1f（门关时 %.1f）；B 收起叠板只伸出 %.1f cm，R3 余量 %.1f；两版关门时柜身不碰内衬（最深 %.2f）、不碰甲板以外任何件'
       % (rmn('W', 'R3_rest_to_watch'), rm('WAo', 'R3_rest_to_watch'), rm('WA', 'R3_rest_to_watch'), CK['WB']['swing']['reachInFrontOfCarcassCm'], rm('WBo', 'R3_rest_to_watch'), CK['WA']['liner']['maxIntoLinerCm'])],
      'WD_wardrobe_full.png')
JT = text_tile(['顶冠：45° 斜板从柜顶前沿收到内衬，盖住柜顶与弧形舱壁之间的空腔，交线处一条密封条', '船尾端板：后缘按内衬曲线刻形（离内衬 0.6），整条密封条', '地面：石墨踢脚退进 6 cm，两侧端板外脚各一只铝合金角码、两颗螺栓',
                'A：铰侧三只外露铰节，门叶厚度和圆折边在开门时正对机位', 'B：船头侧枢轴块 + 顶导轨，两扇背靠背收在铰侧，折叶在背面'], '接点（灰模看这些）')
sheet([('现状', raw('w_obl', 'grey', 'now'), False), ('A · 关', raw('w_obl', 'grey', 'WA'), True), ('B · 关', raw('w_obl', 'grey', 'WB'), True),
       ('接点说明', JT, False), ('A · 开 90°', raw('w_obl', 'grey', 'WAo'), True), ('B · 折叠收起', raw('w_obl', 'grey', 'WBo'), True)],
      '听澜 TL-26 · 休息舱衣柜选稿 · 斜侧灰模（整船，同机位、同尺度）：柜体怎么接舱壁和地板、门怎么开', [cam(SH['w_obl'])], 'WD_wardrobe_obl.png')
DN = ['两版共用：桌面 2.4 厚（z 73.6–76），前缘一条 seat 色软倚条（r 2.2，下面倒角，顶 76.6、前到 x 58.6），斜侧能看到截面；桌面后沿下一条走线槽，屏幕原样立在新桌面上；同一块记录板 23 × 31 × 1 + 铝夹作尺度',
      'A 壁挂悬臂：墙上一条 liner_tech 墙轨 z 54–71，三片铝合金折板托架（y 270 / 350 / 430，腹板 + 3 宽下翻边），墙轨处线缆密封套进走线槽，屏后桌面一个过线孔；记录板放在 y 262 端的石墨板座里（底座、后靠 15°、前挡、两侧黄色夹颊），拿起时向上提出',
      'B 落地折板桌脚：y 262 端一只折板桌脚（腹板 + 前后翻边 + 地脚板两颗螺栓），桌脚朝过道的外侧就是记录板插袋（外板、底托、黄色翻扣，从前面抽出插回），线缆从地面密封套沿桌脚槽上到桌面；另一端墙轨 + 一片托架，前沿一条折边裙板 z 66–73.7',
      '空桌面：两版都留 x 12–52、y 305–432 的整块空面摊开记录；膝部：A 地面全空，托架下沿在 x 20 / 30 / 44 处离地 61.9 / 65.5 / 70.6；B 前裙板下 66，桌脚只占 y 262–276']
sheet([('现状（P0 方块桌 + 屏幕）', raw('d_full', 'look', 'now'), False), ('A 壁挂悬臂', raw('d_full', 'look', 'DA'), True), ('B 一侧落地折板桌脚', raw('d_full', 'look', 'DB'), True)],
      '听澜 TL-26 · 实验室记录桌 lab_desk 选稿 · 颈部出口站姿全幅（同机位、同光照、原尺寸 1280×720）', [cam(SH['d_full'])] + DN, 'WD_desk_full.png')
sheet([('现状', raw('d_obl', 'grey', 'now'), False), ('A 壁挂悬臂', raw('d_obl', 'grey', 'DA'), True), ('B 落地折板桌脚', raw('d_obl', 'grey', 'DB'), True)],
      '听澜 TL-26 · 实验室记录桌选稿 · 斜侧灰模（整船，同机位）：前缘截面、膝部空间、承力件和记录板位', [cam(SH['d_obl'])], 'WD_desk_obl.png')
SN = ['座高 60（台面 90 − 30；P0 是 55），使用位座心 x 282：坐下后膝前缘约 x 330，离分析台面 4 cm（分析台是到地的封闭箱体，没有腿、抽匣和膝凹，膝盖进不去）；停放位推到贴台面',
      'A 带脚圈单柱座：r 21 低矮铝底座、r 3 立柱，脚圈 r 16.5 在 z 24（三根辐条 + 套箍），柱顶轮毂 + 三片三角筋托住压制座盆（r 20，边沿翻到 56.5），软垫 7.1 厚、圆前缘 r 3',
      'B 带低位脚踏和停靠脚的弯管架座：两只闭合侧框（地面滑轨、立腿、座梁，弯角 r 4），后横管 z 30，低位脚踏 z 16 带橡胶套，滑轨前端两只石墨停靠脚停放时顶住台面；圆角方座盆 37 × 35 + 软垫瀑布前缘',
      '走道：R1_analyst 余量 现状 %.0f → A %.0f / B %.1f（使用位），R1_prep_operator 不变；占地 A 直径 42，B 43 × 37' % (rmn('S', 'R1_analyst'), rm('SAu', 'R1_analyst'), rm('SBu', 'R1_analyst'))]
sheet([('现状（P0 十二棱柱）', raw('s_full', 'look', 'now'), False), ('A 单柱座 · 使用位', raw('s_full', 'look', 'SAu'), True), ('B 弯管架座 · 使用位', raw('s_full', 'look', 'SBu'), True),
       ('包络（示意，按比例）', SW_, False), ('A · 靠台停放', raw('s_full', 'look', 'SAp'), True), ('B · 靠台停放（停靠脚顶台）', raw('s_full', 'look', 'SBp'), True)],
      '听澜 TL-26 · 分析台工作凳 lab_stool 选稿 · 颈部出口站姿全幅（同机位、同光照、原尺寸 1280×720）', [cam(SH['s_full'])] + SN, 'WD_stool_full.png')
ST = text_tile(['座壳：A 压制圆盆由柱顶轮毂和三片三角筋托住；B 方盆由四只铝卡扣夹在两条座梁上', '软垫：有厚度的软垫包过圆润前缘，座壳边沿翻起托住软垫', '双脚：A 落在 z 24 的脚圈；B 落在 z 16 的脚踏',
                '停放：A 底座边贴台面；B 两只石墨停靠脚顶住台面'], '接点（灰模看这些）')
sheet([('现状', raw('s_obl', 'grey', 'now'), False), ('A · 使用位', raw('s_obl', 'grey', 'SAu'), True), ('B · 使用位', raw('s_obl', 'grey', 'SBu'), True),
       ('接点说明', ST, False), ('A · 靠台停放', raw('s_obl', 'grey', 'SAp'), True), ('B · 靠台停放', raw('s_obl', 'grey', 'SBp'), True)],
      '听澜 TL-26 · 分析台工作凳选稿 · 斜侧灰模（整船，同机位）：座壳到下支承、双脚位置、靠台停放', [cam(SH['s_obl'])], 'WD_stool_obl.png')
