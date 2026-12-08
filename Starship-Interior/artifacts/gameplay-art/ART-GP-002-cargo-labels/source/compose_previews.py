# ART-GP-002 / 005B formal cargo labels (Claude): preview boards from render_previews.py - the delivered quads and atlas on the real
# crates (board 1), close-ups and the single-sided front / back proof (board 2). Mock runtime text is marked as such.
# Usage: python compose_previews.py <render dir> <font dir> <out dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
R, FONTS, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
def F(px, w="Regular"): return ImageFont.truetype(os.path.join(FONTS, "HarmonyOS_Sans_SC_%s.ttf" % w), px)
INK, SUB = (232, 239, 236), (169, 188, 186)
NOTE = ("Blender Cycles（CPU）· 货箱 = 运行时货箱网格（只读）· 货签 = 本次交付的 FBX 与图集，按 MAIN-163 约定坐标放置，单面（背面透明）。"
        "货签上的中文和件数是【示意】，模拟 Codex 运行时文字，不在交付贴图里。不是 Unreal 实机。")
def board(name, title, shots, cols=2):
    TW, TH = 900, 675; rows = (len(shots) + cols - 1) // cols
    cv = Image.new("RGB", (cols * (TW + 20) + 20, rows * (TH + 52) + 120), (16, 20, 24)); d = ImageDraw.Draw(cv)
    d.text((20, 30), title, font=F(22, "Medium"), fill=INK); d.text((20, 64), NOTE, font=F(14), fill=SUB)
    for i, (f, cap) in enumerate(shots):
        x, y = 20 + (i % cols) * (TW + 20), 100 + (i // cols) * (TH + 52)
        cv.paste(Image.open(os.path.join(R, f + ".png")).convert("RGB").resize((TW, TH), Image.LANCZOS), (x, y)); d.text((x, y + TH + 24), cap, font=F(15), fill=SUB, anchor="lm")
    cv.save(os.path.join(OUT, name)); print("BOARD", name)
board("LBL_board_crates.png", "正式货签 · 真实货箱上的 P2（通道面）/ P3（端面）",
      [("PV1_S1_food_3q", "S1 supplies secured · 食品：P2 + P3"), ("PV2_S1_medicine_back3q", "S1 medical loose · 药品：背面 −Y / −X，同一套四边形转 yaw"),
       ("PV3_L4_parts_3q", "L4 equipment secured · 配件：7 字名称在 P2 截断加省略号，P3 放得下全称（示意）"), ("PV4_S1_neutral_3q", "S1 trade secured · 未知 / 混合货类：中性底板、无图标"),
       ("PV5_S1_ore_3q", "S1 equipment secured · 矿料（石脊矿港封装矿料）")])
board("LBL_board_detail.png", "正式货签 · 近景与单面（正 / 反）",
      [("PV6_P2_closeup", "P2 近景：图标格 + 空白文字区（示意文字在货签前 1 mm 的文字平面）"), ("PV7_P3_closeup", "P3 近景：图标居中在上，文字区在下"),
       ("PV8_quads_front", "两个四边形单独放：正面（看者右方 −Y：左 P3，右 P2）"), ("PV9_quads_back", "同一位置从背后看：单面，背面不渲染（没有背板 / 厚度）")])
