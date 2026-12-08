# ART-GP-006D r4 (Claude): board of the glass / water option previews (rows = views, columns = options) and a sheet of the two water
# normal maps (512 px style check beside the 1K result). Usage: python compose_glass_water.py <renders dir> <water512 dir> <water1024 dir> <out dir> <font ttf>
import sys, os
from PIL import Image, ImageDraw, ImageFont
RD, W5, W1, OUT, FONT = sys.argv[1:6]; F = lambda s: ImageFont.truetype(FONT, s); os.makedirs(OUT, exist_ok=True)
ROWS = [("gh_eye", "温室 · 台地上人眼约 75 m", ("G0", "G1", "G2")), ("gh_oblique", "温室 · 斜上方约 200 m（高 45 m）", ("G0", "G1", "G2")),
        ("river_bank", "河面 · 河岸人眼约 110 m", ("W0", "W1", "W3")), ("river_high", "河面 · 斜上方约 600 m", ("W0", "W1", "W3"))]
CAP = {"G0": "G0 当前预览玻璃", "G1": "G1 不透明假玻璃（推荐）", "G2": "G2 半透明 0.30", "W0": "W0 当前预览水面", "W1": "W1 单层水的 Blender 近似（推荐）", "W3": "W3 远景不透明"}
tw, th = 640, 360; im = Image.new("RGB", (3 * tw + 80, 110 + len(ROWS) * (th + 70)), (246, 246, 242)); d = ImageDraw.Draw(im)
d.text((20, 16), "ART-GP-006D r4 · 温室玻璃与河面方案 CPU 小样（同光照同曝光；Blender Cycles CPU，非 Unreal 实机，无法复现 UE 单层水和半透明排序）", font=F(20), fill=(20, 30, 34))
d.text((20, 50), "地形为 006D 样板材质（同样只在 6 块样板地形上）；河面 W1 使用本包涟漪 3 m + 长波 11 m 法线，静帧不含流动", font=F(15), fill=(70, 80, 84))
for r, (v, cap, opts) in enumerate(ROWS):
    y = 84 + r * (th + 70); d.text((20, y), cap, font=F(17), fill=(20, 30, 34))
    for k, o in enumerate(opts):
        x = 20 + k * (tw + 20); im.paste(Image.open(os.path.join(RD, "%s_%s.png" % (v, o))).convert("RGB").resize((tw, th), Image.LANCZOS), (x, y + 26)); d.text((x, y + 26 + th + 4), CAP[o], font=F(15), fill=(20, 30, 34))
im.save(os.path.join(OUT, "v006D-4-glass-water.png"))
S = 360; sh = Image.new("RGB", (4 * (S + 16) + 24, S + 80), (246, 246, 242)); d = ImageDraw.Draw(sh)
d.text((16, 12), "河面细节法线（DirectX，切线空间，四方连续）· 512 px 风格核对 / 1K 成品", font=F(17), fill=(20, 30, 34))
for k, (dirp, n, s) in enumerate(((W5, "Ripple", "512"), (W1, "Ripple", "1k"), (W5, "Swell", "512"), (W1, "Swell", "1k"))):
    sh.paste(Image.open(os.path.join(dirp, "T_QH_Water%s_N_%s.png" % (n, s))).convert("RGB").resize((S, S), Image.LANCZOS), (16 + k * (S + 16), 44))
    d.text((16 + k * (S + 16), 48 + S), "%s %s（%s）" % (n, s, "平铺 3 m" if n == "Ripple" else "平铺 11 m"), font=F(14), fill=(20, 30, 34))
sh.save(os.path.join(OUT, "water-normals-sheet.png")); print("COMPOSE_GW_OK")
