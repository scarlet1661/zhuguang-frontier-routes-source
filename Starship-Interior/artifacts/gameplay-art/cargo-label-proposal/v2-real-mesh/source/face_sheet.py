# Cargo-label PROPOSAL v2 (Claude): two drawing sheets for Codex's freeze, drawn from the REAL crate triangles (cases-dump.json) and the
# proposed frames (label-faces.json). Sheet 1: orthographic front views of the S1 / L4 aisle (+Y) and end (+X) faces with the label
# frame, icon cell, blank runtime-text area, face origin, u / v axes and clearances. Sheet 2: label-local zone layouts of P2 and P3.
# Nothing here is a label: no goods icons, no text, only zone outlines.
# Usage: python face_sheet.py <cases-dump.json> <label-faces.json> <real-crate-measure.json> <font dir> <out dir>
import json, sys, os, collections
import numpy as np
from PIL import Image, ImageDraw, ImageFont
D = json.load(open(sys.argv[1], encoding="utf-8"))["parts"]; S = json.load(open(sys.argv[2], encoding="utf-8")); M = json.load(open(sys.argv[3], encoding="utf-8"))
FONTS, OUT = sys.argv[4:6]; os.makedirs(OUT, exist_ok=True); SS = 2                                    # supersampling
def F(px, w="Regular"): return ImageFont.truetype(os.path.join(FONTS, "HarmonyOS_Sans_SC_%s.ttf" % w), int(px * SS))
BG, INK, SUB, FAINT = (12, 21, 25), (232, 239, 236), (169, 188, 186), (100, 119, 122)
ROLE_RGB = {"body_supplies": (82, 98, 107), "body_equipment": (62, 80, 90), "steel rim": (150, 156, 157), "dark label plate": (24, 36, 40),
            "amber tag": (146, 106, 57), "securing strap": (156, 121, 71)}
C_P = {"P2": (240, 180, 94), "P3": (214, 120, 220)}; C_ICON, C_TEXT, C_BAND, C_AX = (94, 211, 197), (236, 240, 238), (128, 136, 140), (255, 110, 90)
tris = collections.defaultdict(list)
def role(V, H):
    sx, sy, sz = V.max(0) - V.min(0)
    if sz < 4 and sx > 40 and sy > 40: return "steel rim"
    if (sz > H - 1 and min(sx, sy) < 4) or V[:, 2].min() > H - .5: return "securing strap"
    if sz < 6.5 and (sx > 15 or sy > 15): return "dark label plate"
    return "amber tag"
for cid, p in D.items():
    _, proto, part = p["sourcePath"].split("/"); V = np.array(p["verts"]) * 100.0 + np.array(p["origin"]); tris[proto].append((part, V, p["polys"]))
