# ART-FUT-TRANSIT-01 r4 (Claude): the two NEW boards of r4 - (1) A2 / A2f re-seat on the current-import surface and the C2 / A2 closure
# (连接收口) in exact plane sections at true scale, with the retired armour shell dashed as "not a datum"; (2) the perspective references
# from the source cameras with depth-buffer visibility. The r3 orthographic boards stay as delivered (not redrawn). CPU, PIL only.
# Usage: python transit_r4_boards.py <k01_tris.npz> <k01.json> <reference-membership.json> <clearance-r4.json> <perspective dir (images + json)> <r3 clearance-r3.json> <out dir> <font>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
NPZ, JS, MEMB, CLR, PD, R3, OUT, FONT = sys.argv[1:9]; os.makedirs(OUT, exist_ok=True)
T = np.load(NPZ)["tris"].astype(np.float64); OB = json.load(open(JS, encoding="utf-8"))["objects"]; MB = {o["referenceObject"]: o for o in json.load(open(MEMB, encoding="utf-8"))["objects"]}
OBJ = np.concatenate([np.full(o["triangles"], k) for k, o in enumerate(OB)]); curm = np.array([MB[o["name"]]["currentImportedAndBound"] for o in OB])[OBJ]
CUR, LEG = T[curm], T[~curm]; C = json.load(open(CLR, encoding="utf-8")); R3C = json.load(open(R3, encoding="utf-8"))["candidates"]; P = json.load(open(os.path.join(PD, "perspective-r4.json"), encoding="utf-8"))
def F(s): return ImageFont.truetype(FONT, s)
BG, INK, MUTE = (247, 247, 244), (30, 32, 36), (110, 114, 120)
def wrap(d, text, font, width):
    out, line = [], ""
    for ch in text:
        if d.textlength(line + ch, font=font) > width and line: out.append(line); line = ch
        else: line += ch
    return out + [line] if line else out
def para(d, xy, text, font, width, fill=INK, gap=6):
    x, y = xy
    for ln in wrap(d, text, font, width): d.text((x, y), ln, font=font, fill=fill); y += font.size + gap
    return y
def section(tris, ax, val):
    """exact plane section: segments where triangles cross coordinate ax = val, in the other two axes (ascending axis order)"""
    d = tris[:, :, ax] - val; s = np.sign(d); m = ~((s > 0).all(1) | (s < 0).all(1)); segs = []; oth = [a for a in range(3) if a != ax]
    for t, dd in zip(tris[m], d[m]):
        pts = []
        for i in range(3):
            a, b = i, (i + 1) % 3
            if dd[a] == 0: pts.append(t[a])
            if (dd[a] < 0 < dd[b]) or (dd[b] < 0 < dd[a]): pts.append(t[a] + dd[a] / (dd[a] - dd[b]) * (t[b] - t[a]))
        if len(pts) >= 2: segs.append((pts[0][oth], pts[1][oth]))
    return segs
class Panel:
    """true-scale section panel drawn on its own canvas (so everything is clipped to it), pasted onto the board by done()"""
    def __init__(s, board, x0, y0, width, ur, vr, title):
        s.k = width / (ur[1] - ur[0]); s.w, s.h = int(width), int(round((vr[1] - vr[0]) * s.k)); s.ur, s.vr, s.board, s.x0, s.y0 = ur, vr, board, x0, y0
        s.im = Image.new("RGB", (s.w, s.h), (252, 252, 250)); s.d = ImageDraw.Draw(s.im); ImageDraw.Draw(board).text((x0, y0 - 28), title, font=F(17), fill=INK)
    def p(s, u, v): return ((u - s.ur[0]) * s.k, s.h - (v - s.vr[0]) * s.k)
    def line(s, A, B, fill, w=2, dash=False):
        if not dash: s.d.line([A, B], fill=fill, width=w); return
        n = max(int(math.dist(A, B) / 5), 1)
        for i in range(0, n, 2): s.d.line([(A[0] + (B[0] - A[0]) * i / n, A[1] + (B[1] - A[1]) * i / n), (A[0] + (B[0] - A[0]) * min(i + 1, n) / n, A[1] + (B[1] - A[1]) * min(i + 1, n) / n)], fill=fill, width=w)
    def segs(s, segs, fill, w=2, dash=False):
        for a, b in segs: s.line(s.p(*a), s.p(*b), fill, w, dash)
    def rect(s, u, v, outline, w=2, fill=None, dash=False):
        (x0, y0), (x1, y1) = s.p(u[0], v[1]), s.p(u[1], v[0])
        if fill is not None: s.d.rectangle([x0, y0, x1, y1], fill=fill)
        for A, B in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))): s.line(A, B, outline, w, dash)
    def hline(s, v, fill, tag):
        y = s.p(0, v)[1]; s.line((0, y), (s.w, y), fill, 1, True); s.d.text((s.w - s.d.textlength(tag, font=F(13)) - 4, y - 17), tag, font=F(13), fill=fill)
    def vline(s, u, fill, tag):
        x = s.p(u, 0)[0]; s.line((x, 0), (x, s.h), fill, 1, True); s.d.text((x + 4, 4), tag, font=F(13), fill=fill)
    def done(s): s.d.rectangle([0, 0, s.w - 1, s.h - 1], outline=(196, 198, 204)); s.board.paste(s.im, (s.x0, s.y0)); return s.y0 + s.h
