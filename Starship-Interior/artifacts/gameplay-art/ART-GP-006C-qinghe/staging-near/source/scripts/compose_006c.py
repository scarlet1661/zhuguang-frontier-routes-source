# ART-GP-006C (Claude): review boards of a Qinghe pack, drawn from the delivered files (PIL only):
#   board 1  the CPU previews (human-eye airlock / service desk / pad edge, approach, chase, overview, LOD1 overview)
#   board 2  plan: hill-shade of the pack's terrain OBJ (5 m grid) with every facility's LOD0 footprint and the contract keep-outs;
#            1:1 terrain profiles along the rise (az 150 deg) and drop (az 5 deg) sectors, heights relative to PAD_Z (-2.12 m), read
#            from the terrain OBJ (not from the generator); piece table (triangles, LODs, proposals)
# Usage: python compose_006c.py <pack staging> <previews dir> <font ttf> <contract.json>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ST, PV, FONT, CON = sys.argv[1:5]; F = lambda s: ImageFont.truetype(FONT, s)
B = json.load(open(os.path.join(ST, "data", "build.json"), encoding="utf-8")); PROX = json.load(open(os.path.join(ST, "data", "collision_proposals.json"), encoding="utf-8"))
PADZ = B["terrain"]["padZ"]; os.makedirs(os.path.join(ST, "boards"), exist_ok=True)
CT = json.loads(open(CON, "rb").read().decode("utf-8-sig")); AG = next(p for p in CT["places"] if p["id"] == "agri_surface")
# ---------------------------------------------------------------- board 1
shots = [("eye_airlock", "人眼 · 舷梯口（看台地方向）"), ("eye_service", "人眼 · 服务台（看粮仓）"), ("eye_pad_edge", "人眼 · 坪边（看护坡与温室）"),
         ("approach", "进近（0, −430, 150）"), ("chase", "追尾（0, −36, 8.5）"), ("overview", "俯瞰 LOD0"), ("overview_lod1", "俯瞰 LOD1（有 LOD1 的件换成 LOD1）")]
tw, th = 780, 439; W1 = 3 * tw + 4 * 20; im = Image.new("RGB", (W1, 110 + 3 * (th + 50)), (246, 246, 242)); d = ImageDraw.Draw(im)
HAVE = [n for n, _ in shots if os.path.exists(os.path.join(PV, n + ".png"))]                # board 1 only when the CPU previews exist
d.text((20, 18), "ART-GP-006C 青禾近区包 · CPU 设计预览（Blender Cycles CPU，非 Unreal 实机）· 场景 = 已交付 005 港口（隐藏被替换的 VistaGround / VistaHills）", font=F(24), fill=(20, 30, 34))
d.text((20, 58), "地形在坪区 r < 260 m 内为 PAD_Z −2.12 m（坪顶 −1.655 m 以下）；人眼高 = 坪顶 + 1.6 m", font=F(18), fill=(70, 80, 84))
for i, (n, cap) in enumerate(shots):
    p = os.path.join(PV, n + ".png")
    if not os.path.exists(p): continue
    x, y = 20 + (i % 3) * (tw + 20), 100 + (i // 3) * (th + 50); im.paste(Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS), (x, y)); d.text((x, y + th + 6), cap, font=F(18), fill=(20, 30, 34))
if HAVE: im.save(os.path.join(ST, "boards", "v006C-1-views.png"))
print("BOARD1", "written" if HAVE else "skipped (no previews yet)", len(HAVE))
# ---------------------------------------------------------------- board 2: terrain grid from the OBJ chunks
pts = []
for pc in B["pieces"]:
    if "_Terrain_" not in pc["id"]: continue
    for ln in open(os.path.join(ST, pc["lods"][0]["reviewObjFile"]), encoding="utf-8"):
        if ln.startswith("v "): pts.append([float(v) for v in ln.split()[1:4]])
P = np.asarray(pts); xs = np.unique(np.round(P[:, 0], 6)); ys = np.unique(np.round(P[:, 1], 6))
Z = np.full((len(xs), len(ys)), np.nan); xi = np.searchsorted(xs, np.round(P[:, 0], 6)); yi = np.searchsorted(ys, np.round(P[:, 1], 6)); Z[xi, yi] = P[:, 2]
def h(x, y):                                                                              # height on the triangulated grid (same split as the OBJ)
    i = min(max(np.searchsorted(xs, x) - 1, 0), len(xs) - 2); j = min(max(np.searchsorted(ys, y) - 1, 0), len(ys) - 2)
    u = (x - xs[i]) / (xs[i + 1] - xs[i]); v = (y - ys[j]) / (ys[j + 1] - ys[j]); z00, z10, z11, z01 = Z[i, j], Z[i + 1, j], Z[i + 1, j + 1], Z[i, j + 1]
    return z00 + u * (z10 - z00) + v * (z11 - z10) if u >= v else z00 + v * (z01 - z00) + u * (z11 - z01)
gx, gy = np.gradient(Z, xs, ys); L = np.array([-.5, .5, .7]); L /= np.linalg.norm(L); nrm = np.dstack([-gx, -gy, np.ones_like(Z)]); nrm /= np.linalg.norm(nrm, axis=2)[..., None]
shade = np.clip((nrm @ L), 0, 1); hz = np.clip((Z - PADZ) / 45.0, 0, 1)
rgb = np.dstack([.55 + .3 * shade - .1 * hz, .58 + .3 * shade, .50 + .25 * shade + .1 * hz]) * 255
S = 1.0; img = Image.fromarray(np.clip(np.transpose(rgb, (1, 0, 2))[::-1], 0, 255).astype(np.uint8)).resize((int(len(xs) * 2.6), int(len(ys) * 2.6)), Image.BILINEAR)
W2 = img.width + 980; im2 = Image.new("RGB", (W2, img.height + 1400), (246, 246, 242)); d2 = ImageDraw.Draw(im2); im2.paste(img, (20, 80))
x0, x1, y0, y1 = xs[0], xs[-1], ys[0], ys[-1]
def Pp(x, y): return (20 + (x - x0) / (x1 - x0) * img.width, 80 + (y1 - y) / (y1 - y0) * img.height)
d2.text((20, 18), "青禾近区包 · 地形晕渲（由地形 OBJ 读取）与分件位置；x / y 站点米，北 = +y；红框 = 契约保留区；圆 = 坪区 r 260 m", font=F(22), fill=(20, 30, 34))
for v in AG["newSolidExclusionVolumesBlenderM"]:
    a, b = Pp(v["min"][0], v["max"][1]), Pp(v["max"][0], v["min"][1]); d2.rectangle((max(a[0], 20), max(a[1], 80), min(b[0], 20 + img.width), min(b[1], 80 + img.height)), outline=(200, 40, 40), width=2)
c, r = Pp(0, 0), 260 / (x1 - x0) * img.width; d2.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline=(40, 90, 200), width=2)
rows = []
for pc in B["pieces"]:
    if "_Terrain_" in pc["id"]: continue
    l0 = pc["lods"][0]; (bx0, by0, _), (bx1, by1, _) = l0["boundsSiteM"]; a, b = Pp(bx0, by1), Pp(bx1, by0)
    d2.rectangle((*a, *b), outline=(210, 110, 20), width=3); d2.text((a[0] + 3, a[1] - 18), pc["id"].replace("SM_AGP006_Qinghe_", ""), font=F(15), fill=(160, 70, 10))
    rows.append((pc["id"].replace("SM_AGP006_Qinghe_", ""), l0["triangleCount"], "/".join(str(l["triangleCount"]) for l in pc["lods"][1:]) or "—", sum(1 for p in PROX if p["partIds"][0] == pc["id"])))
