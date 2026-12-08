# ART-GP-006C (Claude): the CPU previews of a pack, delivered NEXT TO the pack (the pack staging is never modified after packaging):
# <batch>/previews-<pack>/ with previews/*.png, board v006C-1-views.png (composed here, same layout as compose_006c.py board 1),
# renders.json (camera list, renderer, pack manifest SHA it belongs to), README.md, FILELIST.json and SHA256SUMS.txt.
# Usage: python preview_supplement.py <batch dir> <pack> <render dir> <font ttf>
import sys, os, json, glob, shutil, hashlib, datetime
from PIL import Image, ImageDraw, ImageFont
ROOT, PACK, RD, FONT = sys.argv[1:5]; OUT = os.path.join(ROOT, "previews-%s" % PACK); PS = os.path.join(ROOT, "staging-%s" % PACK); F = lambda s: ImageFont.truetype(FONT, s)
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
SHOTS = [("eye_airlock", "人眼 · 舷梯口（看台地方向）"), ("eye_service", "人眼 · 服务台（看粮仓）"), ("eye_pad_edge", "人眼 · 坪边（看护坡与温室）"),
         ("approach", "进近（0, −430, 150）"), ("chase", "追尾（0, −36, 8.5）"), ("overview", "俯瞰 LOD0"), ("overview_lod1", "俯瞰 LOD1（有 LOD1 的件换成 LOD1）")]
have = [s for s in SHOTS if os.path.exists(os.path.join(RD, s[0] + ".png"))]; assert have, "no renders yet"
os.makedirs(os.path.join(OUT, "previews"), exist_ok=True)
for n, _ in have: shutil.copy2(os.path.join(RD, n + ".png"), os.path.join(OUT, "previews", n + ".png"))
tw, th = 780, 439; im = Image.new("RGB", (3 * tw + 80, 110 + 3 * (th + 50)), (246, 246, 242)); d = ImageDraw.Draw(im)
d.text((20, 18), "ART-GP-006C 青禾%s包 · CPU 设计预览（Blender Cycles CPU，非 Unreal 实机）· 场景 = 已交付 005 港口（隐藏被替换的 VistaGround / VistaHills）" % ("近区" if PACK == "near" else "远区"), font=F(24), fill=(20, 30, 34))
d.text((20, 58), "地形在坪区 r < 260 m 内为 PAD_Z −2.12 m（坪顶 −1.655 m 以下）；人眼高 = 坪顶 + 1.6 m", font=F(18), fill=(70, 80, 84))
for i, (n, cap) in enumerate(have):
    x, y = 20 + (i % 3) * (tw + 20), 100 + (i // 3) * (th + 50); im.paste(Image.open(os.path.join(OUT, "previews", n + ".png")).convert("RGB").resize((tw, th), Image.LANCZOS), (x, y)); d.text((x, y + th + 6), cap, font=F(18), fill=(20, 30, 34))
im.save(os.path.join(OUT, "v006C-1-views.png"))
man = json.load(open(os.path.join(PS, "manifest.json"), encoding="utf-8"))
json.dump({"pack": man["deliveryId"], "packManifestSha256": sha(os.path.join(PS, "manifest.json")), "packSha256sumsSha256": sha(os.path.join(PS, "SHA256SUMS.txt")),
           "renderer": "Blender Cycles, CPU device, 48 samples + denoise, 1600 x 900, AgX; scene = delivered ART-GP-005-fix port .blend opened read-only (VistaGround / VistaHills hidden) + the pack's LOD0 / LOD1 collections",
           "script": "source/render_qinghe.py (this folder; the copy packed in staging-%s differs only in the three human-eye camera positions, moved off the service desk / fence after a first render)" % PACK, "views": [{"id": n, "caption": c, "file": "previews/%s.png" % n} for n, c in have],
           "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}, open(os.path.join(OUT, "renders.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(os.path.join(OUT, "README.md"), "w", encoding="utf-8").write(
    "# ART-GP-006C 青禾%s包 · CPU 预览补充\n\n"
    "- 属于 `%s`（`staging-%s`）。近区包本身没有改动，其 manifest 的 SHA-256 记录在 `renders.json`。\n"
    "- 图是 Blender Cycles **CPU** 渲染的设计预览，**不是 Unreal / GPU 画面**。\n"
    "- 场景：以只读方式打开已交付的 005 港口 .blend，隐藏将被替换的 VistaGround / VistaHills，再追加本包的 LOD0 件（LOD1 图中有 LOD1 的件换成 LOD1）。\n"
    "- 渲染脚本：本目录的 `source/render_qinghe.py`。与 `staging-%s` 里那份相比，只改了三个人眼机位：第一次渲染时，舷梯口机位被服务台屏幕挡住、坪边机位离围栏太近，所以移开了几米。按门禁，只在没有 Unreal / Shipping 进程时才渲染。\n"
    "- 远区包尚未交付，所以进近图和俯瞰图里能看到 ±650 m 处的地形边缘，这是预期的。\n"
    "- 共 %d 张预览，总板为 `v006C-1-views.png`；`FILELIST.json` 和 `SHA256SUMS.txt` 只覆盖本目录。\n" % ("近区" if PACK == "near" else "远区", man["deliveryId"], PACK, PACK, len(have)))
files = sorted(f for f in glob.glob(os.path.join(OUT, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json"))
rel = lambda f: os.path.relpath(f, OUT).replace("\\", "/")
json.dump({"supplement": "previews-%s" % PACK, "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]}, open(os.path.join(OUT, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(OUT, "FILELIST.json")]
open(os.path.join(OUT, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf))
print("PREVIEW_SUPPLEMENT_OK", len(have), len(allf))
