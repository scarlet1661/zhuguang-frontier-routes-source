# ART-FUT-SHIP-ROLES-01 (Claude, concept): role boards - 伯劳 SHRIKE (escort zones and hardpoint ENVELOPES), 信天翁 ALBATROSS (sensor /
# observation layout, array sweep area, sampling-arm sweep) and the far-reserve medium pair 鹳 STORK (tool modules) + 白鹭 EGRET (passenger /
# crew / medical zoning and flows). Proportion models only; envelopes are illustrations, not frozen mechanism data. Reads data/readability.json
# written by ship_roles_lineup.py. Usage: python ship_roles_role_boards.py <batch dir> <game root> <font ttf>
import sys; sys.dont_write_bytecode = True
import os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import ship_roles_common as C
import ship_roles_models as M
import ship_roles_spec as SP
from gp007_common import render, view
batch, root, FONT, P = C.setup()
F = lambda n: C.font(FONT, n)
RD = json.load(open(os.path.join(P["out"], "data", "readability.json"), encoding="utf-8"))
Q = [0.8, 0.9, 0.55]                                                     # 3/4 view: front-right-above
ZC = dict(C.ZONE, hold=(150, 110, 200))
def zcol(tag): return ZC.get(tag, C.INK)
def panel(B, d, xy, P_, v, s, ship, title=None, alt=None):
    """Render parts P_ with zone colours in view v, paste at xy, draw the ship's callout badges for this view (an `alt` point key, e.g. the
    stowed 3/4 view, wins where a callout has one). Returns (frame, x, y, w, h)."""
    T, tags = M.soup(P_); im, cov, fr = C.shaded(T, tags, ZC, v, s); x, y = xy
    if title: d.text((x, y), title, font=F(17), fill=C.SUB); y += 28
    B.paste(im, (x, y)); key = "q" if isinstance(v, list) else v
    for c in SP.SHIPS[ship]["callouts"]:
        k_ = alt if alt in c["at"] else key
        if k_ in c["at"]:
            px, py = C.proj(v, fr, s, c["at"][k_]); C.badge(d, (x + px, y + py), c["n"], F(14), fill=zcol(c["tag"]) if c["tag"] not in ("passenger", "hull") else C.INK)
    return fr, x, y, im.width, im.height
def to_px(v, fr, s, ox, oy, p): px, py = C.proj(v, fr, s, p); return (ox + px, oy + py)
def legend(d, x, y, ship, width):
    for c in SP.SHIPS[ship]["callouts"]:
        C.badge(d, (x + 12, y + 12), c["n"], F(14), fill=zcol(c["tag"]) if c["tag"] not in ("passenger", "hull") else C.INK)
        y = C.para(d, (x + 34, y + 1), c["label"], F(16), width - 34, gap=4) + 6
    return y
def bullets(d, x, y, items, width, f=15, fill=C.INK):
    for t in items: y = C.para(d, (x, y), "· " + t, F(f), width, fill=fill, gap=4) + 3
    return y
def header(d, title, sub, width):
    d.text((40, 22), title, font=F(30), fill=C.INK); return C.para(d, (40, 68), sub, F(17), width - 80, fill=C.SUB, gap=4) + 14
def rd_check(cid, view_, mode):
    return [c for c in RD["checks"] if c["id"] == cid and c["view"] == view_][0]["result"][mode]
def rd_near(ship, view_, mode):
    return [r for r in RD["nearest"] if r["ship"] == ship and r["view"] == view_ and r["mode"] == mode][0]
def circle_pts(cx, cy, r, z, n=56): return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
def arrow(d, pts, fill, width=3, dashed=False):
    for a, b in zip(pts, pts[1:]):
        if dashed: C.dashed(d, a, b, fill, width, dash=10, gap=7)
        else: d.line([a, b], fill=fill, width=width)
    (x0, y0), (x1, y1) = pts[-2], pts[-1]; L = math.hypot(x1 - x0, y1 - y0) or 1; ux, uy = (x1 - x0) / L, (y1 - y0) / L
    d.polygon([(x1, y1), (x1 - 12 * ux + 6 * uy, y1 - 12 * uy - 6 * ux), (x1 - 12 * ux - 6 * uy, y1 - 12 * uy + 6 * ux)], fill=fill)
