# TL26 machinery-room pump-group handover study (Claude): three sheets, tiles native 1280 x 720.
#   MH_compare.png  row 1: door station  now | A | B (module seated)        row 2: aisle standing station  now | A | B
#   MH_bearing.png  row 1: grey side oblique at the lift  A | B            row 2: side elevation (MH_section) | plan (MH_plan)
#   MH_space.png    row 1: door station  A stowed | B parked | B landed     row 2: retreat check (door station + person capsule)  A | B
# Usage: python -B mh_figs.py <work>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
RW = j(W, 'views', 'raw'); OUT = j(W, 'views'); CKJ = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); CK = CKJ['versions']; assert CKJ['verdict']['A']['pass'] and CKJ['verdict']['B']['pass']
A, Bv = CK['A'], CK['B']; la, lb = A['load'], Bv['load']; sa, sb = A['space'], Bv['space']
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组（舱内点光 + 太阳 + 灰天空），曝光 0，AgX，机务舱门开；底本 candidate-machinery-starboard-b 只读；不是客户端实拍。平面 / 侧立面为 numpy + PIL 按真实几何绘制'
FLAGS = 'installed / unrealVerified / gpuVerified = false：选稿，没有 FBX，未装船、未进 Unreal、未做 GPU 验证；等选定 A / B 再出正式件'
W1, H1, G, LH = 1280, 720, 12, 40
def wrap(lines, width, font):
    out = []
    for t in lines:
        cur = ''
        for ch in t:
            if font.getlength(cur + ch) > width and cur: out.append(cur); cur = '　' + ch
            else: cur += ch
        out.append(cur)
    return out
def sheet(title, rows, foot, name, tw=W1, th=H1):
    cols = max(len(r) for r in rows); foot = wrap(foot, cols * tw + (cols - 1) * G, F(16)); im = Image.new('RGB', (cols * tw + (cols + 1) * G, 56 + len(rows) * (LH + th + G) + 28 * len(foot) + 12), BG); d = ImageDraw.Draw(im)
    d.text((G, 12), title, font=F(26), fill=INK)
    for r, row in enumerate(rows):
        y = 56 + r * (LH + th + G)
        for c, (t, src) in enumerate(row):
            x = G + c * (tw + G); d.text((x + 4, y + 6), t, font=F(18), fill=YEL); s_ = Image.open(src).convert('RGB'); assert s_.size == (W1, H1), src
            im.paste(s_, (x, y + LH))
    y = 56 + len(rows) * (LH + th + G)
    for i, t in enumerate(foot): d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
    im.save(j(OUT, name)); print(name, im.size)
HEAD = '听澜 TL-26 · 机务舱泵组 止挡 → 卸下检修 交接 · 选稿 preview-machinery-handover · '
SHARED = ('两案共用的离轨动作：承托梁接在导轨延长线上（承托条顶 38.0 与导轨顶齐平），前后两根凸轮轴由连杆同步；右端黄色扳杆从“倒向机柜”扳到“竖起”（90°），承托条抬 %.1f，止挡凸耳底到 39.0、越过止挡块顶 37.8（余 %.1f）；'
          '模块沿抬起的承托条再滑 A %.0f / B %.0f 到行程挡片，放倒扳杆，凸耳落进梁上限位挡片之间（前后各 %.1f）。开关、压钩、抽出 18.3 行程沿用已交版本，未改' % (la['lift']['liftCm'], la['lift']['lugOverStopBlockCm'], la['seat']['slideBeyondStopCm'], lb['seat']['slideBeyondStopCm'], la['seat']['lugToKeeperTabsCm']))
NOW = '现状（止挡这一刻）：托盘只压在导轨末端 %.1f cm，估算重心已在导轨末端之外 %.1f cm：没有支承模块会翻出，只能靠人手托着' % (la['atStop']['trayOnRailsCm'], la['atStop']['centroidBeyondRailEndsCm'])
ALINE = ('A 随柜折出承托架：谁接重量 = 架梁 → 柜面两只铰座 + 两条落甲板的支腿（跨 %.1f；支腿分担 止挡 %.0f%% / 落座 %.0f%%）；落点 = 架上，总行程 %.1f，模块后端离柜口沿 %.1f；人形站位离落座模块 %.1f，背后到右舷口沿还有 %.1f，净道 %.1f、门洞可用 %.1f / 90：能退回过道'
         % (la['path']['spanCm'], 100 * la['path']['shareOnLegsAtStop'], 100 * la['path']['shareOnLegsAtSeat'], la['seat']['totalTravelCm'], la['seat']['moduleRearToLipCm'], sa['stand']['capsule']['toSupportAndModuleSeated'], sa['stand']['capsule']['toStarboardLipCm'], sa['deployed']['laneToStarboardLipCm'], sa['deployed']['doorOpeningLeftFreeCm']))
