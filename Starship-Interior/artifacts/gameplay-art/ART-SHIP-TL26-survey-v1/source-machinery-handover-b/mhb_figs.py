# TL26 machinery-room pump-group handover B (low service cart), formal (Claude): one sheet, tiles native 1280 x 720.
#   MHB_formal.png  row 1: door station  now (study frame) | formal rest state (cart parked, as authored) | formal cart_seated
#                   row 2: aisle station formal cart_seated | door station formal cart_landed | grey side oblique formal cart_lifted
# Usage: python -B mhb_figs.py <work (wMHB)> <preview-machinery-handover dir>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W, PRE = sys.argv[1:3]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
RW = j(W, 'views', 'raw'); PRW = j(PRE, 'views', 'raw'); OUT = j(W, 'views'); CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
st, FB, NP, FR, CD = CK['study'], CK['fbx'], CK['newParts'], CK['frameCompare'], CK['collision']; IC = 'SM_TL26_Interior_Crew'; fb = FB[IC]; ld, sp, cl = st['load'], st['space'], CD['clearances']
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组（舱内点光 + 太阳 + 灰天空），曝光 0，AgX，机务舱门开；底本 candidate-machinery-starboard-b 只读；不是客户端实拍'
FLAGS = 'installed / unrealVerified / gpuVerified = false：正式 FBX 已出，未装船、未进 Unreal、未做 GPU 验证。未定、未加入正式件：模块质量（重心按等密度体积估算）、压紧绑带、推车把手、轮刹'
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
tris = {q.replace('SM_TL26_', ''): NP[q]['candidate']['triangles'] for q in NP if isinstance(NP[q], dict) and 'candidate' in NP[q]}
CAM = '机位：门口站位 眼 (−150, −270, 162) → (−330, −272, 72) hfov 76（上排三张、下排中）；过道站位 眼 (−238, −245, 162) → (−290, −325, 55) hfov 76（下排左）；灰模侧斜 眼 (−207, −262, 58) → (−258, −330, 18) hfov 72（下排右，升降条与凸轮轴涂人形橙色）；左上现状为选稿帧'
DESC = ('B 矮检修车正式件：几何与选稿 B 完全相同，六个预览件改正式名。SM_TL26_Interior_Crew 重出（+%d 面 %d 三角：柜面两只锥座 + 锁杆，端墙两只锥座 + 锁杆）；新件 ServiceCart %d、CartLatch %d、CartLiftStrips %d、CartLiftShaftF %d、CartLiftShaftR %d、CartLiftLink %d 三角。'
        '车组按“停放”建模：空车锁在端墙坞位、升降落下，所以原有状态（latched / pulled / on …）里车都停在端墙' % (fb['polygonsAdded'], st['byPart'][IC], tris['ServiceCart'], tris['CartLatch'], tris['CartLiftStrips'], tris['CartLiftShaftF'], tris['CartLiftShaftR'], tris['CartLiftLink']))
MECH = ('机构（data/placements.json，新增 7 条）：service_cart（t0 端墙停放 / t1 柜口坞位，四轮自由推行）、cart_latch（脚踏 0…−12° 解锁）、cart_lift_shaft_f（黄手柄 0…−90°，带动后轴、连杆、升降条 +3.0）、service_module_handover（止挡 → 升 3 → 滑 %.0f → 落座，总行程 %.1f）。'
        '状态 cart_docked / cart_stop / cart_lifted / cart_out / cart_seated / cart_rolled / cart_landed，与选稿各状态逐面最大偏差 %.1e cm' % (ld['seat']['slideBeyondStopCm'], ld['seat']['totalTravelCm'], max(v['maxDeviationCm'] for v in st['statesCheck']['states'].values())))
