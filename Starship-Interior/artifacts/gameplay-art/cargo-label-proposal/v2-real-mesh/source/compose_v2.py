# Cargo-label PROPOSAL v2 (Claude): one board of the four real-mesh close-ups (render_real.py) with captions. Not a label, not Unreal.
# Usage: python compose_v2.py <render dir> <font dir> <out png>
import sys, os
from PIL import Image, ImageDraw, ImageFont
R, FONTS, OUT = sys.argv[1:4]
def F(px, w="Regular"): return ImageFont.truetype(os.path.join(FONTS, "HarmonyOS_Sans_SC_%s.ttf" % w), px)
BG, INK, SUB = (12, 21, 25), (232, 239, 236), (169, 188, 186)
SHOTS = [("LBL2_S1_secured_3q", "S1 supplies secured · 通道面 +Y 的 P2 + 端面 +X 的 P3（约 2.1 m）"),
         ("LBL2_S1_loose_medical_back3q", "S1 medical loose（浅色箱体）· 背面 −Y / −X，同一套框，u 仍是看者的右方"),
         ("LBL2_L4_secured_3q", "L4 equipment secured · P2 在琥珀牌与深色牌之间；P3 在 111.5 宽端面中央（可选放大）"),
         ("LBL2_S1_P2_closeup", "P2 近看：离琥珀牌 / 深色牌各 0.875，离固定带 1.25；货签面离箱面 1 mm")]
TW, TH = 900, 675; cv = Image.new("RGB", (2 * TW + 60, 2 * (TH + 50) + 110), BG); d = ImageDraw.Draw(cv)
d.text((20, 30), "货签安装面 v2 · 真实箱体网格上的 P2 / P3 提案框（Blender Cycles CPU，不是 Unreal；框内只有分区线，不是货签）", font=F(22, "Medium"), fill=INK, anchor="lm")
d.text((20, 62), "青 = 图标格 · 白虚线 = 空白运行时文字区 · 灰 = 货品色条 · 橙 / 紫 = P2 / P3 外框。网格取自 batch_004 / batch_005 只读导入，按 UE 左手系换到 Blender（B = X, −Y, Z），左右与 UE 相机一致。",
       font=F(14), fill=SUB, anchor="lm")
for i, (name, cap) in enumerate(SHOTS):
    x, y = 20 + (i % 2) * (TW + 20), 100 + (i // 2) * (TH + 50)
    cv.paste(Image.open(os.path.join(R, name + ".png")).convert("RGB").resize((TW, TH), Image.LANCZOS), (x, y))
    d.text((x, y + TH + 22), cap, font=F(15), fill=SUB, anchor="lm")
cv.save(OUT); print("BOARD_OK", OUT)
