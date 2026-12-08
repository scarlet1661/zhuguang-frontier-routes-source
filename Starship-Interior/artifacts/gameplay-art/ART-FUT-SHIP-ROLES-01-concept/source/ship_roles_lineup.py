# ART-FUT-SHIP-ROLES-01 (Claude, concept): (1) same-scale light-class lineup board - side / top / front, nose right-aligned, 1 m = 14 px;
# (2) readability board + data: same-distance pixel ladder (K-01 length = 64 / 32 / 16 px) and pairwise 1 - IoU of the silhouettes at the
# 64 px level, both at one common scale and with every ship normalised to the same length. Author CPU check, not a player test.
# Usage: python ship_roles_lineup.py <batch dir> <game root> <font ttf>
import sys; sys.dont_write_bytecode = True
import os, json, itertools
import numpy as np
from PIL import Image, ImageDraw
import ship_roles_common as C
batch, root, FONT, P = C.setup()
SH = C.ships(P); BYK = {s["key"]: s for s in SH}
VIEWS = ("side", "top", "front"); VN = {"side": "侧视", "top": "俯视", "front": "前视"}
def views_of(s): return s.get("views", VIEWS)
F = lambda n: C.font(FONT, n)
# ================================================================ board 1: lineup
S = 14
imgs = {(s["key"], v): C.shaded(s["tris"], s["tags"], s["col"], v, S)[0] for s in SH for v in views_of(s)}
colw = {v: max(im.width for (k, vv), im in imgs.items() if vv == v) for v in VIEWS}
LX, LW = 40, 300; X0 = {"side": LX + LW + 20}; X0["top"] = X0["side"] + colw["side"] + 50; X0["front"] = X0["top"] + colw["top"] + 50
Wb = X0["front"] + colw["front"] + 40
rows = []
for s in SH:
    h = max([imgs[(s["key"], v)].height for v in views_of(s)] + [118]); rows.append(h + 26)
NOTES = ["比例研究体（伯劳、信天翁）只示意职责轮廓：没有碰撞、挂点、LOD、材质，不是可安装网格；尺寸都是比例假设，正式值由 Codex 船型契约冻结（ArtRequests 船型表）。",
         "红隼、雪鸮、雨燕用现有源文件的三角形只读绘制，源文件未改。红隼取 KestrelExterior.blend 当前导出外壳（与 GP-007 相同）；雪鸮 / 雨燕 .blend 里的 K01_ref 是旧对照件（23.15 × 13.02 × 5.52 m），本图不用。",
         "信天翁展开态只画俯视和前视：侧视与收拢态几乎相同。截击艇是 GP-007 概念 r1 的比例模型（炮舱收起），放在这里只为检查伯劳与敌方不混淆。",
         "设计预览，非 Unreal 实机；全部在 CPU 上光栅化，没有用 GPU，也没有窗口。"]
Hb = 190 + sum(rows) + 40 + 34 * len(NOTES) + 40
B = Image.new("RGB", (Wb, Hb), C.BG); d = ImageDraw.Draw(B)
d.text((LX, 24), "ART-FUT-SHIP-ROLES-01 · 轻型船族同比例职责剪影（设计预览，非 Unreal 实机）", font=F(32), fill=C.INK)
d.text((LX, 72), "同一比例 1 m = 14 px，船头向右对齐。新船只是比例研究体，尺寸为比例假设，不冻结长度、货位、速度或价格。", font=F(18), fill=C.SUB)
for v, t in (("side", "侧视（右舷看，船头向右）"), ("top", "俯视（船头向右，左舷在上）"), ("front", "前视（迎面）")):
    d.text((X0[v], 118), t, font=F(19), fill=C.INK); C.scalebar(d, X0[v], 160, S, F(14))