def ship_ext(P_): lo, hi = M.bounds(M.soup(P_)[0]); return hi - lo
info = {}
# ================================================================ 伯劳 SHRIKE
W = 2000; B = Image.new("RGB", (W, 1700), C.BG); d = ImageDraw.Draw(B); sh = M.shrike(); e = ship_ext(sh); S = SP.SHIPS["SHRIKE"]
y0 = header(d, "伯劳 E-04（暂名）· 轻型护航职责剪影（设计预览，非 Unreal 实机）",
            "ArtRequests 船型表：%s；可先准备：%s。比例研究体：长 %.1f · 宽 %.1f · 高 %.1f m（比例假设）。挂点只画包络，不代表已批准安装位置；不写射程、血量或伤害。" % (S["artRequests"]["priority"], S["artRequests"]["prepareNow"], e[1], e[0], e[2]), W)
s = 30.0
frq, xq, yq, wq, hq = panel(B, d, (40, y0), sh, Q, s, "SHRIKE", "3/4 视图（右前上方）· 1 m = 30 px")
xs_ = xq + wq + 60
frs, xs, ys, ws, hs = panel(B, d, (xs_, y0), sh, "side", s, "SHRIKE", "侧视（船头向右）· 1 m = 30 px")
for z in S["zones"]:
    pts = [to_px("side", frs, s, xs, ys, (0, yy, zz)) for yy, zz in ((z["y"][0], z["z"][0]), (z["y"][1], z["z"][0]), (z["y"][1], z["z"][1]), (z["y"][0], z["z"][1]))]
    C.dashed_poly(d, pts, ZC["hold"], 2)
frt, xt, yt, wt, ht = panel(B, d, (xs_, ys + hs + 30), sh, "top", s, "SHRIKE", "俯视（船头向右，左舷在上）· 1 m = 30 px")
for z in S["zones"]:
    pts = [to_px("top", frt, s, xt, yt, (xx, yy, 0)) for xx, yy in ((z["x"][0], z["y"][0]), (z["x"][0], z["y"][1]), (z["x"][1], z["y"][1]), (z["x"][1], z["y"][0]))]
    C.dashed_poly(d, pts, ZC["hold"], 2)
for env in S["envelopes"]:
    C.dashed_poly(d, [to_px("top", frt, s, xt, yt, p) for p in circle_pts(env["centre"][0], env["centre"][1], env["r"], 3.0)], ZC["hardpoint"], 2)
C.scalebar(d, xs, yt + ht + 18, s, F(14), 5)
yl = max(yq + hq, yt + ht) + 56
d.text((40, yl), "编号", font=F(19), fill=C.INK); ly = legend(d, 40, yl + 34, "SHRIKE", 700)
ly = C.para(d, (40, ly + 6), "红色虚线圆 = H1 / H2 回转包络（示意，含示意炮管）；紫色虚线框 = 小货舱区候选。", F(15), 700, fill=C.SUB, gap=4)
nx = 800; d.text((nx, yl), "职责怎么读出来", font=F(19), fill=C.INK)
ny = bullets(d, nx, yl + 34, S["identity"], W - nx - 40)
k = rd_check
ny = bullets(d, nx, ny + 4, [
    "与敌方截击艇（GP-007）不混淆：64 px 同比例差异 侧 %.3f / 俯 %.3f / 前 %.3f，都高于已批准基线。" % (k("shrike-vs-gp007", "side", "same")["value"], k("shrike-vs-gp007", "top", "same")["value"], k("shrike-vs-gp007", "front", "same")["value"]),
    "不是缩小的红隼：按长度归一后与红隼的差异 侧 %.3f / 俯 %.3f / 前 %.3f，都高于基线（%.3f / %.3f / %.3f）。" % tuple([k("shrike-vs-k01-norm", v, "norm")["value"] for v in ("side", "top", "front")] + [k("shrike-vs-k01-norm", v, "norm")["baseline"] for v in ("side", "top", "front")]),
    "未过一项：侧视同比例与雨燕的差异 %.3f，略低于基线 %.3f（红隼 / 雪鸮这一对）；俯视、前视都高于基线。要加强侧视，可加高防护舱或加深钩喙，待评审。" % (rd_near("SHRIKE", "side", "same")["value"], rd_near("SHRIKE", "side", "same")["baseline"]),
    S["landingNote"] + "。"], W - nx - 40)
