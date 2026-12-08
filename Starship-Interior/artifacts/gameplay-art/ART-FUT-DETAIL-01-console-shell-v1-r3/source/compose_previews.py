# ART-FUT-DETAIL-01 console-shell-v1 (Claude): side-by-side boards from the Cycles CPU renders (same camera, lights and exposure per row).
# Only arranges and labels the PNGs; no pixel of a render is altered. Usage: python compose_previews.py <raw render dir> <out dir> <build-report.json>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
RAW, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); LODS = json.load(open(sys.argv[3], encoding="utf-8"))["lods"]
FONT = next((p for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf") if os.path.exists(p)), None)
def font(sz): return ImageFont.truetype(FONT, sz) if FONT else ImageFont.load_default()
def board(name, title, cells, width=760):
    ims = [Image.open(os.path.join(RAW, f + ".png")).convert("RGB") for f, _ in cells]
    h = round(ims[0].size[1] * width / ims[0].size[0]); pad, top = 8, 64
    B = Image.new("RGB", (pad + len(ims) * (width + pad), top + h + pad), (22, 24, 28)); d = ImageDraw.Draw(B)
    d.text((pad + 4, 10), title, fill=(232, 234, 238), font=font(24))
    for i, (im, (_, lab)) in enumerate(zip(ims, cells)):
        x = pad + i * (width + pad); B.paste(im.resize((width, h), Image.LANCZOS), (x, top))
        d.rectangle((x, top, x + 12 + d.textlength(lab, font=font(20)) + 12, top + 34), fill=(22, 24, 28)); d.text((x + 12, top + 5), lab, fill=(255, 196, 92), font=font(20))
    B.save(os.path.join(OUT, name + ".png")); print("BOARD", name, B.size)
for cam, t in (("seat", "座椅眼点 (725, 0, 187)，FOV 76°，看中段"), ("seatLeft", "同一眼点转头看左翼，FOV 76°"), ("wingL34", "左翼正面 3/4 近景"), ("centre", "中段正面与过渡坡")):
    board("compare_%s" % cam, "同机位同曝光 · " + t + " · 灰色为不导出的参考件",
          [("beauty_%s_original" % cam, "原版 mat_0005 纯色"), ("beauty_%s_A" % cam, "A 几何不变 + 新材质"), ("beauty_%s_B" % cam, "B LOD0 倒角/分板")])
board("wire_lods", "线框 · 左翼正面 3/4", [("wire_wingL34_A", "A 112 三角")] +
      [("wire_wingL34_B_%s" % k, "B %s %d 三角" % (k, LODS[k]["triangles"])) for k in ("LOD0", "LOD1", "LOD2")], width=560)
board("normal_passes", "法线通道（世界空间，含各自法线贴图）· 左翼正面 3/4", [("normal_wingL34_original", "原版"), ("normal_wingL34_A", "A"), ("normal_wingL34_B", "B LOD0")])
