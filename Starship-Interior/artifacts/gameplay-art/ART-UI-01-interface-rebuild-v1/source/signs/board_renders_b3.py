# ART-UI-01 batch 3 (Claude): before / after boards of the CPU Cycles renders (render_set.py, same cameras, lights, samples,
# denoiser and device for both scenes; the scenes differ only in the 23 re-lettered signs). Writes, per camera, a half-size
# A/B pair, one crop board around the changed signs, and render-diff.json: the share of changed pixels (any channel > 8/255)
# outside the changed signs' pixel boxes (check_signs.py, dilated 32 px) - the rest of the frame should not change.
# Usage: python board_renders_b3.py <renders dir> <checks.json> <signs.json> <check-b3.json> <font dir> <out dir> <cam,cam,...>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

RD, CK, SJ, CB3, FONTS, OUT, CAMS = sys.argv[1:8]
CAMS = CAMS.split(","); os.makedirs(os.path.join(OUT, "renders"), exist_ok=True)
boxes = json.load(open(CK, encoding="utf-8"))["pixelBoxes"]; CHG = set(json.load(open(CB3, encoding="utf-8"))["changedSigns"])
fr = lambda w, z: ImageFont.truetype(os.path.join(FONTS, "HarmonyOS_Sans_SC_%s.ttf" % w), z)
CAP = "CPU 合成渲染（Blender Cycles CPU，非实机验收）"
res, crops = {}, []
for cam in CAMS:
    a = Image.open(os.path.join(RD, "v132_%s.png" % cam)).convert("RGB"); b = Image.open(os.path.join(RD, "b3_%s.png" % cam)).convert("RGB")
    A, B = np.asarray(a, np.int16), np.asarray(b, np.int16); ch = np.abs(A - B).max(2) > 8
    bx = {n: v for n, v in boxes.get("CAM_" + cam, {}).items() if n in CHG}
    sx, sy = a.width / 1600, a.height / 900
    mask = np.zeros(ch.shape, bool)
    for x0, y0, x1, y1 in bx.values():
        mask[max(0, int(y0 * sy) - 32):int(y1 * sy) + 32, max(0, int(x0 * sx) - 32):int(x1 * sx) + 32] = True
    r = {"changedPixels": int(ch.sum()), "signsInView": sorted(bx)}
    if bx: r["changedOutsideSignBoxes_pct"] = round(100 * float((ch & ~mask).sum()) / ch.size, 4)
    res[cam] = r
    # half-size pair with caption
    w, h = a.width // 2, a.height // 2; pair = Image.new("RGB", (2 * w + 12, h + 64), (14, 20, 24)); d = ImageDraw.Draw(pair)
    pair.paste(a.resize((w, h), Image.LANCZOS), (0, 0)); pair.paste(b.resize((w, h), Image.LANCZOS), (w + 12, 0))
    d.text((8, h + 8), "%s　%s" % (CAP, cam), font=fr("Medium", 16), fill=(232, 239, 236))
    d.text((8, h + 36), "左：v132（MAIN-161 空跑场景）；右：第三批。同机位、同灯光、同采样、同设备。", font=fr("Regular", 13), fill=(169, 188, 186))
    pair.save(os.path.join(OUT, "renders", "UI01B3-ab-%s.png" % cam), optimize=True)
    if bx:
        x0 = min(v[0] for v in bx.values()) * sx; y0 = min(v[1] for v in bx.values()) * sy; x1 = max(v[2] for v in bx.values()) * sx; y1 = max(v[3] for v in bx.values()) * sy
        cx, cy, hw, hh = (x0 + x1) / 2, (y0 + y1) / 2, max(60, (x1 - x0) * .75), max(40, (y1 - y0) * .9)
        hw = max(hw, hh * 2); hh = hw / 2
        c = (int(max(0, cx - hw)), int(max(0, cy - hh)), int(min(a.width, cx + hw)), int(min(a.height, cy + hh)))
        crops.append((cam, a.crop(c), b.crop(c), c))
CW, CH, pad, head = 580, 290, 14, 30
sheet = Image.new("RGB", (2 * CW + 3 * pad, 90 + len(crops) * (CH + head + pad) + 60), (14, 20, 24)); d = ImageDraw.Draw(sheet)
d.text((pad, 14), "标牌重出网格 · 场景渲染局部（左 v132，右 第三批）", font=fr("Medium", 22), fill=(232, 239, 236))
d.text((pad, 48), "裁剪自 1600×900 渲染，按各机位里变化标牌的像素框放大；同机位两侧裁剪框相同。", font=fr("Regular", 13), fill=(169, 188, 186))
y = 80
for cam, ca, cb, c in crops:
    s = min(CW / ca.width, CH / ca.height)
    d.text((pad, y), "%s　裁剪 %s　放大 %.1f×　框外变化 %.3f%%" % (cam, list(c), s, res[cam]["changedOutsideSignBoxes_pct"]), font=fr("Regular", 14), fill=(169, 188, 186))
    for k, im in enumerate((ca, cb)):
        sheet.paste(im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS), (pad + k * (CW + pad), y + head))
    y += CH + head + pad
d.text((pad, y + 6), CAP, font=fr("Medium", 18), fill=(232, 239, 236))
sheet.crop((0, 0, sheet.width, y + 44)).save(os.path.join(OUT, "UI01B3-renders-crops.png"), optimize=True)
json.dump({"note": "changed = any channel differs by more than 8/255; boxes = check_signs.py pixel boxes of the 23 changed signs, dilated 32 px",
           "cameras": res}, open(os.path.join(OUT, "render-diff.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("RENDER_BOARD", len(CAMS), "crops", len(crops), "max outside %", max((r.get("changedOutsideSignBoxes_pct", 0) for r in res.values()), default=0))
