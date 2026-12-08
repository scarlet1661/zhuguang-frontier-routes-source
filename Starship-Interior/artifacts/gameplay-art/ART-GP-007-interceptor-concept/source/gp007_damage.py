# ART-GP-007 (Claude, concept) board 3: the minimal weapon / damage set.
#   A  K-01 dorsal turret DISPLAY candidates (总体策划 6.3: dorsal is only the preferred candidate; position, retraction envelope, power
#      and door clearance are NOT approved). Envelope assumption: ring 1.6 m, stowed 0.45 m, deployed pivot 1.0 m above the local top
#      surface, barrel 1.8 m. Hull masking is measured on the real K-01 triangles: a 0.1 m top height map, then per 2 deg of azimuth the
#      highest hull elevation seen from the pivot - geometry only; the firing arc itself is Codex's to freeze.
#   B  the opponent's one weapon (chin twin-gun bay) and three exterior states (intact / damaged / disabled) shown by SHAPE.
#   C  hit / fault identification: component icons x device states (gp007_icons.py) and the cabin warning-light mapping (7.3).
# No range, hit points, damage or rate-of-fire numbers anywhere. Usage: python gp007_damage.py <k01_tris.npz> <k01.json> <icons dir> <out dir> <font ttf>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gp007_common as C
NPZ, JS, ICD, OUT, FONT = sys.argv[1:6]; F = lambda s: ImageFont.truetype(FONT, s)
K = C.k01(NPZ, JS); SS = 2
RING, STOW, PIV, BARREL = 1.6, .45, 1.0, 1.8
# ---------------------------------------------------------------- K-01 top height map (0.1 m) and turret masking
HS = 10.0; _, cov, zb, (umin, vmax, HW, HH) = C.render(K, C.view("top"), HS, pad=0)
ii, jj = np.nonzero(cov); YC = umin + (jj + .5) / HS; XC = -(vmax - (ii + .5) / HS); ZC = zb[ii, jj]
def base_at(y0):
    m = (np.hypot(XC, YC - y0) <= RING / 2); return float(ZC[m].max()), float(ZC[m].min())
