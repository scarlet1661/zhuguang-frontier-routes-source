# ART-FUT-SHIP-PARTNER-01 (Claude, concept): boards + data for the heavy contract partners.
#   PARTNER-lineup.png    same scale (1 m = 3.5 px), nose right-aligned: K-01 (read-only export) and 鹳 M-12 (SHIP-ROLES-01 proportion model) as
#                         light / medium references, 大宗货轮 BF and 矿业母船 MM; side / top / front
#   PARTNER-role.png      3/4 zone views + numbered side callouts; candidate berth / resupply / transfer zones; contract-object rules
#   PARTNER-distance.png  what must stay readable with distance: silhouettes at 2 / 5 / 10 / 20 km (1920 px wide, 90 deg horizontal view -
#                         visible size only) and the LOD intent per band; no budgets (Codex's)
#   data/partner.json
# Usage: python partner_boards.py <batch dir> <game root> <font>
import sys; sys.dont_write_bytecode = True
import os, json, math
import numpy as np
from PIL import Image, ImageDraw
B_, ROOT, FONT = sys.argv[1:4]
import ship_roles_common as C, ship_roles_models as RM, partner_models as M
OUT = os.path.join(B_, "work", "out"); os.makedirs(os.path.join(OUT, "boards"), exist_ok=True); os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
T1W = os.path.join(ROOT, "Starship-Interior", "artifacts", "gameplay-art", "ART-FUT-TRANSIT-01-concept", "work"); F = lambda n: C.font(FONT, n)
PAINT = {"hull": (128, 136, 146), "cargo": (170, 146, 98), "bridge": (112, 124, 142), "canopy": (40, 46, 54), "propulsion": (100, 108, 118), "nozzle": (70, 70, 70),
         "transfer": (128, 136, 146), "mooring": (128, 136, 146), "beacon": (205, 60, 50), "processing": (146, 118, 92), "bays": (112, 120, 132), "radiator": (196, 200, 204)}
ZON = {"hull": (196, 198, 200), "cargo": (190, 158, 96), "bridge": (120, 136, 160), "canopy": (40, 46, 54), "propulsion": (214, 120, 40), "nozzle": (84, 84, 84),
       "transfer": (40, 160, 140), "mooring": (216, 184, 30), "beacon": (205, 60, 50), "processing": (180, 70, 150), "bays": (50, 120, 200), "radiator": (226, 228, 232)}
bf, tbf = M.soup(M.freighter()); mm, tmm = M.soup(M.mothership()); st, tst = RM.soup(RM.stork())
K = RM.k01(os.path.join(T1W, "k01_tris.npz"), os.path.join(T1W, "k01.json"))
SH = [{"key": "K01", "name": "红隼 K-01", "role": "轻型参照 · 现有唯一主角", "dims": "measured", "tris": K, "tags": None, "col": {"hull": (120, 134, 148)}},
      {"key": "STORK", "name": "鹳 M-12（暂名）", "role": "中型参照 · SHIP-ROLES-01 比例研究体", "dims": "assumed", "tris": st, "tags": tst, "col": C.palette((150, 156, 164))},
      {"key": "BF", "name": "大宗货轮（伙伴，暂名）", "role": "护航 / 转运合同的伙伴 · 远期储备", "dims": "assumed", "tris": bf, "tags": tbf, "col": PAINT},
      {"key": "MM", "name": "矿业母船（伙伴，暂名）", "role": "补给合同的客户 · 远期储备", "dims": "assumed", "tris": mm, "tags": tmm, "col": PAINT}]
