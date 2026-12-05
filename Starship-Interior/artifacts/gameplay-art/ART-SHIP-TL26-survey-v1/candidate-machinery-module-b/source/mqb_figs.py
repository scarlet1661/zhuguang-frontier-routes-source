# TL26 machinery-room service module B, formal (Claude): one sheet, tiles native 1280 x 720.
#   MQB_formal.png  row 1: door station  now (study frame) | formal latched | close-up latched      row 2: inside station  now | formal latched | close-up pulled
# Usage: python -B mqb_figs.py <work> <preview-machinery-service dir>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W, PRE = sys.argv[1:3]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
RW = j(W, 'views', 'raw'); PRW = j(PRE, 'views', 'raw'); OUT = j(W, 'views'); CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
st, FB, NP, FR, CD = CK['study'], CK['fbx'], CK['newParts'], CK['frameCompare'], CK['collision']; IC, MOD = 'SM_TL26_Interior_Crew', 'SM_TL26_ServiceModule'; fb = FB[IC]; m = st['mechanism']
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组（舱内点光 (−300, −270, 240) + 太阳 + 灰天空），曝光 0，AgX；底本 candidate-roof-covers-b / candidate-canopy-inner-frame-a 只读；不是客户端实拍'
FLAGS = 'installed / unrealVerified / gpuVerified = false：正式 FBX 已出，未装船、未进 Unreal、未做 GPU 验证'
W1, H1, G, LH = 1280, 720, 12, 40
def sheet(title, rows, foot, name, tw=W1, th=H1):
    cols = max(len(r) for r in rows); im = Image.new('RGB', (cols * tw + (cols + 1) * G, 56 + len(rows) * (LH + th + G) + 28 * len(foot) + 12), BG); d = ImageDraw.Draw(im)
    d.text((G, 12), title, font=F(26), fill=INK)
    for r, row in enumerate(rows):
        y = 56 + r * (LH + th + G)
        for c, (t, src) in enumerate(row):
            x = G + c * (tw + G); d.text((x + 4, y + 6), t, font=F(18), fill=YEL); s_ = Image.open(src).convert('RGB'); assert s_.size == (W1, H1), src
            im.paste(s_, (x, y + LH))
    y = 56 + len(rows) * (LH + th + G)
    for i, t in enumerate(foot): d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
    im.save(j(OUT, name)); print(name, im.size)
CAM = '机位：左列 现状（选稿帧，底本整船）；中列 正式件；上排 门口站位 眼 (−150, −270, 162) → (−370, −300, 90) hfov 76（门开）；下排 舱内站位 眼 (−290, −240, 162) → (−300, −345, 95) hfov 76；右列 斜上近景 (−240, −275, 135) → (−305, −362, 92) hfov 54，锁止 / 抽出 18.3'
DESC = ('B 抽出模块正式件：几何与选稿 B 完全相同。SM_TL26_Interior_Crew 重出：machine_port 换掉朝过道一面，开 132 × 116 × 35 的设备舱位（口沿、两壁法兰、歧管块 + 两只插接头、两根导轨、两只定位销、两只止挡，+%d 面 %d 三角）；'
        '新件 SM_TL26_ServiceModule（%d 三角：托盘、颊板、前后横梁、黄色拉手、泵、套管）与 SM_TL26_ServiceHookL / R（各 %d 三角）' % (fb['polygonsAdded'], st['byPart'][IC], NP[MOD]['candidate']['triangles'], NP['SM_TL26_ServiceHookL']['candidate']['triangles']))
MECH = ('机构（data/placements.json）：service_hook_l / r 绕 +X 过 (y −347, z 104) 转 0…−40°（握柄拉向过道，鼻子从定位销后抬起 %.1f 到销顶之上）→ service_module 沿 +Y 平移 0…%.1f 到止挡（插接头在 4.8 cm 后脱开，套管后端 y %.1f > 插头端 %.1f；前梁离面 %.1f，过道净宽 %.1f）→ 抬离导轨（手持姿态，未摆）；压钩随模块运动'
        % (m['releasedLowestOverPinBand'] - m['pinTopZ'], m['stop']['travel'], m['couplings']['mq_b_spigot_supply']['socketBackYPulled'], m['couplings']['mq_b_spigot_supply']['spigotTipY'], st['aisle']['moduleFrontPulled'], st['aisle']['clearWidthPulled']))
