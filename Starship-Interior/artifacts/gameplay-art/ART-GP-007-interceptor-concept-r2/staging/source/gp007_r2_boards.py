# ART-GP-007 r2 (Claude, MAIN-186): boards and machine data for the local GP-007 supplement.
#   GP007-r2-turret-reference.png  r1 export-only vs current-import masking (same approximate method), include / exclude by collection, and
#                                   the XY-projection joint check with the TRANSIT-01 pods (historical JC-A, r4 A2 / A2f, r4 C2)
#   GP007-r2-icon-margin.png        r1 vs r2 hostile family at 64 / 48 / 24 px, 4x pixel view with the 2 px border shaded, border audit of all 26
#   GP007-r2-state-channels.png     identification / intent / weapon / device health / exterior damage / repair kept as separate channels
# CPU, numpy + PIL. Usage: python gp007_r2_boards.py <k01_tris.npz> <k01.json> <reference-membership.json> <turret-occlusion-r2.json>
#                          <r2 icons dir> <r1 icons dir> <TRANSIT r4 clearance-r4.json> <out dir> <font>
import sys, os, json, math, hashlib
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gp007_common as C
NPZ, JS, MEMB, TJ, IC2, IC1, TR4, OUT, FONT = sys.argv[1:10]; os.makedirs(OUT, exist_ok=True)
def F(s): return ImageFont.truetype(FONT, s)
BG, INK, MUTE = (246, 246, 242), (20, 30, 34), (90, 98, 104)
def wrap(d, t, f, w):
    out, ln = [], ""
    for ch in t:
        if d.textlength(ln + ch, font=f) > w and ln: out.append(ln); ln = ch
        else: ln += ch
    return out + ([ln] if ln else [])
def para(d, xy, t, f, w, fill=INK, gap=5):
    x, y = xy
    for ln in wrap(d, t, f, w): d.text((x, y), ln, font=f, fill=fill); y += f.size + gap
    return y
TO = json.load(open(TJ, encoding="utf-8")); RES = TO["results"]; RING, PIV, BARREL = TO["assumption"]["ringM"], TO["assumption"]["deployedPivotM"], TO["assumption"]["barrelM"]
# ================================================================ board 1: turret reference
bd = Image.new("RGB", (1900, 1500), BG); d = ImageDraw.Draw(bd)
d.text((20, 14), "ART-GP-007 r2 · K-01 背部炮塔显示件候选：历史导出壳 vs 当前导入参考（同一近似方法；设计预览，非 Unreal 实机，不冻结挂点或射界）", font=F(22), fill=INK)
d.text((20, 50), "方法沿用 r1：0.1 m 顶面高度图，每 2° 方位取展开枢轴看到的最高船壳仰角，枢轴 0.9 m 内不计。身份匹配不等于原生网格逐字节相同；高度图不是精确射界或连续扫掠。", font=F(14), fill=MUTE)
PR = 150; COLE, COLC = (150, 156, 164), (205, 120, 40)
def polar(cx, cy, name):
    e, c = RES["E"]["candidates"][name], RES["currentImportMatched"]["candidates"][name]; rad = lambda el: (90 - el) / 135 * PR
    for b, (me, mc) in enumerate(zip(e["maskElevationDeg"], c["maskElevationDeg"])):
        for m, col in ((mc, COLC), (me, COLE)):
            if m <= -45: continue
            poly = []
            for el in (max(m, -45), -45):
                for a in ((b * 2, b * 2 + 2) if el == max(m, -45) else (b * 2 + 2, b * 2)): th = math.radians(a); r = rad(el); poly.append((cx + r * math.sin(th), cy - r * math.cos(th)))
            d.polygon(poly, fill=col)
    for el, w in ((60, 1), (30, 1), (0, 2), (-30, 1), (-45, 1)):
        r = rad(el); d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(60, 66, 74), width=w)
        if el > -45: d.text((cx + r * .707 + 2, cy - r * .707 - 12), "%d°" % el, font=F(10), fill=(60, 66, 74))
    d.line((cx, cy - PR - 8, cx, cy + PR), fill=(60, 66, 74)); d.line((cx - PR, cy, cx + PR, cy), fill=(60, 66, 74))
    d.text((cx - 14, cy - PR - 26), "机头", font=F(12), fill=INK); d.text((cx + PR + 4, cy - 8), "右舷", font=F(12), fill=INK)
    az = c["maxMaskAzimuthDeg"] + 1; r = rad(c["maxMaskDeg"]); th = math.radians(az); px, py = cx + r * math.sin(th), cy - r * math.cos(th)
    d.ellipse((px - 5, py - 5, px + 5, py + 5), outline=(200, 40, 40), width=2)
    y = cy + PR + 10
    for t, col in (("%s（y %+.1f m）" % (name, e["yM"]), INK), ("历史导出壳：最高遮挡 %+.1f°（方位 %d°，%s）" % (e["maxMaskDeg"], e["maxMaskAzimuthDeg"], e["maxMaskObject"]), (90, 96, 104)),
                   ("当前导入：最高遮挡 %+.1f°（方位 %d°，%s）" % (c["maxMaskDeg"], c["maxMaskAzimuthDeg"], c["maxMaskObject"]), (170, 90, 20)),
                   ("座圈下顶面 %.3f m，高差 %.3f m（两组相同）" % (c["baseTopZM"], c["baseUnevenM"]), INK)):
        d.text((cx - PR - 20, y), t, font=F(13), fill=col); y += 20
    return y
