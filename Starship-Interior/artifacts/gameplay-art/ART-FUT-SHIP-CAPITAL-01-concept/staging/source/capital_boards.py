# ART-FUT-SHIP-CAPITAL-01 (Claude, concept): boards + data for the capital / giant narrative ships.
#   CAPITAL-lineup.png      same scale (1 m = 1 px), nose right-aligned, side + front: K-01 (read-only export), 鹳 M-12 (SHIP-ROLES-01), 大宗货轮 /
#                           矿业母船 (PARTNER-01), 殖民船 CS, 远征母船 EM
#   CAPITAL-role.png        3/4 zone views + numbered side callouts; candidate local-access segments; narrative-object rules
#   CAPITAL-distance.png    what must stay readable at narrative distance: silhouettes at 5 / 20 / 50 / 100 km (1920 px wide, 90 deg horizontal
#                           view - visible size only), LOD intent, and the length-normalised silhouette check against the heavy partners
#   data/capital.json, data/readability-capital.json
# Readability (author CPU check, same D = 1 - IoU rule as SHIP-ROLES-01 / SKIFTS-01, length-normalised only - at one common scale a 1.2 km ship and
# a 23 m one share nothing): masks at 16 px/m for the approved K-01 / 雪鸮 / 雨燕, at 1024 px per ship length for the heavy and capital ships.
# Usage: python capital_boards.py <batch dir> <SHIP-ROLES-01 batch dir (read-only C-03 / S-02 dumps)> <game root> <font>
import sys; sys.dont_write_bytecode = True
import os, json
import numpy as np
from PIL import Image, ImageDraw
B_, SR, ROOT, FONT = sys.argv[1:5]
import ship_roles_common as C, ship_roles_models as RM, partner_models as PM, capital_models as M
OUT = os.path.join(B_, "work", "out"); os.makedirs(os.path.join(OUT, "boards"), exist_ok=True); os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
T1W = os.path.join(ROOT, "Starship-Interior", "artifacts", "gameplay-art", "ART-FUT-TRANSIT-01-concept", "work"); F = lambda n: C.font(FONT, n)
PAINT = {"hull": (128, 136, 146), "cargo": (170, 146, 98), "bridge": (112, 124, 142), "canopy": (40, 46, 54), "propulsion": (100, 108, 118), "nozzle": (70, 70, 70),
         "transfer": (128, 136, 146), "mooring": (128, 136, 146), "beacon": (205, 60, 50), "processing": (146, 118, 92), "bays": (112, 120, 132), "radiator": (196, 200, 204),
         "shield": (150, 146, 136), "habitat": (176, 180, 186), "dock": (52, 58, 66), "berth": (120, 128, 138)}
ZON = {"hull": (196, 198, 200), "cargo": (190, 158, 96), "propulsion": (214, 120, 40), "nozzle": (84, 84, 84), "beacon": (205, 60, 50), "radiator": (226, 228, 232),
       "shield": (150, 120, 190), "habitat": (50, 120, 200), "dock": (40, 160, 140), "berth": (216, 184, 30)}