VIEWS = ("side", "top", "front")
# ================================================================ lineup
S = 3.5; imgs = {(s["key"], v): C.shaded(s["tris"], s["tags"], s["col"], v, S, pad=4)[0] for s in SH for v in VIEWS}
colw = {v: max(im.width for (k, vv), im in imgs.items() if vv == v) for v in VIEWS}; LX, LW = 40, 330
X0 = {"side": LX + LW + 20}; X0["top"] = X0["side"] + colw["side"] + 40; X0["front"] = X0["top"] + colw["top"] + 40; Wb = X0["front"] + colw["front"] + 40
rows = [max([imgs[(s["key"], v)].height for v in VIEWS] + [110]) + 26 for s in SH]
Bd = Image.new("RGB", (Wb, 200 + sum(rows) + 240), C.BG); d = ImageDraw.Draw(Bd)
d.text((LX, 24), "ART-FUT-SHIP-PARTNER-01 · 重型合同伙伴同比例职责剪影（远期储备；设计预览，非 Unreal 实机；只做外观）", font=F(28), fill=C.INK)
d.text((LX, 68), "1 m = 3.5 px，船头向右对齐。伙伴船只是比例研究体，尺寸为比例假设（重型 150–400 m），不可拥有、不可登船，不冻结任何规格。", font=F(17), fill=C.SUB)
def bar50(x, y_):                                                            # 50 m bar, a tick every 10 m
    d.line([(x, y_), (x + 50 * S, y_)], fill=C.SUB, width=2)
    for k in range(6): d.line([(x + k * 10 * S, y_ - 5), (x + k * 10 * S, y_)], fill=C.SUB, width=1)
    d.text((x + 50 * S + 8, y_ - 14), "50 m（刻度 10 m）", font=F(13), fill=C.SUB)
for v, t in (("side", "侧视（右舷看，船头向右）"), ("top", "俯视（船头向右，左舷在上）"), ("front", "前视")): d.text((X0[v], 112), t, font=F(18), fill=C.INK); bar50(X0[v], 150)
y = 186
for s, rh in zip(SH, rows):
    d.line([(LX, y - 10), (Wb - 40, y - 10)], fill=C.RULE); lo, hi, ext = C.extent(s["tris"])
    dims = ("实测 长 %.1f · 宽 %.1f · 高 %.1f m" if s["dims"] == "measured" else "长 %.0f · 宽 %.0f · 高 %.0f m（比例假设）") % (ext[1], ext[0], ext[2])
    yy = y; d.text((LX, yy), s["name"], font=F(21), fill=C.INK); yy += 30
    for t, fs in ((s["role"], 15), (dims, 15)): yy = C.para(d, (LX, yy), t, F(fs), LW - 10, fill=C.SUB, gap=4)
    for v in VIEWS:
        im = imgs[(s["key"], v)]; x = X0[v] + colw[v] - im.width if v != "front" else X0[v] + (colw[v] - im.width) // 2; Bd.paste(im, (x, y))
    y += rh
NOTES = ["伙伴船是合同对象：不可拥有、不可登船，不做驾驶舱内饰，也不做购买按钮（ArtRequests 船型表 PARTNER 行）。舰桥只画外观，玻璃不透明。",
         "鹳 M-12 是 SHIP-ROLES-01 交付的中型比例研究体，红隼取 KestrelExterior.blend 当前导出外壳（只读），都只作尺度参照。",
         "命名不用鸟类名：鸟类名是玩家民用产品家族的暂名（总体策划 6.2），重型伙伴属于别的公司 / 组织，名称待阵营与世界观定稿。"]
y += 6
for n in NOTES: y = C.para(d, (LX, y), "· " + n, F(15), Wb - 2 * LX, fill=C.SUB, gap=4) + 5
Bd = Bd.crop((0, 0, Wb, y + 18)); Bd.save(os.path.join(OUT, "boards", "PARTNER-lineup.png"))
# ================================================================ role board
CALL = {"BF": [("bridge", (0, 146, 28), "舰桥 / 居住块：只做外观，玻璃不透明，不可进入"), ("cargo", (23, -10, 20), "集装模组段：货物在合同规则里结算，模组不是可拆、可拾取的货箱"),
               ("propulsion", (0, -140, 33), "推进段：尾流 / 热区未定义，不画特效"), ("transfer", (27.5, 38, 20), "转运接口候选（中段两处对接环）：接驳艇 / 转运流程待任务范围与 Codex 接口"),
               ("mooring", (0, 156, 24), "系泊挂点候选（首尾）：锚地系泊用，实际泊位接口待定"), ("beacon", (0, 152, 38), "识别信标：常亮，不闪烁装饰")],
        "MM": [("bridge", (0, 0, 62), "舰桥：只做外观，不可进入"), ("processing", (0, 100, 22), "矿料处理前端（“颚口”）：表明是矿业母船，不做开采动画"),
               ("bays", (36, 0, 24), "采矿艇库（两侧，区域）：舱门关闭；采矿艇是否出现由任务决定"), ("radiator", (5, -46, 85), "散热翼：工业热排放的识别特征，数量 / 尺寸示意"),
               ("transfer", (0, -78, 58), "补给接口候选（背部 + 右舷）：补给合同的交接位置，流程待定"), ("propulsion", (0, -112, 28), "推进"),
               ("mooring", (0, -122, 28), "系泊挂点候选（首尾）")]}