yA = max(polar(230, 300, "T1 前背"), polar(640, 300, "T2 中背"))
d.rectangle((40, yA + 6, 60, yA + 20), fill=COLC); d.text((66, yA + 4), "当前导入（275,300 三角）多出的遮挡", font=F(13), fill=INK)
d.rectangle((330, yA + 6, 350, yA + 20), fill=COLE); d.text((356, yA + 4), "历史导出壳 02 + 05（41,876 三角）", font=F(13), fill=INK)
d.ellipse((620, yA + 6, 634, yA + 20), outline=(200, 40, 40), width=2); d.text((640, yA + 4), "当前导入的最高遮挡点", font=F(13), fill=INK)
RA = TO["raisedBinsCurrentVsExport"]; y = yA + 40
for name in ("T1 前背", "T2 中背"):
    v = RA[name]; added = {k: o["azimuthsDeg"] for k, o in v["byObject"].items() if not o["collection"].startswith(("02", "05"))}
    y = para(d, (40, y), "· %s：当前导入比导出壳高出 0.05° 以上的方位共 %d 个，其中新增参考件造成 %d 个（%s），其余 %d 个的最高点仍是导出件——是两组几何包围盒不同、0.1 m 网格平移造成的采样差，不是新几何。"
             % (name, v["binsRaised"], v["binsRaisedByAddedReferenceObjects"], "；".join("%s 方位 %s°" % (k, "/".join(map(str, a))) for k, a in added.items()), v["binsRaisedByExportObjects (grid-alignment shift)"]), F(13), 780) + 2
F3 = RES["fullReferenceUnion"]["candidates"]
y = para(d, (40, y + 4), "· 完整并集（含停用 / 未导入件，只作对照，不作基准）：T1 %+.1f°、T2 %+.1f°，座圈下顶面 %.3f / %.3f m——停用甲壳会抬高座面，所以不能用它。" % (F3["T1 前背"]["maxMaskDeg"], F3["T2 中背"]["maxMaskDeg"], F3["T1 前背"]["baseTopZM"], F3["T2 中背"]["baseTopZM"]), F(13), 780)
y += 10; d.text((40, y), "纳入 / 排除（按集合，依据 reference-membership.json）", font=F(15), fill=INK); y += 26
for i, h in enumerate(("集合", "纳入对象 / 三角", "排除对象 / 三角")): d.text((40 + (0, 430, 600)[i], y), h, font=F(12), fill=MUTE)
y += 20
for k, t in TO["membershipByCollection"].items():
    d.text((40, y), k, font=F(12), fill=INK); d.text((470, y), "%d / %d" % (t["includedObjects"], t["includedTriangles"]), font=F(12), fill=INK); d.text((640, y), "%d / %d" % (t["excludedObjects"], t["excludedTriangles"]), font=F(12), fill=INK); y += 18
