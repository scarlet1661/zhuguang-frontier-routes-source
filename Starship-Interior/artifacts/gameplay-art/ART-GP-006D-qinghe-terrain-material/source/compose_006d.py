# ART-GP-006D (Claude): review boards of the terrain material sample (PIL only).
#   board 1  before / after at close-up, walking and approach distance (same light and exposure)
#   board 2  tiling and far-distance checks (orthographic 120 m / 600 m, ~2 km oblique) and the swatch
#   board 3  the texture set: per layer base colour, roughness, normal, height, a 3 x 3 tiling of the base colour, plus macro and parcels
# Usage: python compose_006d.py <staging> <renders dir> <font ttf>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
ST, RD, FONT = sys.argv[1:4]; F = lambda s: ImageFont.truetype(FONT, s); BD = os.path.join(ST, "boards"); os.makedirs(BD, exist_ok=True)
TS = json.load(open(os.path.join(ST, "data", "texture-stats.json"), encoding="utf-8"))
CAP = {"close_riser": "近景 · 第一级陡坎（az 213°，人眼 1.6 m）：底层 / 岩石 / 耕地", "close_wet": "近景 · 河岸湿地（x 1000 m，人眼 1.6 m）",
       "walk_terraces": "步行距离 · 坪外平地看台地（30–400 m）", "walk_river": "步行距离 · 河谷看河岸（20–250 m）", "approach": "进近距离 · (0, −430, 150) → 坪心",
       "top_120m": "平铺检查 · 正交俯视 120 m 宽", "top_600m": "平铺检查 · 正交俯视 600 m 宽（台地田块）", "far_oblique": "远距离 · 约 2 km 斜视（样板区与原预览区并存）",
       "swatch_old": "", "swatch": "小样网格 64 × 24 m（底层 | 岩石含 45° 坡 | 耕地 | 湿地；上方 1/3 权重减半露出底层）"}
def board(views, title, out):
    tw, th = 780, 439; im = Image.new("RGB", (2 * tw + 60, 120 + len(views) * (th + 52)), (246, 246, 242)); d = ImageDraw.Draw(im)
    d.text((20, 16), title, font=F(22), fill=(20, 30, 34)); d.text((20, 52), "左：当前预览材质（顶点色着色）  右：样板材质 M_QH_TerrainSample；同光照、同曝光（AgX MHC，曝光 0，太阳 3.2，天空 0.9）。Blender Cycles CPU，不是 Unreal 实机", font=F(16), fill=(70, 80, 84))
    for r, v in enumerate(views):
        y = 90 + r * (th + 52)
        for k, mode in enumerate(("old", "new")):
            p = os.path.join(RD, "%s_%s.png" % (v, mode)); im.paste(Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS), (20 + k * (tw + 20), y))
        d.text((20, y + th + 8), CAP[v], font=F(18), fill=(20, 30, 34))
    im.save(os.path.join(BD, out)); print("BOARD", out)
board(["close_riser", "close_wet", "walk_terraces", "walk_river", "approach"], "ART-GP-006D 青禾地形材质样板 · 近景 / 步行距离 / 进近距离对比", "v006D-1-distances.png")
board(["top_120m", "top_600m", "far_oblique", "swatch"], "ART-GP-006D 青禾地形材质样板 · 平铺与远距离检查、小样网格", "v006D-2-tiling-far.png")
S = 300; TX = os.path.join(ST, "textures"); L = ["Base", "Rock", "Field", "Wet"]
im = Image.new("RGB", (5 * (S + 16) + 220, 120 + 4 * (S + 46) + S + 60), (246, 246, 242)); d = ImageDraw.Draw(im)
d.text((20, 16), "ART-GP-006D 贴图组（2048²；程序生成，无外部图片）· 每行：基础色 / 粗糙度 / 法线（DirectX）/ 高度（仅混合用）/ 基础色 3×3 平铺", font=F(20), fill=(20, 30, 34))
for r, l in enumerate(L):
    y = 60 + r * (S + 46); st = TS["layers"][l]
    for k, suf in enumerate(("BC", "R", "N", "H")):
        a = Image.open(os.path.join(TX, "T_QH_%s_%s_2k.png" % (l, suf))); a = a.convert("RGB") if a.mode != "I;16" else a.point(lambda v: v / 257).convert("RGB")
        im.paste(a.resize((S, S), Image.LANCZOS), (20 + k * (S + 16), y))
    t = Image.new("RGB", (3 * S, 3 * S)); s_ = Image.open(os.path.join(TX, "T_QH_%s_BC_2k.png" % l)).convert("RGB").resize((S, S), Image.LANCZOS)
    for a in range(3):
        for b in range(3): t.paste(s_, (a * S, b * S))
    im.paste(t.resize((S, S), Image.LANCZOS), (20 + 4 * (S + 16), y))
    d.text((20, y + S + 6), "%s · 平铺 %g m · 平均基础色 sRGB %s · 粗糙度均值 %.2f · 单块低频反差 %.3f · 接缝比 %s" % (l, st["tileM"], tuple(st["meanBaseColorSRGB8"]), st["meanRoughness"], st["tileLowFrequencyContrast"], tuple(st["seamRatioUV"])), font=F(15), fill=(20, 30, 34))
y = 60 + 4 * (S + 46)
for k, (f, cap) in enumerate((("T_QH_Macro_1k.png", "宏观变化 400 m（R 大斑 / G 中 / B 细）"), ("T_QH_FieldParcel_2k.png", "田块 240 m（R 随机 / G 距边 / B 随机）"))):
    im.paste(Image.open(os.path.join(TX, f)).convert("RGB").resize((S, S), Image.LANCZOS), (20 + k * (S + 16), y)); d.text((20 + k * (S + 16), y + S + 6), cap, font=F(15), fill=(20, 30, 34))
im.save(os.path.join(BD, "v006D-3-textures.png")); print("BOARD v006D-3-textures.png")
