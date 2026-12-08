# ART-FUT-TRANSIT-01 r3 (Claude): the necessary side / top / bottom / section views, a local form sketch of the two kept candidates, a
# visibility matrix (how much of each candidate the usual external views show - the "same visual function" test) and the comparison
# boards. CPU (numpy + PIL), read-only geometry dump. Visibility: orthographic painter's-algorithm render of hull (E) + 01b reference exterior
# (landing-gear legs left out: in flight they are stowed) + ONE candidate at a time; an estimate, not a GPU frame. All candidates are concept
# outlines - nothing here is a model, an envelope or a mount point.
# Usage: python transit_r3_boards.py <k01_tris.npz> <k01.json> <clearance-r3.json> <gp007-spec.json> <out dir> <font ttf>
import sys, os, json, math, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont
NPZ, JS, CJ, G7, OUT, FONT = sys.argv[1:7]; F = lambda s: ImageFont.truetype(FONT, s); os.makedirs(OUT, exist_ok=True)
T = np.load(NPZ)["tris"].astype(np.float64); OB = json.load(open(JS, encoding="utf-8"))["objects"]; CL = json.load(open(CJ, encoding="utf-8")); TBD = CL["tbd"]
T7 = json.load(open(G7, encoding="utf-8"))["k01Turret"]
def pick(pred):
    sel, k = [], 0
    for o in OB:
        if pred(o): sel.append(np.arange(k, k + o["triangles"]))
        k += o["triangles"]
    return T[np.concatenate(sel)] if sel else np.zeros((0, 3, 3))
EXP = ("02 Exterior P2 - export", "05 Drives P4a - export")
E = pick(lambda o: o["collections"][0] in EXP); R01b = pick(lambda o: o["collections"][0].startswith("01b") and "LandingMechanisms/Node_" not in o["name"])
GEAR = pick(lambda o: "LandingMechanisms/Node_" in o["name"]); MECH = pick(lambda o: o["collections"][0].startswith("01 Reference") and ("BoardingCassette" in o["name"] or "CargoLift" in o["name"]))
CAND = CL["candidates"]; RTmin, RTmax = CL["runtimeReference"]["surfaceHullCm"]["min"][2] / 100, CL["runtimeReference"]["surfaceHullCm"]["max"][2] / 100; FLOOR = CL["runtimeReference"]["padFloorRuleM"]
lo, hi = np.array(CL["exportAabbM"]["min"]), np.array(CL["exportAabbM"]["max"]); GZ = min(CL["runtimeReference"]["gearLowestZM"].values()); RB = CL["referenceBoxesM"]
COL = {"notRecommendedHistory": (190, 70, 60), "notRecommended": (150, 150, 150), "fallbackFlat": (170, 140, 60), "conditional": (220, 140, 30), "recommended": (40, 150, 90)}
STZ = {"notRecommendedHistory": "不推荐（历史保留）", "notRecommended": "不推荐", "fallbackFlat": "包络内退路（偏扁）", "conditional": "有条件候选", "recommended": "推荐候选"}
SHORT = {k: k.split(" ")[0] for k in CAND}
def wrap(t, maxw, fs=11):                                                                        # by pixel width; Latin words / numbers stay whole
    out, cur = [], ""
    for tok in re.findall(r"[A-Za-z0-9_.+\-/%()]+|\s+|.", t):
        if F(fs).getlength(cur + tok) > maxw and cur.strip(): out.append(cur.rstrip()); cur = tok.lstrip()
        else: cur += tok
    return out + [cur] if cur else out
def boxtris(b):
    x0, x1 = b["x"]; y0, y1 = b["y"]; z0, z1 = b["z"]; V = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])
    F_ = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]; return V[np.array(F_)]
# ---------------------------------------------------------------- visibility
VIEWS = {"后上方追尾（仰 20°）": (0, -1, math.tan(math.radians(20))), "斜前上方（外部视角）": (.55, .45, .70), "正侧（仰 10°）": (1, 0, math.tan(math.radians(10))), "正后（仰 5°）": (0, -1, math.tan(math.radians(5)))}
def basis(cd):
    c = np.array(cd, float); c /= np.linalg.norm(c); f = -c; r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); return f, r, u
