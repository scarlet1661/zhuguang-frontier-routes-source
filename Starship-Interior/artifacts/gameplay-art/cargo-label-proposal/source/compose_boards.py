# Cargo-label mounting-face PROPOSAL (Claude): one board per camera, variant A (P1 only) next to variant B (P1 + P2 + P3), with
# the measured icon heights (readability.json, pixels at 1920x1080) under each. Blender previews, not Unreal; label text = mock.
# Usage: python compose_boards.py <renders dir> <readability.json> <font dir> <out dir>
import os, sys, json
from PIL import Image, ImageDraw, ImageFont
R, RJ, FONTS, OUT = sys.argv[1:5]; RD = json.load(open(RJ, encoding="utf-8")); os.makedirs(OUT, exist_ok=True)
def F(px, w="Regular"): return ImageFont.truetype(os.path.join(FONTS, "HarmonyOS_Sans_SC_%s.ttf" % w), px)
INK, SUB, FAINT = (232, 239, 236), (169, 188, 186), (110, 128, 130); C = {"P1": (94, 211, 197), "P2": (240, 180, 94), "P3": (214, 120, 220)}
TITLE = {"hold_near": "货舱 · 近：通道内 1.3 m 看左舷前铺位", "hold_F12": "货舱 · Codex Unreal F12 机位（phase 8，UE (−200, 30, 166)，朝后）",
         "hold_far": "货舱 · 远：通道前端看左舷后铺位（约 4 m）", "port_near": "石脊矿港 · 近：步行线上看货梯上的矿料垛（约 4 m）",
         "port_far": "石脊矿港 · 远：服务台站位看货梯（约 6.6 m）", "port_lane": "石脊矿港 · 远：搬运车通道上看货梯（约 9.6 m）"}
for key, title in TITLE.items():
    a, b = os.path.join(R, "LBL_%s_A.png" % key), os.path.join(R, "LBL_%s_B.png" % key)
    if not (os.path.exists(a) and os.path.exists(b)): continue
    A, Bm = Image.open(a).convert("RGB"), Image.open(b).convert("RGB"); W, H = A.size
    cv = Image.new("RGB", (W * 2 + 30, H + 190), (11, 20, 24)); cv.paste(A, (10, 60)); cv.paste(Bm, (W + 20, 60)); d = ImageDraw.Draw(cv)
    d.text((14, 30), title, font=F(24, "Medium"), fill=INK, anchor="lm")
    d.text((cv.width - 14, 30), "提案预览 · Blender CPU，非 Unreal 实机；牌上文字为运行时示意", font=F(15), fill=FAINT, anchor="rm")
    d.text((14, H + 82), "A：只用 P1（现有深色牌 16×5）", font=F(18, "Medium"), fill=C["P1"], anchor="lm")
    d.text((W + 24, H + 82), "B：P1 + P2（通道面新牌 26×9）+ P3（端面新牌 30×20）", font=F(18, "Medium"), fill=C["P2"], anchor="lm")
    s = RD["cameras"][key]["summary"]; y = H + 118
    for i, k in enumerate(("P1", "P2", "P3")):
        v = s[k]; t = "%s：可见 %d 块，图标高 %s px（中位 %s）" % (k, v["visibleLabels"], "%s–%s" % (v["iconPxMin"], v["iconPxMax"]) if v["visibleLabels"] else "—", v["iconPxMedian"] if v["visibleLabels"] else "—")
        d.text((14 + i * 520, y), t, font=F(16), fill=C[k], anchor="lm")
    d.text((14, y + 34), "像素按 1920×1080、水平视角 76°（与 F12 机位相同）计；遮挡用射线检查。ART-GP-002 图标按 24/32 像素设计：≥ 24 px 易辨，16–24 勉强，< 16 难辨。",
           font=F(14), fill=SUB, anchor="lm")
    cv.save(os.path.join(OUT, "LBL_board_%s.png" % key)); print("BOARD_OK", key)
