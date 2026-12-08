# ART-GP-006A (Claude): review boards. The 1:1 sections and the plan are drawn EXACTLY from the delivered review OBJs (each
# LOD0 triangle sliced by the plane), with the contract keep-out volumes, the K-01 envelope and the mouth planes; they are also
# saved as previews. Board 1 = rendered views, board 2 = sections / plan / LOD / collision / checks.
# Usage: python compose_006a.py <renders dir> <staging dir> <fonts dir> <boards out dir>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
RD, STAGE, FONTS, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
DR = os.path.join(os.path.dirname(os.path.abspath(OUT)), "drawn"); os.makedirs(DR, exist_ok=True)      # drawn sections / plan (listed in drawn.json)
def F(px, w="Regular"): return ImageFont.truetype(os.path.join(FONTS, "HarmonyOS_Sans_SC_%s.ttf" % w), px)
B = json.load(open(os.path.join(STAGE, "data", "build.json"), encoding="utf-8")); CK = json.load(open(os.path.join(STAGE, "data", "check-006a.json"), encoding="utf-8"))
FV = json.load(open(os.path.join(STAGE, "data", "fbx-verify.json"), encoding="utf-8")); NPX = len(json.load(open(os.path.join(STAGE, "data", "collision_proposals.json"))))
PAL = {"BerthGroupA": (51, 115, 217), "BerthGroupB": (242, 140, 31), "BerthGroupC": (191, 56, 64), "DeckFrame": (150, 150, 160), "Berth07Marker": (26, 230, 89),
       "CraneDeck": (217, 204, 64), "TankFarm": (89, 191, 204), "RepairCradle": (153, 89, 191)}
NAME = {"BerthGroupA": "A 通用泊位组", "BerthGroupB": "B 维修泊位组", "BerthGroupC": "C 重载泊位组", "DeckFrame": "楼板与立柱", "Berth07Marker": "07 号标牌/导引灯",
        "CraneDeck": "集装箱甲板", "TankFarm": "储罐区", "RepairCradle": "维修托架"}
def obj_tris(p):
    V, Fc = [], []
    for ln in open(p, encoding="utf-8"):
        w = ln.split()
        if w and w[0] == "v": V.append([float(x) for x in w[1:4]])
        elif w and w[0] == "f": Fc.append([int(x) - 1 for x in w[1:4]])
    V = np.asarray(V); return V[np.asarray(Fc)]
TRI = {p["id"].replace("SM_AGP006_Haven_", ""): obj_tris(os.path.join(STAGE, next(l for l in p["lods"] if l["lod"] == 0)["reviewObjFile"])) for p in B["pieces"]}
def slice_(T, ax, val):
    d = T[:, :, ax] - val; T = T[(d.min(1) < 0) & (d.max(1) > 0)]; d = T[:, :, ax] - val; segs = []
    for t, dd in zip(T, d):
        pts = [t[i] + (t[(i + 1) % 3] - t[i]) * (dd[i] / (dd[i] - dd[(i + 1) % 3])) for i in range(3) if (dd[i] < 0) != (dd[(i + 1) % 3] < 0)]
        if len(pts) == 2: segs.append(pts)
    return segs
W_, H_ = 1600, 900
def canvas(): im = Image.new("RGB", (W_, H_), (236, 237, 233)); return im, ImageDraw.Draw(im)
def lab(d, x, y, s, col=(30, 30, 30), bg=(255, 255, 255), size=22):
    f = F(size, "Medium"); b = d.textbbox((x, y), s, font=f); d.rectangle((b[0] - 5, b[1] - 3, b[2] + 5, b[3] + 3), fill=bg); d.text((x, y), s, font=f, fill=col)
def hatch(d, box, col, step=14):
    x0, y0, x1, y1 = box; d.rectangle(box, outline=col, width=3)
    for k in range(int(x0 - (y1 - y0)), int(x1), step):
        a, b = max(x0, k), min(x1, k + (y1 - y0)); d.line((a, y1 - (a - k), b, y1 - (b - k)), fill=col, width=1)
def scalebar(d, pxm, x0=40, y0=H_ - 40):
    d.line((x0, y0, x0 + 50 * pxm, y0), fill=(20, 20, 20), width=5)
    for t in (0, 25, 50): d.line((x0 + t * pxm, y0 - 9, x0 + t * pxm, y0 + 5), fill=(20, 20, 20), width=3)
    lab(d, x0 + 50 * pxm + 10, y0 - 16, "50 m")