def render(groups, cd, W=440, H=248, scale=None, ctr=None):
    f, r, u = basis(cd); allp = np.concatenate([g.reshape(-1, 3) for g, _ in groups if len(g)]); sx, sy = allp @ r, allp @ u
    if scale is None: ctr = ((sx.min() + sx.max()) / 2, (sy.min() + sy.max()) / 2); scale = .9 * min(W / (sx.max() - sx.min()), H / (sy.max() - sy.min()))
    A = np.concatenate([g for g, _ in groups if len(g)]); I = np.concatenate([np.full(len(g), i) for g, i in groups if len(g)]); order = np.argsort(-(A.mean(1) @ f))
    im = Image.new("I", (W, H), 0); d = ImageDraw.Draw(im); X = W / 2 + (A @ r - ctr[0]) * scale; Y = H / 2 - (A @ u - ctr[1]) * scale
    for k in order: d.polygon([(X[k, 0], Y[k, 0]), (X[k, 1], Y[k, 1]), (X[k, 2], Y[k, 2])], fill=int(I[k]))
    return np.asarray(im), scale, ctr
SHIP = np.concatenate([E, R01b]); VIS = {}; THUMB = {}
for vn, cd in VIEWS.items():
    base, sc_, ct = render([(SHIP, 1)], cd); shipPx = int((base == 1).sum())
    for cn, c in CAND.items():
        bt = boxtris(c["boxM"]); alone, _, _ = render([(bt, 2)], cd, scale=sc_, ctr=ct); full, _, _ = render([(SHIP, 1), (bt, 2)], cd, scale=sc_, ctr=ct)
        tot, vis = int((alone == 2).sum()), int((full == 2).sum()); VIS.setdefault(cn, {})[vn] = {"visiblePx": vis, "drawnAlonePx": tot, "visibleFraction": round(vis / tot, 3) if tot else 0, "shareOfShipPx": round(vis / max(shipPx, 1), 4)}
        rgb = np.full(full.shape + (3,), 246, np.uint8); rgb[full == 1] = (88, 94, 102); rgb[full == 2] = COL[c["status"]]; THUMB[(cn, vn)] = Image.fromarray(rgb)
# ---------------------------------------------------------------- drawing helpers
def ortho(groups, axes, W, H, flipx=False, pad=30, lims=None):
    a, b = axes; s = min((W - 2 * pad) / (lims[1] - lims[0]), (H - 2 * pad) / (lims[3] - lims[2]))
    U = lambda v: pad + ((-v if flipx else v) - (-lims[1] if flipx else lims[0])) * s; V = lambda v: H - pad - (v - lims[2]) * s
    im = Image.new("RGB", (W, H), (246, 246, 242)); d = ImageDraw.Draw(im)
    for g, col in groups:
        for t in g: d.polygon([(U(p[a]), V(p[b])) for p in t], fill=col)
    return im, d, U, V, s