yL = y
# joint top view (current import) with T1 / T2 and the TRANSIT pods
T = np.load(NPZ)["tris"].astype(np.float64); OB = json.load(open(JS, encoding="utf-8"))["objects"]; MB = {o["referenceObject"]: o for o in json.load(open(MEMB, encoding="utf-8"))["objects"]}
OBJ = np.concatenate([np.full(o["triangles"], k) for k, o in enumerate(OB)]); CUR = T[np.array([MB[o["name"]]["currentImportedAndBound"] for o in OB])[OBJ]]
SC = 34; img, cov, zb, fr = C.render(CUR[(CUR[:, :, 1].max(1) > -13.5) & (CUR[:, :, 1].min(1) < 3.6)], C.view("top"), SC, colours=C.K01COL, pad=10)
tv = C.to_image(img, cov); X0, Y0 = 880, 100; bd.paste(tv, (X0, Y0)); Rt = C.view("top")
def wp(x, y_): q = np.array([x, y_, 0.0]) @ Rt.T; return (X0 + (q[0] - fr[0]) * SC, Y0 + (fr[1] - q[1]) * SC)
CL = json.load(open(TR4, encoding="utf-8"))["candidates"]
PODS = [("JC-A1 历史（r1，虚线）", CL["JC-A1 背脊（r1）"]["boxM"], (150, 60, 150), True, "below"), ("A2 / A2f（r4）", CL["JC-A2 低矮背脊整流罩"]["boxM"], (40, 130, 210), False, "above"),
        ("C2（r4）", CL["JC-C2 尾部收纳（不加长）"]["boxM"], (225, 115, 25), False, "below")]
for nm, b, col, dash, where in PODS:
    (ax, ay), (bx, by) = wp(b["x"][0], b["y"][1]), wp(b["x"][1], b["y"][0]); x0_, x1_, y0_, y1_ = min(ax, bx), max(ax, bx), min(ay, by), max(ay, by)
    if dash:
        for xx in np.arange(x0_, x1_, 10): d.line((xx, y0_, min(xx + 5, x1_), y0_), fill=col, width=2); d.line((xx, y1_, min(xx + 5, x1_), y1_), fill=col, width=2)
        for yy in np.arange(y0_, y1_, 10): d.line((x0_, yy, x0_, min(yy + 5, y1_)), fill=col, width=2); d.line((x1_, yy, x1_, min(yy + 5, y1_)), fill=col, width=2)
    else: d.rectangle((x0_, y0_, x1_, y1_), outline=col, width=3)
    d.text((x0_, y0_ - 18) if where == "above" else (x0_, y1_ + 4), nm, font=F(12), fill=col, stroke_width=2, stroke_fill=BG)
for tn, y0 in (("T1", 1.5), ("T2", -3.0)):
    cx, cy = wp(0, y0); r1, r2 = RING / 2 * SC, BARREL * SC
    d.ellipse((cx - r1, cy - r1, cx + r1, cy + r1), outline=(30, 30, 30), width=3); d.ellipse((cx - r2, cy - r2, cx + r2, cy + r2), outline=(30, 30, 30), width=1)
    d.text((cx + r2 + 4, cy - 8), tn, font=F(13), fill=INK, stroke_width=2, stroke_fill=BG)
d.text((X0, Y0 - 26), "俯视（当前导入，只画 y −13.5…+3.6 m 段，机头向右，左舷在上）：粗圈 = 0.8 m 座圈；细圈 = 1.8 m 炮管投影半径", font=F(14), fill=INK)
y = max(Y0 + tv.height + 14, 560); JO = TO["jointWithTransit"]
for i, h in enumerate(("组合", "座圈投影间距", "炮管圆投影间距", "候选舱 z")): d.text((X0 + (0, 330, 470, 620)[i], y), h, font=F(12), fill=MUTE)
y += 20
for k, v in JO.items():
    col = (190, 40, 40) if v["barrelReachGapXYM"] < 0 else INK
    for i, t in enumerate((k, "%+.2f m" % v["ringGapXYM"], "%+.2f m" % v["barrelReachGapXYM"], "%.2f–%.2f" % tuple(v["podZM"]))): d.text((X0 + (0, 330, 470, 620)[i], y), t, font=F(12), fill=col)
    y += 19