y = 190
for s, rh in zip(SH, rows):
    d.line([(LX, y - 12), (Wb - 40, y - 12)], fill=C.RULE, width=1)
    lo, hi, ext = C.extent(s["tris"])
    dims = ("实测 长 %.1f · 宽 %.1f · 高 %.1f m" if s["dims"] == "measured" else "长 %.1f · 宽 %.1f · 高 %.1f m（比例假设）") % (ext[1], ext[0], ext[2])
    yy = y; d.text((LX, yy), s["name"], font=F(22), fill=C.WARN if not s["family"] else C.INK); yy += 32
    for t, fs in ((s["role"], 17), (s["status"], 16), (dims, 15)): yy = C.para(d, (LX, yy), t, F(fs), LW - 10, fill=C.SUB, gap=4)
    for v in views_of(s):
        im = imgs[(s["key"], v)]; x = X0[v] + colw[v] - im.width if v != "front" else X0[v] + (colw[v] - im.width) // 2
        B.paste(im, (x, y))
    if not s["family"]:
        C.dashed_poly(d, [(LX - 10, y - 8), (Wb - 30, y - 8), (Wb - 30, y + rh - 18), (LX - 10, y + rh - 18)], C.WARN, 2)
    y += rh
y += 10
for n in NOTES: y = C.para(d, (LX, y), "· " + n, F(16), Wb - 2 * LX, fill=C.SUB, gap=4) + 6
B = B.crop((0, 0, B.width, min(B.height, y + 24)))
B.save(os.path.join(P["out"], "boards", "SHIP-ROLES-light-lineup.png"))
# ================================================================ readability: masks at 16 px/m, then shrink
HS = 16.0
MK = {(s["key"], v): C.mask(s["tris"], v, HS) for s in SH for v in views_of(s)}
LK = float(C.extent(BYK["K01"]["tris"])[2][1])                              # K-01 length, metres
LEVELS = (64, 32, 16)
def same(key, v, n=64): return C.shrink(MK[(key, v)], (n / LK) / HS)
def norm(key, v, n=64): m = MK[(key, v)]; return C.shrink(m, n / m.shape[1])
SAME_SHIP = {frozenset(("ALB_S", "ALB_D"))}
pairs = [(a, b) for a, b in itertools.combinations([s["key"] for s in SH], 2) if frozenset((a, b)) not in SAME_SHIP]
D = {}
for a, b in pairs:
    for v in VIEWS:
        if v in views_of(BYK[a]) and v in views_of(BYK[b]):
            D[(a, b, v)] = {"same": round(C.iou_d(same(a, v), same(b, v), v), 4), "norm": round(C.iou_d(norm(a, v), norm(b, v), v), 4)}
def get(a, b, v): return D.get((a, b, v)) or D.get((b, a, v))
APPROVED = [("K01", "S02"), ("K01", "C03"), ("S02", "C03")]
base = {v: {m: min(get(a, b, v)[m] for a, b in APPROVED) for m in ("same", "norm")} for v in VIEWS}
base_pair = {v: {m: min(APPROVED, key=lambda p: get(p[0], p[1], v)[m]) for m in ("same", "norm")} for v in VIEWS}
checks = []
def chk(cid, title, a, b, v, modes):
    r = get(a, b, v); res = {m: {"value": r[m], "baseline": base[v][m], "pass": r[m] >= base[v][m]} for m in modes}
    checks.append({"id": cid, "title": title, "a": a, "b": b, "view": v, "result": res, "pass": all(x["pass"] for x in res.values())})
for v in VIEWS: chk("shrike-vs-gp007", "伯劳 vs 截击艇（敌我不混淆）", "SHRIKE", "GP007", v, ("same", "norm"))
for v in VIEWS: chk("shrike-vs-k01-norm", "伯劳 vs 红隼，按长度归一（不是缩小的红隼）", "SHRIKE", "K01", v, ("norm",))
nearest = {}
for x in ("SHRIKE", "ALB_S", "ALB_D"):
    for v in views_of(BYK[x]):
        for m in ("same", "norm"):
            others = [k for k in BYK if k != x and frozenset((x, k)) not in SAME_SHIP and v in views_of(BYK[k])]
            nb = min(others, key=lambda k: get(x, k, v)[m]); val = get(x, nb, v)[m]
            nearest[(x, v, m)] = {"neighbour": nb, "value": val, "baseline": base[v][m], "pass": val >= base[v][m]}
