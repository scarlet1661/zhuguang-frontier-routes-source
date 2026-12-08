# ART-FUT-SHIP-SKIFTS-01 (Claude, concept): boards + data for the port / transfer boats.
#   SKIFTS-lineup.png       same scale (1 m = 24 px), nose right-aligned: K-01 (scale, read-only export), 蜂鸟 HB, 啄木鸟 WP, GP-007 interceptor
#                           (enemy reference, not family), a 1.8 m figure
#   SKIFTS-readability.png  64 / 32 / 16 px ladder (K-01 length) and 1 - IoU at 64 px, common scale and length-normalised; baseline = the
#                           smallest difference among the approved K-01 / 雪鸮 / 雨燕 pairs (same rule as SHIP-ROLES-01). Author CPU check only
#   SKIFTS-role.png         3/4 zone views, numbered side / top callouts, display rules (parked, no interaction, not boardable)
#   data/skifts.json, data/readability-skifts.json
# Usage: python skifts_boards.py <batch dir> <SHIP-ROLES-01 batch dir (read-only C-03 / S-02 dumps)> <game root> <font>
import sys; sys.dont_write_bytecode = True
import os, json, itertools, math
import numpy as np
from PIL import Image, ImageDraw
B_, SR, ROOT, FONT = sys.argv[1:5]
import ship_roles_common as C, ship_roles_models as RM, skifts_models as M
from gp007_common import TAGCOL
OUT = os.path.join(B_, "work", "out"); os.makedirs(os.path.join(OUT, "boards"), exist_ok=True); os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
GA = os.path.join(ROOT, "Starship-Interior", "artifacts", "gameplay-art"); T1W = os.path.join(GA, "ART-FUT-TRANSIT-01-concept", "work")
F = lambda n: C.font(FONT, n)
FAM = {"hull": (128, 140, 154), "crew": (128, 140, 154), "cargo": (146, 156, 168), "canopy": (40, 46, 54), "lift": (196, 150, 64), "beacon": (214, 96, 44), "skid": (70, 74, 80),
       "nozzle": (84, 84, 84), "tool": (196, 150, 64), "lamp": (206, 190, 96), "propulsion": (110, 118, 128)}
ZON = {"hull": (196, 198, 200), "crew": (120, 136, 160), "cargo": (190, 158, 96), "canopy": (40, 46, 54), "lift": (214, 120, 40), "beacon": (205, 60, 50), "skid": (90, 94, 100),
       "nozzle": (84, 84, 84), "tool": (216, 184, 30), "lamp": (50, 120, 200), "propulsion": (40, 160, 140)}
hb, thb = M.soup(M.hummingbird()); wp, twp = M.soup(M.woodpecker()); gi, tg = M.soup(RM.interceptor(guns="stowed"))
K = RM.k01(os.path.join(T1W, "k01_tris.npz"), os.path.join(T1W, "k01.json"))
S02 = RM.dumped(os.path.join(SR, "work", "s02_tris.npz"), os.path.join(SR, "work", "s02.json"), ("S02",)); C03 = RM.dumped(os.path.join(SR, "work", "c03v21_tris.npz"), os.path.join(SR, "work", "c03v21.json"), ("C03v2",))
SH = [{"key": "K01", "name": "红隼 K-01", "role": "比例参照 · 现有唯一主角", "status": "现有", "dims": "measured", "tris": K, "tags": None, "col": {"hull": (120, 134, 148)}, "family": True},
      {"key": "HB", "name": "蜂鸟 HB（暂名）", "role": "港区转运艇 · 阶段2可选陈设 / 阶段7接驳候选", "status": "等实际任务", "dims": "assumed", "tris": hb, "tags": thb, "col": FAM, "family": True},
      {"key": "WP", "name": "啄木鸟 WP（暂名）", "role": "港区维修艇 · 港口维修服务的表现对象", "status": "等实际任务", "dims": "assumed", "tris": wp, "tags": twp, "col": FAM, "family": True},
      {"key": "GP007", "name": "对手截击艇（ART-GP-007 r1）", "role": "敌方参照 · 非本族、另行编号", "status": "阶段4 · 概念", "dims": "assumed", "tris": gi, "tags": tg, "col": TAGCOL, "family": False}]