ny = C.para(d, (nx, ny + 10), "待 Codex 冻结", F(19), 600) + 4; ny = bullets(d, nx, ny, S["pending"], W - nx - 40)
ny = C.para(d, (nx, ny + 10), "不做", F(19), 600) + 4; ny = bullets(d, nx, ny, S["notToDo"] + ["门槛（ArtRequests）：" + S["artRequests"]["gate"]], W - nx - 40)
B = B.crop((0, 0, W, max(ly, ny) + 30)); B.save(os.path.join(P["out"], "boards", "SHIP-SHRIKE-role.png")); info["SHRIKE"] = {"size": B.size}
# ================================================================ 信天翁 ALBATROSS
W = 2000; B = Image.new("RGB", (W, 2000), C.BG); d = ImageDraw.Draw(B); A = SP.SHIPS["ALBATROSS"]
ad, ast = M.albatross("deployed"), M.albatross("stowed"); ed, es = ship_ext(ad), ship_ext(ast)
y0 = header(d, "信天翁 X-05（暂名）· 远程勘探：传感 / 观测功能概念布局（设计预览，非 Unreal 实机）",
            "ArtRequests 船型表：%s；可先准备：%s。比例研究体：长 %.1f m，收拢宽 %.1f m，展开宽 %.1f m，高 %.1f m（比例假设）。本包不写任何探测距离。" % (A["artRequests"]["priority"], A["artRequests"]["prepareNow"], ed[1], es[0], ed[0], ed[2]), W)
s = 18.0
fq1, x1, y1, w1, h1 = panel(B, d, (40, y0), ad, Q, 26.0, "ALBATROSS", "展开（勘测态）· 3/4 视图 · 1 m = 26 px")
fq2, x2, y2, w2, h2 = panel(B, d, (x1 + w1 + 60, y0), ast, Q, 26.0, "ALBATROSS", "收拢（进港 / 着陆态）· 3/4 视图 · 1 m = 26 px", alt="qs")
yr = max(y1 + h1, y2 + h2) + 30
frt, xt, yt, wt, ht = panel(B, d, (40, yr), ad, "top", s, "ALBATROSS", "俯视（船头向右，左舷在上）：展开态 + 收放扫掠区 + 收拢位置")
sweep = Image.new("L", B.size, 0); sd = ImageDraw.Draw(sweep); polys = []
for f in np.linspace(0, 1, 41):
    for sgn in (1, -1):
        poly = [(sgn * x, y) for x, y in M.array_poly(f)]; polys.append(poly); sd.polygon([to_px("top", frt, s, xt, yt, (x, y, 3.5)) for x, y in poly], fill=255)
edge = Image.fromarray((np.asarray(sweep) > 0) & ~(np.asarray(sweep.filter(ImageFilter.MinFilter(3))) > 0))
tint = Image.new("RGB", B.size, ZC["array"]); B.paste(Image.blend(B, tint, .30), (0, 0), sweep); d = ImageDraw.Draw(B)
B.paste(Image.new("RGB", B.size, (150, 110, 20)), (0, 0), edge.convert("L"))
for sgn in (1, -1): C.dashed_poly(d, [to_px("top", frt, s, xt, yt, (sgn * x, y, 3.5)) for x, y in M.array_poly(1.0)], (120, 80, 10), 2)
for c in A["callouts"]:                                                          # redraw badges over the sweep tint
    if "top" in c["at"]: px, py = C.proj("top", frt, s, c["at"]["top"]); C.badge(d, (xt + px, yt + py), c["n"], F(14), fill=zcol(c["tag"]))
def seg_dist(p, a, b):
    ax, ay = a; bx, by = b; px_, py_ = p; dx, dy = bx - ax, by - ay; t = max(0, min(1, ((px_ - ax) * dx + (py_ - ay) * dy) / ((dx * dx + dy * dy) or 1)))
    return math.hypot(px_ - ax - t * dx, py_ - ay - t * dy)
edges = [(poly[i], poly[(i + 1) % 4]) for poly in polys for i in range(4)]
spine_clear = min(abs(x) for poly in polys for x, _ in poly) - 0.3
dish_clear = min(seg_dist((0, 5.0), a, b) for a, b in edges) - 1.5
dome_clear = min(seg_dist((0, 10.6), a, b) for a, b in edges) - 1.3
info["ALBATROSS"] = {"sweepClearanceTopViewM": {"sensorSpine": round(spine_clear, 2), "dish": round(dish_clear, 2), "observationDome": round(dome_clear, 2)},
                     "stowAngleDeg": round(math.degrees(M.array_stow_angle()), 1), "arrayZ": M.ARRAY_Z}