def heights(proto): return max(V[:, 2].max() for part, V, _ in tris[proto] if part == "Package00")
def draw_face(cv, d, x0, y0, s, proto, fname, title):
    f = S["prototypes"][proto][fname]; n, u = np.array(f["normal"]), np.array(f["uAxis"]); H = heights(proto)
    body = "body_equipment" if proto.startswith("equipment") else "body_supplies"
    meas = M["prototypes"][proto]; bmin, bmax = np.array(meas["bodyMin"]), np.array(meas["bodyMax"])
    half_w = max(abs(bmin @ np.abs(u)), abs(bmax @ np.abs(u))) + 2.0
    def P(uu, zz): return (x0 + (uu + half_w) * s * SS, y0 + (H + 2 - zz) * s * SS)
    polys = []
    for part, V, PL in tris[proto]:
        r = "body" if part == "Package00" else role(V, H); rgb = ROLE_RGB[body if r == "body" else r]
        for poly in PL:
            Q = V[poly]; N = np.cross(Q[1] - Q[0], Q[2] - Q[0]); L = np.linalg.norm(N)
            if L < 1e-9: continue
            shade = .55 + .45 * abs(N @ n) / L
            polys.append((float((Q @ n).mean()), [P(q @ u, q[2]) for q in Q], tuple(int(c * shade) for c in rgb)))
    for _, pts, c in sorted(polys, key=lambda r: r[0]): d.polygon(pts, fill=c)
    d.text((x0, y0 - 64 * SS), title, font=F(19, "Medium"), fill=INK, anchor="lm")
    d.text((x0, y0 - 38 * SS), "%s  ·  法线 n = %s  ·  u = %s  ·  v = +Z  ·  yaw %g°" % (fname, vec(n), vec(u), f["yaw_deg"]), font=F(13), fill=SUB, anchor="lm")
    fr = f["faceFlatRegion"]; a, b = P(fr["u_cm"][0], fr["z_cm"][1]), P(fr["u_cm"][1], fr["z_cm"][0]); dashed_rect(d, a, b, FAINT, 1)
    w, h = f["size_cm"]; zc = sum(f["labelZ_cm"]) / 2; key = f["kind"]
    def L(lu, lv): return P(lu, zc + lv)
    zones = S["layouts_labelLocal_cm"][key]
    bz = zones["colourBand"]; d.rectangle([L(bz["u"][0], bz["v"][1]), L(bz["u"][1], bz["v"][0])], fill=C_BAND)
    iz = zones["iconCell"]; d.rectangle([L(iz["u"][0], iz["v"][1]), L(iz["u"][1], iz["v"][0])], outline=C_ICON, width=2 * SS)
    tz = zones["textSafe"]; dashed_rect(d, L(tz["u"][0], tz["v"][1]), L(tz["u"][1], tz["v"][0]), C_TEXT, 2)
    d.rectangle([L(-w / 2, h / 2), L(w / 2, -h / 2)], outline=C_P[key], width=3 * SS)
    o = P(0, sum(fr["z_cm"]) / 2); d.line([(o[0] - 9 * SS, o[1]), (o[0] + 9 * SS, o[1])], fill=FAINT, width=SS); d.line([(o[0], o[1] - 9 * SS), (o[0], o[1] + 9 * SS)], fill=FAINT, width=SS)
    c = L(0, 0); ax = 12 * s * SS / 6.5
    arrow(d, c, (c[0] + ax, c[1]), C_AX); arrow(d, c, (c[0], c[1] - ax), C_AX)
    d.text((c[0] + ax + 4 * SS, c[1]), "u", font=F(13, "Medium"), fill=C_AX, anchor="lm"); d.text((c[0], c[1] - ax - 4 * SS), "v", font=F(13, "Medium"), fill=C_AX, anchor="mb")
    xr = P(half_w, 0)[0] + 18 * SS; yt = P(0, f["labelZ_cm"][1])[1]
    lines = [("%s %g × %g cm" % (key, w, h), C_P[key], "Medium"), ("中心 %s" % vec(f["labelCentre_cm"]), SUB, "Regular"),
             ("（箱面 %s + 1 mm）" % vec(f["labelCentreOnFace_cm"]), FAINT, "Regular"), ("z %.3f – %.3f" % tuple(f["labelZ_cm"]), SUB, "Regular"),
             ("离钢边 %.2f · 离其他件 %s" % (f["clearance_cm"]["toRims"], "%.3f" % f["clearance_cm"]["toOtherParts"] if f["clearance_cm"]["toOtherParts"] is not None else "—"), SUB, "Regular"),
             ("离平面区边 %.2f" % f["clearance_cm"]["toFlatRegionEdge"], SUB, "Regular"),
             ("文字区 %g × %g（文字平面 +2 mm）" % tuple(f["textSafe"]["size_cm"]), C_TEXT, "Regular")]
    for i, (t, col, wgt) in enumerate(lines): d.text((xr, yt + i * 21 * SS), t, font=F(13, wgt), fill=col, anchor="lm")
    yb = P(0, -1)[1] + 14 * SS; xa, xb = P(-(fr["size_cm"][0] / 2), 0)[0], P(fr["size_cm"][0] / 2, 0)[0]
    d.line([(xa, yb), (xb, yb)], fill=FAINT, width=SS); d.text(((xa + xb) / 2, yb + 13 * SS), "平面区 %.2f × %.2f（z %.2f – %.2f）" % (fr["size_cm"][0], fr["size_cm"][1], fr["z_cm"][0], fr["z_cm"][1]), font=F(12), fill=FAINT, anchor="mm")
