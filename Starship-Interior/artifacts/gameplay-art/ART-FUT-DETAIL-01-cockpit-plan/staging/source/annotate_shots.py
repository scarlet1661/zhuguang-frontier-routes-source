# ART-FUT-DETAIL-01 (Claude, plan only): annotate EXISTING screenshots of the cockpit main console - M = needs a model change (amber),
# T = material alone can improve it (teal), dashed box = proposed local sample (left wing station). Measured numbers come from
# data/console-measure.json. PIL compositing only: nothing is re-rendered, re-lit or modelled. No window, no GPU.
# Usage: python annotate_shots.py <game root> <font> <out png>
import sys, os
from PIL import Image, ImageDraw, ImageFont
ROOT, FONT, OUT = sys.argv[1:4]
AMBER, TEAL, INK, SUB, BG = (240, 180, 94), (94, 211, 197), (232, 239, 236), (169, 188, 186), (9, 15, 18)
SHOTS = [("Unreal · 座椅后视（LightingPreview 候选）", "Starship-Unreal-Lab/Automation/Evidence/LightingPreview/20261024-163441-751-Candidate/cockpit.png",
          [("M1", 232, 583), ("M1", 430, 548), ("M1", 238, 482), ("M2", 280, 702), ("M2", 470, 612), ("M3", 530, 692), ("M4", 1265, 562), ("M5", 300, 782),
           ("T1", 90, 690), ("T1", 140, 622), ("T3", 370, 470)], (30, 390, 570, 805)),
         ("Unreal · 就座视角（Shipping 验收截图）", "Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/20261026-160235-7b448f62/stellar-10-03.png",
          [("M2", 640, 478), ("M1", 229, 517), ("M1", 1050, 517), ("T3", 900, 610)], None),
         ("Blender · 左翼近景（v132 标牌证据）", "Starship-Interior/artifacts/freight-art-v132/staging/signage/evidence/renders/after_W3_console_L.png",
          [("M1", 505, 468), ("M1", 705, 428), ("M1", 868, 418), ("M1", 1150, 300), ("M2", 640, 692), ("M3", 700, 782), ("M5", 470, 612), ("T2", 960, 650), ("T1", 600, 455)],
          (400, 110, 1230, 892))]
LEGEND = [("模型需要改", AMBER, ["M1 比例：按钮帽 6.5 × 8 cm、旋钮座 9.2 cm 宽 × 7 cm 高、屏框螺钉头约 2 cm、屏侧把手高 34 cm",
                                  "M2 厚度：台面前沿 25 cm 一整块；嵌板 4.5 cm 厚直接叠在台面上；遮光罩是 7.5 cm 平板",
                                  "M3 倒角：台面 112 面、台座 44 面、回边 64 面，只够一道大斜切，没有小倒角高光",
                                  "M4 接缝：没有分板缝；摇杆防尘套是 3 片 1.3 cm 平环", "M5 连接：台面、回边、屏幕看不到支撑、铰接和走线"]),
          ("材质即可改善", TEAL, ["T1 颜色：浅灰台面在座舱灯下发白；米黄按钮像积木", "T2 粗糙度：一件一个值（0.55–0.88），细节强度仅 0.05–0.06，没有磨损和缝内积污",
                                 "T3 屏幕：平板材质（粗糙度 0.8、弱自发光），没有玻璃反射"])]
H = 360; F = lambda n: ImageFont.truetype(FONT, n); tiles = []
def dashed_rect(d, box, col, w=3, dash=12):
    x0, y0, x1, y1 = box
    for x in range(int(x0), int(x1), dash * 2): d.line([(x, y0), (min(x + dash, x1), y0)], fill=col, width=w); d.line([(x, y1), (min(x + dash, x1), y1)], fill=col, width=w)
    for y in range(int(y0), int(y1), dash * 2): d.line([(x0, y), (x0, min(y + dash, y1))], fill=col, width=w); d.line([(x1, y), (x1, min(y + dash, y1))], fill=col, width=w)
for title, rel, marks, box in SHOTS:
    im = Image.open(os.path.join(ROOT, *rel.split("/"))).convert("RGB"); s = H / im.height; t = im.resize((round(im.width * s), H), Image.LANCZOS); d = ImageDraw.Draw(t)
    if box: dashed_rect(d, [v * s for v in box], (255, 255, 255)); d.text((box[0] * s + 6, box[1] * s + 4), "样板：左翼", font=F(15), fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    for code, x, y in marks:
        cx, cy = x * s, y * s; col = AMBER if code[0] == "M" else TEAL; d.rounded_rectangle((cx - 17, cy - 11, cx + 17, cy + 11), 5, fill=col, outline=(11, 26, 30), width=2)
        d.text((cx, cy), code, font=F(14), fill=(11, 26, 30), anchor="mm")
    tiles.append((title, rel, t))
W = sum(t.width for _, _, t in tiles) + 40 * (len(tiles) + 1); B = Image.new("RGB", (W, H + 700), BG); d = ImageDraw.Draw(B)
d.text((40, 22), "ART-FUT-DETAIL-01 · 驾驶舱主操控台：卡通感问题标注", font=F(28), fill=INK)
d.text((40, 62), "尚未制作 · 尚未实机验证 · 只在现有截图上标注，未重新渲染；尺寸取自 Unreal 导入清单", font=F(17), fill=(255, 154, 77)); x = 40
for title, rel, t in tiles: d.text((x, 100), title, font=F(16), fill=SUB); B.paste(t, (x, 126)); x += t.width + 40
y = 126 + H + 22
for head, col, lines in LEGEND:
    d.text((40, y), head, font=F(19), fill=col); y += 30
    for ln in lines: d.text((60, y), ln, font=F(17), fill=INK); y += 27
    y += 8
d.text((40, y), "白色虚线框 = 建议局部样板（左翼操控台）。M4 的摇杆在右翼，只作问题示例。", font=F(16), fill=SUB); y += 34
for _, rel, _ in tiles: d.text((40, y), rel, font=F(13), fill=(100, 119, 122)); y += 20
B.crop((0, 0, W, y + 16)).save(OUT); print("SHOTS_OK", W, y + 16)