def legend(d, x, y, items, width):
    cx = x
    for kind, col, label in items:
        tw = d.textlength(label, font=F(14)) + 44
        if cx + tw > x + width: cx, y = x, y + 24
        if kind == "line": d.line([(cx, y + 9), (cx + 28, y + 9)], fill=col, width=3)
        elif kind == "dash": [d.line([(cx + i, y + 9), (cx + i + 4, y + 9)], fill=col, width=2) for i in range(0, 28, 8)]
        elif kind == "box": d.rectangle([cx, y + 2, cx + 28, y + 16], outline=col, width=2)
        else: d.rectangle([cx, y + 2, cx + 28, y + 16], fill=col, outline=(90, 90, 90))
        d.text((cx + 34, y), label, font=F(14), fill=INK); cx += tw
    return y + 26
CU, LG, A2C, AFC, C2C, R3G, RED, FILL = (50, 56, 66), (160, 160, 160), (40, 130, 210), (30, 160, 120), (225, 115, 25), (175, 175, 175), (185, 55, 55), (196, 202, 210)
cand = C["candidates"]; A2 = cand["JC-A2 低矮背脊整流罩"]["boxM"]; A2f = cand["JC-A2f 背脊贴合（不超运行时整船高度）"]["boxM"]; C2 = cand["JC-C2 尾部收纳（不加长）"]["boxM"]
A2r3 = R3C["JC-A2 低矮背脊整流罩"]["boxM"]; RT = C["datums"]["runtimeBoundsZM"][1]; seat = C["seat"]; clo = C["closure"]; AFT = C["exportAabbM"]["min"][1]
cy = clo["JC-C2"]["exactAftFaceInBandY"]["currentImportMatched"]
# ================================================================ board 1: seat and closure
img = Image.new("RGB", (2000, 1540), BG); d = ImageDraw.Draw(img)
d.text((40, 24), "ART-FUT-TRANSIT-01 r4 · A2 坐面重算与连接收口（设计预览，非 Unreal 实机；候选，不冻结尺寸，不改船迁就）", font=F(26), fill=INK)
d.text((40, 64), "真比例精确平面剖切；实线 = 当前导入参考面（reference-membership.json，275,300 三角）；灰虚线 = 停用甲壳 n01815–n01831（不在当前船上，不作基准）；单位 m，Blender 坐标", font=F(15), fill=MUTE)
yc = (A2["y"][0] + A2["y"][1]) / 2
pa = Panel(img, 60, 150, 1000, (-8.9, -4.15), (3.35, 4.6), "A  纵剖 x = 0（从右舷看，机头向右）")
pa.segs(section(LEG, 0, 0.0), LG, 2, True); pa.rect(A2["y"], (seat["A2CurrentImportTopZ"], A2["z"][0]), (90, 90, 90), 1, fill=FILL); pa.segs(section(CUR, 0, 0.0), CU, 3)
pa.rect(A2r3["y"], A2r3["z"], R3G, 2, dash=True); pa.rect(A2["y"], A2["z"], A2C, 3); pa.rect(A2f["y"], A2f["z"], AFC, 2)
pa.hline(RT, RED, "运行时最高 %.3f" % RT); pa.hline(A2["z"][1], A2C, "A2 顶 %.3f" % A2["z"][1]); pa.hline(A2r3["z"][1], R3G, "r3 顶 %.3f" % A2r3["z"][1])
ya_ = pa.done()
pb = Panel(img, 1120, 150, 820, (-2.3, 2.3), (3.35, 4.6), "B  横剖 y = %.2f（足迹中部，看向机头）" % yc)
pb.segs(section(LEG, 1, yc), LG, 2, True); pb.rect(A2["x"], (seat["A2CurrentImportTopZ"], A2["z"][0]), (90, 90, 90), 1, fill=FILL); pb.segs(section(CUR, 1, yc), CU, 3)
pb.rect(A2r3["x"], A2r3["z"], R3G, 2, dash=True); pb.rect(A2["x"], A2["z"], A2C, 3); pb.rect(A2f["x"], A2f["z"], AFC, 2); pb.hline(RT, RED, "运行时最高 %.3f" % RT)
yb_ = pb.done()
y = legend(d, 60, max(ya_, yb_) + 12, [("line", CU, "当前导入面（精确剖切）"), ("dash", LG, "停用甲壳（不作基准）"), ("box", A2C, "r4 A2  %.3f–%.3f" % tuple(A2["z"])), ("box", AFC, "r4 A2f  %.3f–%.3f（可用 %.3f）" % (A2f["z"][0], A2f["z"][1], A2f["z"][1] - A2f["z"][0])),
                                           ("dash", R3G, "r3 A2  %.3f–%.3f（坐在停用甲壳上，废弃）" % tuple(A2r3["z"])), ("fill", FILL, "收口（坐垫 / 收口板）"), ("dash", RED, "当前运行时最高点（天线 n01894）")], 1880)