REF = {"S02": S02, "C03": C03}
VIEWS = ("side", "top", "front"); VN = {"side": "侧视", "top": "俯视", "front": "前视"}
# ================================================================ lineup
S = 24; imgs = {(s["key"], v): C.shaded(s["tris"], s["tags"], s["col"], v, S)[0] for s in SH for v in VIEWS}
man = C.shaded(np.array(M.human(), float), None, {"hull": (60, 64, 70)}, "side", S)[0]
colw = {v: max(im.width for (k, vv), im in imgs.items() if vv == v) for v in VIEWS}; LX, LW = 40, 330
X0 = {"side": LX + LW + 20}; X0["top"] = X0["side"] + colw["side"] + 50; X0["front"] = X0["top"] + colw["top"] + 50; Wb = X0["front"] + colw["front"] + 120
rows = [max(imgs[(s["key"], v)].height for v in VIEWS) + 30 for s in SH]
B = Image.new("RGB", (Wb, 220 + sum(rows) + 260), C.BG); d = ImageDraw.Draw(B)
d.text((LX, 24), "ART-FUT-SHIP-SKIFTS-01 · 港区 / 接驳艇同比例职责剪影（设计预览，非 Unreal 实机；停放陈设态）", font=F(30), fill=C.INK)
d.text((LX, 70), "1 m = 24 px，船头向右对齐。新艇只是比例研究体，尺寸为比例假设（艇级 8–14 m），不冻结货位、乘员、速度或价格。", font=F(18), fill=C.SUB)
for v, t in (("side", "侧视（右舷看，船头向右）"), ("top", "俯视（船头向右，左舷在上）"), ("front", "前视（迎面）")): d.text((X0[v], 118), t, font=F(19), fill=C.INK); C.scalebar(d, X0[v], 160, S, F(14), 5)
y = 196
for s, rh in zip(SH, rows):
    d.line([(LX, y - 12), (Wb - 40, y - 12)], fill=C.RULE); lo, hi, ext = C.extent(s["tris"])
    dims = ("实测 长 %.1f · 宽 %.1f · 高 %.1f m" if s["dims"] == "measured" else "长 %.1f · 宽 %.1f · 高 %.1f m（比例假设）") % (ext[1], ext[0], ext[2])
    yy = y; d.text((LX, yy), s["name"], font=F(22), fill=C.WARN if not s["family"] else C.INK); yy += 32
    for t, fs in ((s["role"], 16), (s["status"], 15), (dims, 15)): yy = C.para(d, (LX, yy), t, F(fs), LW - 10, fill=C.SUB, gap=4)
    for v in VIEWS:
        im = imgs[(s["key"], v)]; x = X0[v] + colw[v] - im.width if v != "front" else X0[v] + (colw[v] - im.width) // 2; B.paste(im, (x, y))
    if s["key"] == "HB": B.paste(man, (X0["front"] + colw["front"] + 30, y + imgs[("HB", "front")].height - man.height)); d.text((X0["front"] + colw["front"] + 22, y + imgs[("HB", "front")].height + 4), "1.8 m", font=F(13), fill=C.SUB)
    if not s["family"]: C.dashed_poly(d, [(LX - 10, y - 8), (Wb - 30, y - 8), (Wb - 30, y + rh - 18), (LX - 10, y + rh - 18)], C.WARN, 2)
    y += rh
NOTES = ["新艇是放样体比例研究模型，按“停放陈设态”画：风挡不透明、门关闭、起落橇放下、工具喙收拢；没有碰撞、挂点、LOD、材质，不是可安装网格。",
         "红隼取 KestrelExterior.blend 当前导出外壳（只读，与 GP-007 / SHIP-ROLES-01 同一份导出）。截击艇是 GP-007 r1 的比例模型（炮舱收起），只用来检查敌我不混淆。",
         "配色只示意家族语言：成熟现役蓝灰 + 港务赭色（升力涵道 / 工具）；敌方截击艇是暖灰旧式改装。正式涂装、编号与标识由运行时 / 后续资源单决定。"]
