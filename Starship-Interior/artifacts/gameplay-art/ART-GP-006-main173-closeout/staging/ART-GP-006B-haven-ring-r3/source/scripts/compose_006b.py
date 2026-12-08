# ART-GP-006B (Claude): review boards for the spine / ring slice. Sections and details are drawn EXACTLY from the delivered review
# OBJs (each LOD0 triangle sliced by the plane); the ART-GP-006A near slice is sliced too and drawn grey as context. The spine
# clearance over the 006A repair cradle is measured from the OBJs. Drawn images go to <boards out>/../drawn (listed in drawn.json).
# Usage: python compose_006b.py <renders dir> <staging dir> <006A staging dir> <fonts dir> <boards out dir>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
RD, STAGE, SA, FONTS, OUT = sys.argv[1:6]; os.makedirs(OUT, exist_ok=True)
DR = os.path.join(os.path.dirname(os.path.abspath(OUT)), "drawn"); os.makedirs(DR, exist_ok=True)
def F(px, w="Regular"): return ImageFont.truetype(os.path.join(FONTS, "HarmonyOS_Sans_SC_%s.ttf" % w), px)
B = json.load(open(os.path.join(STAGE, "data", "build.json"), encoding="utf-8")); CK = json.load(open(os.path.join(STAGE, "data", "check-006b.json"), encoding="utf-8"))
FV = json.load(open(os.path.join(STAGE, "data", "fbx-verify.json"), encoding="utf-8")); NPX = len(json.load(open(os.path.join(STAGE, "data", "collision_proposals.json"))))
BA = json.load(open(os.path.join(SA, "data", "build.json"), encoding="utf-8"))
PAL = {"SpineInner": (242, 140, 31), "SpineOuter": (217, 191, 51), "RingArc_Far": (51, 115, 217), "RingArc_Top": (64, 179, 230), "RingArc_Near": (38, 77, 166),
       "RingArc_Bottom": (102, 140, 242), "RingHabitat_Far": (191, 56, 64), "RingHabitat_Top": (230, 89, 102), "RingHabitat_Near": (153, 38, 51), "RingHabitat_Bottom": (242, 128, 140),
       "RingHub": (89, 191, 115), "RingSpokes": (153, 89, 191), "RingMast": (26, 200, 89)}
NAME = {"SpineInner": "脊梁内段", "SpineOuter": "脊梁外段", "RingArc_Far": "环段·远", "RingArc_Top": "环段·顶", "RingArc_Near": "环段·近", "RingArc_Bottom": "环段·底",
        "RingHabitat_Far": "住区·远", "RingHabitat_Top": "住区·顶", "RingHabitat_Near": "住区·近", "RingHabitat_Bottom": "住区·底", "RingHub": "环毂", "RingSpokes": "辐条", "RingMast": "天线桅杆"}
def obj_tris(p):
    V, Fc = [], []
    for ln in open(p, encoding="utf-8"):
        w = ln.split()
        if w and w[0] == "v": V.append([float(x) for x in w[1:4]])
        elif w and w[0] == "f": Fc.append([int(x) - 1 for x in w[1:4]])
    V = np.asarray(V); return V[np.asarray(Fc)]
def lod0(b, root): return {p["id"].replace("SM_AGP006_Haven_", ""): obj_tris(os.path.join(root, next(l for l in p["lods"] if l["lod"] == 0)["reviewObjFile"])) for p in b["pieces"]}
TRI = lod0(B, STAGE); TRA = lod0(BA, SA)
def slice_(T, ax, val):
    d = T[:, :, ax] - val; T = T[(d.min(1) < 0) & (d.max(1) > 0)]; d = T[:, :, ax] - val; segs = []
    for t, dd in zip(T, d):
        pts = [t[i] + (t[(i + 1) % 3] - t[i]) * (dd[i] / (dd[i] - dd[(i + 1) % 3])) for i in range(3) if (dd[i] < 0) != (dd[(i + 1) % 3] < 0)]
        if len(pts) == 2: segs.append(pts)
    return segs