CANDS = {"T1 前背": 1.5, "T2 中背": -3.0}; OCC = {}
for name, y0 in CANDS.items():
    zmax, zmin = base_at(y0); zp = zmax + PIV; r = np.hypot(XC, YC - y0); keep = r > .9
    el = np.degrees(np.arctan2(ZC[keep] - zp, r[keep])); az = np.degrees(np.arctan2(XC[keep], YC[keep] - y0)) % 360
    b = (az // 2).astype(int); mask = np.full(180, -90.0); np.maximum.at(mask, b, el)
    OCC[name] = {"yM": y0, "baseTopZM": round(zmax, 3), "baseUnevenM": round(zmax - zmin, 3), "pivotZM": round(zp, 3), "azimuthBinDeg": 2,
                 "maskElevationDeg": [round(float(v), 1) for v in mask], "maxMaskDeg": round(float(mask.max()), 1),
                 "azimuthsAboveHorizonDeg": [int(i * 2) for i in np.nonzero(mask > 0)[0]]}
    print(name, "base z %.2f (uneven %.2f)  pivot %.2f  mask max %.1f deg  min %.1f" % (zmax, zmax - zmin, zp, mask.max(), mask[mask > -90].min()))
def turret(y0, zb_, deployed):
    oc = [(RING / 2 * math.cos(math.radians(22.5 + 45 * k)), y0 + RING / 2 * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    hc = [(.65 * math.cos(math.radians(22.5 + 45 * k)), y0 + .65 * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    t = C.ext_z(oc, zb_, zb_ + .2)
    if deployed:
        t += C.ext_z([(x * .5, y0 + (y - y0) * .5) for x, y in hc], zb_ + .2, zb_ + PIV - .25) + C.ext_z(hc, zb_ + PIV - .25, zb_ + PIV + .25)
        t += C.loft(y0, C.rect(-.07, .07, zb_ + PIV - .07, zb_ + PIV + .07), y0 + BARREL, C.rect(-.06, .06, zb_ + PIV - .06, zb_ + PIV + .06))
    else:
        t += C.ext_z(hc, zb_ + .2, zb_ + STOW) + C.loft(y0 - BARREL + .4, C.rect(-.06, .06, zb_ + STOW - .1, zb_ + STOW + .02), y0, C.rect(-.07, .07, zb_ + STOW - .1, zb_ + STOW + .02))
    return t
W, H = 1900, 1700; bd = Image.new("RGB", (W, H), (246, 246, 242)); d = ImageDraw.Draw(bd)
d.text((20, 14), "ART-GP-007 · 最小武器 / 损伤方案（概念；设计预览，非 Unreal 实机；不含射程、血量、伤害或射速数值）", font=F(24), fill=(20, 30, 34))
d.text((20, 50), "A K-01 自卫炮塔显示件候选（只画包络）· B 对手唯一武器与外观三态 · C 命中 / 故障辨识（图标 × 设备状态，舱内告警灯）", font=F(15), fill=(70, 80, 84))
# ---------------------------------------------------------------- A: K-01 views with the envelopes
SC = 22; d.text((20, 92), "A  K-01 背部炮塔候选（位置、收放包络、供电、门梯净空均未批准 —— 总体策划 6.3）· 1 m = %d px" % SC, font=F(17), fill=(20, 30, 34))
def kview(v):
    img, cov, zb_, fr = C.render(K, C.view(v), SC * SS, colours=C.K01COL, pad=24); im = C.to_image(img, cov); return im.resize((im.width // SS, im.height // SS), Image.LANCZOS), fr
def wpx(fr, R, p): q = np.asarray(p, float) @ R.T; return ((q[0] - fr[0]) * SC, (fr[1] - q[1]) * SC)
TC = {"T1 前背": (210, 120, 20), "T2 中背": (40, 120, 200)}; y = 160                     # (124 put the deployed envelopes into the title line)
def label(xy, t, col, s=12): d.text(xy, t, font=F(s), fill=col, stroke_width=3, stroke_fill=(246, 246, 242))
sv, sfr = kview("side"); bd.paste(sv, (20, y)); Rs = C.view("side")
for n, y0 in CANDS.items():
    o = OCC[n]; zb_ = o["baseTopZM"]
    for (z0, z1, dash) in ((zb_, zb_ + STOW, False), (zb_, zb_ + PIV + .25, True)):
        a, b = wpx(sfr, Rs, (0, y0 - RING / 2, z1)), wpx(sfr, Rs, (0, y0 + RING / 2, z0))
        d.rectangle((20 + a[0], y + a[1], 20 + b[0], y + b[1]), outline=TC[n], width=2 if dash else 3)
    a, b = wpx(sfr, Rs, (0, y0, zb_ + PIV)), wpx(sfr, Rs, (0, y0 + BARREL, zb_ + PIV)); d.line((20 + a[0], y + a[1], 20 + b[0], y + b[1]), fill=TC[n], width=3)
    t = wpx(sfr, Rs, (0, y0, zb_ + PIV + .3)); label((20 + t[0] - 10, y + t[1] - 20), n.split()[0], TC[n], 14)
d.text((20, y + sv.height - 2), "侧视：实线 = 收起 0.45 m；细线 = 展开（枢轴 +1.0 m，炮管 1.8 m）", font=F(13), fill=(30, 40, 44))
y2 = y + sv.height + 26; tv, tfr = kview("top"); bd.paste(tv, (20, y2)); Rt = C.view("top")
for n, y0 in CANDS.items():
    c = wpx(tfr, Rt, (0, y0, 0)); rr = RING / 2 * SC; d.ellipse((20 + c[0] - rr, y2 + c[1] - rr, 20 + c[0] + rr, y2 + c[1] + rr), outline=TC[n], width=3)
    rb = BARREL * SC; d.ellipse((20 + c[0] - rb, y2 + c[1] - rb, 20 + c[0] + rb, y2 + c[1] + rb), outline=TC[n], width=1)
a, b = wpx(tfr, Rt, (-.9, -8.5, 0)), wpx(tfr, Rt, (.9, -4.5, 0))                        # ART-FUT-TRANSIT-01 JC-A dorsal pod candidate, for reference
for xx in np.arange(min(a[0], b[0]), max(a[0], b[0]), 8): d.line((20 + xx, y2 + min(a[1], b[1]), 20 + min(xx + 4, max(a[0], b[0])), y2 + min(a[1], b[1])), fill=(150, 60, 150)); d.line((20 + xx, y2 + max(a[1], b[1]), 20 + min(xx + 4, max(a[0], b[0])), y2 + max(a[1], b[1])), fill=(150, 60, 150))
label((20 + min(a[0], b[0]), y2 + max(a[1], b[1]) + 2), "TRANSIT-01 JC-A（虚线）", (150, 60, 150))
a, b = wpx(tfr, Rt, (3.86, -1.45, 0)), wpx(tfr, Rt, (3.48, 1.45, 0)); d.rectangle((20 + min(a[0], b[0]), y2 + min(a[1], b[1]), 20 + max(a[0], b[0]), y2 + max(a[1], b[1])), outline=(200, 60, 50), width=2)
label((20 + min(a[0], b[0]), y2 + max(a[1], b[1]) + 2), "右舷舱门门楣", (200, 60, 50))
d.text((20, y2 + tv.height - 2), "顶视：粗圈 = 1.6 m 座圈；细圈 = 1.8 m 炮管扫掠", font=F(13), fill=(30, 40, 44))
# polar masking plots
PX0 = 20 + tv.width + 30; PR = 130
def polar(cx, cy, name):
    o = OCC[name]; rad = lambda el: (90 - el) / 135 * PR
    for b, m in enumerate(o["maskElevationDeg"]):
        if m <= -45: continue
        poly = []
        for e in (max(m, -45), -45):
            for a in ((b * 2, b * 2 + 2) if e == max(m, -45) else (b * 2 + 2, b * 2)):
                th = math.radians(a); r = rad(e); poly.append((cx + r * math.sin(th), cy - r * math.cos(th)))
        d.polygon(poly, fill=(150, 156, 164))
    for el, w in ((60, 1), (30, 1), (0, 2), (-30, 1), (-45, 1)):
        r = rad(el); d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(60, 66, 74), width=w)
        if el > -45: label((cx + r * .707 + 2, cy - r * .707 - 12), "%d°" % el, (60, 66, 74), 10)
    d.line((cx, cy - PR - 8, cx, cy + PR), fill=(60, 66, 74)); d.line((cx - PR, cy, cx + PR, cy), fill=(60, 66, 74))
    d.text((cx - 14, cy - PR - 26), "机头", font=F(12), fill=(30, 40, 44)); d.text((cx + PR + 4, cy - 8), "右舷", font=F(12), fill=(30, 40, 44)); d.text((cx - PR - 30, cy - 8), "左舷", font=F(12), fill=(30, 40, 44))
    d.text((cx - PR, cy + PR + 8), "%s（y = %+.1f m）：灰 = 船壳遮挡" % (name, o["yM"]), font=F(13), fill=TC[name])
    d.text((cx - PR, cy + PR + 28), "最高遮挡仰角 %+.1f°；座圈下表面高差 %.2f m" % (o["maxMaskDeg"], o["baseUnevenM"]), font=F(12), fill=(30, 40, 44))
for k, name in enumerate(CANDS): polar(PX0 + PR + 30 + k * (2 * PR + 90), y + PR + 40, name)
d.multiline_text((PX0, y + 2 * PR + 110), "方位图：中心 = 天顶，粗圈 = 水平，外圈 = 俯 45°；枢轴取展开高度。\n遮挡由 K-01 真实三角的 0.1 m 顶面高度图逐 2° 计算，只是几何事实；射界由 Codex 冻结。",
                 font=F(12), fill=(30, 40, 44), spacing=5)
# turret appearance + a 3/4 view of K-01 with T1 deployed / T2 stowed
AX0 = PX0 + 2 * (2 * PR + 90) + 10
KT = np.concatenate([K, np.array(turret(CANDS["T1 前背"], OCC["T1 前背"]["baseTopZM"], True)), np.array(turret(CANDS["T2 中背"], OCC["T2 中背"]["baseTopZM"], False))])
tags = np.array(["hull"] * len(K) + ["weapon"] * (len(KT) - len(K))); img, cov, zb_, fr = C.render(KT, C.view((.75, .55, .45)), 17 * SS, tags, colours={"hull": C.K01COL["hull"], "weapon": (200, 140, 60)}, pad=12)
im = C.to_image(img, cov); im = im.resize((im.width // SS, im.height // SS), Image.LANCZOS); bd.paste(im, (AX0, y + 10))
d.text((AX0, y + 14 + im.height), "3/4 视图：T1 展开、T2 收起（赭色 = 显示件包络示意）", font=F(13), fill=(30, 40, 44))
TN = ["· 一种辅助瞄准炮塔：圆座、低矮炮罩、单管、侧挂瞄准传感器", "· 收起时是否下沉进船体（影响舱顶内侧）由 Codex 定；本图只画船体外部分",
      "· T1 在右舷舱门前方，座圈下顶面平整（高差 0.07 m）", "· T2 在舱门后方，与 TRANSIT-01 JC-A 不重叠；但座在背脊上升坡",
      "  （高差约 0.3 m），需要垫座或改位", "· 两处船壳遮挡都在水平线以下，只挡低角度俯射；舱内影响未核",
      "· 炮塔动作、开火特效、弹道表现待射界和特效预算冻结后再做"]
for i, t in enumerate(TN): d.text((AX0, y + 40 + im.height + i * 21), t, font=F(13), fill=(30, 40, 44))
AY_END = max(y2 + tv.height + 20, y + 40 + im.height + len(TN) * 21 + 10, y + 2 * PR + 140)
# ---------------------------------------------------------------- B: exterior states of the interceptor
BY = AY_END + 10; d.text((20, BY), "B  对手截击艇：唯一武器 + 外观三态（靠形状，不只靠变暗；无爆炸包、无火焰特效）", font=F(17), fill=(20, 30, 34))
SCORCH = {"damaged": {"pod_P": .45, "pod_nozzles": .8, "reactor_hump": .7}, "disabled": {"pod_P": .4, "pod_S": .55, "pod_cap_S": .55, "reactor_hump": .5, "sensor_fin": .55, "main_drive": .6, "radiators": .6}}
def state_img(state):
    P = C.interceptor(guns="deployed" if state != "disabled" else "stowed", damage=None if state == "intact" else state); tris, cols = [], []
    for n, (tag, t) in P.items():
        base = np.array(C.TAGCOL[tag], float); f = SCORCH.get(state, {}).get(n, 1.0); tris += t; cols += [tuple((base * f).astype(int))] * len(t)
    T = np.array(tris); uniq = {c: "c%d" % i for i, c in enumerate(dict.fromkeys(cols))}; tg = np.array([uniq[c] for c in cols])
    img, cov, zb_, fr = C.render(T, C.view((.75, .55, .45)), 24 * SS, tg, colours={v: k for k, v in uniq.items()}, pad=16); im = C.to_image(img, cov); return im.resize((im.width // SS, im.height // SS), Image.LANCZOS)
ST = [("intact", "完好", ["炮舱展开时炮管伸出、舱门下翻", "三个喷口完整"]),
      ("damaged", "受损（示例：左外挂推进舱中弹）", ["左舱进气罩缺失（外形缺口）", "左舱、喷口、反应堆隆起局部焦黑", "对应组件：推进降级 → 机动 / 脱离变差（运行时）"]),
      ("disabled", "失能", ["背鳍折断（外形变化）、炮管收回", "多处焦黑；无尾焰由运行时关闭推进", "漂移；是否可靠近 / 回收由运行时规则决定"])]
x = 20
for k, (s, n, cues) in enumerate(ST):
    im = state_img(s); bd.paste(im, (x, BY + 30)); d.text((x + 10, BY + 30 + im.height), n, font=F(15), fill=(20, 30, 34))
    for j, c in enumerate(cues): d.text((x + 10, BY + 54 + im.height + j * 20), "· " + c, font=F(13), fill=(30, 40, 44))
    x += im.width + 20
BEND = BY + 54 + im.height + 3 * 20 + 10
WN = ["唯一武器：机腹双管炮舱（位置 y +2.6…+7.6 m，炮口约 y +7.6 m）", "是否固定前射、可动角度多大，由 Codex 定射界后再定外观细节", "命中闪光、弹道、炮口火光都属于特效预算，本包不做"]
for j, t in enumerate(WN): d.text((x + 10, BY + 40 + j * 22), "· " + t, font=F(13), fill=(30, 40, 44))
# ---------------------------------------------------------------- C: hit / fault identification
CY = BEND + 10; d.rectangle((20, CY, W - 20, CY + 470), fill=(30, 34, 40))
d.text((36, CY + 10), "C  命中 / 故障辨识：组件图标 × 设备状态（K-01 HUD；同一套也用于玩家查看所选目标系统）", font=F(17), fill=(230, 232, 235))
COMP = [("propulsion", "推进", "机动与脱离"), ("sensor", "传感器", "识别与锁定"), ("power", "供电", "设备工作"), ("cooling", "冷却", "持续负荷"), ("weapon", "武器", "压制或防护")]
STS = [("normal", "正常"), ("degraded", "降级"), ("failed", "失效"), ("isolated", "已隔离")]
def icon(key, px, col=(240, 240, 240)):
    a = Image.open(os.path.join(ICD, "64", key + ".png")).getchannel("A").resize((px, px), Image.LANCZOS); return Image.new("RGB", (px, px), col), a
for j, (sk, sn) in enumerate(STS): d.text((220 + j * 150, CY + 46), sn, font=F(15), fill=(230, 232, 235))
for i, (ck, cn, role) in enumerate(COMP):
    yy = CY + 76 + i * 76; d.text((40, yy + 14), cn, font=F(16), fill=(230, 232, 235)); d.text((40, yy + 38), role, font=F(12), fill=(170, 176, 182))
    for j, (sk, sn) in enumerate(STS):
        t, a = icon("dmg_%s_%s" % (ck, sk), 64); bd.paste(t, (220 + j * 150, yy), a); t, a = icon("dmg_%s_%s" % (ck, sk), 24); bd.paste(t, (220 + j * 150 + 76, yy + 20), a)
LX = 220 + 4 * 150 + 30
d.text((LX, CY + 46), "状态记号（形状）与舱内设备告警灯（总体策划 7.3）", font=F(15), fill=(230, 232, 235))
LG = [("正常", "无记号", "不亮"), ("降级", "下划线", "琥珀常亮"), ("失效", "斜杠", "红色慢闪 1 Hz（≤ 3 Hz）"), ("已隔离", "方括号", "白色常亮 + 隔离标签")]
for i, (a_, b_, c_) in enumerate(LG):
    d.text((LX, CY + 80 + i * 30), a_, font=F(15), fill=(230, 232, 235)); d.text((LX + 90, CY + 80 + i * 30), b_, font=F(14), fill=(200, 204, 210)); d.text((LX + 200, CY + 80 + i * 30), c_, font=F(14), fill=(200, 204, 210))
RULES = ["· 外部命中要落到真实设备状态：HUD 图标、舱内对应设备的告警灯、可前往处理的位置，三者一致（7.3）",
         "· 维修中显示运行时的诊断 / 材料 / 进度；测试通过才回到“正常”，不做“喊修好但状态不变”",
         "· 命中反馈：单次短亮斑（≤ 0.15 s）；连续命中合并显示，同一目标闪光合计 ≤ 3 次 / 秒；不改曝光，不遮挡 HUD",
         "· 隔离 / 降载是玩家可选的处置（7.3），图标用方括号表示“已主动隔离”，与“失效”区分",
         "· 图标不带数字和文字；数值（如有）由运行时文字给出。本包不定射程、血量、伤害、射速"]
for i, r in enumerate(RULES): d.text((LX, CY + 220 + i * 26), r, font=F(13), fill=(200, 204, 210))
bd = bd.crop((0, 0, W, CY + 490)); bd.save(os.path.join(OUT, "GP007-weapon-damage.png"))
json.dump({"assumption": {"ringM": RING, "stowedHeightM": STOW, "deployedPivotM": PIV, "barrelM": BARREL, "status": "display envelope candidate - not approved (总体策划 6.3)"},
           "method": "K-01 export collections, top height map 0.1 m from the real triangles; per 2 deg azimuth (0 = nose, 90 = starboard) the highest hull elevation seen from the deployed pivot; cells within 0.9 m of the pivot axis ignored",
           "candidates": OCC}, open(os.path.join(OUT, "turret-occlusion.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("DAMAGE_OK", bd.size)