# distance at which K-01 shows at N px across: 1920 px wide, 90 deg horizontal FOV (visible size only - not a weapon or sensor range)
dist = {n: round(960.0 * LK / n) for n in LEVELS}
out = {"schema": "claude-readability/1", "note": "作者 CPU 检查，非玩家实测；只比较剪影形状，不涉及颜色、灯光或运动",
       "method": {"masks": "CPU 光栅化覆盖掩码，16 px/m，裁到包围盒", "same": "统一比例：红隼长度 = 64 px（%.3f px/m），面积平均缩小，阈值 0.5；侧 / 俯视船头右对齐、上下居中，前视居中" % (64 / LK),
                  "norm": "按长度归一：每艘船的长度（前视为宽度）都缩到 64 px，其余同上", "metric": "D = 1 - IoU（0 = 完全重合，1 = 毫无重叠）",
                  "baseline": "已批准为不同船型的三对（红隼 / 雨燕、红隼 / 雪鸮、雨燕 / 雪鸮）中，每个视图、每种方式下的最小 D",
                  "ladderDistances": {"K01=%dpx" % n: "%d m" % dist[n] for n in LEVELS}, "ladderDistanceNote": "按 1920 px 宽、水平视角 90° 换算的可见大小，不是射程或探测距离"},
       "shipLengthsM": {s["key"]: round(float(C.extent(s["tris"])[2][1]), 2) for s in SH},
       "pairs": [{"a": a, "b": b, "view": v, **r} for (a, b, v), r in sorted(D.items())],
       "baseline": {v: {m: {"value": base[v][m], "pair": "/".join(base_pair[v][m])} for m in ("same", "norm")} for v in VIEWS},
       "checks": checks, "nearest": [{"ship": x, "view": v, "mode": m, **r} for (x, v, m), r in nearest.items()]}