xs_ = xt + wt + 50
frs, xs, ys, ws, hs = panel(B, d, (xs_, yr), ast, "side", s, "ALBATROSS", "侧视（收拢态）：采样臂扫掠与探测器发射方向（示意）")
sa = A["sampleArm"]; pv = sa["pivot"]
arc = [to_px("side", frs, s, xs, ys, (0, pv[1] + sa["length"] * math.cos(math.radians(t)), pv[2] + sa["length"] * math.sin(math.radians(t)))) for t in np.linspace(sa["fromDeg"], sa["toDeg"], 40)]
for a, b in zip(arc, arc[1:]): C.dashed(d, a, b, ZC["sample"], 2, dash=6, gap=5)
pp = to_px("side", frs, s, xs, ys, pv)
for t in (sa["fromDeg"], sa["toDeg"]): C.dashed(d, pp, to_px("side", frs, s, xs, ys, (0, pv[1] + sa["length"] * math.cos(math.radians(t)), pv[2] + sa["length"] * math.sin(math.radians(t)))), ZC["sample"], 2, dash=6, gap=5)
arrow(d, [to_px("side", frs, s, xs, ys, (0, 12.6, -0.25)), to_px("side", frs, s, xs, ys, (0, 15.6, -0.25))], ZC["probe"], 3)
sy = max(ys + hs, int(max(p[1] for p in arc))) + 16
sy = C.para(d, (xs, sy), "绿色虚线：" + sa["label"] + "。紫色箭头：探测器发射方向（示意）。", F(15), W - xs - 40, fill=C.SUB, gap=4) + 18
d.text((xs, sy), "编号", font=F(19), fill=C.INK); sy = legend(d, xs, sy + 34, "ALBATROSS", W - xs - 40)
sy = C.para(d, (xs, sy + 6), "黄色区域 = 传感阵从展开到收拢的后掠扫掠区（每侧绕后根铰点转 %.1f°）；深色虚线 = 收拢后平躺在船背上的位置。" % abs(info["ALBATROSS"]["stowAngleDeg"]), F(15), W - xs - 40, fill=C.SUB, gap=4)
yl = max(yt + ht, sy) + 40
d.text((40, yl), "职责怎么读出来", font=F(19), fill=C.INK)
yb = bullets(d, 40, yl + 34, A["identity"] + [
    "扫掠区在俯视上与背部传感脊、碟形天线、观测穹都不重叠，最小间距 %.2f / %.2f / %.2f m（比例模型数字，不是机构数据）；收拢后传感阵位于 %.2f–%.2f m 高，在船顶（约 3.3 m）之上。" % (spine_clear, dish_clear, dome_clear, M.ARRAY_Z[0], M.ARRAY_Z[1]),
    "可辨度：收拢态同比例最近邻是雪鸮，俯视差异 %.3f（基线 %.3f）；展开态俯视差异 %.3f。第一版（30.4 m、侧舷收放、收拢宽 12.3 m）收拢态和雪鸮太像，已改，见 README。" % (rd_near("ALB_S", "top", "same")["value"], rd_near("ALB_S", "top", "same")["baseline"], rd_near("ALB_D", "top", "same")["value"])], W - 80)
yb = C.para(d, (40, yb + 8), "待 Codex 冻结", F(19), 600) + 4; yb = bullets(d, 40, yb, A["pending"], W - 80)
yb = C.para(d, (40, yb + 8), "不做", F(19), 600) + 4; yb = bullets(d, 40, yb, A["notToDo"] + ["门槛（ArtRequests）：" + A["artRequests"]["gate"]], W - 80)
B = B.crop((0, 0, W, yb + 30)); B.save(os.path.join(P["out"], "boards", "SHIP-ALBATROSS-role.png")); info["ALBATROSS"]["size"] = B.size
# ================================================================ 鹳 STORK + 白鹭 EGRET (far reserve, medium)
W = 2000; B = Image.new("RGB", (W, 2600), C.BG); d = ImageDraw.Draw(B); ST, EG = SP.SHIPS["STORK"], SP.SHIPS["EGRET"]
sk, eg = M.stork(), M.egret(); esk, eeg = ship_ext(sk), ship_ext(eg)
y0 = header(d, "鹳 M-12 / 白鹭 M-14（暂名）· 中型远期储备：职责剪影与工具模块 / 分区提案（设计预览，非 Unreal 实机）",
            "两型都是 ArtRequests 的“远期储备”：只留职责剪影、工具模块提案与客货 / 乘员分区提案，作业 / 客运玩法成立前不拆资源单、不做模型。中型船族的共同骨架以 7B 首艘鹈鹕为准（本包不做鹈鹕）。同一比例 1 m = 9 px。", W)