def vec(v): return "(%s)" % ", ".join(("%g" % round(x, 3)) for x in v)
def dashed_rect(d, a, b, col, wd):
    (x0, y0), (x1, y1) = a, b; step = 7 * SS
    for (p, q) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        L = np.hypot(q[0] - p[0], q[1] - p[1]); k = max(1, int(L / step))
        for i in range(0, k, 2):
            t0, t1 = i / k, min(1, (i + 1) / k); d.line([(p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0), (p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1)], fill=col, width=wd * SS)
def arrow(d, a, b, col):
    d.line([a, b], fill=col, width=2 * SS); v = np.array(b) - np.array(a); v = v / np.linalg.norm(v); n_ = np.array([-v[1], v[0]]); h = 7 * SS
    d.polygon([tuple(b), tuple(np.array(b) - v * h + n_ * h * .5), tuple(np.array(b) - v * h - n_ * h * .5)], fill=col)
# sheet 1: faces
W1, H1 = 2700, 1470; cv = Image.new("RGB", (W1 * SS, H1 * SS), BG); d = ImageDraw.Draw(cv)
d.text((30 * SS, 34 * SS), "货签安装面 v2 · 真实箱体网格量取（提案，待 Codex 冻结；不是正式货签）", font=F(24, "Medium"), fill=INK, anchor="lm")
d.text((30 * SS, 66 * SS), "网格 = SourceData/RuntimeCargo/FBX/batch_004 + batch_005 的 CasePrototypes 三角面原样正投影；坐标 = 箱体局部 UE cm（X 深、Y 宽、Z 自箱底向上，与 runtime-cargo-bindings.json 相同）",
       font=F(14), fill=SUB, anchor="lm")
s = 6.5
draw_face(cv, d, 40 * SS, 190 * SS, s, "supplies_S1_secured", "+Y", "S1 通道面 +Y（−Y 相同）· P2")
draw_face(cv, d, 680 * SS, 190 * SS, s, "supplies_S1_secured", "+X", "S1 端面 +X（−X 相同）· P3")
draw_face(cv, d, 40 * SS, 710 * SS, s, "equipment_L4_secured", "+Y", "L4 通道面 +Y（−Y 相同）· P2")
draw_face(cv, d, 1330 * SS, 190 * SS, s, "equipment_L4_secured", "+X", "L4 端面 +X（−X 相同）· P3")
legend = [((240, 180, 94), "P2 / P3 货签外框（提案）"), (C_ICON, "图标格（ART-GP-002 good.*，正式货签才放）"), (C_TEXT, "虚线 = 空白运行时文字区（不烘焙任何文字）"),
          (C_BAND, "货品色条（辅助）"), (FAINT, "虚线 = 箱面平面区（圆角 / 倒角以内）；+ = 箱面原点"), (C_AX, "u = 面向货签时的右方，v = 上")]
for i, (c, t) in enumerate(legend):
    y = (1010 + i * 30) * SS; d.rectangle([700 * SS, y - 7 * SS, 718 * SS, y + 7 * SS], fill=c); d.text((730 * SS, y), t, font=F(14), fill=SUB, anchor="lm")
notes = ["· 10 个原型（S1 supplies / medical / trade / equipment × loose / secured，L4 equipment × 2）全部量过：同尺寸箱体网格逐点相同，±Y、±X 两面完全对称。",
         "· secured 版两条固定带在 u ±14.25–17.75，凸 1.5；loose 版没有固定带，货签位置不变。trade_S1_secured 有 4 条带在 batch_005.fbx。",
         "· 货签面离箱面 1 mm，单面、无背面无侧面；运行时文字平面离箱面 2 mm（在货签前 1 mm），两者都不与任何网格面共面或穿插。",
         "· 货舱堆放（FWayfarerCargo::Plan）：相邻 S1 端面间隙 2.5 cm、通道面 3.5 cm，两张相对的货签 + 文字共 0.4 cm，不碰。"]