RB = Image.new("RGB", (1900, 2200), C.BG); d = ImageDraw.Draw(RB)
d.text((30, 20), "ART-FUT-SHIP-PARTNER-01 · 职责板（合同对象外观与候选接口；设计预览，非 Unreal 实机；比例研究体，不是可安装网格）", font=F(24), fill=C.INK)
y = 70
for key, tris, tags, title, s34, ss in (("BF", bf, tbf, "大宗货轮（伙伴，暂名）· 护航 / 转运合同的伙伴", 2.0, 4.2), ("MM", mm, tmm, "矿业母船（伙伴，暂名）· 补给合同的客户", 2.6, 5.2)):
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
RULES = ["合同对象：不可拥有、不可登船；不做驾驶舱内饰、购买按钮或可交互舱门。",
         "只做外观：护航 / 补给任务范围确定后，才拆“合同对象外观 + 泊位 / 补给挂点 + 必要远近 LOD”的资源单。",
         "泊位 / 补给 / 转运接口只是候选位置：实际对接、转运、补给流程与碰撞，由任务范围和 Codex 接口决定。",
         "不是战舰：没有武器挂点；护航是玩家侧任务，伙伴船不展示战力。",
         "远景层 / LOD 预算由 Codex 定；本包只说明哪些轮廓特征在多远时必须还能认出（见 PARTNER-distance.png）。"]
d.text((30, y), "合同对象规则与边界", font=F(20), fill=C.INK); y += 32
for t in RULES: y = C.para(d, (30, y), "· " + t, F(15), 1840, fill=C.INK, gap=4) + 4
RB = RB.crop((0, 0, 1900, y + 20)); RB.save(os.path.join(OUT, "boards", "PARTNER-role.png"))
# ================================================================ distance board: what must stay readable
HS = 2.0; MK = {(k, v): C.mask(T, v, HS) for k, T in (("BF", bf), ("MM", mm)) for v in ("side", "top")}
LEN = {"BF": float(C.extent(bf)[2][1]), "MM": float(C.extent(mm)[2][1])}; DISTS = (2000, 5000, 10000, 20000)
def px_at(L, dist): return 960.0 * L / dist                                  # 1920 px wide, 90 deg horizontal view: visible size only
def sil(k, v, dist):
    m = MK[(k, v)]; f = px_at(LEN[k], dist) / m.shape[1]; s_ = C.shrink(m, f); z = max(1, int(round(140 / max(s_.shape[1], 1))))
    return Image.fromarray(np.where(s_, 40, 246).astype(np.uint8)).resize((s_.shape[1] * z, s_.shape[0] * z), Image.NEAREST).convert("RGB"), s_.shape[1], z
