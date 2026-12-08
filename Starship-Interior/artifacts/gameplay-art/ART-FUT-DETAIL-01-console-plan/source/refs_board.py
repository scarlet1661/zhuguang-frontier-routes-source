# ART-FUT-DETAIL-01 (Claude, plan only): one annotated board made from EXISTING reference images of the cockpit main console - no modelling,
# no rendering, nothing re-lit. Numbered markers point at the "cartoon" sources listed in README section 2. CPU / PIL only, no window.
# Usage: python refs_board.py <game root> <font> <out png>
import sys, os
from PIL import Image, ImageDraw, ImageFont
ROOT, FONT, OUT = sys.argv[1:4]
REFS = [("Unreal 座椅后视（LightingPreview 候选）", "Starship-Unreal-Lab/Automation/Evidence/LightingPreview/20261024-163441-751-Candidate/cockpit.png",
         [(1, 290, 705), (3, 195, 598), (3, 335, 520), (5, 365, 470), (4, 1110, 690), (6, 1310, 790), (7, 800, 330)]),
        ("Blender 左翼近景（v132 标牌证据）", "Starship-Interior/artifacts/freight-art-v132/staging/signage/evidence/renders/after_W3_console_L.png",
         [(1, 700, 780), (2, 640, 690), (3, 505, 470), (3, 705, 430), (5, 1100, 330), (6, 470, 610)]),
        ("Blender 主台正面（v112 渲染）", "Starship-Interior/artifacts/cockpit-urp-v112/renders/after-cockpit-helm.png",
         [(5, 720, 400), (5, 720, 175), (3, 470, 680), (1, 720, 750), (6, 720, 930)])]
LEGEND = ["① 体块：整块实心台体 + 一道大斜切，无分板", "② 边缘：锐角或统一大倒角，缺小倒角高光", "③ 尺度：按钮 / 油门柄偏大，色块像积木",
          "④ 材质：一件一色、一个粗糙度，浅灰发白", "⑤ 屏幕：平板 + 厚平边框，无玻璃层", "⑥ 结构：台下无支撑 / 走线 / 检修盖",
          "⑦ 灯光偏高调（不在本样板，归 Codex）"]
H = 380; F = lambda n: ImageFont.truetype(FONT, n); tiles = []
for title, rel, marks in REFS:
    im = Image.open(os.path.join(ROOT, *rel.split("/"))).convert("RGB"); s = H / im.height; t = im.resize((round(im.width * s), H), Image.LANCZOS); d = ImageDraw.Draw(t)
    for n, x, y in marks:
        cx, cy = x * s, y * s; d.ellipse((cx - 15, cy - 15, cx + 15, cy + 15), fill=(240, 180, 94), outline=(11, 26, 30), width=2); d.text((cx, cy), str(n), font=F(18), fill=(11, 26, 30), anchor="mm")
    tiles.append((title, rel, t))
W = sum(t.width for _, _, t in tiles) + 40 * (len(tiles) + 1); B = Image.new("RGB", (W, H + 420), (9, 15, 18)); d = ImageDraw.Draw(B)
d.text((40, 24), "ART-FUT-DETAIL-01 · 主操控台卡通感来源（只标注现有参考图）", font=F(28), fill=(232, 239, 236))
d.text((40, 66), "尚未制作 · 尚未实机验证 · 未重新渲染", font=F(18), fill=(255, 154, 77)); x = 40
for title, rel, t in tiles:
    d.text((x, 108), title, font=F(17), fill=(169, 188, 186)); B.paste(t, (x, 136)); x += t.width + 40
y = 136 + H + 24
for i, line in enumerate(LEGEND): d.text((40 + (i % 2) * 640, y + (i // 2) * 34), line, font=F(20), fill=(232, 239, 236))
y += 4 * 34 + 10
for _, rel, _ in tiles: d.text((40, y), rel, font=F(14), fill=(100, 119, 122)); y += 22
B.crop((0, 0, W, y + 20)).save(OUT); print("REFS_BOARD_OK", W, y + 20)