BLINE = ('B 矮检修车：谁接重量 = 车梁 → 四只脚轮；入坞时柜口两只定位锥 + 锁钩防滚防翻（止挡处重心只在后轮线内 %.2f，必须先入坞再抬）；落点 = 车上，总行程 %.1f，脚踏解锁后可推到端墙坞位锁住（模块后端离端墙 %.1f，柜口让空）；净道 %.1f、门洞可用 %.1f / 90，人形背后还有 %.1f：能退回过道'
         % (lb['path']['centroidAtStopInsideRearWheelsCm'], lb['seat']['totalTravelCm'], sb['landedWithModule']['moduleRearToEndWallCm'], sb['deployed']['laneToStarboardLipCm'], sb['deployed']['doorOpeningLeftFreeCm'], sb['stand']['capsule']['toStarboardLipCm']))
ALIM = 'A 卡在哪里：柜口下沿离甲板只有 35，架子收起后垂挂在柜面（凸 %.1f、离甲板 %.1f），长度最多约 30：模块只能再出 %.0f，后端（接头）仍离柜口沿 %.1f，模块背面和舱位内部够不到；架子离不开机柜，模块要出舱仍得人抬' % (sa['stowed']['proudOfFaceCm'], sa['stowed']['lowestZ'], la['seat']['slideBeyondStopCm'], la['seat']['moduleRearToLipCm'])
BLIM = ('B 卡在哪里：车深 %.0f，站在车外第一把够拉手要 %.0f（小腿贴车 %.0f，A 为 %.0f / %.0f）；载物掉头圆直径 %.0f，过道 147.5，两侧各只余 %.1f；横向倾翻角约 %.1f°（重心高 %.1f，轮距 35）；没有压紧带、推把和轮刹（正式件项）；空车停在端墙占过道 %.1f'
        % (sb['turning']['emptyPlan'][1], sb['stand']['capsule']['reachToHandleLatchedCm'], sb['stand']['shinsAgainstSupport']['reachToHandleLatchedCm'], sa['stand']['capsule']['reachToHandleLatchedCm'], sa['stand']['shinsAgainstSupport']['reachToHandleLatchedCm'], sb['turning']['loadedDiagonalCm'], sb['turning']['marginEachSideLoadedCm'], lb['path']['tipAngleAcrossDegAtSeat'], lb['path']['centroidHeightCm'], sb['parkedEmpty']['aisleTakenFromEndWallCm']))