d.rectangle([60, y + 4, 1940, y + 70], fill=(236, 239, 243))
para(d, (76, y + 12), "A2：足迹内当前导入面是平面（z %.3f，1 cm 竖直射线网格全覆盖），收口厚度处处 %.3f m。2 cm 是净空检查余量，图上画成贴合坐垫 / 收口，不是永久悬空；固定结构、承力与检修（D7）待Codex工程验证。r3 的 3.945 m 舱底坐在停用甲壳（3.925 m）上，已废弃。"
     % (seat["A2CurrentImportTopZ"], clo["JC-A2 / A2f"]["skirtDepthUnderFootprintM"]["min"]), F(15), 1850)
y0 = y + 120
pc = Panel(img, 60, y0, 520, (-12.85, -10.85), (-0.2, 2.6), "C  纵剖 x = 0：C2 与尾面收口")
pc.rect((C2["y"][1], cy), C2["z"], (90, 90, 90), 1, fill=FILL); pc.segs(section(CUR, 0, 0.0), CU, 3); pc.rect(C2["y"], C2["z"], C2C, 3)
pc.vline(AFT, RED, "本参考最尾 %.2f" % AFT); yc_ = pc.done()
pd_ = Panel(img, 700, y0, 1240, (-3.4, 3.4), (-13.0, -10.3), "D  水平剖 z = 1.2（俯视，机头向上）：两台推进之间的空档")
pd_.rect(C2["x"], (C2["y"][1], cy), (90, 90, 90), 1, fill=FILL); pd_.segs(section(CUR, 2, 1.2), CU, 2); pd_.rect(C2["x"], C2["y"], C2C, 3)
pd_.hline(AFT, RED, "本参考最尾 y %.2f" % AFT); pd_.hline(cy, CU, "带内精确最尾 y %.2f" % cy); yd_ = pd_.done()
y = legend(d, 60, max(yc_, yd_) + 12, [("line", CU, "当前导入面（精确剖切）"), ("box", C2C, "C2  y %.2f..%.2f · x ±%.1f · z %.1f..%.1f" % (C2["y"][0], C2["y"][1], C2["x"][1], C2["z"][0], C2["z"][1])),
                                         ("fill", FILL, "收口（深 %.3f–%.3f m）" % (clo["JC-C2"]["closureDepthToAftFaceM"]["min"], clo["JC-C2"]["closureDepthToAftFaceM"]["max"])), ("dash", RED, "本参考最尾（总长不变）")], 1880)
ie = {k: cand[k]["exactSurfaceIntersection"] for k in ("JC-C2 尾部收纳（不加长）", "JC-A2 低矮背脊整流罩")}
notes = ["坐面：A2 足迹内当前导入面精确最高 %.3f m（Codex %.3f）；完整并集含停用甲壳为 %.3f m。r4 舱底 %.3f、A2 舱顶 %.3f（比运行时最高点 %.5f 高 %.3f m）、A2f 可用高度 %.3f m。"
         % (seat["A2CurrentImportTopZ"], seat["codexA2TopZ"], seat["A2FullUnionTopZ"], A2["z"][0], A2["z"][1], RT, A2["z"][1] - RT, A2f["z"][1] - A2f["z"][0]),
         "相交（三角形—盒 SAT 精确）：C2 与 E / 当前导入 / 完整并集均为 %d / %d / %d；A2 与 E / 当前导入为 %d / %d，与完整并集 %d——相交的全是未导入当前船的旧件（停用甲壳 n01815–n01822 及 n01755、n01763）。零表面相交不等于实际碰撞、实体包含、热防护或安装强度通过。"
         % (ie["JC-C2 尾部收纳（不加长）"]["E"]["trianglesIntersecting"], ie["JC-C2 尾部收纳（不加长）"]["currentImportMatched"]["trianglesIntersecting"], ie["JC-C2 尾部收纳（不加长）"]["fullReferenceUnion"]["trianglesIntersecting"],
            ie["JC-A2 低矮背脊整流罩"]["E"]["trianglesIntersecting"], ie["JC-A2 低矮背脊整流罩"]["currentImportMatched"]["trianglesIntersecting"], ie["JC-A2 低矮背脊整流罩"]["fullReferenceUnion"]["trianglesIntersecting"]),
         "C2 不扩大本参考的总长和最高点，但改变尾部局部剪影（两台推进之间的空档被填实）。C2 / A2 舱底都高于当前地面参考（坪面 −1.655、泊位 −1.635），机构扫掠与进近仍待验。",
         "C2 继续优先、A2 备选；热区（D5）、连续机构扫掠（D2）、检修空间（D7）保持待验证，不补造数值，不开始正式建模或特效。"]