CHK = ('选稿规则在正式场景重跑：与选稿 B 结果逐项相等（%d 项，仅零件改名）；与现有件交叉只有新面板与甲板面（预期）；共面 0；锁止鼻子在销后 %.1f、板销间隙 %.2f；解锁扫掠 0…−40° 与抽出扫掠 0…18.2 均 0 交叉；插接头间隙 %.2f / %.2f；托盘离轨 %.1f'
       % (len(st['equalToStudyB']), m['latched']['noseToPinRear'], m['latched']['hookPinClearance'], m['couplings']['mq_b_spigot_supply']['latchedClearance'], m['couplings']['mq_b_spigot_return']['latchedClearance'], m['trayOverRails']))
FBX = ('FBX 逐角比对（位置 / 法线 / UV0 / UV1）：Interior_Crew 对 candidate-canopy-inner-frame-a（f6a1257a）%d 面保留、−1（machine_port 朝过道面，按位置核对 %d/1）、+%d，%d → %d 三角；模块与钩件节点 / 材质槽 MI_TL26_Surface / UVMap+UV1 / 导出设置同 Interior_Crew 底本，包围盒偏差 < 0.01，右钩 = 左钩关于 x −300 镜像（点集相同）'
       % (fb['polygonsEqualToBase'], fb['removedIsMachinePortFace']['matchedByPosition'], fb['polygonsAdded'], fb['base']['triangles'], fb['candidate']['triangles']))
COL = ('碰撞提案（data/collision-proposal.json，%d → %d 盒）：machine_port 一盒换成舱位四周五盒（同体积减舱位），歧管块与两根导轨各一盒；模块托盘 / 两颊板 / 前后梁 / 拉手 / 泵壳 / 电机 共 %d 只活动盒随 service_module 走 t0 / t1；口沿、法兰、插接头、定位销、止挡、套管、小配件与压钩为无盒图形；t1 时过道净宽 %.1f，门洞无盒'
       % (CD['baseCounts']['total'], CD['counts']['total'], len(CD['addedMoving']), CD['rules']['aisleClearAtT1']))
FRM = '帧对照（正式帧 vs 选稿 B 帧，同机位同采样）：' + '；'.join('%s 逐通道最大差 %s、>8 像素 %.3f%%%s' % (k, v['maxDiffPerChannel'], v['pixelsOver8Percent'], '，像素完全相同' if v['pixelsIdentical'] else '') for k, v in FR.items())
rows = [[('现状 · 门口站位（选稿帧）', j(PRW, 'M1_door_look_now.png')), ('正式件 · 门口站位 · 锁止', j(RW, 'M1_door_look_cand.png')), ('正式件 · 斜上近景 · 锁止：套管套住插接头，压钩卡住定位销', j(RW, 'M1_close_look_cand.png'))],
        [('现状 · 舱内站位（选稿帧）', j(PRW, 'M1_inside_look_now.png')), ('正式件 · 舱内站位 · 锁止', j(RW, 'M1_inside_look_cand.png')), ('正式件 · 斜上近景 · 解锁并抽出 %.1f cm：插接头脱开，歧管与导轨露出' % m['stop']['travel'], j(RW, 'M1_close_pulled_look_cand.png'))]]
sheet('听澜 TL-26 · 机务舱左舷检修设备 B 抽出模块 · 正式件 candidate-machinery-module-b · 现状 | 正式 | 近景 · CPU 预览', rows, [CAM, DESC, MECH, CHK, FBX, COL, FRM, SRC, FLAGS], 'MQB_formal.png')