notes = ["只比较 XY 投影：“座圈投影分离”不等于炮管、俯仰、收纳、炮口装置或跃迁硬件全行程无冲突；投影重叠也不等于 3D 碰撞。",
         "历史 JC-A：T2 炮管圆在投影上伸进 0.30 m（Codex 已测）。r4 A2 / A2f：投影间距 +0.15 m；C2 在尾部，距 T2 6.7 m 以上。",
         "按假设（枢轴在座圈中心、炮管 1.8 m 线段），T2 炮管在任何方位 / 俯仰下的投影都到不了 A2 / A2f 足迹——这只是已查范围；俯仰范围、收纳动作、热区和炮口焰都未定义，留给 Codex。",
         "本包不改任何运行部件，不冻结挂点、射界或 T1 / T2 选择。"]
y += 6
for t in notes: y = para(d, (X0, y), "· " + t, F(13), 990) + 3
bd = bd.crop((0, 0, 1900, max(yL, y) + 30)); bd.save(os.path.join(OUT, "GP007-r2-turret-reference.png"))
# ================================================================ icon audit + board 2
names = sorted(f[:-4] for f in os.listdir(os.path.join(IC2, "48")) if f.endswith(".png")); AUD = {}
def alpha(p): return np.array(Image.open(p).getchannel("A"))
def edge(a, n): return int(max(a[:n].max(), a[-n:].max(), a[:, :n].max(), a[:, -n:].max()))
def boxmip(a): return (a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2).astype(float).mean((1, 3)) + .5).astype(np.uint8)
for nm in names:
    row = {}
    for px in (64, 48, 24):
        a = alpha(os.path.join(IC2, str(px), nm + ".png")); row[str(px)] = {"edgeRowColMaxAlpha": edge(a, 1), "border2pxMaxAlpha": edge(a, 2)}
        if px != 24: row[str(px)]["sameAsR1"] = hashlib.sha256(open(os.path.join(IC2, str(px), nm + ".png"), "rb").read()).hexdigest() == hashlib.sha256(open(os.path.join(IC1, str(px), nm + ".png"), "rb").read()).hexdigest()
    m1 = boxmip(alpha(os.path.join(IC2, "48", nm + ".png"))); m2 = boxmip(m1); row["mipFrom48"] = {"24": {"edgeRowColMaxAlpha": edge(m1, 1)}, "12": {"edgeRowColMaxAlpha": edge(m2, 1)}}
    AUD[nm] = row
masks = {nm: alpha(os.path.join(IC2, "24", nm + ".png")) for nm in names}; uniq24 = len({m.tobytes() for m in masks.values()}) == len(names)
a24h, a24a = masks["tgt_hostile"].astype(int), masks["tgt_hostile_armed"].astype(int); spike24 = int(np.abs(a24a - a24h).sum())
a48 = alpha(os.path.join(IC2, "48", "tgt_hostile_armed.png")).astype(int); h48 = alpha(os.path.join(IC2, "48", "tgt_hostile.png")).astype(int)
ICONJ = {"rule": "final 48 / 64 px: outer 2 px fully transparent for the hostile family (r2); other glyphs unchanged from r1", "hostileFamilyScale": 0.9,
         "borderGuard": {nm: json.load(open(os.path.join(IC2, "icons.json"), encoding="utf-8"))[[x["key"] for x in json.load(open(os.path.join(IC2, "icons.json"), encoding="utf-8"))].index(nm)]["r2"] for nm in ("tgt_hostile", "tgt_hostile_armed", "tgt_retreating", "tgt_disabled")},
         "audit": AUD, "unique24pxAlphaMasks": uniq24, "armedVsHostileAlphaDifference": {"24": spike24, "48": int(np.abs(a48 - h48).sum())},
         "notes": ["24 px is a diagnostic size only (not delivered as a HUD size): at 24 px the outer row / column of the armed marker is 0 (tips not cut), but the 2 px border is not met - a real 24 px size would need its own padding",
                   "mipFrom48 = 2x2 box average of the delivered 48 px file (an atlas / mip chain), showing the 2 px border survives as >= 1 px at 24",
                   "the *_isolated brackets keep the r1 edge alpha 3 (resampling residue noted by Codex as minor) - unchanged in r2"]}