CHK = ('选稿规则重跑：与选稿 B 逐项相等（%d 项，仅零件改名），八段动作扫掠 0 交叉，共面 0。止挡时托盘压轨 %.1f、重心已出轨端 %.2f、在后轮线内 %.2f（先锁车再抽模块）；抬起后止挡凸耳过挡块 %.1f；落座重心距后 / 前轮 %.2f / %.2f；净道 %.1f，门洞可用 %.1f / 90；'
       '载物掉头直径 %.1f，两侧各余 %.1f；落位后模块后端离端墙 %.1f' % (len(st['equalToStudyB']), ld['atStop']['trayOnRailsCm'], ld['atStop']['centroidBeyondRailEndsCm'], ld['path']['centroidAtStopInsideRearWheelsCm'], ld['lift']['lugOverStopBlockCm'],
                                                ld['path']['centroidAtSeatFromRearWheelsCm'], ld['path']['centroidAtSeatFromFrontWheelsCm'], sp['deployed']['laneToStarboardLipCm'], sp['deployed']['doorOpeningLeftFreeCm'], sp['turning']['loadedDiagonalCm'],
                                                sp['turning']['marginEachSideLoadedCm'], sp['landedWithModule']['moduleRearToEndWallCm']))
FBX = ('FBX 逐角比对（位置 / 法线 / UV0 / UV1）：Interior_Crew 对 candidate-machinery-starboard-b（280154ab）%d 面全部保留、−0、+%d，%d → %d 三角；六个新件节点名 / 材质槽 MI_TL26_Surface / UVMap+UV1 / 导出设置同 Interior_Crew 底本，三角数 = 场景 = 导出报告 = 选稿，包围盒偏差 < 0.01'
       % (fb['polygonsEqualToBase'], fb['polygonsAdded'], fb['base']['triangles'], fb['candidate']['triangles']))
COL = ('碰撞提案（data/collision-proposal.json，%d → %d 盒）：不加固定盒（锥座、锁杆为图形）；车 15 只活动盒逐件给（2 梁含落下的升降条、4 腿、4 轮、2 底管、3 横撑），随 service_cart 走 t0 停放 / t1 柜口；模块 8 盒保留 t0 / t1，另给 handover.seated / landed。'
       '梁盒顶 38.0，落座托盘盒底 38.2；锥、锁舌、脚踏、手柄、轴与凸轮、连杆为无盒图形；门洞内无盒' % (CD['baseCounts']['total'], CD['counts']['total']))
NM = {'door_parked': '门口 停放', 'door_seated': '门口 落座', 'aisle_seated': '过道 落座', 'door_landed': '门口 落位', 'side_lifted': '灰模 抬起'}
FRM = '帧对照（正式帧 vs 选稿 B 帧，同机位同采样；正式场景车按停放建模、由状态摆位）：' + '；'.join('%s 逐通道最大差 %s、>8 像素 %.3f%%' % (NM[k], v['maxDiffPerChannel'], v['pixelsOver8Percent']) for k, v in FR.items())
rows = [[('现状 · 门口站位（选稿帧）：模块锁定，无车', j(PRW, 'M1_door_now_look_now.png')), ('正式件 · 静止状态（按建模）：空车锁在端墙坞位', j(RW, 'M1_door_parked_look_cand.png')), ('正式件 · cart_seated：车锁柜口，模块落座车上（行程 32.3）', j(RW, 'M1_door_seated_look_cand.png'))],
        [('正式件 · cart_seated · 过道站位：右舷隔离手柄在身后', j(RW, 'M1_aisle_seated_look_cand.png')), ('正式件 · cart_landed：载模块转 90° 锁回端墙，柜口敞开', j(RW, 'M1_door_landed_look_cand.png')),
         ('正式件 · cart_lifted 灰模：手柄竖起，升降条抬 3 cm，凸耳越过止挡', j(RW, 'M1_side_lifted_grey_cand.png'))]]
sheet('听澜 TL-26 · 机务舱泵组交接 B 矮检修车 · 正式件 candidate-machinery-handover-b · 现状 | 停放 | 落座 | 落位 | 抬起 · CPU 预览', rows, [CAM, DESC, MECH, CHK, FBX, COL, FRM, SRC, FLAGS], 'MHB_formal.png')
