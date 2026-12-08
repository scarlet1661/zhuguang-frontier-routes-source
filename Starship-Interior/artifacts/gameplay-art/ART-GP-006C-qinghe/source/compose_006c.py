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
FARPACK = B.get("pack") == "far"
# ---------------------------------------------------------------- board 1
shots = [("eye_airlock", "人眼 · 舷梯口（看台地方向）"), ("eye_service", "人眼 · 服务台（看粮仓）"), ("eye_pad_edge", "人眼 · 坪边（看护坡与温室）"),
         ("approach", "进近（0, −430, 150）"), ("chase", "追尾（0, −36, 8.5）"), ("overview", "俯瞰 LOD0"), ("overview_lod1", "俯瞰 LOD1（有 LOD1 的件换成 LOD1）")] if not FARPACK else \
        [("approach", "进近（0, −430, 150）"), ("chase", "追尾（0, −36, 8.5）"), ("overview", "俯瞰（近区 + 远区）"), ("high_overview", "高空总览（河谷、高架桥、山脊）"),
         ("eye_viaduct", "人眼 · 坪边看高架桥"), ("eye_turbines", "人眼 · 坪边看山脊风机"), ("seam_rise", "近远接缝 · 台地侧 x = −650 m"), ("seam_valley", "近远接缝 · 河谷侧 x = +650 m")]
tw, th = 780, 439; W1 = 3 * tw + 4 * 20; im = Image.new("RGB", (W1, 110 + 3 * (th + 50)), (246, 246, 242)); d = ImageDraw.Draw(im)
HAVE = [n for n, _ in shots if os.path.exists(os.path.join(PV, n + ".png"))]                # board 1 only when the CPU previews exist
d.text((20, 18), "ART-GP-006C 青禾%s包 · CPU 设计预览（Blender Cycles CPU，非 Unreal 实机）· 场景 = 已交付 005 港口（隐藏被替换的 VistaGround / VistaHills）%s"
       % ("远区" if FARPACK else "近区", " + 近区 r2" if FARPACK else ""), font=F(24), fill=(20, 30, 34))