DB = Image.new("RGB", (1900, 1300), C.BG); d = ImageDraw.Draw(DB)
d.text((30, 20), "ART-FUT-SHIP-PARTNER-01 · 远近可辨分层（只说明哪些轮廓必须保住；不定 LOD 预算；设计预览）", font=F(24), fill=C.INK)
d.text((30, 58), "按 1920 px 宽、水平视角 90° 换算的可见大小（像素 = 960 × 船长 / 距离）；每格放大显示，标注实际像素宽度。只是可见大小，不是任何射程或探测距离。", font=F(15), fill=C.SUB)
x0s = [300 + i * 400 for i in range(len(DISTS))]
for i, dist in enumerate(DISTS): d.text((x0s[i], 96), "%d km" % (dist // 1000), font=F(18), fill=C.INK)
y = 130
for k, nm in (("BF", "大宗货轮"), ("MM", "矿业母船")):
    for v, vn in (("side", "侧视"), ("top", "俯视")):
        d.text((30, y + 10), "%s · %s" % (nm, vn), font=F(16), fill=C.INK); rh = 0
        for i, dist in enumerate(DISTS):
            im, w, z = sil(k, v, dist); DB.paste(im, (x0s[i], y)); d.text((x0s[i], y + im.height + 2), "宽 %d px（×%d 显示）" % (w, z), font=F(12), fill=C.SUB); rh = max(rh, im.height + 22)
        y += rh + 10
TIERS = [("近（< 2 km：货轮 > %d px、母船 > %d px）" % (px_at(LEN["BF"], 2000), px_at(LEN["MM"], 2000)), "大宗货轮：模组分格、两处转运接口环、舰桥窗带可见；矿业母船：颚口、艇库门、三片散热翼分开可见"),
         ("中（2–10 km）", "大宗货轮：“脊梁 + 一串模组块 + 首尾两个体块”的节奏；矿业母船：前端颚口 + 背部散热翼的竖向剪影"),
         ("远（> 10 km：货轮 < %d px、母船 < %d px）" % (round(px_at(LEN["BF"], 10000)), round(px_at(LEN["MM"], 10000))), "只剩长条 + 首尾体块（货轮）/ 胖体 + 竖翼（母船）；身份和合同状态交给 HUD 标记，不靠模型细节"),
         ("预算", "各级面数、贴图、远景层与切换距离都由 Codex 按目标硬件定；本表只是“必须保住的特征”清单")]
y += 10; d.text((30, y), "LOD 意图（不是预算）", font=F(19), fill=C.INK); y += 30
for a, b in TIERS: d.text((30, y), a, font=F(15), fill=C.INK); y = C.para(d, (330, y), b, F(15), 1540) + 6
DB = DB.crop((0, 0, 1900, y + 20)); DB.save(os.path.join(OUT, "boards", "PARTNER-distance.png"))
def dims(T): lo, hi, e = C.extent(T); return {"lengthM": round(float(e[1]), 1), "widthM": round(float(e[0]), 1), "heightM": round(float(e[2]), 1)}
json.dump({"deliveryId": "ART-FUT-SHIP-PARTNER-01-concept", "conceptOnly": True, "installable": False, "unrealVerified": False, "ownable": False, "boardable": False,
           "artRequestsRow": {"id": "ART-FUT-SHIP-PARTNER 重型伙伴", "status": "阶段7以后，远期储备", "prepare": "合同对象外观、泊位/补给挂点、必要远近LOD，不先造全内饰", "gate": "护航/补给任务范围确定；不可拥有时不做驾驶舱/购买按钮"},
           "partners": {"BF": {"name": "大宗货轮（伙伴，暂名）", "contract": "护航 / 转运", "dimsAssumed": dims(bf), "callouts": [t for _, _, t in CALL["BF"]]},
                        "MM": {"name": "矿业母船（伙伴，暂名）", "contract": "补给", "dimsAssumed": dims(mm), "callouts": [t for _, _, t in CALL["MM"]]}},
           "references": {"K01MeasuredM": dims(K), "STORK (SHIP-ROLES-01 proportion model)": dims(st)}, "rules": RULES,
           "distanceBands": {"method": "960 x length / distance (1920 px wide, 90 deg) - visible size only", "pxWidth": {k: {"%dkm" % (d_ // 1000): round(px_at(LEN[k], d_), 1) for d_ in DISTS} for k in LEN},
                             "lodIntent": [{"band": a, "mustRead": b} for a, b in TIERS]},
           "notFrozen": ["sizes", "contract flows", "berth / resupply / transfer interfaces", "collision", "LOD budgets and switch distances", "names, factions, livery"]},
          open(os.path.join(OUT, "data", "partner.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("PARTNER_OK", dims(bf), dims(mm))