for az, col in ((150, (120, 40, 140)), (5, (20, 110, 140))):
    a = math.radians(az); rmax = min(650 / max(abs(math.cos(a)), 1e-9), 650 / max(abs(math.sin(a)), 1e-9)); d2.line((*Pp(0, 0), *Pp(rmax * math.cos(a), rmax * math.sin(a))), fill=col, width=2)
# profiles (1:1 and x5 exaggerated)
px = 40 + img.width; d2.text((px, 80), "地形剖面（高度相对 PAD_Z −2.12 m，由 OBJ 三角面插值；灰线 = PAD_Z）", font=F(20), fill=(20, 30, 34)); ytop = 120
for k, (az, lab, col) in enumerate(((150, "台地方向 az 150°", (120, 40, 140)), (5, "河谷方向 az 5°", (20, 110, 140)))):
    a = math.radians(az); rmax = min(649 / max(abs(math.cos(a)), 1e-9), 649 / max(abs(math.sin(a)), 1e-9)); R = np.arange(0, rmax, 1.0)
    zz = np.array([h(r * math.cos(a), r * math.sin(a)) - PADZ for r in R])
    kh = 810.0 / rmax                                                                     # same px per metre on both axes for the 1:1 line
    for ex, tag in ((1, "1:1"), (3, "竖向 ×3")):
        d2.text((px, ytop), "%s · %s · 0–%.0f m · 最低 %.1f m / 最高 %.1f m" % (lab, tag, rmax, zz.min(), zz.max()), font=F(16), fill=col)
        base = ytop + 30 + max(zz.max(), 0) * ex * kh
        d2.line([(px + r * kh, base - z * ex * kh) for r, z in zip(R, zz)], fill=col, width=2); d2.line((px, base, px + 810, base), fill=(150, 150, 150), width=1)
        ytop = base - min(zz.min(), 0) * ex * kh + 30
ty = int(max(80 + img.height, ytop)) + 20; d2.text((20, ty), "分件（LOD0 三角 / LOD1 三角 / 碰撞建议数）", font=F(20), fill=(20, 30, 34))
for i, rw in enumerate(rows): d2.text((20 + (i % 3) * 600, ty + 34 + (i // 3) * 28), "%s：%d / %s / %d" % rw, font=F(18), fill=(20, 30, 34))
tt = sum(pc["lods"][0]["triangleCount"] for pc in B["pieces"] if "_Terrain_" in pc["id"])
d2.text((20, ty + 34 + ((len(rows) + 2) // 3) * 28 + 10), "地形 %d 块，共 %d 三角，碰撞 = 各块自身三角（triangleSurface），接缝顶点逐位相同；设施碰撞建议 %d 个（盒 + 精确凸包）" %
        (sum(1 for pc in B["pieces"] if "_Terrain_" in pc["id"]), tt, sum(1 for p in PROX if p["shape"] in ("box", "convex"))), font=F(18), fill=(20, 30, 34))
im2 = im2.crop((0, 0, W2, ty + 34 + ((len(rows) + 2) // 3) * 28 + 60))
im2.save(os.path.join(ST, "boards", "v006C-2-technical.png")); print("COMPOSE_006C_OK")