def section(x0, fn, title, marks):
    """Plane x = x0, image x = +Y (departure to the RIGHT), up = +Z, 1:1."""
    im, d = canvas(); pxm = W_ / 340.0; cz = 10.0
    def P(y, z): return (W_ / 2 + y * pxm, H_ / 2 - (z - cz) * pxm)
    if abs(x0) < 32:
        pa = P(-700, 32); pb = P(-48, -10); d.rectangle((pa[0], pa[1], pb[0], pb[1]), fill=(250, 214, 210))
        pa = P(48, 32); pb = P(700, -10); d.rectangle((pa[0], pa[1], pb[0], pb[1]), fill=(250, 214, 210))
        lab(d, W_ - 470, 14, "浅红 = 两侧通道 |x|<32, z -10…32（契约 r2）", (160, 30, 30))
    elif not (-29 <= x0 <= 131.908): lab(d, W_ - 330, 14, "此截面不穿过保留区 / 通道", (90, 90, 90))
    if -29 <= x0 <= 131.908:
        pa = P(-48.85, 28.48); pb = P(81, -12); hatch(d, (pa[0], pa[1], pb[0], pb[1]), (200, 40, 40))
        lab(d, P(-46, 26)[0], P(-46, 26)[1], "原机库保护区（原模型不在本包，不改）", (160, 20, 20))
    if abs(x0) <= 6.42:
        pa = P(-12.43, 4.11); pb = P(10.68, -1.635); d.rectangle((pa[0], pa[1], pb[0], pb[1]), fill=(245, 120, 30)); lab(d, P(12, 6)[0], P(12, 6)[1], "K-01 包络", (190, 80, 0))
    for k, T in TRI.items():
        for a, b in slice_(T, 0, x0): d.line(P(a[1], a[2]) + P(b[1], b[2]), fill=PAL[k], width=3)
    for i, (yv, s, col) in enumerate(marks):
        for sg in (1, -1):
            px = P(sg * yv, 0)[0]
            for yy in range(60, H_ - 70, 18): d.line((px, yy, px, yy + 9), fill=col, width=2)
        lab(d, P(yv, 0)[0] + 6, 62 + 34 * i, s, col)
    lab(d, 20, 14, title, (20, 20, 20), size=26)
    scalebar(d, pxm); im.save(os.path.join(DR, fn + ".png")); return fn
def plan(fn):
    im, d = canvas(); pxm = W_ / 520.0; cx, cy = 170.0, 0.0
    def P(x, y): return (W_ / 2 + (x - cx) * pxm, H_ / 2 - (y - cy) * pxm)
    for lo, hi in (((-32, 48), (32, 700)), ((-32, -700), (32, -48))):
        a, b = P(lo[0], hi[1]), P(hi[0], lo[1]); d.rectangle((a[0], a[1], b[0], b[1]), fill=(250, 214, 210))
    a, b = P(-29, 81), P(131.908, -48.85); hatch(d, (a[0], a[1], b[0], b[1]), (200, 40, 40)); lab(d, a[0] + 6, a[1] + 6, "原机库保护区（z -12…28.5，在本层之下）", (160, 20, 20))
    for k, T in TRI.items():
        for p, q in slice_(T, 2, 35.6): d.line(P(p[0], p[1]) + P(q[0], q[1]), fill=tuple(int(.55 * c + .45 * 236) for c in PAL[k]), width=2)
        for p, q in slice_(T, 2, 45.0): d.line(P(p[0], p[1]) + P(q[0], q[1]), fill=PAL[k], width=3)
    for x_, yv, s, col in ((-25, 52, "A 口部 ±52", PAL["BerthGroupA"]), (105, 46, "B 口部 ±46", PAL["BerthGroupB"]), (165, 58, "B 平台 ±58", (200, 100, 0)), (232, 56, "C 口部 ±56", PAL["BerthGroupC"])):
        q = P(x_, -yv); lab(d, q[0], q[1] + 8, s, col)
    lab(d, 20, 14, "平面 1:1：实线 z = 45 m 切片（第 52 排泊位、门吊），浅线 z = 35.6 m（作业平台）· 上 = +Y 离港侧", (20, 20, 20), size=24)
    lab(d, W_ - 470, 54, "浅红 = 两侧通道（契约 r2）", (160, 30, 30)); scalebar(d, pxm); im.save(os.path.join(DR, fn + ".png")); return fn
