# Cargo-label mounting-face PROPOSAL (Claude): dimensioned front views of the candidate faces, drawn straight from crate-faces.json
# (runtime-cargo-bindings bounds, UE cm). Existing parts in grey / amber / dark, straps tan, candidates as coloured outlines.
# Usage: python face_drawing.py <crate-faces.json> <font dir> <out png>
import json, sys, os
from PIL import Image, ImageDraw, ImageFont
D = json.load(open(sys.argv[1], encoding="utf-8")); FONTS, OUT = sys.argv[2:4]
def F(px, w="Regular"): return ImageFont.truetype(os.path.join(FONTS, "HarmonyOS_Sans_SC_%s.ttf" % w), px)
BG, INK, SUB, FAINT = (12, 21, 25), (232, 239, 236), (169, 188, 186), (100, 119, 122)
COL = {"steel rim": (150, 156, 157), "amber tag": (146, 106, 57), "securing strap": (156, 121, 71)}
CAND = {"P1_plate": ((94, 211, 197), "P1"), "P2_panel": ((240, 180, 94), "P2"), "P3_end": ((214, 120, 220), "P3")}
S = 8.0                                                                                        # px per cm
cv = Image.new("RGB", (2480, 1240), BG); d = ImageDraw.Draw(cv)
d.text((30, 34), "货签安装面提案 · 候选箱面正视尺寸图（提案，待 Codex 冻结；数据取自 runtime-cargo-bindings.json，单位 cm）", font=F(24, "Medium"), fill=INK, anchor="lm")
def face(x0, y0, title, proto, which):
    f = D["faces"][proto]; W, H = f["aisleFace_cm"] if which == "aisle" else f["endFace_cm"]
    items = f["aisleItems"] if which == "aisle" else f["endItems"]
    def P(u, v): return (x0 + (u + W / 2) * S, y0 + (H - v) * S)
    d.text((x0, y0 - 46), title, font=F(18, "Medium"), fill=INK, anchor="lm")
    d.text((x0, y0 - 22), "%s 面 %.1f × %.1f" % ("通道" if which == "aisle" else "端", W, H), font=F(14), fill=SUB, anchor="lm")
    d.rectangle([P(-W / 2, H), P(W / 2, 0)], fill=(52, 64, 72), outline=(120, 132, 138), width=2)
    for it in items:
        if it["v"][0] >= H - .01: continue                                                    # straps lying on top
        role = it["role"]; c = COL.get(role, (24, 36, 40) if "plate" in role else (90, 90, 90))
        d.rectangle([P(it["u"][0], it["v"][1]), P(it["u"][1], it["v"][0])], fill=c)
    for k, (c, short) in CAND.items():
        r = f["candidates"][k]
        if (which == "aisle") != r["face"].startswith("aisle"): continue
        a, b = P(r["u"][0], r["v"][1]), P(r["u"][1], r["v"][0]); d.rectangle([a, b], outline=c, width=3)
        xr = P(W / 2, 0)[0] + 14; ym = (a[1] + b[1]) / 2                                     # note outside the face, leader to the box
        d.line([(b[0], ym), (xr - 4, ym)], fill=c, width=1)
        d.text((xr, ym - 8), "%s %g×%g" % (short, r["size_cm"][0], r["size_cm"][1]), font=F(14, "Medium"), fill=c, anchor="lm")
        d.text((xr, ym + 10), "v %.1f–%.1f · 间隙 %.2f" % (r["v"][0], r["v"][1], r["minGapToExistingParts_cm"]), font=F(12), fill=SUB, anchor="lm")
    yb = y0 + H * S + 18; d.line([P(-W / 2, 0)[0], yb, P(W / 2, 0)[0], yb], fill=FAINT, width=1); d.text(((P(-W / 2, 0)[0] + P(W / 2, 0)[0]) / 2, yb + 12), "%.1f" % W, font=F(13), fill=FAINT, anchor="mm")
    xl = x0 - 18; d.line([xl, P(0, H)[1], xl, P(0, 0)[1]], fill=FAINT, width=1); d.text((xl - 6, (P(0, H)[1] + P(0, 0)[1]) / 2), "%.1f" % H, font=F(13), fill=FAINT, anchor="rm")
face(80, 140, "S1 箱（supplies / medical / trade / equipment 同形）", "supplies_S1_secured", "aisle")
face(80, 720, "S1 箱 · 端面", "supplies_S1_secured", "end")
face(780, 140, "L4 箱（equipment）", "equipment_L4_secured", "aisle")
face(1420, 140, "L4 箱 · 端面", "equipment_L4_secured", "end")
notes = ["· 通道面 = 箱体局部 ±Y 面：在货舱里朝向中间通道；Unity 原版在这里的深色牌（cmat_0001）上放「货物 / 1 U」文字，Unreal 现未生成这段文字。",
         "· 端面 = 箱体局部 ±X 面：货舱里与相邻一排相贴，只有铺位两端外露；装在货梯 / 搬运车上时朝向港口步行线一侧。",
         "· P1 = 直接用现有深色牌（16×5）；P2 = 琥珀牌与深色牌之间的新牌（26×9，离现有件 ≥ 0.87）；P3 = 端面新牌（30×20）。都在上下钢边之间，P1/P2 在两条固定带内侧。",
         "· 灰 = 钢边；暗 = 深色牌；琥珀 = 琥珀牌；黄褐 = 固定带（secured 版才有）。间隙 = 候选框到同面现有件的最小距离。"]
for i, t in enumerate(notes): d.text((780, 1060 + i * 30), t, font=F(14), fill=SUB, anchor="lm")
cv.save(OUT); print("FACE_OK", OUT)