def dash(d, p0, p1, col, n=8, w=2):
    (x0, y0), (x1, y1) = p0, p1; L = max(abs(x1 - x0), abs(y1 - y0)); k = max(int(L // n), 1)
    for i in range(0, k, 2): t0, t1 = i / k, min((i + 1) / k, 1); d.line((x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1), fill=col, width=w)
def rect(d, U, V, b, a1, a2, col, w=3, cross=False, dashed=False):
    x0, x1, y0, y1 = U(b[a1][0]), U(b[a1][1]), V(b[a2][1]), V(b[a2][0]); L, R_ = min(x0, x1), max(x0, x1)
    if dashed:
        for p, q in (((L, y0), (R_, y0)), ((R_, y0), (R_, y1)), ((R_, y1), (L, y1)), ((L, y1), (L, y0))): dash(d, p, q, col, 6, 2)
    else: d.rectangle((L, y0, R_, y1), outline=col, width=w)
    if cross: d.line((L, y0, R_, y1), fill=col, width=2); d.line((L, y1, R_, y0), fill=col, width=2)
def title(d, t, y=8): d.text((12, y), t, font=F(15), fill=(20, 30, 34))
LG = (200, 205, 210); TAN = (214, 200, 168); MC = (190, 210, 228); DG = (88, 94, 102)
# ---------------------------------------------------------------- side
im, d, U, V, _ = ortho([(R01b, LG), (MECH, MC), (GEAR, TAN), (E, DG)], (1, 2), 1760, 660, lims=(-14.2, 11.2, -2.0, 4.9))
for z, col, lab, dy in ((hi[2], (200, 60, 40), "导出外壳最高 %.3f" % hi[2], 2), (RTmax, (150, 60, 160), "日志运行时整船最高 %.3f（天线 n01894）" % RTmax, -16), (lo[2], (200, 60, 40), "导出外壳最低 %.3f" % lo[2], -16),
                        (GZ, (150, 110, 20), "起落架最低点 %.3f（静态参考姿态）" % GZ, -16), (FLOOR, (40, 120, 200), "坪面规则推算 %.3f（%s）" % (FLOOR, TBD), 2)):
    dash(d, (U(-14.2), V(z)), (U(11.2), V(z)), col); d.text((U(5.4), V(z) + dy), lab, font=F(12), fill=col)
dash(d, (U(lo[1]), V(-2.0)), (U(lo[1]), V(4.9)), (200, 60, 40)); d.text((U(lo[1]) + 4, V(4.9) + 2), "全船最尾 y %.2f" % lo[1], font=F(12), fill=(200, 60, 40))
for cn, c in CAND.items():
    rect(d, U, V, c["boxM"], "y", "z", COL[c["status"]], cross=c["status"] == "notRecommendedHistory", dashed=c["status"] in ("notRecommended", "fallbackFlat"))
cy = RB["cockpit (01 CabinDetail/CockpitMesh)"]; d.text((U(cy["y"][0]), V(cy["z"][1]) - 16), "座舱（参考）", font=F(12), fill=(170, 210, 255))   # light: it sits on the dark hull
lab = {"JC-A1": (-6.9, 4.72), "JC-A2": (-9.3, 4.47), "JC-A2f": (-9.3, 4.20), "JC-C1": (-13.9, 1.48), "JC-C2": (-12.4, 2.18), "JC-B": (-3.0, -1.95)}
for cn, c in CAND.items(): yy, zz = lab[SHORT[cn]]; d.text((U(yy), V(zz) - 6), SHORT[cn], font=F(12), fill=COL[c["status"]])
title(d, "TRANSIT-01 r3 · 侧视（机头向右）· 深灰 = 导出外壳；浅灰 = 01b 参考外壳；浅蓝 = 01 登船梯 / 货梯（着陆态）；土黄 = 起落架（静态参考姿态）· 实线 = 推荐 / 有条件候选，虚线 = 不推荐 / 退路，叉 = 腹部（不推荐，历史保留）· 单位 m")
im.save(os.path.join(OUT, "TRANSIT-01-r3-side.png"))
# ---------------------------------------------------------------- top (from above, nose up; +x on the right)
im, d, U, V, s = ortho([(R01b, LG), (E, DG)], (0, 1), 960, 1180, lims=(-7.5, 7.5, -14.2, 11.2))
for k, col in (("aft radiator ribs", (240, 120, 60)), ("shoulder radiator S", (240, 120, 60)), ("shoulder radiator P", (240, 120, 60)), ("nozzle S", (230, 80, 60)), ("nozzle P", (230, 80, 60))): rect(d, U, V, RB[k], "x", "y", col, 2)
rect(d, U, V, RB["01b dorsal panel n01763 (purpose unknown)"], "x", "y", (120, 200, 230), dashed=True); d.text((U(3.1), V(-6.6)), "01b 背脊板 n01763（用途待Codex工程验证）", font=F(11), fill=(120, 200, 230))
for k, t in T7["candidates"].items():
    cx_, cy_ = U(0), V(t["yM"]); rr = T7["assumption"]["ringM"] / 2 * s; rb = T7["assumption"]["barrelM"] * s
    d.ellipse((cx_ - rr, cy_ - rr, cx_ + rr, cy_ + rr), outline=(160, 200, 255), width=2)
    for a in range(0, 360, 8): a0, a1 = math.radians(a), math.radians(a + 4); d.line((cx_ + rb * math.cos(a0), cy_ + rb * math.sin(a0), cx_ + rb * math.cos(a1), cy_ + rb * math.sin(a1)), fill=(160, 200, 255), width=1)
    d.text((cx_ + rb + 4, cy_ - 8), "GP-007 %s（候选，炮管 1.8 m）" % k.split(" ")[0], font=F(11), fill=(160, 200, 255))
for cn, c in CAND.items():
    if c["boxM"]["z"][1] > 1.0: rect(d, U, V, c["boxM"], "x", "y", COL[c["status"]], dashed=c["status"] in ("notRecommended", "fallbackFlat"))
d.text((U(.9), V(-4.95) - 2), "A2 / A2f", font=F(12), fill=COL["conditional"]); d.text((U(-1.1) - 2, V(-12.41) + 4), "C2", font=F(12), fill=COL["recommended"]); d.text((U(.95), V(-4.5) - 30), "A1（r1）", font=F(11), fill=(150, 150, 150))
cy = RB["cockpit (01 CabinDetail/CockpitMesh)"]; rect(d, U, V, cy, "x", "y", (40, 90, 150), 2); d.text((U(.7), V(cy["y"][1])), "座舱（参考）", font=F(12), fill=(40, 90, 150))
title(d, "TRANSIT-01 r3 · 俯视（机头向上，+x 在右）· 橙 = 散热肋 / 肩部散热器；红 = 喷口；蓝 = GP-007 炮塔候选与炮管可达圈 · 单位 m"); im.save(os.path.join(OUT, "TRANSIT-01-r3-top.png"))
# ---------------------------------------------------------------- bottom (history of the ventral candidate)
im, d, U, V, _ = ortho([(R01b, LG), (E, DG), (MECH, MC), (GEAR, TAN)], (0, 1), 900, 1100, flipx=True, lims=(-7.5, 7.5, -14.2, 11.2))
b_ = CAND["JC-B 腹部龙骨（r1）"]; rect(d, U, V, b_["boxM"], "x", "y", COL["notRecommendedHistory"], cross=True); d.text((U(-1.0), V(b_["boxM"]["y"][1]) - 18), "JC-B（不推荐，历史保留）", font=F(12), fill=COL["notRecommendedHistory"])
title(d, "TRANSIT-01 r3 · 底视（从下往上看，机头向上；+x 侧在左）· 土黄 = 起落架；浅蓝 = 登船梯 / 货梯 · 单位 m")
ref = b_["datums"]["vsLandingGround"]; d.text((12, 30), "JC-B 参考值：舱底 − 日志整船最低点 %+.3f m；舱底 − 坪面规则 %+.3f m；实际着陆净空：%s" % (ref["reference_podBottomMinusLoggedHullMin"], ref["reference_podBottomMinusPadFloorRule"], TBD), font=F(13), fill=COL["notRecommendedHistory"])
im.save(os.path.join(OUT, "TRANSIT-01-r3-bottom.png"))
# ---------------------------------------------------------------- sections
CUT = .013
def section(tris, axis, c):
    i = "xyz".index(axis); keep = [j for j in range(3) if j != i]; s_ = tris[:, :, i] - c; sg = np.sign(s_); cross = (sg.max(1) > 0) & (sg.min(1) < 0); segs = []
    for t, dd in zip(tris[cross], s_[cross]):
        pts = [t[a] + (t[b] - t[a]) * (dd[a] / (dd[a] - dd[b])) for a, b in ((0, 1), (1, 2), (2, 0)) if (dd[a] > 0) != (dd[b] > 0)]
        if len(pts) == 2: segs.append(((pts[0][keep[0]], pts[0][keep[1]]), (pts[1][keep[0]], pts[1][keep[1]])))
    return segs
SW, SH = 870, 520; board = Image.new("RGB", (2 * SW + 36, 2 * SH + 90), (246, 246, 242)); bd = ImageDraw.Draw(board)
title(bd, "TRANSIT-01 r3 · 必要剖面（深色 = 导出外壳，浅色 = 01b 参考外壳；剖切面偏 13 mm 以免正好落在顶点上）· 单位 m")
def panel(k, ttl, axis, c, lims, extra):
    im = Image.new("RGB", (SW, SH), (252, 252, 250)); d = ImageDraw.Draw(im); s_ = min((SW - 60) / (lims[1] - lims[0]), (SH - 70) / (lims[3] - lims[2])); U = lambda v: 30 + (v - lims[0]) * s_; V = lambda v: SH - 30 - (v - lims[2]) * s_
    for segs, col, w in ((section(R01b, axis, c), (170, 176, 182), 1), (section(E, axis, c), (60, 66, 74), 2)):
        for p, q in segs: d.line((U(p[0]), V(p[1]), U(q[0]), V(q[1])), fill=col, width=w)
    extra(d, U, V); d.rectangle((4, 4, 16 + d.textlength(ttl, font=F(14)), 28), fill=(252, 252, 250)); d.text((10, 8), ttl, font=F(14), fill=(20, 30, 34)); board.paste(im, (12 + (k % 2) * (SW + 12), 40 + (k // 2) * (SH + 12)))
A2 = CAND["JC-A2 低矮背脊整流罩"]; A2f = CAND["JC-A2f 背脊贴合（不超运行时整船高度）"]; C2 = CAND["JC-C2 尾部收纳（不加长）"]; C1b = CAND["JC-C1 尾部（r1）"]["boxM"]
def exB(d, U, V):
    for z, col, lab, dy in ((lo[2], (200, 60, 40), "导出最低 %.3f" % lo[2], -15), (GZ, (150, 110, 20), "起落架最低点 %.3f（静态）" % GZ, -15), (FLOOR, (40, 120, 200), "坪面规则推算 %.3f" % FLOOR, 2)):
        dash(d, (U(-6), V(z)), (U(6), V(z)), col); d.text((U(2.6), V(z) + dy), lab, font=F(12), fill=col)
    rect(d, U, V, b_["boxM"], "x", "z", COL["notRecommendedHistory"], cross=True); d.text((U(1.0), V(b_["boxM"]["z"][1]) - 16), "JC-B（不推荐，历史保留）", font=F(12), fill=COL["notRecommendedHistory"])
panel(0, "前剖 y = %.1f · 腹部：三种基准（实际着陆净空 %s）" % ((b_["boxM"]["y"][0] + b_["boxM"]["y"][1]) / 2, TBD), "y", (b_["boxM"]["y"][0] + b_["boxM"]["y"][1]) / 2 + CUT, (-6.5, 6.5, -2.0, 4.5), exB)
yA = (A2["boxM"]["y"][0] + A2["boxM"]["y"][1]) / 2
def exA(d, U, V):
    for z, col, lab in ((hi[2], (200, 60, 40), "导出最高 %.3f" % hi[2]), (RTmax, (150, 60, 160), "日志运行时最高 %.3f" % RTmax)): dash(d, (U(-6), V(z)), (U(6), V(z)), col); d.text((U(2.2), V(z) - 15), lab, font=F(12), fill=col)
    rect(d, U, V, A2["boxM"], "x", "z", COL["conditional"]); rect(d, U, V, A2f["boxM"], "x", "z", COL["fallbackFlat"], 2, dashed=True); d.text((U(.9), V(A2["boxM"]["z"][1]) - 2), "A2 高 0.45 m", font=F(12), fill=COL["conditional"])
panel(1, "前剖 y = %.1f · 背脊：A2（0.45 m）与 A2f（贴合）" % yA, "y", yA + CUT, (-6.5, 6.5, -1.5, 4.8), exA)
def exC(d, U, V):
    dash(d, (U(-6.6), V(lo[1])), (U(6.6), V(lo[1])), (200, 60, 40)); d.text((U(2.0), V(lo[1]) + 2), "全船最尾 y %.2f" % lo[1], font=F(12), fill=(200, 60, 40))
    rect(d, U, V, C2["boxM"], "x", "y", COL["recommended"]); d.text((U(-1.1), V(C2["boxM"]["y"][1]) - 16), "C2（不加长）", font=F(12), fill=COL["recommended"]); rect(d, U, V, C1b, "x", "y", COL["notRecommended"], 2, dashed=True)
    for k in ("nozzle S", "nozzle P"): rect(d, U, V, RB[k], "x", "y", (230, 80, 60), 2)
panel(2, "水平剖 z = 1.2 · 尾部：C2 在两台主推进之间（红 = 喷口；灰虚线 = r1 的 C1）", "z", 1.2 + CUT, (-7.0, 7.0, -14.0, -7.0), exC)
def exC2(d, U, V):
    dash(d, (U(lo[1]), V(-1.2)), (U(lo[1]), V(4.2)), (200, 60, 40)); rect(d, U, V, C2["boxM"], "y", "z", COL["recommended"]); rect(d, U, V, C1b, "y", "z", COL["notRecommended"], 2, dashed=True)
    emb = C1b["y"][1] - (C2["boxM"]["y"][1] + .02); d.text((U(C2["boxM"]["y"][0]), V(C2["boxM"]["z"][1]) - 16), "C2", font=F(12), fill=COL["recommended"])
    d.text((U(C1b["y"][0]), V(.25)), "C1（伸进外壳 %.2f m）" % emb, font=F(12), fill=(120, 120, 120))       # (first draw reused r2's 2.18 m - that is how far C1 sticks out behind the aft face)
panel(3, "纵剖 x = 0 · 尾部（机头向右）", "x", CUT, (-14.0, -7.0, -1.2, 4.3), exC2)
board.save(os.path.join(OUT, "TRANSIT-01-r3-sections.png"))
# ---------------------------------------------------------------- local form sketch of A2 / C2 (r1 pod form language, concept only)
im = Image.new("RGB", (1500, 560), (246, 246, 242)); d = ImageDraw.Draw(im); GREY, RING, FIN = (70, 76, 84), (112, 118, 126), (92, 98, 106)
title(d, "TRANSIT-01 r3 · 局部外形示意（沿用 r1 的发射环 / 散热鳍语言，只示意比例；外形、尺寸、挂点均为候选，不是模型）")
LA2 = A2["boxM"]["y"][1] - A2["boxM"]["y"][0]
def sk_a2(x0, y0, s):                                                                            # A2 side: low fairing on the spine, three flush ring bands
    L_, H_ = LA2 * s, .45 * s; d.line((x0 - 20, y0 + 2, x0 + L_ + 20, y0 + 2), fill=(150, 150, 150), width=2)
    d.polygon([(x0, y0), (x0 + .25 * s, y0 - H_), (x0 + L_ - .45 * s, y0 - H_), (x0 + L_, y0 - .15 * s), (x0 + L_, y0)], fill=GREY)
    for k in (LA2 - 1.2, LA2 - .85, LA2 - .5): d.rectangle((x0 + k * s - 4, y0 - H_ - 3, x0 + k * s + 4, y0), fill=RING)
    for k in (.45, .65, .85): d.line((x0 + k * s, y0 - H_, x0 + k * s, y0 - 2), fill=FIN, width=3)
    d.text((x0, y0 + 10), "A2 侧视（机头向右）：长 %.2f m × 高 0.45 m 低矮整流罩；前段三道发射环，后段散热鳍；尾端离尾部散热器 %.2f m" % (LA2, A2["impacts"]["heatRejection"]["gapToAftRadiatorRibsM"]), font=F(12), fill=(30, 40, 44))
def sk_c2(x0, y0, s):                                                                            # C2 rear view: aft-facing emitter between the nozzles
    W_, H_ = 2.2 * s, 1.8 * s; d.rectangle((x0 - W_ / 2, y0 - H_, x0 + W_ / 2, y0), fill=GREY); d.ellipse((x0 - .65 * s, y0 - H_ / 2 - .65 * s, x0 + .65 * s, y0 - H_ / 2 + .65 * s), outline=RING, width=6)
    d.ellipse((x0 - .4 * s, y0 - H_ / 2 - .4 * s, x0 + .4 * s, y0 - H_ / 2 + .4 * s), outline=RING, width=4)
    for sx in (-1, 1): cx_ = x0 + sx * 4.7 * s; d.ellipse((cx_ - 1.16 * s, y0 - .3 * s - 1.16 * s - .58 * s, cx_ + 1.16 * s, y0 - .3 * s + 1.16 * s - .58 * s), outline=(200, 90, 70), width=3)
    d.text((x0 - 4.7 * s - 60, y0 + 10), "C2 后视：2.2 × 1.8 m 尾板，朝后的同心发射环；两侧红圈 = 主推进喷口（参考位置）；进深 0.94 m，不加长", font=F(12), fill=(30, 40, 44))
sk_a2(60, 300, 150); sk_c2(1110, 340, 42)
d.text((12, 470), "· 外壳不发光、不带状态灯：状态仍只在 HUD / NAV 图标显示（MAIN-183 契约不变，阶段 6 运行时键仍为 null）", font=F(13), fill=(30, 40, 44))
d.text((12, 494), "· 不加碎装饰；与 K-01 的工业语言一致：平板、倒角、散热鳍、检修口；材质 / 特效本轮不做", font=F(13), fill=(30, 40, 44))
im.save(os.path.join(OUT, "TRANSIT-01-r3-local-form.png"))
# ---------------------------------------------------------------- visibility matrix
names = list(CAND); tw, th = 300, 169; im = Image.new("RGB", (240 + len(VIEWS) * (tw + 10), 70 + len(names) * (th + 34)), (246, 246, 242)); d = ImageDraw.Draw(im)
title(d, "TRANSIT-01 r3 · 可见度（正交、画家算法的 CPU 估算；飞行中起落架收起，不画）：露出 = 候选露出部分 / 候选单独画出的面积；占船 = 露出面积 / 船体面积")
for j, vn in enumerate(VIEWS): d.text((240 + j * (tw + 10), 40), vn, font=F(13), fill=(20, 30, 34))
for i, cn in enumerate(names):
    y = 66 + i * (th + 34); d.text((12, y + 40), cn, font=F(12), fill=COL[CAND[cn]["status"]]); d.text((12, y + 60), STZ[CAND[cn]["status"]], font=F(12), fill=COL[CAND[cn]["status"]])
    for j, vn in enumerate(VIEWS):
        im.paste(THUMB[(cn, vn)].resize((tw, th), Image.NEAREST), (240 + j * (tw + 10), y)); v = VIS[cn][vn]; d.text((240 + j * (tw + 10), y + th + 2), "露出 %d %% · 占船 %.1f %%" % (round(100 * v["visibleFraction"]), 100 * v["shareOfShipPx"]), font=F(12), fill=(30, 40, 44))
im.save(os.path.join(OUT, "TRANSIT-01-r3-visibility.png"))
# ---------------------------------------------------------------- comparison: datums + reasons
cols = [(12, "候选"), (250, "结论"), (400, "舱底 − 全船最低 m"), (540, "舱底 − 本处壳面 m"), (690, "相对着陆地面"), (830, "舱顶 − 日志最高 m"), (980, "总长 + m"), (1070, "穿入 外壳 / 并集"), (1200, "可见 追尾 / 斜前上"), (1350, "理由")]
rh = 128; im = Image.new("RGB", (1960, 90 + len(names) * rh + 60), (246, 246, 242)); d = ImageDraw.Draw(im)
title(d, "TRANSIT-01 r3 · 候选比较（静态测量，不代表机构全行程或着陆通过；位置 / 容量 / 功率 / 挂点 / 包络均不冻结）· 单位 m")
for x, t in cols: d.text((x, 44), t, font=F(12), fill=(20, 30, 34))
for i, cn in enumerate(names):
    c = CAND[cn]; y = 70 + i * rh; d.rectangle((8, y - 4, 1952, y + rh - 10), outline=(210, 210, 206)); col = COL[c["status"]]; dt = c["datums"]
    lb = dt["vsLocalHull"]["exportBottom"]; lt = dt["vsLocalHull"]["exportTop"]; above = c["boxM"]["z"][0] > 0
    af = dt["vsLocalHull"]["aftFaceExportY"]
    loc = ("%+.3f（壳底）" % (c["boxM"]["z"][0] - lb)) if not above else ("%+.3f（壳顶）" % (c["boxM"]["z"][0] - lt)) if lt is not None and (af is None or c["boxM"]["y"][1] > af) else ("尾面后 %+.3f" % dt["vsLocalHull"]["gapBehindAftFaceExportM"])
    vals = [cn, STZ[c["status"]], "%+.3f" % (c["boxM"]["z"][0] - lo[2]), loc, "待验证 *",
            "%+.3f" % c["vsRuntimeHull"]["aboveMaxZ"], "%.3f" % max(dt["vsExportAabb"]["behindMinY"], 0), "%d / %d" % (c["pointsInsideExportHull"], c["pointsInsideUnion"]),
            "%d %% / %d %%" % (round(100 * VIS[cn]["后上方追尾（仰 20°）"]["visibleFraction"]), round(100 * VIS[cn]["斜前上方（外部视角）"]["visibleFraction"]))]
    for (x, _), v in zip(cols, vals): d.text((x, y), v, font=F(12), fill=col if x < 400 else (30, 40, 44))
    lines = [ln for w_ in c["why"] for ln in ["· " + l if k == 0 else "  " + l for k, l in enumerate(wrap(w_, 590))]]
    for j, ln in enumerate(lines[:8]): d.text((1350, y + j * 14), ln, font=F(11), fill=(30, 40, 44))
d.text((12, 80 + len(names) * rh), "* 相对实际着陆地面的净空一律%s；参考值（舱底 − 日志整船最低点 / 坪面规则）见 measurements-r3.csv 与 clearance-r3.json。" % TBD, font=F(12), fill=(90, 98, 106))
d.text((12, 102 + len(names) * rh), "推荐：C2 作首选候选（不加长、不加高、与着陆无关）；A2 显示效果最好，但比日志运行时最高点高 0.28 m，净高待Codex工程验证后再定；A2f 是包络内退路但偏扁。腹部 JC-B 列为不推荐，保留原方案与理由。", font=F(13), fill=(20, 30, 34))
im.save(os.path.join(OUT, "TRANSIT-01-r3-compare.png"))
# ---------------------------------------------------------------- impacts
IMP = [("船体轮廓", lambda c: "+%.2f m 高 / +%.2f m 长" % (max(c["boxM"]["z"][1] - RTmax, 0), max(c["datums"]["vsExportAabb"]["behindMinY"], 0)) if c["boxM"]["z"][0] > 0 else "腹部下凸 %.2f m" % (c["datums"]["vsExportAabb"]["belowMinZ"])),
       ("驾驶视野", lambda c: "在座舱后 %.1f m，前向不挡（相机视场待验证）" % (RB["cockpit (01 CabinDetail/CockpitMesh)"]["y"][0] - c["boxM"]["y"][1])),
       ("发动机出口", lambda c: "离喷口 %.2f m%s" % (min(c["impacts"]["driveExits"]["gapToNozzleSM"], c["impacts"]["driveExits"]["gapToNozzlePM"]), "，与出口面平齐，尾流 / 热待验证" if c["boxM"]["y"][0] < -12.3 else "")),
       ("散热", lambda c: "离尾散热肋 %.2f m、肩散热器 %.2f m" % (c["impacts"]["heatRejection"]["gapToAftRadiatorRibsM"], c["impacts"]["heatRejection"]["gapToShoulderRadiatorsM"])),
       ("检修", lambda c: ("盖住背脊板 n01763（用途待验证）" if c["impacts"]["maintenance"]["coversDorsalPanel_n01763"] else "不盖已知面板") + "；舱底离坪面规则 %.2f m" % c["impacts"]["maintenance"]["podBottomAbovePadFloorRuleM"]),
       ("机构空间", lambda c: ("静态重叠：" + "、".join(c["impacts"]["mechanismSpace"]["staticOverlaps"])) if c["impacts"]["mechanismSpace"]["staticOverlaps"] else "静态无重叠；扫掠待验证")]
cw = 300; im = Image.new("RGB", (250 + len(IMP) * cw, 80 + len(names) * 52 + 50), (246, 246, 242)); d = ImageDraw.Draw(im)
title(d, "TRANSIT-01 r3 · 潜在影响对比（静态几何；“待验证” = %s）" % TBD)
for j, (k, _) in enumerate(IMP): d.text((250 + j * cw, 44), k, font=F(13), fill=(20, 30, 34))
for i, cn in enumerate(names):
    y = 70 + i * 52; c = CAND[cn]; d.rectangle((8, y - 4, 250 + len(IMP) * cw - 8, y + 44), outline=(210, 210, 206)); d.text((12, y), cn, font=F(12), fill=COL[c["status"]]); d.text((12, y + 18), STZ[c["status"]], font=F(11), fill=COL[c["status"]])
    for j, (_, fn) in enumerate(IMP):
        for k, ln in enumerate(wrap(fn(c), cw - 14)[:3]): d.text((250 + j * cw, y + k * 14), ln, font=F(11), fill=(30, 40, 44))
d.text((12, 80 + len(names) * 52), "炮塔：A1 离 GP-007 T2 枢轴 1.50 m（炮管 1.8 m，挡后向射界）；A2 / A2f 离 T2 1.95 m；C2 与两个炮塔候选无关。GP-007 炮塔本身也只是候选。", font=F(12), fill=(30, 40, 44))
im.save(os.path.join(OUT, "TRANSIT-01-r3-impacts.png"))
json.dump({"method": "orthographic painter's-algorithm render at 440 x 248, hull E + 01b reference exterior (gear legs omitted), one candidate at a time", "views": {k: list(v) for k, v in VIEWS.items()}, "visibility": VIS},
          open(os.path.join(OUT, "visibility-r3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("BOARDS_OK", json.dumps({k: {vn: v["visibleFraction"] for vn, v in VIS[k].items()} for k in VIS}, ensure_ascii=False))
