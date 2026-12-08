# ART-GP-006C (Claude): the CPU previews of a pack, delivered NEXT TO the pack (the pack staging is never modified after packaging):
# <batch>/previews-<pack>/ with previews/*.png, board v006C-1-views.png (composed here, same layout as compose_006c.py board 1),
# renders.json (view list, renderer, manifest / SHA256SUMS SHA of every pack shown), render-params.json (camera, film, colour management,
# world and lights of every image as read from the scene at render time, when the render script wrote it), README.md, FILELIST.json and
# SHA256SUMS.txt. Usage: python preview_supplement.py <batch dir> <pack> <render dir> <font ttf>
import sys, os, json, glob, shutil, hashlib, datetime
from PIL import Image, ImageDraw, ImageFont
ROOT, PACK, RD, FONT = sys.argv[1:5]; OUT = os.path.join(ROOT, "previews-%s" % PACK); F = lambda s: ImageFont.truetype(FONT, s)
SHOWN = ["near"] if PACK == "near" else ["near", "far"]                                    # far previews show the locked near pack too
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
SHOTS = {"near": [("eye_airlock", "人眼 · 舷梯口（看台地方向）"), ("eye_service", "人眼 · 服务台（看粮仓）"), ("eye_pad_edge", "人眼 · 坪边（看护坡与温室）"),
                  ("approach", "进近（0, −430, 150）"), ("chase", "追尾（0, −36, 8.5）"), ("overview", "俯瞰 LOD0"), ("overview_lod1", "俯瞰 LOD1（有 LOD1 的件换成 LOD1）")],
         "far": [("approach", "进近（0, −430, 150）"), ("chase", "追尾（0, −36, 8.5）"), ("overview", "俯瞰（近区 + 远区）"), ("high_overview", "高空总览（河谷、高架桥、山脊）"),
                 ("eye_viaduct", "人眼 · 坪边看高架桥"), ("eye_turbines", "人眼 · 坪边看山脊风机"), ("seam_rise", "近远接缝 · 台地侧 x = −650 m"), ("seam_valley", "近远接缝 · 河谷侧 x = +650 m")]}[PACK]
have = [s for s in SHOTS if os.path.exists(os.path.join(RD, s[0] + ".png"))]; assert have, "no renders yet"
os.makedirs(os.path.join(OUT, "previews"), exist_ok=True)
for n, _ in have: shutil.copy2(os.path.join(RD, n + ".png"), os.path.join(OUT, "previews", n + ".png"))
if os.path.exists(os.path.join(RD, "render-params.json")): shutil.copy2(os.path.join(RD, "render-params.json"), os.path.join(OUT, "render-params.json"))
tw, th = 780, 439; rows = (len(have) + 2) // 3; im = Image.new("RGB", (3 * tw + 80, 110 + rows * (th + 50)), (246, 246, 242)); d = ImageDraw.Draw(im)
d.text((20, 18), "ART-GP-006C 青禾%s包 · CPU 设计预览（Blender Cycles CPU，非 Unreal 实机）· 场景 = 已交付 005 港口（隐藏被替换的 VistaGround / VistaHills）%s"
       % ("近区" if PACK == "near" else "远区", "" if PACK == "near" else " + 已锁定近区包"), font=F(24), fill=(20, 30, 34))
d.text((20, 58), "地形在坪区 r < 260 m 内为 PAD_Z −2.12 m（坪顶 −1.655 m 以下）；人眼高 = 坪顶 + 1.6 m", font=F(18), fill=(70, 80, 84))
for i, (n, cap) in enumerate(have):
    x, y = 20 + (i % 3) * (tw + 20), 100 + (i // 3) * (th + 50); im.paste(Image.open(os.path.join(OUT, "previews", n + ".png")).convert("RGB").resize((tw, th), Image.LANCZOS), (x, y)); d.text((x, y + th + 6), cap, font=F(18), fill=(20, 30, 34))
im.save(os.path.join(OUT, "v006C-1-views.png"))
packs = []
for p in SHOWN:
    ps = os.path.join(ROOT, "staging-%s" % p); man = json.load(open(os.path.join(ps, "manifest.json"), encoding="utf-8"))
    packs.append({"pack": man["deliveryId"], "staging": "staging-%s" % p, "manifestSha256": sha(os.path.join(ps, "manifest.json")), "sha256sumsSha256": sha(os.path.join(ps, "SHA256SUMS.txt"))})
json.dump({"packs": packs, "renderer": "Blender Cycles, CPU device, 48 samples + denoise, 1600 x 900, AgX; scene = delivered ART-GP-005-fix port .blend opened read-only (VistaGround / VistaHills hidden) + the LOD0 / LOD1 collections of the packs listed",
           "script": "source/render_qinghe.py (this folder)", "renderParams": "render-params.json" if os.path.exists(os.path.join(OUT, "render-params.json")) else None,
           "views": [{"id": n, "caption": c, "file": "previews/%s.png" % n} for n, c in have], "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds")},
          open(os.path.join(OUT, "renders.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
os.makedirs(os.path.join(OUT, "source"), exist_ok=True)
for s in ("render_qinghe.py", "preview_supplement.py"): shutil.copy2(os.path.join(os.path.dirname(os.path.abspath(__file__)), s), os.path.join(OUT, "source", s))
files = sorted(f for f in glob.glob(os.path.join(OUT, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json"))
rel = lambda f: os.path.relpath(f, OUT).replace("\\", "/")
json.dump({"supplement": "previews-%s" % PACK, "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]}, open(os.path.join(OUT, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(OUT, "FILELIST.json")]
open(os.path.join(OUT, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf))
print("PREVIEW_SUPPLEMENT_OK", len(have), len(allf))