W_, H_ = 1600, 900
def lab(d, x, y, s, col=(30, 30, 30), bg=(255, 255, 255), size=22):
    f = F(size, "Medium"); b = d.textbbox((x, y), s, font=f); d.rectangle((b[0] - 5, b[1] - 3, b[2] + 5, b[3] + 3), fill=bg); d.text((x, y), s, font=f, fill=col)
def scalebar(d, pxm, metres, x0=40, y0=H_ - 40):
    d.line((x0, y0, x0 + metres * pxm, y0), fill=(20, 20, 20), width=5)
    for t in (0, metres / 2, metres): d.line((x0 + t * pxm, y0 - 9, x0 + t * pxm, y0 + 5), fill=(20, 20, 20), width=3)
    lab(d, x0 + metres * pxm + 10, y0 - 16, "%g m" % metres)
def drawing(fn, title, ax, val, hx, vx, centre, span, extra=None, width=3):
    """Plane coordinate ax = val; image x = component hx, image up = component vx; span = metres across the image."""
    im = Image.new("RGB", (W_, H_), (236, 237, 233)); d = ImageDraw.Draw(im); pxm = W_ / span
    val = val + 0.013                                                                     # off the vertex rings that lie exactly on y = 0 / x = 1050
    def P(p): return (W_ / 2 + (p[hx] - centre[0]) * pxm, H_ / 2 - (p[vx] - centre[1]) * pxm)
    for k, T in TRA.items():
        for a, b in slice_(T, ax, val): d.line(P(a) + P(b), fill=(150, 150, 155), width=2)
    for k, T in TRI.items():
        for a, b in slice_(T, ax, val): d.line(P(a) + P(b), fill=PAL[k], width=width)
    if extra: extra(d, P, pxm)
    lab(d, 20, 14, title, (20, 20, 20), size=26); lab(d, W_ - 380, 14, "灰 = 已交 006A 近区件（参照）", (90, 90, 90))
    scalebar(d, pxm, 100 if span > 400 else (20 if span > 80 else 5)); im.save(os.path.join(DR, fn + ".png")); return fn
# spine clearance over the 006A repair cradle, measured on the OBJs
cr = TRA["RepairCradle"].reshape(-1, 3); cr = cr[cr[:, 0] >= 350]                         # cradle frame + freighter footprint (its link truss starts in the wall)
sp = np.concatenate([TRI["SpineInner"], TRI["SpineOuter"]]).reshape(-1, 3)
sel = (sp[:, 0] >= cr[:, 0].min()) & (sp[:, 0] <= cr[:, 0].max()); CLEAR = float(sp[sel, 2].min() - cr[:, 2].max())
def ann_root(d, P, pxm):
    x0, x1 = cr[:, 0].min(), cr[:, 0].max(); zt = cr[:, 2].max(); zs = sp[sel, 2].min()
    a, b = P((x0, 0, zt)), P((x0, 0, zs)); d.line((a[0] - 30, a[1], b[0] - 30, b[1]), fill=(200, 30, 30), width=3)
    lab(d, a[0] - 300, (a[1] + b[1]) / 2 - 12, "脊梁底到修船架顶 %.1f m" % CLEAR, (180, 20, 20))
    q = P((285, 0, 160)); lab(d, q[0] - 120, q[1] - 30, "重载组墙面 x 285", (120, 40, 40))
DRAWN = [drawing("section_y000", "1:1 剖面 y = 0（离港轴所在竖面）：脊梁、环、环毂、辐条、桅杆", 1, 0.0, 0, 2, (835, 140), 1220),
         drawing("section_x1050", "1:1 剖面 x = 1050（环毂中心）：环顶 / 环底管体与住区、环毂、辐条", 0, 1050.0, 1, 2, (0, 140), 1150),
         drawing("detail_tube_top", "环管 1:1 细部（x = 1050，环顶）：管径 40 m、外侧与两侧玻璃带、住区块与舷窗板", 0, 1050.0, 1, 2, (0, 405), 110, width=4),
         drawing("detail_spine_root", "脊梁根部 1:1 细部（y = 0）：套箍伸入重载组墙内 3 m，越过修船架", 1, 0.0, 0, 2, (330, 60), 260, extra=ann_root, width=4)]