MASS = '质量未定义（P0 源件没有任何质量数据）：重心按模块实体等密度体积重心估算；承重分担、倾翻角都是几何估算，不是强度校核'
CHK = '核对（data/check.json，两案 pass）：新件与现有件只在铰座 / 定位座 / 锁钩耳让进柜面与端墙 0.1；共面 > 1 mm² 0；交接动作分步扫掠（A 折出、放腿；B 停放、入坞；抽到止挡、抬起 0…90°、滑出、放下落座；B 解锁推离、端墙落位）活动件对固定件及互相 0 交叉（凸轮轴轴承、锁钩销、压钩销除外）；反向对照（不抬就滑、滑过头、入坞偏 3 cm）都被扫掠抓到'
CAM1 = '机位：上排 门口站位 眼 (−150, −270, 162) → (−330, −272, 72) hfov 76：左侧龛内黄色件是右舷隔离手柄，中间是退回舱门的过道，右侧是左舷泵组；下排 过道站位 眼 (−238, −245, 162) → (−290, −325, 55) hfov 76（离左舷柜口沿 100，三帧同一站姿同一视场，原大对照）。现状 = 模块抽到止挡；A / B = 模块落座'
CAM2 = '机位：上排 灰模侧斜（门内膝高，A 眼 (−207, −272, 58) → (−258, −336, 20)，B 眼 (−207, −262, 58) → (−258, −330, 18)，hfov 72），抬起瞬间，承托条 / 凸轮轴 / 连杆涂人形橙色；下排 侧立面与平面按真实几何正投影绘制'
CAM3 = '机位：全部为门口站位（同对照帧，眼 (−150, −270, 162) → (−330, −272, 72) hfov 76）；下排 退路检查 = 同机位加人形胶囊 r 32 / h 178，放在各案的站位（A (−300, −275.2)，B (−300, −263.6)）：人形与镜头（舱门）之间的空甲板就是退路，左侧龛内是隔离手柄，右侧是落座的模块'
sheet(HEAD + '门口站位 / 过道站位 · 现状 | A | B · CPU 预览',
      [[('现状 · 门口站位：模块抽到止挡，下面没有任何支承', j(RW, 'M1_door_now_look_now.png')), ('A 折出承托架 · 门口站位：模块落座（总行程 %.1f）' % la['seat']['totalTravelCm'], j(RW, 'M1_door_a_look_A.png')), ('B 矮检修车 · 门口站位：模块落座（总行程 %.1f）' % lb['seat']['totalTravelCm'], j(RW, 'M1_door_b_look_B.png'))],
       [('现状 · 过道站位', j(RW, 'M1_aisle_now_look_now.png')), ('A · 过道站位（同站姿）', j(RW, 'M1_aisle_a_look_A.png')), ('B · 过道站位（同站姿）', j(RW, 'M1_aisle_b_look_B.png'))]],
      [CAM1, NOW, SHARED, ALINE, BLINE, ALIM, BLIM, MASS, SRC, FLAGS], 'MH_compare.png')
sheet(HEAD + '离轨时的承重点 · 灰模侧斜 A | B + 侧立面 + 平面 · CPU 预览',
      [[('A · 灰模侧斜 · 抬起瞬间：扳杆竖起，承托条（橙）压在前后两排凸轮上；柜面铰座 + 甲板支腿', j(RW, 'M1_side_a_grey_A.png')), ('B · 灰模侧斜 · 抬起瞬间：前后两排凸轮；定位锥入座 + 四只脚轮', j(RW, 'M1_side_b_grey_B.png'))],
       [('侧立面（真实几何）：① 后凸轮 ② 前凸轮，止挡块 / 凸耳 / 导轨', j(OUT, 'MH_section.png')), ('平面（真实几何）：站位、净道、退路、隔离手柄', j(OUT, 'MH_plan.png'))]],
      [CAM2, SHARED, ALINE, BLINE, MASS, CHK, SRC, FLAGS], 'MH_bearing.png')
sheet(HEAD + '收起 / 停放 / 落位 与退路 · CPU 预览',
      [[('A 收起：架子垂挂在柜面（凸 %.1f），模块锁定' % sa['stowed']['proudOfFaceCm'], j(RW, 'M1_door_a_stowed_look_A.png')), ('B 停放：空车锁在端墙坞位（占过道 %.1f）' % sb['parkedEmpty']['aisleTakenFromEndWallCm'], j(RW, 'M1_door_b_parked_look_B.png')), ('B 落位：带模块转 90° 锁在端墙坞位，柜口让空', j(RW, 'M1_door_b_landed_look_B.png'))],
       [('A 退路检查：人形在站位，离落座模块 %.1f，背后 %.1f' % (sa['stand']['capsule']['toSupportAndModuleSeated'], sa['stand']['capsule']['toStarboardLipCm']), j(RW, 'M1_stand_a_look_A.png')), ('B 退路检查：人形在站位，离车 %.1f，背后 %.1f' % (sb['stand']['capsule']['toSupportAndModuleSeated'], sb['stand']['capsule']['toStarboardLipCm']), j(RW, 'M1_stand_b_look_B.png'))]],
      [CAM3, ALIM, BLIM, 'B 落位：车与模块在端墙占 x −399.8…−352.6 / y %.1f…%.1f，离左舷口沿 %.1f、右舷口沿 %.1f；到舱门还剩过道长 %.1f。B 过门：载物车宽 %.1f < 门净宽 90（顺长度方向推），起居舱通道 172' % (sb['landedWithModule']['box'][0][1], sb['landedWithModule']['box'][1][1], sb['landedWithModule']['toPortLipCm'], sb['landedWithModule']['toStarboardLipCm'], sb['landedWithModule']['aisleLengthLeftToDoorCm'], sb['doorPassage']['loadedWidthCm']), MASS, SRC, FLAGS], 'MH_space.png')
