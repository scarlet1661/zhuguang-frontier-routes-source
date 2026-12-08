# ART-GP-006D r5 (Claude): review boards from the r5 CPU renders - same camera / exposure per row, columns r1 | A | B; crop details at 2x
# (nearest) of the places MAIN-181 named; a parameter table. PIL only. Usage: python compose_r5.py <renders dir> <out dir> <font ttf>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
RD, OUT, FONT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); F = lambda s: ImageFont.truetype(FONT, s)
COLS = [("old", "r1（现交付）"), ("A", "A：距离淡出 + 边带随距加宽"), ("B", "B：沿台地等高线田块（建议）")]
VIEWS = [("close_riser", "近景 · 台地护坡（岩石 / 底土，田块不变）"), ("close_field", "近景 · 一号台地耕地，眼高 1.6 m"), ("walk_terraces", "步行 · 一号台地，眼高 1.6 m"),
         ("top_120m", "120 m 正交俯视（相机高 600 m：A / B 按距离已淡出作物行）"), ("oblique_200m", "200 m 斜视（高 45 m，r4 摩尔纹机位）"), ("top_600m", "600 m 正交俯视（田块布局）"),
         ("approach", "进近（0, −430, 150），约 450 m"), ("far_oblique", "约 2 km 进近斜视")]
FOOT = "Blender Cycles CPU 预览，每像素 48 采样：看不出 GPU 闪烁，不代表 Unreal 实机通过；远景里样板 6 块与其余地形的材质交界不是几何裂缝；温室 G1、河面 W1 三列相同"
def board(views, title, name, pw=620):
    ph = pw * 9 // 16; W = 3 * (pw + 10) + 210; H = 60 + len(views) * (ph + 10) + 40; im = Image.new("RGB", (W, H), (246, 246, 242)); d = ImageDraw.Draw(im)
    d.text((12, 10), title, font=F(19), fill=(20, 30, 34))
    for j, (_, t) in enumerate(COLS): d.text((210 + j * (pw + 10), 38), t, font=F(15), fill=(20, 30, 34))
    for i, (v, t) in enumerate(views):
        y = 60 + i * (ph + 10); d.multiline_text((12, y + 4), "\n".join(t[k:k + 11] for k in range(0, len(t), 11)), font=F(14), fill=(20, 30, 34), spacing=4)
        for j, (k, _) in enumerate(COLS): im.paste(Image.open(os.path.join(RD, "%s_%s.png" % (v, k))).resize((pw, ph), Image.LANCZOS), (210 + j * (pw + 10), y))
    d.text((12, H - 30), FOOT, font=F(13), fill=(90, 98, 106)); im.save(os.path.join(OUT, name)); return name
made = [board(VIEWS[:4], "ART-GP-006D r5 · 同机位 / 同曝光 / 同灯光对照（1 / 2）：近景、步行、120 m", "v006D-5-compare-1.png"),
        board(VIEWS[4:], "ART-GP-006D r5 · 同机位 / 同曝光 / 同灯光对照（2 / 2）：200 m 斜视、600 m 俯视、进近、2 km", "v006D-5-compare-2.png")]
CROPS = [("oblique_200m", (0, 470, 640, 830), "200 m 斜视 · 下方田块（r1 细密行纹 / 摩尔纹处）"), ("walk_terraces", (300, 500, 1100, 760), "步行 · 30–150 m 的田面"),
         ("top_600m", (560, 150, 1200, 510), "600 m 俯视 · 田块布局"), ("far_oblique", (440, 260, 1120, 460), "2 km · 台地田块")]
cw = 560; rows = []
for v, box, t in CROPS:
    c = [Image.open(os.path.join(RD, "%s_%s.png" % (v, k))).crop(box) for k, _ in COLS]; s = cw / c[0].width; rows.append((t, [x.resize((cw, int(x.height * s)), Image.NEAREST) for x in c]))
H = 60 + sum(r[1][0].height + 34 for r in rows) + 30; im = Image.new("RGB", (3 * (cw + 10) + 12, H), (246, 246, 242)); d = ImageDraw.Draw(im)
d.text((12, 10), "ART-GP-006D r5 · 裁切细节（最近邻放大，原渲染像素）：r1 | A | B", font=F(19), fill=(20, 30, 34)); y = 50
for t, c in rows:
    d.text((12, y), t, font=F(15), fill=(20, 30, 34)); y += 26
    for j, x in enumerate(c): im.paste(x, (12 + j * (cw + 10), y))
    y += c[0].height + 8
d.text((12, H - 26), FOOT, font=F(12), fill=(90, 98, 106)); im.save(os.path.join(OUT, "v006D-5-crops.png")); made.append("v006D-5-crops.png")
P = [("作物行淡出 fade", "smoothstep(60, 200, 相机距离 m)；Unreal 另取 max(该值, 1 − smoothstep(2, 4, 0.727 m / 像素足迹 m))", "0 = 全细节，1 = 层平均"),
     ("淡出对象", "耕地 BaseColor → 层平均线性 (0.0960, 0.1006, 0.0286)；粗糙度 → 0.807；高度 → 0.360；法线强度 1 − fade", "只动耕地层"),
     ("田块边带", "宽度 0.24–0.56 m × kE，kE = max(1, 距离 / 150 m)；强度 0.85 / kE；颜色线性 (0.165, 0.108, 0.062)", "远处保留田块轮廓、不出高反差细线"),
     ("B 田块环带", "T_QH_ParcelBands_LUT：按站点半径 1 m / 像素；台地平台上每带 24–48 m 宽，护坡自成一带", "原点 = 台地中心"),
     ("B 沿弧切段", "段长 80–200 m（每带一个基准），t = (a + Aw·sin(2π(a/Pw + φ))) / L + o，a = ψ·ρ", "ψ 从起伏方位 150° 量起，断点在 330°（无耕地）"),
     ("B 行向", "约 71 % 顺等高线，约 29 % 径向；每块 ±4° 抖动、行相位随机", "法线 XY 随行框架转角 Φ 旋转"),
     ("新增贴图", "T_QH_ParcelBands_LUT 2048×1、T_QH_ParcelRandom_LUT 256×256，8 位线性 RGBA，最近邻 / 无 mip / 不压缩", "r1 的 18 张 2K 贴图全部不变"),
     ("不变", "R 岩石 / G 耕地 / B 湿地权重、HeightLerp c = 0.35 与端点、站点坐标、DirectX 法线约定、宏观 / 防平铺、湿地积水规则", "无位移 / WPO，不改地形与碰撞")]
im = Image.new("RGB", (1500, 70 + 74 * len(P)), (246, 246, 242)); d = ImageDraw.Draw(im); d.text((12, 10), "ART-GP-006D r5 · 参数表（单位：米；距离 = 相机到像素的距离）", font=F(19), fill=(20, 30, 34))
for i, (k, v, n) in enumerate(P):
    y = 50 + i * 74; d.rectangle((12, y, 1488, y + 68), outline=(200, 200, 196)); d.text((22, y + 8), k, font=F(16), fill=(20, 30, 34))
    d.text((200, y + 8), v, font=F(14), fill=(30, 40, 44)); d.text((200, y + 38), n, font=F(13), fill=(90, 98, 106))
im.save(os.path.join(OUT, "v006D-5-params.png")); made.append("v006D-5-params.png"); print("COMPOSE_OK", made)
