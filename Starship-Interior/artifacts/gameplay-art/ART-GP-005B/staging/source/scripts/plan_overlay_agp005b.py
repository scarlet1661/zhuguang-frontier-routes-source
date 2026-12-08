# ART-GP-005B (Claude): label the two top-down preview renders as alignment plans. Draws Codex's graybox boxes, the K-01 flight
# envelope, the boarding / freight reserve band and the approach, straight from build.json (interface numbers verbatim).
# Cameras (render_agp005b.py): top_ortho centre (0,0) 150 m / 1800 px; top_service centre (x 2, y 8) 46 m / 1600 px; both rotated so
# K-01's nose (+UE X = Blender +y) points right and the boarding side (+UE Y = Blender +x) points down.
# Usage: python plan_overlay_agp005b.py <staging dir> <font dir>
import os, sys, json
from PIL import Image, ImageDraw, ImageFont
STAGE, FONTS = sys.argv[1:3]; B = json.load(open(os.path.join(STAGE, "data", "build.json"), encoding="utf-8")); I = B["interface_ue_cm"]
def F(px, w="Regular"): return ImageFont.truetype(os.path.join(FONTS, "HarmonyOS_Sans_SC_%s.ttf" % w), px)
INK, SUB, FAINT, AMBER, TEAL, RED, CYAN, MAG = (232, 239, 236), (169, 188, 186), (110, 128, 130), (240, 180, 94), (94, 211, 197), (236, 96, 84), (110, 190, 240), (214, 120, 220)
def U(X, Y): return (Y / 100.0, X / 100.0)                     # UE cm -> Blender (x, y)
def panel(src, out, cx, cy, width_m, title, tags, notes):
    im = Image.open(os.path.join(STAGE, "previews", src)).convert("RGB"); W, H = im.size; S = W / width_m
    top, bottom = 70, 40 + 30 * len(notes)
    cv = Image.new("RGB", (W, H + top + bottom), (11, 20, 24)); ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)   # plan marks clip to the render
    def P(x, y): return (W / 2 + (y - cy) * S, H / 2 + (x - cx) * S)
    def dashed_rect(x0, x1, y0, y1, col, w=2, dash=10):
        pts = [P(x0, y0), P(x0, y1), P(x1, y1), P(x1, y0), P(x0, y0)]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            L = max(1, ((bx - ax) ** 2 + (by - ay) ** 2) ** .5); n = int(L // dash)
            for k in range(0, n, 2):
                t0, t1 = k / n, min(1, (k + 1) / n); d.line([(ax + (bx - ax) * t0, ay + (by - ay) * t0), (ax + (bx - ax) * t1, ay + (by - ay) * t1)], fill=col, width=w)
    def ubox(c, h, col, w=2):
        (x0, y0), (x1, y1) = U(c[0] - h[0], c[1] - h[1]), U(c[0] + h[0], c[1] + h[1]); dashed_rect(x0, x1, y0, y1, col, w)
    ubox(I["pad"]["center"], I["pad"]["half"], CYAN, 2)
    for v in I["fences"].values(): ubox(v["center"], v["half"], CYAN, 1)
    ubox(I["service"]["center"], I["service"]["half"], MAG, 2)
    hc = [(a + b) / 2 for a, b in zip(I["hullMin"], I["hullMax"])]; hh = [(b - a) / 2 for a, b in zip(I["hullMin"], I["hullMax"])]; ubox(hc, hh, RED, 2)
    (x0, y0), (x1, y1) = U(I["hullMin"][0] - 130, I["reservedBoardingY"][0]), U(I["hullMax"][0] + 130, I["reservedBoardingY"][1]); dashed_rect(x0, x1, y0, y1, AMBER, 2, 14)
    for p, col in ((I["serviceSample"], MAG), (I["stand"], TEAL), (I["roverHome"], AMBER)):
        x, y = U(p[0], p[1]); q = P(x, y); d.ellipse([q[0] - 5, q[1] - 5, q[0] + 5, q[1] + 5], outline=col, width=2)
    for (x, y, text, dx, dy, col) in tags:
        a = P(x, y); b = (a[0] + dx, a[1] + dy); d.line([a, b], fill=col, width=2); d.ellipse([a[0] - 3, a[1] - 3, a[0] + 3, a[1] + 3], fill=col)
        f = F(14, "Medium"); tw = d.textlength(text, font=f); bx = b[0] - (tw + 14 if dx < 0 else 0)
        d.rounded_rectangle([bx, b[1] - 12, bx + tw + 14, b[1] + 12], 5, fill=(16, 28, 33), outline=col); d.text((bx + 7, b[1]), text, font=f, fill=col, anchor="lm")
    cv.paste(Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB"), (0, top)); d = ImageDraw.Draw(cv)
    d.text((24, 36), title, font=F(22, "Medium"), fill=INK, anchor="lm")
    d.text((W - 24, 36), "Blender 预览渲染 + 接口叠加，非 Unreal 实机", font=F(14), fill=FAINT, anchor="rm")
    for i, t in enumerate(notes): d.text((24, top + H + 26 + i * 30), t, font=F(14), fill=SUB if not t.startswith("  ") else FAINT, anchor="lm")
    cv.save(os.path.join(STAGE, "previews", out)); print("PLAN_OK", out)
LEG = "图例：青色虚线 = Codex 灰盒盒体（地坪 / 四边护栏）；品红 = 服务台盒体与 E 采样点；红虚线 = K-01 飞行包络；琥珀虚线 = 登船 / 货运保留带（UE Y 300–3000）；青圈 = 站位；琥珀圈 = 搬运车回位点"
panel("GP5B_top_ortho.png", "GP5B_plan_overall.png", 0, 0, 150, "ART-GP-005B · 石脊矿港（mine_surface）港区可视模块 · 俯视（船头朝右，下方为登船侧 +UE Y）",
      [(25, -45, "SM_AGP005B_Floor：140×120 m 地坪 + 外沿 25 cm；顶点色 B = 矿尘（靠堆场一侧和搬运车通道更重，船下被吹净）", 60, -60, INK),
       (-60, -15, "SM_AGP005B_Fence：80 cm 新泽西式混凝土护墙 + 立柱两道栏，全部在 50 cm×200 cm 护栏盒内", 40, 70, CYAN),
       (-4, -22, "进近 V 形（从 −UE X 进近，同青禾港）", -60, -70, INK), (7.9, 6.8, "着陆框 = 包络 + 1 m，嵌灯 ×10", 60, -80, AMBER),
       (20, 1.6, "货运引导（见服务区放大图）", 90, 60, AMBER), (58.6, -30, "步行界线（距护栏盒内面约 1.1 m）", 50, -50, AMBER),
       (60.5, 6, "护栏外：装车料仓、皮带廊、破碎房（见 GP5B_lane_to_yard.png）", 60, -70, INK)],
      [LEG, "· 地坪、引导、护栏和服务台的接口与 ART-GP-005 青禾港完全相同（Codex 对每个地表港生成同一套 6 个盒体）；远景是矿区专用，全部在护栏外。",
       "· 全部网格 NoCollision；碰撞、航点、交互锚点和地坪高度 −165.5 cm 都是 Codex 现有接口，资源只贴合，不改。"])
panel("GP5B_top_service.png", "GP5B_plan_service.png", 2.0, 8.0, 46, "ART-GP-005B · 服务区放大（船头朝右，下方为登船侧 +UE Y）",
      [(0, 12.2, "机头停止线", -40, -60, INK), (-1.8, 4.5, "起落架接地标记 ×4（多被轮脚遮住）", -60, -90, INK),
       (6.4, -1.2, "货梯落地区：黑黄斜纹框（货梯平台 x 5.62–7.26 m）", -60, 150, AMBER), (9.1, 0, "货箱图标", -90, 140, INK),
       (14, -1.6, "搬运车通道 3.2 m + 指向货梯的 V 形", 80, 120, AMBER), (12, 3.5, "站位圈 = Codex 站位 (350,1200)", 120, 70, TEAL),
       (4.6, 3.6, "梯脚 → 服务台步行引导（青色，V 形指向服务台）", -200, 110, TEAL),
       (12.4, 5.2, "SM_AGP005B_ServiceDesk：加固型，黄色护罩，屏幕下有空白状态显示面（MAIN-157，由代码填数）", 140, -40, MAG),
       (7.72, 3.6, "着陆框在步行线处断开", 60, -120, AMBER)],
      [LEG, "· 引导线全是贴地漆面（高 5 mm，低于包络底面 2 cm）；搬运车 / 货梯 / 舷梯的真实行程仍以 Codex 机构验收为准，漆线只作提示，不是间隙规格。"])
