# MAIN-159 fixes (Claude): before / after boards for ART-GP-005 and ART-GP-005B. "Before" = the delivered previews (same render
# script, camera, samples and size); "after" = the fix batch rendered the same way. Crops are 1:1 pixels of the 1600 x 900 frames,
# i.e. the chevrons at their in-frame size. Blender CPU previews, not Unreal.
# Usage: python compose_fix_boards.py <before previews dir> <after renders dir> <prefix GP5|GP5B> <port name> <font dir> <out dir>
import os, sys
from PIL import Image, ImageDraw, ImageFont
BEF, AFT, PRE, PORT, FONTS, OUT = sys.argv[1:7]; os.makedirs(OUT, exist_ok=True)
def F(px, w="Regular"): return ImageFont.truetype(os.path.join(FONTS, "HarmonyOS_Sans_SC_%s.ttf" % w), px)
INK, SUB, FAINT, A1, A2 = (232, 239, 236), (169, 188, 186), (110, 128, 130), (240, 180, 94), (94, 211, 197)
VIEWS = {"stair_to_desk": "舷梯脚看服务台（Codex 指出的机位）", "desk_front": "站位 (350, 1200) 看服务面", "desk_three_quarter": "服务台 3/4 视角（侧面识别）",
         "cargo_lane": "搬运车回位框回看货道 V 形", "top_service": "服务区俯视（箭头形状）",
         "fence_corner": "护栏转角（栏杆转角改为对接、不再重叠）", "approach_start": "进近起点看远景（温室拱肋改为连续拱带）",
         "west_ridges": "左舷护墙转角与远景", "headframe": "井架（横撑改为对接、不再重叠）"}
CROPS = {"stair_to_desk": (700, 560, 1400, 900), "cargo_lane": (900, 560, 1600, 900)}
def board(title, a, b, out, note):
    W, H = a.size; cv = Image.new("RGB", (W * 2 + 30, H + 140), (11, 20, 24)); cv.paste(a, (10, 60)); cv.paste(b, (W + 20, 60)); d = ImageDraw.Draw(cv)
    d.text((14, 30), title, font=F(24, "Medium"), fill=INK, anchor="lm")
    d.text((cv.width - 14, 30), "Blender CPU 预览，非 Unreal 实机", font=F(15), fill=FAINT, anchor="rm")
    d.text((14, H + 84), "改前（已交付预览）", font=F(18, "Medium"), fill=A1, anchor="lm"); d.text((W + 24, H + 84), "改后（MAIN-159 返修批）", font=F(18, "Medium"), fill=A2, anchor="lm")
    d.text((14, H + 116), note, font=F(14), fill=SUB, anchor="lm"); cv.save(out)
for k, t in VIEWS.items():
    pa, pb = os.path.join(BEF, "%s_%s.png" % (PRE, k)), os.path.join(AFT, "%s_%s.png" % (PRE, k))
    if not (os.path.exists(pa) and os.path.exists(pb)): continue
    a, b = Image.open(pa).convert("RGB"), Image.open(pb).convert("RGB")
    board("%s · %s" % (PORT, t), a, b, os.path.join(OUT, "FIX_%s_%s.png" % (PRE, k)),
          "改动：服务台侧面识别；V 形箭头改为单一不重叠形状、磨损集中在边缘 / 车轮轨迹；全部件共面重叠清零（转角对接、隐藏接触面删除）。温室拱肋从粗大的重叠盒改为 30 cm 连续拱带，远看由分段变为细肋。")
    if k in CROPS:
        c = CROPS[k]; board("%s · %s · 1:1 局部（游戏画面原尺寸）" % (PORT, t), a.crop(c), b.crop(c), os.path.join(OUT, "FIX_%s_%s_crop.png" % (PRE, k)),
                            "1600×900 帧的原像素；改前尖角处的深色斑块来自两条臂在尖角重叠共面，改后不再重叠。")
    print("FIX_BOARD", k)