json.dump(DRAWN, open(os.path.join(DR, "drawn.json"), "w"))
# ---------------------------------------------------------------- boards
CW, CH, M = 1200, 675, 30
def board(title, sub, cells, extra_h=0):
    rows = (len(cells) + 1) // 2; Wb = 2 * CW + 3 * M; Hb = 150 + rows * (CH + 56 + M) + extra_h + M
    im = Image.new("RGB", (Wb, Hb), (24, 26, 29)); d = ImageDraw.Draw(im)
    d.text((M, 26), title, font=F(48, "Bold"), fill=(236, 238, 240)); d.text((M, 92), sub, font=F(24), fill=(170, 176, 182))
    for k, (fn, cap, deco) in enumerate(cells):
        x = M + (k % 2) * (CW + M); y = 150 + (k // 2) * (CH + 56 + M)
        im.paste(Image.open(os.path.join(DR if fn in DRAWN else RD, fn + ".png")).convert("RGB").resize((CW, CH), Image.LANCZOS), (x, y))
        if deco: deco(ImageDraw.Draw(im), x, y)
        d.text((x, y + CH + 10), cap, font=F(25), fill=(214, 218, 222))
    return im, 150 + rows * (CH + 56 + M)
def tag(d, x, y, s):
    f = F(22, "Medium"); b = d.textbbox((x, y), s, font=f); d.rectangle((b[0] - 6, b[1] - 4, b[2] + 6, b[3] + 4), fill=(0, 0, 0)); d.text((x, y), s, font=f, fill=(255, 255, 255))
def legend(d, x, y):
    yy = y + 10
    for k, c in list(PAL.items()) + [("ctx", (51, 51, 56))]:
        d.rectangle((x + 14, yy, x + 36, yy + 18), fill=c, outline=(240, 240, 240)); tag(d, x + 46, yy - 3, NAME.get(k, "006A 近区件 / 原机库（参照）")); yy += 30
def mk(s): return lambda d, x, y: tag(d, x + 14, y + 14, s)
tri0 = sum(next(l for l in p["lods"] if l["lod"] == 0)["triangleCount"] for p in B["pieces"]); tri1 = sum((next((l for l in p["lods"] if l["lod"] == 1), None) or p["lods"][0])["triangleCount"] for p in B["pieces"])
cells1 = [("far_station", "整站：脊梁从重载组墙中段接出，直线连到 520 m 居住环（终点不变）", None),
          ("ring_front", "环正面（沿离港轴看）：环毂、六根辐条、24 个住区块，环孔开放", None),
          ("habitat_close", "住区近景：住区块落在管体上，舷窗板 + 外侧 / 两侧玻璃带", None),
          ("hub_close", "环毂近景：琥珀色环带，辐条插入毂体", None),
          ("spine_root", "脊梁根部：套箍伸入重载组墙；下方修船架与货船（006A）不再被穿过", None),
          ("spine_node", "脊梁中节套箍：内外两段在此分件（同一直线，同材质槽）", None),
          ("mast", "远端天线桅杆：根部套箍伸入管体，桅头 + 信标", None),
          ("above", "俯视：脊梁在离港轴所在竖面内，环面垂直于离港轴", None),
          ("underside", "仰视", None), ("piece_map", "分件色块（13 件；灰 = 006A 近区件与原机库）", legend)]
im, _ = board("ART-GP-006B 启明脊梁与居住环分件 · 视图", "契约 revision 2 · 站点坐标 station165 · Blender CPU 预览，非 Unreal / GPU 验收", cells1)
im.save(os.path.join(OUT, "v006B-1-views.png")); print("BOARD v006B-1", im.size)
cells2 = [("section_y000", "1:1 剖面 y = 0（由交付 OBJ 精确切出）", None), ("section_x1050", "1:1 剖面 x = 1050：环管、住区、环毂、辐条", None),
          ("detail_tube_top", "环管细部：住区块下缘伸入管体（不悬空），舷窗板为装饰", None), ("detail_spine_root", "脊梁根部细部：到修船架顶 %.1f m 净空（从 OBJ 实测）" % CLEAR, None),
          ("lod0_far", "LOD0 · 远景：%d 三角（%d 件）" % (tri0, len(B["pieces"])), mk("LOD0")),
          ("lod1_far", "LOD1 · 同机位：%d 三角（%d 件有 LOD1，顶点是 LOD0 的子集）" % (tri1, sum(len(p["lods"]) > 1 for p in B["pieces"])), mk("LOD1")),
          ("collision_ring", "碰撞建议（红）：环按 11.25° 扇区凸包、环孔开放；辐条、住区、环毂逐件", mk("碰撞建议")),
          ("collision_spine_root", "碰撞建议：每根桁架一个贴合凸包（K-01 穿不过面板），三个套箍各一盒", mk("碰撞建议"))]
im2, y_end = board("ART-GP-006B 启明脊梁与居住环分件 · 剖面 / LOD / 碰撞", "站点坐标 station165（Blender X 右、Y 离港、Z 上，米）→ UE 厘米 = 100·(y, x, z) · 检查只在 CPU 几何上做", cells2, extra_h=330)
d = ImageDraw.Draw(im2); f = F(25); boxes = CK["keepoutAndSweep"]["proposalBoxesObb"]; cr_ = CK["coplanarRawFbx"]
lines = ["检查（交付文件本身）",
         "· 共面重叠 >1 mm²：原始 FBX 水平 LOD0 %d / LOD1 %d 对，连同 006A 一起 %d 对；float64 全方向 LOD0 %d / LOD1 %d，连同 006A %d 对" % (
             cr_["LOD0"]["positiveAreaPairs"], cr_["LOD1"]["positiveAreaPairs"], cr_["LOD0_withEarlierSlices"]["positiveAreaPairs"], B["coplanarFloat64"]["LOD0"]["positiveAreaPairs"],
             B["coplanarFloat64"]["LOD1"]["positiveAreaPairs"], B["coplanarFloat64"]["LOD0_with_006A_LOD0"]["positiveAreaPairs"]),
         "· FBX 回读%s：顶点误差 ≤ %.1e m，材质槽顺序一致；FBX ↔ 复核 OBJ 顶点最大差 %.1e m" % ("通过" if FV["passed"] else "未通过", max(v["maxErrorRefToFbx_m"] for v in FV["pieces"].values()),
                                                                max(max(v["maxFbxToObjM"], v["maxObjToFbxM"]) for v in CK["fbxVsObj"].values())),
         "· Codex stellar_geometry：全部 LOD 网格 + %d 个碰撞建议对保留区 / 通道静态 0 命中、整船固定朝向离港扫掠 0 命中（%d 个盒另做 OBB 检查 0 命中）" % (NPX, boxes["boxes"]),
         "· 实体顶点覆盖（Codex 口径）：%d 个顶点全在碰撞建议内（最大 %.0e m）；装饰 = 住区舷窗板（理由 + 实测突出距离）" % (CK["vertexCoverageAllLods"]["solidVertices"], CK["vertexCoverageAllLods"]["maxM"]),
         "· 没做：Unreal 导入、引擎碰撞、旋转/门梯扫掠、GPU 与 LOD 切换距离（Codex 负责）"]
for i, s in enumerate(lines): d.text((M, y_end + i * 46), s, font=F(28, "Bold") if i == 0 else f, fill=(236, 238, 240) if i == 0 else (205, 210, 214))
im2.save(os.path.join(OUT, "v006B-2-technical.png")); print("BOARD v006B-2", im2.size, "clearance", round(CLEAR, 2))