d.text((20, 58), "地形在坪区 r < 260 m 内为 PAD_Z −2.12 m（坪顶 −1.655 m 以下）；人眼高 = 坪顶 + 1.6 m", font=F(18), fill=(70, 80, 84))
for i, (n, cap) in enumerate(shots):
    p = os.path.join(PV, n + ".png")
    if not os.path.exists(p): continue
    x, y = 20 + (i % 3) * (tw + 20), 100 + (i // 3) * (th + 50); im.paste(Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS), (x, y)); d.text((x, y + th + 6), cap, font=F(18), fill=(20, 30, 34))
if HAVE: im.save(os.path.join(ST, "boards", "v006C-1-views.png"))
print("BOARD1", "written" if HAVE else "skipped (no previews yet)", len(HAVE))
if FARPACK:
    # ------------------------------------------------------------ far board 2: the COMPLETE terrain (near OBJ + far OBJ, grid lines from build.json),
    # resampled bilinearly on the rectilinear grid; whole site +-18 km (30 m / px) and middle +-4.5 km (7.5 m / px); profiles 0-18 km
    NEARST = os.path.join(os.path.dirname(os.path.abspath(ST)), "staging-near"); BN = json.load(open(os.path.join(NEARST, "data", "build.json"), encoding="utf-8"))
    n = max(p["terrainGrid"]["lines"][1] for p in B["pieces"] + BN["pieces"] if "terrainGrid" in p) + 1; Z = np.full((n, n), np.nan); AXv = np.full(n, np.nan)
    for root, bj in ((NEARST, BN), (ST, B)):
        for pc in bj["pieces"]:
            if "_Terrain_" not in pc["id"]: continue
            i0, i1, j0, j1 = pc["terrainGrid"]["lines"]; T = np.array([[float(x) for x in l.split()[1:4]] for l in open(os.path.join(root, pc["lods"][0]["reviewObjFile"]), encoding="utf-8") if l.startswith("v ")])
            T = T.reshape(i1 - i0 + 1, j1 - j0 + 1, 3); Z[i0:i1 + 1, j0:j1 + 1] = T[:, :, 2]; AXv[i0:i1 + 1] = T[:, 0, 0]
    assert not np.isnan(Z).any()
    def resample(xs):
        i = np.clip(np.searchsorted(AXv, xs) - 1, 0, n - 2); f = (xs - AXv[i]) / (AXv[i + 1] - AXv[i]); return i, f
    def raster(half, px):
        xs = np.linspace(-half, half, px); i, fx = resample(xs); j, fy = i, fx
        z = (Z[i][:, j] * (1 - fx)[:, None] * (1 - fy)[None] + Z[i + 1][:, j] * fx[:, None] * (1 - fy)[None] + Z[i][:, j + 1] * (1 - fx)[:, None] * fy[None] + Z[i + 1][:, j + 1] * fx[:, None] * fy[None])
        gx, gy = np.gradient(z, xs, xs); L = np.array([-.5, .5, .7]); L /= np.linalg.norm(L); nn = np.dstack([-gx, -gy, np.ones_like(z)]); nn /= np.linalg.norm(nn, axis=2)[..., None]
        sh = np.clip(nn @ L, 0, 1); hz = np.clip((z - PADZ) / 1500.0, 0, 1)
        rgb = np.dstack([.50 + .35 * sh + .05 * hz, .55 + .33 * sh - .02 * hz, .48 + .28 * sh + .08 * hz]) * 255
        return Image.fromarray(np.clip(np.transpose(rgb, (1, 0, 2))[::-1], 0, 255).astype(np.uint8))
    PX = 1200; panels = [(18000.0, "全场 ±18 km（30 m/像素）"), (4500.0, "中区 ±4.5 km（7.5 m/像素）")]
    im2 = Image.new("RGB", (2 * PX + 60, PX + 3200), (246, 246, 242)); d2 = ImageDraw.Draw(im2)
    d2.text((20, 18), "青禾远区包 · 完整地形晕渲（近区 r1 OBJ + 远区 OBJ，按网格线拼合；北 = +y）· 橙框 = 远区分件包络，黄框 = 近区 ±650 m，红框 = 契约保留区", font=F(22), fill=(20, 30, 34))
    for k, (half, lab) in enumerate(panels):
        ox = 20 + k * (PX + 20); im2.paste(raster(half, PX), (ox, 80)); d2.text((ox, 54), lab, font=F(18), fill=(20, 30, 34))
        Pp = lambda x, y: (ox + (x + half) / (2 * half) * PX, 80 + (half - y) / (2 * half) * PX)
        a, b = Pp(-650, 650), Pp(650, -650); d2.rectangle((*a, *b), outline=(230, 200, 30), width=2)
        for v in AG["newSolidExclusionVolumesBlenderM"]:
            a, b = Pp(v["min"][0], v["max"][1]), Pp(v["max"][0], v["min"][1]); d2.rectangle((*a, *b), outline=(200, 40, 40), width=1)
        for pc in B["pieces"]:
            if "_Terrain_" in pc["id"]: continue
            (bx0, by0, _), (bx1, by1, _) = pc["lods"][0]["boundsSiteM"]; a, b = Pp(bx0, by1), Pp(bx1, by0); d2.rectangle((min(a[0], b[0] - 3), min(a[1], b[1] - 3), max(b[0], a[0] + 3), max(b[1], a[1] + 3)), outline=(210, 110, 20), width=2)
            if k == 1: d2.text((a[0] + 3, a[1] - 18), pc["id"].replace("SM_AGP006_Qinghe_", ""), font=F(14), fill=(160, 70, 10))
    px0 = 20; ytop = PX + 100; d2.text((px0, ytop), "地形剖面 0–18 km（高度相对 PAD_Z −2.12 m，由 OBJ 网格插值）", font=F(20), fill=(20, 30, 34)); ytop += 34
    def hz_(x, y):
        i, fx = resample(np.array([x])); j, fy = resample(np.array([y])); i, j, fx, fy = i[0], j[0], fx[0], fy[0]
        return Z[i, j] * (1 - fx) * (1 - fy) + Z[i + 1, j] * fx * (1 - fy) + Z[i, j + 1] * (1 - fx) * fy + Z[i + 1, j + 1] * fx * fy
    for az, lab, col in ((150, "台地方向 az 150°", (120, 40, 140)), (5, "河谷方向 az 5°", (20, 110, 140))):   # both 1:1: the whole run, then the first 3 km enlarged
        a = math.radians(az); rmax = min(17999 / max(abs(math.cos(a)), 1e-9), 17999 / max(abs(math.sin(a)), 1e-9))
        for r1, tag in ((rmax, "全程 1:1"), (3000.0, "近场 0–3 km 1:1（放大）")):
            R = np.arange(0, r1, 10.0 if r1 > 3000 else 2.0); zz = np.array([hz_(r * math.cos(a), r * math.sin(a)) - PADZ for r in R]); kh = (2 * PX) / r1
            d2.text((px0, ytop), "%s · %s · 0–%.0f m · 最低 %.1f m / 最高 %.1f m" % (lab, tag, r1, zz.min(), zz.max()), font=F(16), fill=col)
            base = ytop + 30 + max(zz.max(), 0) * kh
            d2.line([(px0 + r * kh, base - z * kh) for r, z in zip(R, zz)], fill=col, width=2); d2.line((px0, base, px0 + 2 * PX, base), fill=(150, 150, 150), width=1)
            ytop = base - min(zz.min(), 0) * kh + 24
    rows = [(pc["id"].replace("SM_AGP006_Qinghe_", ""), pc["lods"][0]["triangleCount"], "/".join(str(l["triangleCount"]) for l in pc["lods"][1:]) or "—", sum(1 for p in PROX if p["partIds"][0] == pc["id"]))
            for pc in B["pieces"] if "_Terrain_" not in pc["id"]]
    ty = int(ytop) + 10; d2.text((20, ty), "分件（LOD0 三角 / LOD1 三角 / 碰撞建议数）", font=F(20), fill=(20, 30, 34))
    for i, rw in enumerate(rows): d2.text((20 + (i % 3) * 800, ty + 34 + (i // 3) * 28), "%s：%d / %s / %d" % rw, font=F(18), fill=(20, 30, 34))
    tt = sum(pc["lods"][0]["triangleCount"] for pc in B["pieces"] if "_Terrain_" in pc["id"]); yb = ty + 34 + ((len(rows) + 2) // 3) * 28 + 10
    d2.text((20, yb), "远区地形 %d 块，共 %d 三角；碰撞 = 各块自身三角（triangleSurface）；近远及远远共边的位置 / 法线 / UV / 颜色逐点对照见 data/seam" %
            (sum(1 for pc in B["pieces"] if "_Terrain_" in pc["id"]), tt), font=F(18), fill=(20, 30, 34))
    im2.crop((0, 0, im2.width, yb + 50)).save(os.path.join(ST, "boards", "v006C-2-technical.png")); print("COMPOSE_006C_OK far"); sys.exit(0)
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