s = 9.0
d.text((40, y0), "鹳 M-12 · 工程（长 %.1f · 宽 %.1f · 高 %.1f m，比例假设）" % (esk[1], esk[0], esk[2]), font=F(21), fill=C.INK); y0 += 36
frs, xs, ys, ws, hs = panel(B, d, (40, y0), sk, "side", s, "STORK", "侧视（船头向右）")
frt, xt, yt, wt, ht = panel(B, d, (40, ys + hs + 24), sk, "top", s, "STORK", "俯视（左舷在上）")
K = M.k01(P["k01_npz"], P["k01_json"]) + np.array(ST["ghost"]["offset"])
for v, fr, ox, oy in (("side", frs, xs, ys), ("top", frt, xt, yt)):
    _, cov, _, _ = render(K, view(v), s, frame=fr); er = np.asarray(Image.fromarray(cov.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(3))) > 0
    yy, xx = np.nonzero(cov & ~er); keep = ((xx + yy) // 5) % 2 == 0
    for px_, py_ in zip(xx[keep], yy[keep]): B.putpixel((int(ox + px_), int(oy + py_)), C.WARN)
d = ImageDraw.Draw(B)
for v, fr, ox, oy in (("side", frs, xs, ys), ("top", frt, xt, yt)):
    for c in ST["callouts"]:
        if v in c["at"]: px, py = C.proj(v, fr, s, c["at"][v]); C.badge(d, (ox + px, oy + py), c["n"], F(14), fill=zcol(c["tag"]))
gy = yt + ht + 10; C.scalebar(d, 40, gy + 12, s, F(14), 10)
gy = C.para(d, (40, gy + 28), "红色虚线 = " + ST["ghost"]["label"] + "。", F(15), wt + 20, fill=C.SUB, gap=4)
gy = legend(d, 40, gy + 8, "STORK", wt + 20)
tx = 40 + max(ws, wt) + 60; tw = W - tx - 40; cols = [("模块", .17), ("依赖的玩法对象", .29), ("需要 Codex 的接口", .30), ("不做", .24)]
d.text((tx, y0), "工具模块提案（只列有玩法对象的模块）", font=F(19), fill=C.INK); ty = y0 + 36
cx_ = [tx]; [cx_.append(cx_[-1] + int(tw * f)) for _, f in cols]
for (h_, _), x_ in zip(cols, cx_): d.text((x_, ty), h_, font=F(15), fill=C.SUB)
ty += 26; d.line([(tx, ty - 4), (tx + tw, ty - 4)], fill=C.RULE)
for m in ST["modules"]:
    yy_ = []
    for (key, _), x_, w_ in zip([("module", 0), ("gameplayObject", 0), ("codexInterface", 0), ("notToDo", 0)], cx_, [int(tw * f) - 14 for _, f in cols]):
        yy_.append(C.para(d, (x_, ty), m[key], F(15), w_, gap=3))
    ty = max(yy_) + 10; d.line([(tx, ty - 5), (tx + tw, ty - 5)], fill=C.RULE)
ty = bullets(d, tx, ty + 6, ST["identity"] + ["门槛（ArtRequests）：" + ST["artRequests"]["gate"]] + ST["pending"], tw)
ys2 = max(gy, ty) + 40; d.line([(40, ys2 - 16), (W - 40, ys2 - 16)], fill=C.RULE, width=2)
d.text((40, ys2), "白鹭 M-14 · 客运 / 医疗（长 %.1f · 宽 %.1f · 高 %.1f m，比例假设）" % (eeg[1], eeg[0], eeg[2]), font=F(21), fill=C.INK); ys2 += 36
fes, xe, ye, we, he = panel(B, d, (40, ys2), eg, "side", s, "EGRET", "侧视")
fet, xe2, ye2, we2, he2 = panel(B, d, (40, ye + he + 24), eg, "top", s, "EGRET", "俯视（左舷在上）")
ey = legend(d, 40, ye2 + he2 + 20, "EGRET", we2 + 20)
# zoning plan
ps = 17.0; px0 = 40 + max(we, we2) + 60; py0 = ys2
d.text((px0, py0), "单层分区与流线提案（俯视示意，左舷在上，1 m = 17 px）", font=F(18), fill=C.INK); py0 += 32
Tg, tg = M.soup(eg); _, cov, frp = C.shaded(Tg, tg, {t: (228, 228, 224) for t in ZC}, "top", ps)
plan = Image.fromarray(np.where(cov[..., None], np.array([226, 226, 222], np.uint8), np.array(C.BG, np.uint8)).astype(np.uint8))
B.paste(plan, (px0, py0)); d = ImageDraw.Draw(B)
er = np.asarray(Image.fromarray(cov.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(3))) > 0
for yy, xx in zip(*np.nonzero(cov & ~er)): B.putpixel((int(px0 + xx), int(py0 + yy)), (120, 124, 130))
WHO = {"乘客": (70, 140, 220), "船员": (130, 134, 140), "医疗": (50, 165, 105), "乘客（紧急）": (70, 140, 220)}
ov = Image.new("RGBA", B.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
for z in EG["plan"]["zones"]:
    a = to_px("top", frp, ps, px0, py0, (z["x"][0], z["y"][0], 0)); b = to_px("top", frp, ps, px0, py0, (z["x"][1], z["y"][1], 0))
    od.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], fill=WHO[z["who"]] + (70,), outline=WHO[z["who"]] + (255,), width=2)