cs, tcs = M.soup(M.colony()); em, tem = M.soup(M.mothership()); bf, tbf = PM.soup(PM.freighter()); mm, tmm = PM.soup(PM.mothership()); st, tst = RM.soup(RM.stork())
K = RM.k01(os.path.join(T1W, "k01_tris.npz"), os.path.join(T1W, "k01.json"))
S02 = RM.dumped(os.path.join(SR, "work", "s02_tris.npz"), os.path.join(SR, "work", "s02.json"), ("S02",)); C03 = RM.dumped(os.path.join(SR, "work", "c03v21_tris.npz"), os.path.join(SR, "work", "c03v21.json"), ("C03v2",))
SH = [{"key": "K01", "name": "红隼 K-01", "role": "轻型参照 · 现有唯一主角", "dims": "measured", "tris": K, "tags": None, "col": {"hull": (120, 134, 148)}},
      {"key": "STORK", "name": "鹳 M-12（暂名）", "role": "中型参照 · SHIP-ROLES-01", "dims": "assumed", "tris": st, "tags": tst, "col": C.palette((150, 156, 164))},
      {"key": "BF", "name": "大宗货轮（暂名）", "role": "重型参照 · PARTNER-01", "dims": "assumed", "tris": bf, "tags": tbf, "col": PAINT},
      {"key": "MM", "name": "矿业母船（暂名）", "role": "重型参照 · PARTNER-01", "dims": "assumed", "tris": mm, "tags": tmm, "col": PAINT},
      {"key": "CS", "name": "殖民船（暂名）", "role": "主力 / 巨型 · 远期叙事 · 环形剪影", "dims": "assumed", "tris": cs, "tags": tcs, "col": PAINT},
      {"key": "EM", "name": "远征母船（暂名）", "role": "主力 / 巨型 · 远期叙事 · 城市化剪影", "dims": "assumed", "tris": em, "tags": tem, "col": PAINT}]