json.dump(ICONJ, open(os.path.join(OUT, "icon-margin-r2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
bd = Image.new("RGB", (1900, 1800), BG); d = ImageDraw.Draw(bd)
d.text((20, 14), "ART-GP-007 r2 · 敌意族目标标记边距：64 / 48 px 预留 2 px 全透明边框（设计预览；24 px 仅作诊断）", font=F(22), fill=INK)
d.text((20, 50), "敌意族 4 个标记同比缩 0.9（菱形在状态切换时不变大小），最外 2 px 清零（被清掉的最大 alpha：武器展开 2/255，其余 0）；其余 22 个图标与 r1 逐字节相同。", font=F(14), fill=MUTE)
FAM = ["tgt_hostile", "tgt_hostile_armed", "tgt_retreating", "tgt_disabled"]; LBL = {"tgt_hostile": "敌意", "tgt_hostile_armed": "敌意·武器展开", "tgt_retreating": "撤退", "tgt_disabled": "失能"}
def zoom(path, px, z, bgc):
    a = Image.open(path).getchannel("A"); base = Image.new("RGB", (px, px), bgc); fg = Image.new("RGB", (px, px), (240, 240, 240) if sum(bgc) < 300 else (30, 34, 40)); base.paste(fg, (0, 0), a)
    big = base.resize((px * z, px * z), Image.NEAREST); dd = ImageDraw.Draw(big, "RGBA"); b = 2 * z
    dd.rectangle((0, 0, px * z - 1, b - 1), fill=(220, 60, 60, 60)); dd.rectangle((0, px * z - b, px * z - 1, px * z - 1), fill=(220, 60, 60, 60))
    dd.rectangle((0, b, b - 1, px * z - b - 1), fill=(220, 60, 60, 60)); dd.rectangle((px * z - b, b, px * z - 1, px * z - b - 1), fill=(220, 60, 60, 60)); return big
x0, y = 30, 100
for j, (px, z) in enumerate(((64, 3), (48, 4), (24, 6))): d.text((260 + j * 520, y), "%d px（×%d，红 = 外侧 2 px）" % (px, z), font=F(15), fill=INK)
y += 30
for nm in FAM:
    d.text((x0, y + 60), LBL[nm], font=F(15), fill=INK)
    for j, (px, z) in enumerate(((64, 3), (48, 4), (24, 6))):
        xx = 200 + j * 520
        if px != 24: bd.paste(zoom(os.path.join(IC1, str(px), nm + ".png"), px, z, (32, 36, 42)), (xx, y)); d.text((xx, y + px * z + 2), "r1", font=F(12), fill=MUTE)
        bd.paste(zoom(os.path.join(IC2, str(px), nm + ".png"), px, z, (32, 36, 42)), (xx + (px * z + 12 if px != 24 else 0), y))
        d.text((xx + (px * z + 12 if px != 24 else 0), y + px * z + 2), "r2  边 2 px 最大 alpha %d" % AUD[nm][str(px)]["border2pxMaxAlpha"], font=F(12), fill=(170, 40, 40) if (AUD[nm][str(px)]["border2pxMaxAlpha"] and px != 24) else MUTE)
    y += 64 * 3 + 30
y += 4; d.text((30, y), "全部 26 个图标的边框审计（最外 1 px / 2 px 最大 alpha；48 px 文件 2×2 盒式下采样到 24、12 px 后最外 1 px）", font=F(15), fill=INK); y += 26
cols = ["图标", "64：1/2 px", "48：1/2 px", "24 诊断：1/2 px", "48→24 / 12", "与 r1"]; cx = [30, 330, 470, 610, 770, 900]
for i, h in enumerate(cols): d.text((cx[i], y), h, font=F(12), fill=MUTE)
y += 18; half = (len(names) + 1) // 2
for k, nm in enumerate(names):
    col0 = 0 if k < half else 950; yy = y + (k % half) * 18; r = AUD[nm]
    cells = [nm, "%d / %d" % (r["64"]["edgeRowColMaxAlpha"], r["64"]["border2pxMaxAlpha"]), "%d / %d" % (r["48"]["edgeRowColMaxAlpha"], r["48"]["border2pxMaxAlpha"]), "%d / %d" % (r["24"]["edgeRowColMaxAlpha"], r["24"]["border2pxMaxAlpha"]),
             "%d / %d" % (r["mipFrom48"]["24"]["edgeRowColMaxAlpha"], r["mipFrom48"]["12"]["edgeRowColMaxAlpha"]), "相同" if r["64"]["sameAsR1"] and r["48"]["sameAsR1"] else "r2 改"]
    for i, t in enumerate(cells): d.text((col0 + cx[i], yy), t, font=F(11), fill=INK if cells[-1] == "相同" else (170, 90, 20))
y += half * 18 + 12
for t in ["24 px 只作诊断，不是交付尺寸：武器展开标记在 24 px 的最外一行 / 列为 0（尖端没有被截掉），但达不到 2 px 边框；若以后真要 24 px，需要单独留边。",
          "26 个图标在 24 px 下 alpha 掩码仍两两不同：%s；武器展开与敌意在 24 px 的 alpha 差总和 %d（尖刺仍可分辨）。" % ("是" if uniq24 else "否", spike24),
          "五个 *_isolated（方括号）沿用 r1：边缘 alpha 3 是重采样尾迹（Codex 已注明属轻微），r2 不改；如需统一 2 px 规则，可同样加边框守卫。"]: y = para(d, (30, y), "· " + t, F(13), 1840) + 2
bd = bd.crop((0, 0, 1900, y + 24)); bd.save(os.path.join(OUT, "GP007-r2-icon-margin.png"))
# ================================================================ board 3: state channels
CH = [("识别 / 隶属", "tgt_unknown / tgt_neutral / tgt_hostile", "运行时识别结果（扫描、身份、合同）", "外形、武器状态、损伤"),
      ("意图", "tgt_hostile / tgt_retreating", "运行时判定的行为（拦截、脱离）", "撤退 ≠ 中立：撤退仍可再交战；中立需运行时重新识别"),
      ("武器收展", "tgt_hostile_armed（尖刺）", "运行时武器状态（炮舱展开 / 瞄准）", "收炮 ≠ 失能，收炮 ≠ 无敌意"),
      ("设备健康", "dmg_<组件>_<状态>（正常 / 降级 / 失效 / 已隔离）", "运行时设备状态（7.2 / 7.3）", "失能 ≠ 安全：失能只说推进 / 武器不可用，靠近与回收由规则决定"),
      ("外观损伤", "模型外形：进气罩缺失、焦黑、背鳍折断", "命中历史（表现层）", "外观破口不表示当前设备状态；修复后不靠“断鳍长回”表示恢复"),
      ("维修 / 恢复", "HUD 运行时文字 / 进度", "运行时诊断、材料、测试结果", "测试通过才回到“正常”；外观损伤何时消除由运行时 / 策划决定，不随设备修好自动消失")]
bd = Image.new("RGB", (1900, 760), BG); d = ImageDraw.Draw(bd)
d.text((20, 14), "ART-GP-007 r2 · 状态通道互不推导（设计说明；运行时键仍为 null，阶段 4 未实现）", font=F(22), fill=INK)
d.text((20, 50), "每一行是一个独立通道，只由它自己的运行时确认状态驱动；图标和模型外观都不从别的通道推出。", font=F(14), fill=MUTE)
cx = [30, 230, 760, 1170]; y = 100
for i, h in enumerate(("通道", "表现", "唯一来源", "不能推出")): d.text((cx[i], y), h, font=F(15), fill=MUTE)
y += 32
for row in CH:
    hs = []
    for i, t in enumerate(row): hs.append(para(d, (cx[i], y), t, F(15) if i == 0 else F(14), (cx + [1880])[i + 1] - cx[i] - 20))
    y = max(hs) + 16; d.line((30, y - 8, 1870, y - 8), fill=(214, 216, 220))
for t in ["组合由运行时同时给出，例如“敌意 + 武器展开 + 推进降级”；HUD 叠加的是各通道的确认结果，不由一个通道推出另一个。",
          "命中闪光、损伤外形只服务“看得见”；是否可靠近、可回收、可交互，全部由运行时规则决定。键名只是提案，仍为 null。"]: y = para(d, (30, y + 4), "· " + t, F(14), 1840) + 2
bd = bd.crop((0, 0, 1900, y + 24)); bd.save(os.path.join(OUT, "GP007-r2-state-channels.png"))
json.dump({"runtimeKeys": None, "stage4Implemented": False, "channels": [{"channel": a, "presentation": b, "onlySource": c, "mustNotImply": e} for a, b, c, e in CH],
           "rules": ["收炮不等于失能", "撤退不等于中立", "失能不等于安全", "外观破口与设备健康 / 可维修状态分开", "修复后不靠外形“长回”表示恢复"]},
          open(os.path.join(OUT, "state-independence.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("R2_BOARDS_OK", uniq24, spike24)