out["allPass"] = all(c["pass"] for c in checks) and all(r["pass"] for r in nearest.values())
json.dump(out, open(os.path.join(P["out"], "data", "readability.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# ================================================================ board 2: ladder + check table
MAG = {64: 2, 32: 4, 16: 8}
def ladder_img(key, v, n):
    m = same(key, v, n); return Image.fromarray(np.where(m, 40, 246).astype(np.uint8)).resize((m.shape[1] * MAG[n], m.shape[0] * MAG[n]), Image.NEAREST).convert("RGB")
LAD = {(s["key"], v, n): ladder_img(s["key"], v, n) for s in SH for v in views_of(s) for n in LEVELS}
cw = {v: max(im.width for (k, vv, n), im in LAD.items() if vv == v) + 18 for v in VIEWS}
LW2 = 250; xs = {}; x = 40 + LW2
for n in LEVELS:
    for v in VIEWS: xs[(n, v)] = x; x += cw[v]
    x += 24
Wr = x + 20
rh2 = [max([LAD[(s["key"], v, 64)].height for v in views_of(s)] + [44]) + 22 for s in SH]
NAMES = {"S02": "雨燕", "K01": "红隼", "C03": "雪鸮", "SHRIKE": "伯劳", "ALB_S": "信天翁收拢", "ALB_D": "信天翁展开", "GP007": "截击艇"}
tab_rows = [("伯劳 vs 截击艇（敌我不混淆）", [(v, [c for c in checks if c["id"] == "shrike-vs-gp007" and c["view"] == v][0]["result"]) for v in VIEWS]),
            ("伯劳 vs 红隼（按长度归一：不是缩小的红隼）", [(v, [c for c in checks if c["id"] == "shrike-vs-k01-norm" and c["view"] == v][0]["result"]) for v in VIEWS])]
for x_ in ("SHRIKE", "ALB_S", "ALB_D"):
    tab_rows.append(("%s 的最近邻" % NAMES[x_], [(v, {m: dict(nearest[(x_, v, m)]) for m in ("same", "norm")}) for v in views_of(BYK[x_])]))
Hr = 200 + sum(rh2) + 60 + 44 * (len(tab_rows) + 2) + 260
R = Image.new("RGB", (max(Wr, 2140), Hr), C.BG); d = ImageDraw.Draw(R)
d.text((40, 24), "ART-FUT-SHIP-ROLES-01 · 剪影可辨度（作者 CPU 检查，非玩家实测）", font=F(30), fill=C.INK)
d.text((40, 70), "同一距离的像素阶梯：红隼长度分别为 64 / 32 / 16 px，其余船按同一比例；为看清像素，三档分别放大 2 / 4 / 8 倍显示。只比形状，不比颜色。", font=F(17), fill=C.SUB)
for n in LEVELS:
    d.text((xs[(n, "side")], 112), "红隼 = %d px（约 %d m 处）" % (n, dist[n]), font=F(18), fill=C.INK)
    for v in VIEWS: d.text((xs[(n, v)], 142), VN[v], font=F(15), fill=C.SUB)
y = 176
for s, rh in zip(SH, rh2):
    d.line([(40, y - 8), (Wr - 20, y - 8)], fill=C.RULE, width=1)
    d.text((40, y), NAMES[s["key"]], font=F(19), fill=C.WARN if not s["family"] else C.INK)
    d.text((40, y + 26), s["role"], font=F(14), fill=C.SUB)
    for n in LEVELS:
        for v in views_of(s): R.paste(LAD[(s["key"], v, n)], (xs[(n, v)], y))
    y += rh
y += 14
d.text((40, y), "64 px 档的两两差异 D = 1 − IoU（同 = 统一比例，归一 = 长度归一）。基线 = 已批准的红隼 / 雪鸮 / 雨燕三对中的最小值；不低于基线记为“通过”。", font=F(17), fill=C.INK); y += 34
TX = [40, 450, 1010, 1570]
d.text((TX[0], y), "检查", font=F(16), fill=C.SUB)
for i, v in enumerate(VIEWS): d.text((TX[i + 1], y), VN[v], font=F(16), fill=C.SUB)
y += 28; d.line([(40, y - 4), (TX[3] + 540, y - 4)], fill=C.RULE)
d.text((TX[0], y), "基线（最小的已批准差异）", font=F(16), fill=C.INK)
for i, v in enumerate(VIEWS):
    d.text((TX[i + 1], y), "同 %.3f（%s） · 归一 %.3f（%s）" % (base[v]["same"], "/".join(NAMES[k] for k in base_pair[v]["same"]), base[v]["norm"], "/".join(NAMES[k] for k in base_pair[v]["norm"])), font=F(14), fill=C.SUB)
y += 30
for title, cells in tab_rows:
    d.text((TX[0], y), title, font=F(16), fill=C.INK)
    for v, res in cells:
        i = VIEWS.index(v); x_ = TX[i + 1]
        for m in ("same", "norm"):
            if m not in res: continue
            r = res[m]; lab = ("同 " if m == "same" else "归一 ") + "%.3f" % r["value"] + ("（%s）" % NAMES[r["neighbour"]] if "neighbour" in r else "") + (" 通过" if r["pass"] else " 未过")
            d.text((x_, y), lab, font=F(14), fill=C.OK if r["pass"] else C.WARN); x_ += d.textlength(lab, font=F(14)) + 14
    y += 30
y += 16
foot = ["结论只说明剪影形状彼此不重合到什么程度；实机的抗锯齿、星空背景、灯光和运动下是否可辨，需要 Codex 在 GPU 画面里确认。",
        "距离按 1920 px 宽、水平视角 90° 换算，只表示可见大小，不是射程或探测距离。全部数值见 data/readability.json。"]
for t in foot: y = C.para(d, (40, y), "· " + t, F(15), 1400, fill=C.SUB, gap=4) + 4
R = R.crop((0, 0, R.width, min(R.height, y + 30)))
R.save(os.path.join(P["out"], "boards", "SHIP-ROLES-readability.png"))
print("LINEUP_OK allPass=%s" % out["allPass"])
for c in checks: print(" ", c["id"], c["view"], {m: (r["value"], r["baseline"], r["pass"]) for m, r in c["result"].items()})
for (x_, v, m), r in nearest.items(): print("  nearest", x_, v, m, r["neighbour"], r["value"], r["baseline"], r["pass"])
print("  baseline", base)