B = Image.alpha_composite(B.convert("RGBA"), ov).convert("RGB"); d = ImageDraw.Draw(B)
for fl in EG["plan"]["flows"]:
    pts = [to_px("top", frp, ps, px0, py0, (x, y, 0)) for x, y in fl["path"]]; arrow(d, pts, tuple(int(c * .75) for c in WHO[fl["who"]]), 3, dashed=fl["style"] == "dashed")
for z in EG["plan"]["zones"]:
    cxy = to_px("top", frp, ps, px0, py0, tuple(z["badge"]) + (0,)); C.badge(d, cxy, z["n"], F(13), fill=WHO[z["who"]], r=11)
for dr in EG["plan"]["doors"]:
    c_ = to_px("top", frp, ps, px0, py0, (dr["x"], dr["y"], 0)); d.rectangle([c_[0] - 9, c_[1] - 5, c_[0] + 9, c_[1] + 5], fill=(40, 44, 50))
pl_h = plan.height; ly = py0 + pl_h + 18
col_w = (W - px0 - 40) // 2
ly1 = ly
for z in EG["plan"]["zones"]:
    C.badge(d, (px0 + 11, ly1 + 11), z["n"], F(13), fill=WHO[z["who"]], r=11); ly1 = C.para(d, (px0 + 30, ly1 + 1), "%s（%s）" % (z["label"], z["who"]), F(15), col_w - 40, gap=3) + 5
lx2 = px0 + col_w; ly2 = ly
for who, sty, txt in (("乘客", "solid", "乘客：左舷乘客气闸 → 登船厅 → 乘客区"), ("乘客（紧急）", "dashed", "乘客紧急：乘客区 → 安全集合点 → 左舷救生艇"),
                      ("船员", "dashed", "船员：驾驶台 → 颈部 → 右舷船员通道 → 设备 / 推进，不穿过乘客区"), ("医疗", "solid", "医疗：左舷后担架气闸 → 医疗舱，不穿过乘客区")):
    arrow(d, [(lx2, ly2 + 10), (lx2 + 40, ly2 + 10)], tuple(int(c * .75) for c in WHO[who]), 3, dashed=sty == "dashed"); ly2 = C.para(d, (lx2 + 52, ly2), txt, F(15), col_w - 60, gap=3) + 8
d.rectangle([lx2 + 11, ly2 + 5, lx2 + 29, ly2 + 15], fill=(40, 44, 50)); ly2 = C.para(d, (lx2 + 52, ly2), "黑块 = 气闸（乘客 / 担架 / 船员分开）", F(15), col_w - 60, gap=3) + 8
yb = max(ey, ly1, ly2) + 24
yb = bullets(d, 40, yb, EG["identity"] + ["分区原则：乘客、船员、医疗三条动线分开入口；安全空间（集合点 + 救生艇）紧贴乘客区；乘客区只做最小座椅 / 铺位候选。",
                                          "门槛（ArtRequests）：" + EG["artRequests"]["gate"]] + ["待定：" + t for t in EG["pending"]] +
             ["白鹭不做：" + "；".join(EG["notToDo"]), "鹳不做：" + "；".join(ST["notToDo"])], W - 80)
B = B.crop((0, 0, W, yb + 30)); B.save(os.path.join(P["out"], "boards", "SHIP-STORK-EGRET-proposals.png")); info["STORK_EGRET"] = {"size": B.size}
json.dump(info, open(os.path.join(P["out"], "data", "role-boards-info.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=list)
print("ROLE_BOARDS_OK", json.dumps(info, ensure_ascii=False, default=list))