VIEWS = ("side", "front")
# ================================================================ lineup (1 m = 1 px)
S = 1.0; imgs = {(s["key"], v): C.shaded(s["tris"], s["tags"], s["col"], v, S, pad=2)[0] for s in SH for v in VIEWS}
colw = {v: max(im.width for (k, vv), im in imgs.items() if vv == v) for v in VIEWS}; LX, LW = 40, 330
X0 = {"side": LX + LW + 20}; X0["front"] = X0["side"] + colw["side"] + 60; Wb = X0["front"] + colw["front"] + 60
rows = [max([imgs[(s["key"], v)].height for v in VIEWS] + [96]) + 22 for s in SH]
Bd = Image.new("RGB", (Wb, 200 + sum(rows) + 260), C.BG); d = ImageDraw.Draw(Bd)
d.text((LX, 24), "ART-FUT-SHIP-CAPITAL-01 · 主力 / 巨型同比例职责剪影（远期叙事，只登记；设计预览，非 Unreal 实机；只做外观）", font=F(28), fill=C.INK)
d.text((LX, 68), "1 m = 1 px，船头向右对齐。两型都是比例研究体，尺寸为比例假设（600 m 以上），不可拥有，不承诺可登船或全舰可走，不冻结任何规格。", font=F(17), fill=C.SUB)
def bar(x, y_, L=200, tick=50):
    d.line([(x, y_), (x + L * S, y_)], fill=C.SUB, width=2)
    for k in range(L // tick + 1): d.line([(x + k * tick * S, y_ - 5), (x + k * tick * S, y_)], fill=C.SUB, width=1)
    d.text((x + L * S + 8, y_ - 14), "%d m（刻度 %d m）" % (L, tick), font=F(13), fill=C.SUB)
for v, t in (("side", "侧视（右舷看，船头向右）"), ("front", "前视")): d.text((X0[v], 112), t, font=F(18), fill=C.INK); bar(X0[v], 150)
y = 182
for s, rh in zip(SH, rows):
    d.line([(LX, y - 10), (Wb - 40, y - 10)], fill=C.RULE); lo, hi, ext = C.extent(s["tris"])
    dims = ("实测 长 %.1f · 宽 %.1f · 高 %.1f m" if s["dims"] == "measured" else "长 %.0f · 宽 %.0f · 高 %.0f m（比例假设）") % (ext[1], ext[0], ext[2])
    yy = y; d.text((LX, yy), s["name"], font=F(20), fill=C.INK); yy += 28
    for t in (s["role"], dims): yy = C.para(d, (LX, yy), t, F(14), LW - 10, fill=C.SUB, gap=3)
    for v in VIEWS:
        im = imgs[(s["key"], v)]; x = X0[v] + colw[v] - im.width if v == "side" else X0[v] + (colw[v] - im.width) // 2; Bd.paste(im, (x, y))
    y += rh
NOTES = ["两型分别示范策划给出的两种巨舰剪影：环形（殖民船）与城市化（远征母船）。总体策划 6.2 不规定所有巨舰都是环形；军用的战略支援舰身份未定，本包不画。",
         "红隼 K-01 在本图约 23 px 长，用来体会尺度；鹳、大宗货轮、矿业母船都是已交概念包里的比例研究体，只作参照，未改。",
         "命名不用鸟类名：鸟类名是玩家民用产品家族的暂名（总体策划 6.2）；巨舰属于别的组织 / 社区，名称、阵营、代际都等世界观真相表。"]
y += 6
for n in NOTES: y = C.para(d, (LX, y), "· " + n, F(15), Wb - 2 * LX, fill=C.SUB, gap=4) + 5
Bd = Bd.crop((0, 0, Wb, y + 18)); Bd.save(os.path.join(OUT, "boards", "CAPITAL-lineup.png"))
# ================================================================ role board
CALL = {"CS": [("shield", (0, 616, 0), "首部防撞盾：造型识别特征；防护对象和原理等世界观，不写数值"),
               ("habitat", (0, 250, 232), "居住环（四根辐条）：远处认出“环形巨舰”的主特征；是否旋转、重力怎么来等世界观，不做环内场景"),
               ("hull", (0, 450, 12), "中轴桁架：连接盾、环、货段与推进段"),
               ("cargo", (0, -120, 46), "殖民物资模组段：集装 / 设备块的节奏，不是可拾取货箱，不代表货位"),
               ("dock", (0, 300, 22), "环心前端接驳口（候选）：剧情里接驳艇 / 红隼靠泊的候选位置；有具体任务才拆“局部访问段”"),
               ("radiator", (95, -395, 0), "散热板（左右各一）：俯视识别，数量 / 尺寸示意"),
               ("propulsion", (0, -560, 60), "推进段：尾流 / 热区未定义，不画特效"),
               ("beacon", (0, 607, 104), "识别信标：常亮，不闪烁装饰")],
        "EM": [("habitat", (0, 15, 235), "城市化上层（居住 / 工作塔群）：远处靠“天际线”认出；窗光只作远景层，不做可进入建筑"),
               ("dock", (0, 446, 5), "首部主船坞：局部访问段的第一候选（剧情靠泊只做到船坞 + 一条通道），有具体任务才拆单"),
               ("berth", (178, 120, -12), "两侧泊位臂：中型 / 重型船停靠的候选位，不代表开放给玩家的泊位或经营功能"),
               ("hull", (0, -250, 55), "龙骨船体：承载城市与船坞的“地面”"),
               ("radiator", (40, -265, -150), "腹部散热鳍：避免与矿业母船背部散热翼相混"),
               ("propulsion", (0, -455, 50), "推进段：尾流 / 热区未定义，不画特效"),
               ("beacon", (0, 402, 90), "首部信标桅 + 塔顶信标：常亮")]}
RB = Image.new("RGB", (1900, 3600), C.BG); d = ImageDraw.Draw(RB)
d.text((30, 20), "ART-FUT-SHIP-CAPITAL-01 · 职责板（叙事对象外观与候选局部访问段；设计预览，非 Unreal 实机；比例研究体，不是可安装网格）", font=F(24), fill=C.INK)
y = 70
for key, tris, tags, title, s34, ss in (("CS", cs, tcs, "殖民船（暂名）· 环形剪影 · 远期叙事对象", 0.62, 1.15), ("EM", em, tem, "远征母船（暂名）· 城市化剪影 · 远期叙事对象", 0.8, 1.5)):
    d.text((30, y), title, font=F(20), fill=C.INK); y += 32
    im34, _, _ = C.shaded(tris, tags, ZON, [0.8, 0.9, 0.55], s34); RB.paste(im34, (30, y))
    sv, _, fs = C.shaded(tris, tags, ZON, "side", ss); sx, sy = 30, y + im34.height + 16
    if 60 + im34.width + sv.width < 1880: sx, sy = 60 + im34.width, y
    RB.paste(sv, (sx, sy))
    for i, (zone, p, text) in enumerate(CALL[key], 1): q = C.proj("side", fs, ss, p); C.badge(d, (sx + q[0], sy + q[1]), i, F(13))
    ty = max(y + im34.height, sy + sv.height) + 10
    for i, (zone, p, text) in enumerate(CALL[key], 1):
        C.badge(d, (44, ty + 10), i, F(13)); d.rectangle((62, ty + 3, 76, ty + 17), fill=ZON[zone]); ty = C.para(d, (84, ty), text, F(15), 1780) + 4
    y = ty + 24
RULES = ["远期叙事对象，只登记：用于新闻、远景和少量剧情（飞船分级提案 §5），不进入首版和阶段 7 的拥有范围。",
         "不可拥有：不做购买按钮、驾驶舱或船员岗位；不承诺全舰可走。",
         "局部访问段只在有具体任务时拆单，而且只做任务需要的那一段（例如船坞 + 一条通道）；接驳口 / 船坞位置只是候选。",
         "不做舰队战：不画武器挂点，也不展示战力。军用的战略支援舰等阵营定了再说。",
         "世界观身份（谁建造、属于谁、为何在此）、名称、代际都待世界观真相表；本包两型只是两种剪影方向，不是两个已定的势力。",
         "远景层 / LOD 预算、灯光与切换距离由 Codex 按目标硬件定；本包只说明多远时哪些轮廓必须还能认出（见 CAPITAL-distance.png）。"]
d.text((30, y), "叙事对象规则与边界", font=F(20), fill=C.INK); y += 32
for t in RULES: y = C.para(d, (30, y), "· " + t, F(15), 1840, fill=C.INK, gap=4) + 4
RB = RB.crop((0, 0, 1900, y + 20)); RB.save(os.path.join(OUT, "boards", "CAPITAL-role.png"))
# ================================================================ readability: length-normalised silhouettes vs the heavy partners and each other
ALL = {"K01": K, "S02": S02, "C03": C03, "BF": bf, "MM": mm, "CS": cs, "EM": em}; LEN = {k: float(C.extent(T)[2][1]) for k, T in ALL.items()}
HSK = {k: (16.0 if k in ("K01", "S02", "C03") else 1024.0 / LEN[k]) for k in ALL}; RV = ("side", "top", "front")
MK = {(k, v): C.mask(T, v, HSK[k]) for k, T in ALL.items() for v in RV}
def norm(k, v, n=64): m = MK[(k, v)]; return C.shrink(m, n / m.shape[1])
def D(a, b, v): return round(C.iou_d(norm(a, v), norm(b, v), v), 4)
APPROVED = [("K01", "S02"), ("K01", "C03"), ("S02", "C03")]; base = {v: min(D(a, b, v) for a, b in APPROVED) for v in RV}
CHK = [{"a": a, "b": b, "why": why, "view": v, "value": D(a, b, v), "baseline": base[v], "pass": D(a, b, v) >= base[v]}
       for a, b, why in (("CS", "BF", "主力不像重型"), ("CS", "MM", "主力不像重型"), ("EM", "BF", "主力不像重型"), ("EM", "MM", "主力不像重型"), ("CS", "EM", "两型彼此可分")) for v in RV]
RD = {"note": "作者 CPU 检查，非玩家实测；只比较剪影形状", "method": "D = 1 - IoU，长度归一（每艘长度 64 px，前视为宽度 64 px）；掩码：红隼 / 雪鸮 / 雨燕 16 px/m，重型与巨舰每艘长度 1024 px；基线 = 已批准红隼 / 雪鸮 / 雨燕三对中的最小 D（同 SHIP-ROLES-01 / SKIFTS-01）",
      "baseline": base, "checks": CHK, "allPass": all(c["pass"] for c in CHK)}
json.dump(RD, open(os.path.join(OUT, "data", "readability-capital.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# ================================================================ distance board
HS = 1.0; MD = {(k, v): C.mask(T, v, HS) for k, T in (("CS", cs), ("EM", em)) for v in ("side", "front")}; DISTS = (5000, 20000, 50000, 100000)
def px_at(L, dist): return 960.0 * L / dist
def sil(k, v, dist):
    m = MD[(k, v)]; L = LEN[k] if v == "side" else float(C.extent(ALL[k])[2][0]); f = px_at(L, dist) / m.shape[1]; s_ = C.shrink(m, f); z = max(1, int(round(140 / max(s_.shape[1], 1))))
    return Image.fromarray(np.where(s_, 40, 246).astype(np.uint8)).resize((s_.shape[1] * z, s_.shape[0] * z), Image.NEAREST).convert("RGB"), s_.shape[1], z
DB = Image.new("RGB", (1900, 1700), C.BG); d = ImageDraw.Draw(DB)
d.text((30, 20), "ART-FUT-SHIP-CAPITAL-01 · 叙事距离可辨分层（只说明哪些轮廓必须保住；不定 LOD 预算；设计预览）", font=F(24), fill=C.INK)
d.text((30, 58), "按 1920 px 宽、水平视角 90° 换算的可见大小（像素 = 960 × 尺寸 / 距离；侧视用船长、前视用船宽）；每格放大显示，标注实际像素宽度。只是可见大小，不是射程或探测距离。", font=F(15), fill=C.SUB)
x0s = [300 + i * 400 for i in range(len(DISTS))]
for i, dist in enumerate(DISTS): d.text((x0s[i], 96), "%d km" % (dist // 1000), font=F(18), fill=C.INK)
y = 130
for k, nm in (("CS", "殖民船"), ("EM", "远征母船")):
    for v, vn in (("side", "侧视"), ("front", "前视")):
        d.text((30, y + 10), "%s · %s" % (nm, vn), font=F(16), fill=C.INK); rh = 0
        for i, dist in enumerate(DISTS):
            im, w, z = sil(k, v, dist); DB.paste(im, (x0s[i], y)); d.text((x0s[i], y + im.height + 2), "宽 %d px（×%d 显示）" % (w, z), font=F(12), fill=C.SUB); rh = max(rh, im.height + 22)
        y += rh + 10
PX = lambda k, dd: round(px_at(LEN[k], dd))
TIERS = [("近（< 5 km）", "侧视殖民船 > %d px、母船 > %d px。殖民船：盾、环与四根辐条、货段分格、散热板分开可见；远征母船：塔群天际线、首部船坞口、两侧泊位臂可见（新闻 / 剧情近景只取局部）" % (PX("CS", 5000), PX("EM", 5000))),
         ("中（5–20 km）", "侧视约 %d / %d px（20 km）。殖民船：“推进 — 长轴 — 环 — 盾”的十字节奏，前视一个完整圆环带中心盾；远征母船：起伏的天际线 + 平直龙骨 + 腹部散热鳍，前视塔群 + 泊位臂" % (PX("CS", 20000), PX("EM", 20000))),
         ("远（20–50 km）", "侧视约 %d / %d px（50 km）。殖民船侧视还剩“环的竖条 + 一条长轴”，前视 9 px 时环还在；远征母船侧视剩“顶线有起伏的长块”，前视只剩竖块" % (PX("CS", 50000), PX("EM", 50000))),
         ("极远（≥ 100 km）", "侧视约 %d / %d px。殖民船侧视只剩环的竖条、前视只剩 4 px 方块；母船只剩带一个凸起的短条——这是远景层光点的范围，身份交给 HUD 标记或剧情文字，不靠模型细节" % (PX("CS", 100000), PX("EM", 100000))),
         ("预算", "各级面数、贴图、远景层与切换距离都由 Codex 按目标硬件定；本表只是“必须保住的特征”清单")]
y += 10; d.text((30, y), "LOD 意图（不是预算）", font=F(19), fill=C.INK); y += 30
for a, b in TIERS: d.text((30, y), a, font=F(15), fill=C.INK); y = C.para(d, (200, y), b, F(15), 1670) + 6
y += 14; d.text((30, y), "剪影可辨度（作者 CPU 检查，长度归一，D = 1 − IoU；基线 = 已批准红隼 / 雪鸮 / 雨燕三对最小值）", font=F(19), fill=C.INK); y += 30
VN = {"side": "侧视", "top": "俯视", "front": "前视"}; NM = {"CS": "殖民船", "EM": "远征母船", "BF": "大宗货轮", "MM": "矿业母船"}
d.text((30, y), "基线：" + "；".join("%s %.3f" % (VN[v], base[v]) for v in RV), font=F(15), fill=C.SUB); y += 26
for a, b, why in (("CS", "BF", "主力不像重型"), ("CS", "MM", "主力不像重型"), ("EM", "BF", "主力不像重型"), ("EM", "MM", "主力不像重型"), ("CS", "EM", "两型彼此可分")):
    cs_ = [c for c in CHK if c["a"] == a and c["b"] == b]
    d.text((30, y), "%s vs %s（%s）：" % (NM[a], NM[b], why) + "；".join("%s %.3f %s" % (VN[c["view"]], c["value"], "过" if c["pass"] else "未过") for c in cs_), font=F(15), fill=C.INK if all(c["pass"] for c in cs_) else C.WARN); y += 24
DB = DB.crop((0, 0, 1900, y + 20)); DB.save(os.path.join(OUT, "boards", "CAPITAL-distance.png"))
def dims(T): lo, hi, e = C.extent(T); return {"lengthM": round(float(e[1]), 1), "widthM": round(float(e[0]), 1), "heightM": round(float(e[2]), 1)}
json.dump({"deliveryId": "ART-FUT-SHIP-CAPITAL-01-concept", "conceptOnly": True, "installable": False, "unrealVerified": False, "ownable": False, "boardable": False, "walkable": False,
           "artRequestsRow": {"id": "ART-FUT-SHIP-CAPITAL 主力/巨型", "status": "远期叙事，只登记", "prepare": "叙事距离所需剪影/局部访问段；另有任务才制作", "gate": "世界观身份与访问范围先定；不承诺全舰可走、舰队战或玩家拥有"},
           "design": {"总体策划 6.1": "主力舰与巨型船 600m以上；殖民船、移动居住站／战略支援舰；远期叙事对象，不进入首版或首批船队", "总体策划 6.2": "不规定所有巨舰必须环形",
                      "飞船分级提案 §5 / §9": "殖民船、远征母船，用于新闻、远景和少量剧情；主力：环形或城市化外形"},
           "ships": {"CS": {"name": "殖民船（暂名）", "silhouette": "环形", "dimsAssumed": dims(cs), "callouts": [t for _, _, t in CALL["CS"]]},
                     "EM": {"name": "远征母船（暂名）", "silhouette": "城市化", "dimsAssumed": dims(em), "callouts": [t for _, _, t in CALL["EM"]]}},
           "notDrawn": ["战略支援舰（军用，阵营身份未定）", "任何内饰 / 局部访问段（有任务才拆单）", "武器挂点"],
           "references": {"K01MeasuredM": dims(K), "STORK (SHIP-ROLES-01)": dims(st), "BF (PARTNER-01)": dims(bf), "MM (PARTNER-01)": dims(mm)}, "rules": RULES,
           "distanceBands": {"method": "960 x size / distance (1920 px wide, 90 deg) - visible size only", "pxWidthSide": {k: {"%dkm" % (d_ // 1000): round(px_at(LEN[k], d_), 1) for d_ in DISTS} for k in ("CS", "EM")},
                             "lodIntent": [{"band": a, "mustRead": b} for a, b in TIERS]},
           "readability": {"allPass": RD["allPass"], "file": "data/readability-capital.json"},
           "notFrozen": ["sizes", "identity / faction / name / tech generation", "local access segments and their location", "collision", "LOD budgets and switch distances", "livery"]},
          open(os.path.join(OUT, "data", "capital.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("CAPITAL_OK", dims(cs), dims(em), "readability allPass", RD["allPass"]); print("baseline", base); print([(c["a"], c["b"], c["view"], c["value"]) for c in CHK if not c["pass"]])
