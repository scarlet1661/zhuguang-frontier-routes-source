# ART-GP-002 / 005B formal cargo labels (Claude): annotated sheet of the delivered atlas - every cell outlined and keyed with its UE
# UV rect, plus one P2 and one P3 cell enlarged with the contract zones (colour band, icon cell, blank text area) drawn over them.
# Usage: python atlas_sheet.py <staging dir> <font dir> <out png>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
ST, FONTS, OUT = sys.argv[1:4]
def F(px, w="Regular"): return ImageFont.truetype(os.path.join(FONTS, "HarmonyOS_Sans_SC_%s.ttf" % w), px)
T = json.load(open(os.path.join(ST, "data", "uv-table.json"), encoding="utf-8")); A = Image.open(os.path.join(ST, "textures", T["atlas"])).convert("RGB")
k = .5; AW = int(A.width * k); cv = Image.new("RGB", (AW + 1180, max(AW, 1700) + 120), (16, 20, 24)); d = ImageDraw.Draw(cv)
d.text((20, 26), "货签图集 T_CargoLabel_Atlas_BC · 2048 × 2048 · sRGB · 每厘米 20 像素 · 单元四周 32 像素扩边（缩小 50% 显示）", font=F(22, "Medium"), fill=(232, 239, 236))
d.text((20, 58), "单元 = 看者看到的整张货签：底板、细边框、货品色条（辅助）、ART-GP-002 图标；文字区只留底板，中文 / 件数由 Codex 运行时绘制。neutral = 未知或混合货类。", font=F(15), fill=(169, 188, 186))
cv.paste(A.resize((AW, AW), Image.LANCZOS), (20, 100))
for key, c in T["cells"].items():
    x0, y0, x1, y1 = [20 + v * k if i % 2 == 0 else 100 + v * k for i, v in enumerate(c["rect_px"])]
    d.rectangle([x0, y0, x1, y1], outline=(240, 180, 94), width=2); d.text((x0 + 4, y1 - 4), key, font=F(13, "Medium"), fill=(240, 180, 94), anchor="lb")
x = AW + 50; y = 110
d.text((x, y), "UV 表（UE 约定：左上原点，v 向下；AtlasUV = uv[0:2] + UV0 × (uv[2:4] − uv[0:2])）", font=F(15, "Medium"), fill=(232, 239, 236)); y += 32
for key, c in T["cells"].items():
    d.text((x, y), "%-12s  u %.6f – %.6f   v %.6f – %.6f" % (key, c["uv"][0], c["uv"][2], c["uv"][1], c["uv"][3]), font=F(13), fill=(169, 188, 186)); y += 22
y += 20
ZC = {"colourBand": (128, 136, 140), "iconCell": (94, 211, 197), "textSafe": (236, 240, 238)}
for key, scale in (("P2.food", 1.6), ("P3.parts", 1.2)):
    c = T["cells"][key]; x0, y0, x1, y1 = c["rect_px"]; crop = A.crop((x0, y0, x1, y1)); W, H = int(crop.width * scale), int(crop.height * scale)
    cv.paste(crop.resize((W, H), Image.LANCZOS), (x, y + 26)); d.text((x, y + 10), "%s · 约定分区叠加（青 = 图标格，白 = 空白文字区，灰 = 色条）" % key, font=F(14, "Medium"), fill=(232, 239, 236))
    for z, col in ZC.items():
        a, b_, c_, e = c["zones_px"][z]; r = [x + (a - x0) * scale, y + 26 + (b_ - y0) * scale, x + (c_ - x0) * scale - 1, y + 26 + (e - y0) * scale - 1]
        d.rectangle(r, outline=col, width=2)
    y += H + 60
qa = T["qaSummary"]; d.text((x, y), "自检：12 个单元文字区全为底板色、图标墨迹全在图标格内、色条颜色正确：%s；扩边逐像素复制：%s" % (qa["allCellsPass"], qa["gutterEdgeReplicated"]), font=F(14), fill=(169, 188, 186))
cv = cv.crop((0, 0, cv.width, max(100 + AW + 20, y + 40))); cv.save(OUT); print("SHEET_OK", OUT)