y += 8
for n in NOTES: y = C.para(d, (LX, y), "· " + n, F(16), Wb - 2 * LX, fill=C.SUB, gap=4) + 6
B = B.crop((0, 0, Wb, y + 20)); B.save(os.path.join(OUT, "boards", "SKIFTS-lineup.png"))
# ================================================================ readability (same rule as SHIP-ROLES-01)
HS = 16.0; ALL = {s["key"]: s["tris"] for s in SH}; ALL.update(REF)
MK = {(k, v): C.mask(T, v, HS) for k, T in ALL.items() for v in VIEWS}; LK = float(C.extent(K)[2][1])
def same(k, v, n=64): return C.shrink(MK[(k, v)], (n / LK) / HS)
def norm(k, v, n=64): m = MK[(k, v)]; return C.shrink(m, n / m.shape[1])
def D(a, b, v): return {"same": round(C.iou_d(same(a, v), same(b, v), v), 4), "norm": round(C.iou_d(norm(a, v), norm(b, v), v), 4)}
APPROVED = [("K01", "S02"), ("K01", "C03"), ("S02", "C03")]
base = {v: {m: min(D(a, b, v)[m] for a, b in APPROVED) for m in ("same", "norm")} for v in VIEWS}
CHK = []
for x in ("HB", "WP"):
    for y_, why in (("GP007", "敌我不混淆"), ("K01", "不是缩小的红隼")):
        for v in VIEWS:
            r = D(x, y_, v); modes = ("same", "norm") if y_ == "GP007" else ("norm",)
            CHK.append({"a": x, "b": y_, "why": why, "view": v, "result": {m: {"value": r[m], "baseline": base[v][m], "pass": r[m] >= base[v][m]} for m in modes}})
for v in VIEWS:
    r = D("HB", "WP", v); CHK.append({"a": "HB", "b": "WP", "why": "两艇彼此可分", "view": v, "result": {m: {"value": r[m], "baseline": base[v][m], "pass": r[m] >= base[v][m]} for m in ("same", "norm")}})
RD = {"note": "作者 CPU 检查，非玩家实测；只比较剪影形状", "method": "同 SHIP-ROLES-01：16 px/m 覆盖掩码；统一比例 = 红隼长度 64 px；长度归一 = 每艘长度（前视为宽度）64 px；D = 1 - IoU；基线 = 已批准红隼 / 雪鸮 / 雨燕三对中的最小 D",
      "baseline": base, "checks": CHK, "allPass": all(all(m["pass"] for m in c["result"].values()) for c in CHK)}