for i, t in enumerate(notes): d.text((1330 * SS, (1010 + i * 30) * SS), t, font=F(13), fill=SUB, anchor="lm")
cv.resize((W1, H1), Image.LANCZOS).save(os.path.join(OUT, "LBL2_face_frames.png"))
# sheet 2: label-local zones
W2, H2 = 1800, 820; cv = Image.new("RGB", (W2 * SS, H2 * SS), BG); d = ImageDraw.Draw(cv)
d.text((30 * SS, 34 * SS), "P2 / P3 货签内分区（货签局部 cm，原点 = 货签中心，u 右 v 上；沿用 v1 占位版式，Codex 已看过）", font=F(22, "Medium"), fill=INK, anchor="lm")
def zones_panel(x0, y0, s, key):
    z = S["layouts_labelLocal_cm"][key]; w, h = z["size"]
    def L(lu, lv): return (x0 + (lu + w / 2) * s * SS, y0 + (h / 2 - lv) * s * SS)
    d.rectangle([L(-w / 2, h / 2), L(w / 2, -h / 2)], fill=(14, 34, 38), outline=C_P[key], width=3 * SS)
    m = z["edgeMargin"]; dashed_rect(d, L(-w / 2 + m, h / 2 - m), L(w / 2 - m, -h / 2 + m), FAINT, 1)
    b = z["colourBand"]; d.rectangle([L(b["u"][0], b["v"][1]), L(b["u"][1], b["v"][0])], fill=C_BAND)
    ic = z["iconCell"]; d.rectangle([L(ic["u"][0], ic["v"][1]), L(ic["u"][1], ic["v"][0])], outline=C_ICON, width=2 * SS)
    d.line([L(ic["u"][0], ic["v"][1]), L(ic["u"][1], ic["v"][0])], fill=C_ICON, width=SS); d.line([L(ic["u"][0], ic["v"][0]), L(ic["u"][1], ic["v"][1])], fill=C_ICON, width=SS)
    t = z["textSafe"]; dashed_rect(d, L(t["u"][0], t["v"][1]), L(t["u"][1], t["v"][0]), C_TEXT, 2)
    d.text(((L(t["u"][0], 0)[0] + L(t["u"][1], 0)[0]) / 2, L(0, (t["v"][0] + t["v"][1]) / 2)[1]), "空白 · 运行时文字", font=F(15), fill=FAINT, anchor="mm")
    d.text((x0, y0 - 30 * SS), "%s  %g × %g cm" % (key, w, h), font=F(18, "Medium"), fill=C_P[key], anchor="lm")
    rows = [("色条", b), ("图标格", ic), ("文字区", t)]
    yy = L(0, -h / 2)[1] + 30 * SS
    for i, (nm, r) in enumerate(rows):
        d.text((x0, yy + i * 24 * SS), "%s  u %g … %g   v %g … %g   (%g × %g)" % (nm, r["u"][0], r["u"][1], r["v"][0], r["v"][1], round(r["u"][1] - r["u"][0], 3), round(r["v"][1] - r["v"][0], 3)), font=F(14), fill=SUB, anchor="lm")
    d.text((x0, yy + 3 * 24 * SS), "边距 %g · %s" % (m, z["text"]), font=F(13), fill=FAINT, anchor="lm")
zones_panel(40 * SS, 140 * SS, 24, "P2"); zones_panel(800 * SS, 140 * SS, 24, "P3")
cv.resize((W2, H2), Image.LANCZOS).save(os.path.join(OUT, "LBL2_label_zones.png")); print("SHEETS_OK", OUT)