y += 8
for t in notes: y = para(d, (60, y), "· " + t, F(15), 1880) + 4
img = img.crop((0, 0, 2000, min(y + 30, img.height))); img.save(os.path.join(OUT, "TRANSIT-01-r4-seat-closure.png"))
# ================================================================ board 2: perspective references
img = Image.new("RGB", (2000, 1360), BG); d = ImageDraw.Draw(img)
d.text((40, 24), "ART-FUT-TRANSIT-01 r4 · 源码相机透视参考（CPU 深度缓冲；设计预览，非 Unreal 实机，未改工程相机）", font=F(26), fill=INK)
d.text((40, 64), "几何 = 当前导入集合（座舱玻璃 n01810–n01812 视为透明）；橙 = C2（优先），蓝 = A2（备选）；斜线 = 被船体挡住的部分；帧 16:9（1600×900 缩放显示），FOV 按水平角解释", font=F(15), fill=MUTE)
order = [("default orbit (source preset)", "默认外部相机（源码预设，斜前上方，FOV 52°）"), ("rear reference (not a preset)", "正后参考（非预设：同默认距离与仰角，方位转到正后）"), ("pilot seat (source preset)", "驾驶座（源码预设，朝 +X，FOV 76°，聚焦 42°）")]
pos = [(40, 130), (1010, 130), (40, 700)]
for (k, label), (x, y) in zip(order, pos):
    im = Image.open(os.path.join(PD, P["cameras"][k]["image"])).resize((950, 534), Image.LANCZOS); img.paste(im, (x, y + 30)); d.text((x, y), label, font=F(17), fill=INK)
x, y = 1010, 700; d.text((x, y), "深度缓冲可见像素（1600×900 帧）", font=F(17), fill=INK); y += 34
hdr = ["相机", "候选", "可见 / 投影像素", "可见占投影", "占全帧"]; cw = [250, 70, 200, 130, 110]
for i, h in enumerate(hdr): d.text((x + sum(cw[:i]), y), h, font=F(14), fill=MUTE)
y += 26
short = {"default orbit (source preset)": "默认外部", "rear reference (not a preset)": "正后参考", "pilot seat (source preset)": "驾驶座"}
for k, _ in order:
    for c in ("C2", "A2", "A2f"):
        v = P["cameras"][k]["candidates"][c]; cells = [short[k], c, "%d / %d" % (v["visiblePixels"], v["projectedPixels"]), "—" if v["visibleOfProjected"] is None else "%.0f%%" % (100 * v["visibleOfProjected"]), "%.2f%%" % (100 * v["visibleOfFrame"])]
        for i, t in enumerate(cells): d.text((x + sum(cw[:i]), y), t, font=F(14), fill=INK)
        y += 22
    y += 6
seatc = P["cameras"]["pilot seat (source preset)"]["candidates"]
notes2 = ["驾驶座：三个候选都在眼点之后（C2 / A2 中心距眼点约 %.1f / %.1f m），没有一个角点落进 76° 或 42° 视锥，不进入前向驾驶视野。" % (seatc["C2"]["distanceToBoxCentreM"], seatc["A2"]["distanceToBoxCentreM"]),
          "默认外部相机是斜前视角，不是“后上方追尾”；r3 的正交百分比不再引用。正后参考不是源码预设，只用于对比。",
          "未模拟：轨道相机 22 cm 碰撞球扫掠（靠近机库墙时会缩短距离）、实际宽高比 / DPI / 轴约束（需运行时截图）、HUD 层、后处理与灯光。",
          "A2f 与 A2 同一足迹，只是更矮；数值单列，图上只画 A2。"]
y += 10
for t in notes2: y = para(d, (x, y), "· " + t, F(14), 950) + 2
img.save(os.path.join(OUT, "TRANSIT-01-r4-perspective.png")); print("BOARDS_OK")