json.dump(RD, open(os.path.join(OUT, "data", "readability-skifts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
LEVELS, MAG = (64, 32, 16), {64: 3, 32: 6, 16: 12}
def lad(k, v, n): m = same(k, v, n); return Image.fromarray(np.where(m, 40, 246).astype(np.uint8)).resize((max(1, m.shape[1]) * MAG[n], max(1, m.shape[0]) * MAG[n]), Image.NEAREST).convert("RGB")
LAD = {(s["key"], v, n): lad(s["key"], v, n) for s in SH for v in VIEWS for n in LEVELS}
cw = {v: max(im.width for (k, vv, n), im in LAD.items() if vv == v) + 16 for v in VIEWS}; xs = {}; x = 290
for n in LEVELS:
    for v in VIEWS: xs[(n, v)] = x; x += cw[v]
    x += 24
R = Image.new("RGB", (max(x + 40, 1900), 1500), C.BG); d = ImageDraw.Draw(R)
d.text((40, 24), "ART-FUT-SHIP-SKIFTS-01 · 剪影可辨度（作者 CPU 检查，非玩家实测）", font=F(28), fill=C.INK)
d.text((40, 66), "同一距离的像素阶梯：红隼长度 64 / 32 / 16 px（约 %d / %d / %d m，按 1920 px 宽、水平视角 90° 换算，只表示可见大小）。只比形状。" % tuple(round(960 * LK / n) for n in LEVELS), font=F(16), fill=C.SUB)
for n in LEVELS:
    d.text((xs[(n, "side")], 104), "红隼 = %d px" % n, font=F(17), fill=C.INK)
    for v in VIEWS: d.text((xs[(n, v)], 130), VN[v], font=F(14), fill=C.SUB)
y = 160; NM = {"K01": "红隼", "HB": "蜂鸟", "WP": "啄木鸟", "GP007": "截击艇"}
for s in SH:
    rh = max(LAD[(s["key"], v, 64)].height for v in VIEWS) + 26; d.text((40, y), NM[s["key"]], font=F(18), fill=C.WARN if not s["family"] else C.INK)
    for n in LEVELS:
        for v in VIEWS: R.paste(LAD[(s["key"], v, n)], (xs[(n, v)], y))
    y += rh
y += 10; d.text((40, y), "64 px 档 D = 1 − IoU；基线（已批准三对最小）：" + "；".join("%s 同 %.3f / 归一 %.3f" % (VN[v], base[v]["same"], base[v]["norm"]) for v in VIEWS), font=F(15), fill=C.INK); y += 30
for c in CHK:
    t = "%s vs %s（%s）· %s：" % (NM[c["a"]], NM[c["b"]], c["why"], VN[c["view"]]) + "  ".join(("同 " if m == "same" else "归一 ") + "%.3f%s" % (r["value"], " 通过" if r["pass"] else " 未过") for m, r in c["result"].items())
    d.text((40, y), t, font=F(14), fill=C.OK if all(r["pass"] for r in c["result"].values()) else C.WARN); y += 21
y += 8; C.para(d, (40, y), "· 只说明剪影形状彼此不重合的程度；实机抗锯齿、星空 / 港区背景、灯光和运动下是否可辨，需要 Codex 在 GPU 画面确认。", F(14), 1800, fill=C.SUB)
R = R.crop((0, 0, R.width, y + 40)); R.save(os.path.join(OUT, "boards", "SKIFTS-readability.png"))
# ================================================================ role board
CALL = {"HB": [("crew", (0, 4.6, 2.4), "驾驶段：遮光风挡（陈设态不透明，不暗示可进入）"), ("cargo", (0, -0.4, 1.9), "货舱段：小件 / 人员转运；容量待定（艇级候选 0–4U，不冻结）"),
                ("lift", (2.75, 2.2, 3.4), "四个顶置升力涵道：停放时水平；悬停 / 转向姿态待任务定义"), ("hull", (1.8, -2.9, 3.15), "外伸梁"),
                ("beacon", (0, -.45, 3.45), "顶部信标：常亮识别灯（不闪烁装饰）"), ("skid", (1.35, 0, .07), "起落橇：放在港坪时的接地件"),
                ("cargo", (1.7, .4, 1.6), "侧门轮廓（关闭）：陈设态无交互、无登船梯")],
        "WP": [("crew", (0, 1.9, 2.4), "驾驶段：遮光风挡（陈设态不透明）"), ("tool", (0, 4.4, 1.37), "工具喙（收拢）：唯一的作业臂；伸出包络 / 动作待维修玩法定义"),
               ("lamp", (0, -1.6, 3.6), "工作灯冠：作业照明，陈设态熄灭"), ("hull", (1.4, -.8, 1.5), "左右工具舱（区域）：工具状态由维修玩法给出"),
               ("propulsion", (.75, -4.4, 1.2), "推进"), ("skid", (1.1, 0, .07), "起落橇")]}
ZRECT = {"HB": [((0, 0.2, 2.6), (0, 1.6, 0.8))], "WP": [((0, -2.2, 2.0), (0, 0.4, 0.8))]}       # (y, z) corners: HB side door (closed), WP tool bay
RB = Image.new("RGB", (1900, 1900), C.BG); d = ImageDraw.Draw(RB)
d.text((30, 20), "ART-FUT-SHIP-SKIFTS-01 · 职责板（停放陈设态；设计预览，非 Unreal 实机；比例研究体，不是可安装网格）", font=F(26), fill=C.INK)
y = 70
for key, tris, tags, title in (("HB", hb, thb, "蜂鸟 HB（暂名）· 港区转运艇"), ("WP", wp, twp, "啄木鸟 WP（暂名）· 港区维修艇")):
    d.text((30, y), title, font=F(21), fill=C.INK); y += 34
    im34, _, _ = C.shaded(tris, tags, ZON, [0.8, 0.9, 0.55], 40); RB.paste(im34, (30, y))
    sv, _, fs = C.shaded(tris, tags, ZON, "side", 40); RB.paste(sv, (60 + im34.width, y))
    for (p0, p1) in ZRECT[key]:                                                        # zones drawn as dashed outlines (closed door / tool bays), not geometry
        a, b = C.proj("side", fs, 40, p0), C.proj("side", fs, 40, p1); ox = 60 + im34.width
        C.dashed_poly(d, [(ox + a[0], y + a[1]), (ox + b[0], y + a[1]), (ox + b[0], y + b[1]), (ox + a[0], y + b[1])], (30, 34, 40), 2)
    for i, (zone, p, text) in enumerate(CALL[key], 1):
        q = C.proj("side", fs, 40, p); C.badge(d, (60 + im34.width + q[0], y + q[1]), i, F(13))
    ty = y + max(im34.height, sv.height) + 10
    for i, (zone, p, text) in enumerate(CALL[key], 1):
        C.badge(d, (44, ty + 10), i, F(13)); d.rectangle((62, ty + 3, 76, ty + 17), fill=ZON[zone]); ty = C.para(d, (84, ty), text, F(15), 1780) + 4
    y = ty + 24
RULES = ["港区陈设：停放态、无交互；碰撞（无 / 简易 / 只作远景）、放置位置与 005 / 005B 坪面保护区的关系，由 Codex 定。",
         "不暗示可驾驶 / 可进入：风挡不透明、门关闭、无登船梯、无购买 / 驾驶入口；不带玩家船编号。",
         "与阶段 4 敌方截击艇分开：编号 ART-FUT-SHIP-SKIFTS vs ART-GP-007，用途（民用港务 vs 敌方拦截）、配色（蓝灰 + 港务赭 vs 暖灰旧式改装）、剪影（顶置涵道 / 工具喙 vs 三叉 / H 形）都分开。",
         "阶段 7 接驳：蜂鸟能否作为鹈鹕等中型船的搭载艇，要先核母船舱口、完整收纳与接驳规则；本图不代表能装入任何母船。",
         "不做：可进入内饰、乘客座舱、货物装卸动画、悬停 / 起降特效、机械臂堆叠。"]
d.text((30, y), "陈设与边界", font=F(20), fill=C.INK); y += 32
for t in RULES: y = C.para(d, (30, y), "· " + t, F(15), 1840, fill=C.INK, gap=4) + 4
RB = RB.crop((0, 0, 1900, y + 20)); RB.save(os.path.join(OUT, "boards", "SKIFTS-role.png"))
def dims(T): lo, hi, e = C.extent(T); return {"lengthM": round(float(e[1]), 2), "widthM": round(float(e[0]), 2), "heightM": round(float(e[2]), 2)}
json.dump({"deliveryId": "ART-FUT-SHIP-SKIFTS-01-concept", "conceptOnly": True, "installable": False, "unrealVerified": False, "state": "parked display",
           "artRequestsRow": {"id": "ART-FUT-SHIP-SKIFTS 港区/接驳艇", "status": "阶段2可选陈设、阶段7接驳候选，等实际任务", "prepare": "可共享家族语言，按任务先做外观；与阶段4敌方截击艇分开编号和用途",
                              "gate": "港区陈设不隐含可驾驶/可进入；中型搭载先核母船舱口、完整收纳与接驳规则"},
           "boats": {"HB": {"name": "蜂鸟 HB（暂名）", "role": "港区转运艇", "dimsAssumed": dims(hb), "callouts": [t for _, _, t in CALL["HB"]]},
                     "WP": {"name": "啄木鸟 WP（暂名）", "role": "港区维修艇", "dimsAssumed": dims(wp), "callouts": [t for _, _, t in CALL["WP"]]}},
           "k01MeasuredForScale": dims(K), "rules": RULES, "notFrozen": ["sizes", "cargo / crew capacity", "speed", "price", "colours / numbering", "collision", "placement"],
           "readabilityAllPass": RD["allPass"]}, open(os.path.join(OUT, "data", "skifts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SKIFTS_OK allPass=%s" % RD["allPass"]); print("baseline", base)
for c in CHK: print(" ", c["a"], c["b"], c["view"], {m: (r["value"], r["pass"]) for m, r in c["result"].items()})