MK_A = [(52, "A 口部 ±52", PAL["BerthGroupA"])]; MK_B = [(46, "B 口部 ±46", PAL["BerthGroupB"]), (58, "平台 ±58", (200, 100, 0))]; MK_C = [(56, "C 口部 ±56", PAL["BerthGroupC"])]
DRAWN = [section(0.0, "section_x000", "1:1 剖面 x = 0（07 列）：A 组在原机库上下，07 口与通道不动；标牌 / 导引灯在通道外", MK_A),
         section(140.0, "section_x140", "1:1 剖面 x = 140（维修组第一列）：口部后退到 ±46，平台挑到 ±58，门吊导轨", MK_B),
         section(256.0, "section_x256", "1:1 剖面 x = 256（重载组）：口部前出到 ±56，下方储罐", MK_C), plan("plan_z45")]
json.dump(DRAWN, open(os.path.join(DR, "drawn.json"), "w"))
# ---------------------------------------------------------------- boards
CW, CH, M, CAP = 1200, 675, 30, 56
def board(title, sub, cells, extra_h=0):
    rows = (len(cells) + 1) // 2; Wb = 2 * CW + 3 * M; Hb = 150 + rows * (CH + CAP + M) + extra_h + M
    im = Image.new("RGB", (Wb, Hb), (24, 26, 29)); d = ImageDraw.Draw(im)
    d.text((M, 26), title, font=F(48, "Bold"), fill=(236, 238, 240)); d.text((M, 92), sub, font=F(24), fill=(170, 176, 182))
    for k, (fn, cap, deco) in enumerate(cells):
        x = M + (k % 2) * (CW + M); y = 150 + (k // 2) * (CH + CAP + M)
        im.paste(Image.open(os.path.join(DR if fn in DRAWN else RD, fn + ".png")).convert("RGB").resize((CW, CH), Image.LANCZOS), (x, y))
        if deco: deco(ImageDraw.Draw(im), x, y)
        d.text((x, y + CH + 10), cap, font=F(25), fill=(214, 218, 222))
    return im, 150 + rows * (CH + CAP + M)
def tag(d, x, y, s):
    f = F(22, "Medium"); b = d.textbbox((x, y), s, font=f); d.rectangle((b[0] - 6, b[1] - 4, b[2] + 6, b[3] + 4), fill=(0, 0, 0)); d.text((x, y), s, font=f, fill=(255, 255, 255))
def legend(d, x, y):
    yy = y + 14
    for k, c in list(PAL.items()) + [("Module", (30, 30, 34))]:
        d.rectangle((x + 14, yy, x + 40, yy + 22), fill=c, outline=(240, 240, 240)); tag(d, x + 50, yy - 1, NAME.get(k, "原机库（不导出）")); yy += 34
def mk(s): return lambda d, x, y: tag(d, x + 14, y + 14, s)
tri0 = sum(next(l for l in p["lods"] if l["lod"] == 0)["triangleCount"] for p in B["pieces"]); tri1 = sum((next((l for l in p["lods"] if l["lod"] == 1), None) or p["lods"][0])["triangleCount"] for p in B["pieces"])
cells1 = [("approach", "同机位进近：离港门点 (0, 300 m) 看泊位墙；橙色 = K-01 停在 07 / 在离港线 y=150 m", None),
          ("far_approach", "远景进近：三组泊位三个深度；灰色脊梁与环 = 下一批（概念几何作背景）", None),
          ("approach_chase", "进近追尾：07 口上方绿色标牌（空白安装板，数字运行时绘制）与导引灯", None),
          ("apron_eye", "机库口外侧、地坪高度斜看墙面：A 齐平、B 后退带平台、C 前出", None),
          ("groupB_close", "维修组近景：口部后退到 ±46 m，作业平台挑出到 ±58 m，门吊 + 吊钩；黄色人物 1.8 m", None),
          ("side_rear", "侧后：修船架夹持货船，桁架从重载组墙内接出（r3 悬空起点已修）", None),
          ("underside", "仰视：储罐支柱伸入上方泊位（r3 差 2 m 悬空已修）", None),
          ("piece_map", "分件色块（每色一件，LOD0 / LOD1 同轴心）", legend)]
im, _ = board("ART-GP-006A 启明近区第一批分件 · 视图", "泊位组 A/B/C、楼板框架、07 号标牌、集装箱甲板、储罐区、维修托架 · 契约 revision 2 · Blender CPU 预览，非 Unreal / GPU 验收", cells1)
im.save(os.path.join(OUT, "v006A-1-views.png")); print("BOARD v006A-1", im.size)
cells2 = [("section_x000", "1:1 剖面 x = 0（由交付 OBJ 精确切出）：新件都在保护区与通道之外", None), ("section_x140", "1:1 剖面 x = 140：B 组后退口部、平台与门吊", None),
          ("section_x256", "1:1 剖面 x = 256：C 组与储罐", None), ("plan_z45", "平面切片 + 保留区：全部新件在原机库保护区与两侧通道之外", None),
          ("lod0_far", "LOD0 · 约 1.2 km：%d 三角（%d 件）" % (tri0, len(B["pieces"])), mk("LOD0")),
          ("lod1_far", "LOD1 · 同机位：%d 三角（%d 件有 LOD1，同轴心同材质槽）" % (tri1, sum(len(p["lods"]) > 1 for p in B["pieces"])), mk("LOD1")),
          ("collision_groupB", "碰撞建议（红）叠 LOD0：平台、门吊立柱、导轨、吊钩逐件，不封平台与导轨之间", mk("碰撞建议")),
          ("collision_approach", "碰撞建议叠 LOD0（进近机位）：泊位、门组、楼板、立柱逐件；灯罩 / 门牌 / 导引灯为装饰", mk("碰撞建议"))]
im2, y_end = board("ART-GP-006A 启明近区第一批分件 · 剖面 / 平面 / LOD / 碰撞", "站点坐标 station165（Blender X 右、Y 离港、Z 上，米）→ UE 厘米 = 100·(y, x, z) · 检查只在 CPU 几何上做", cells2, extra_h=330)
d = ImageDraw.Draw(im2); f = F(25); boxes = CK["keepoutAndSweep"]["proposalBoxesObb"]
lines = ["检查（交付文件本身）",
         "· 共面重叠 >1 mm²（件内 + 件间）：原始 FBX 水平 LOD0 %d / LOD1 %d 对；float64 全方向 LOD0 %d / LOD1 %d 对" % (CK["coplanarRawFbx"]["LOD0"]["positiveAreaPairs"], CK["coplanarRawFbx"]["LOD1"]["positiveAreaPairs"],
                                                                                B["coplanarFloat64"]["LOD0"]["positiveAreaPairs"], B["coplanarFloat64"]["LOD1"]["positiveAreaPairs"]),
         "· FBX 回读%s：顶点误差 ≤ %.1e m，材质槽顺序一致，07 挂点误差 0；FBX ↔ 复核 OBJ 顶点最大差 %.1e m" % ("通过" if FV["passed"] else "未通过", max(v["maxErrorRefToFbx_m"] for v in FV["pieces"].values()),
                                                                        max(max(v["maxFbxToObjM"], v["maxObjToFbxM"]) for v in CK["fbxVsObj"].values())),
         "· Codex stellar_geometry：全部 LOD 网格 + %d 个碰撞建议对原机库保护区 / 两侧通道静态 0 命中；整船固定朝向沿离港折线连续平移 0 命中（%d 个盒另做 OBB 检查 0 命中）" % (NPX, boxes["boxes"]),
         "· 实体顶点覆盖（Codex 口径）：%d 个顶点全在碰撞建议内（最大 %.0e m）；装饰 = 灯罩 / 门牌 / 导引灯条 / 舷窗，均列理由和实测突出距离" % (CK["vertexCoverageAllLods"]["solidVertices"], CK["vertexCoverageAllLods"]["maxM"]),
         "· 没做：Unreal 导入、引擎碰撞响应、旋转/门梯扫掠、GPU 与 LOD 切换距离（Codex 负责）；脊梁与环在下一批"]
for i, s in enumerate(lines): d.text((M, y_end + i * 46), s, font=F(28, "Bold") if i == 0 else f, fill=(236, 238, 240) if i == 0 else (205, 210, 214))
im2.save(os.path.join(OUT, "v006A-2-technical.png")); print("BOARD v006A-2", im2.size)
