# ART-UI-01 batch 3 (Claude): flat front views of the delivered sign geometry, v132 (left) against batch 3 (right), drawn
# straight from the raw FBX triangles (no renderer, CPU only). Each sign is projected on its own (right, up) axes, faces drawn
# far to near, coloured by material slot (linear tint -> sRGB). Printed-ink signs (no plate) get a neutral stand-in surface.
# Usage: python board_signs_b3.py <new build dir> <v132 fbx dir> <v132 signs.json> <font dir> <check-b3.json> <out png>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coplanar_raw import parse_fbx, find

NB, OFBX, OSJ, FONTS, CK, OUT = sys.argv[1:7]
NJ = json.load(open(os.path.join(NB, "signs.json"), encoding="utf-8")); OJ = json.load(open(OSJ, encoding="utf-8"))
NEW = {s["name"]: s for s in NJ["signs"]}; OLD = {s["name"]: s for s in OJ["signs"]}
CHG = json.load(open(CK, encoding="utf-8"))["changedSigns"]
SS = 2


def srgb(c): c = np.clip(np.array(c, float), 0, 1); return tuple(int(round(255 * (12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055))) for x in c)
def RZ(p): return np.array([p[1], -p[0], p[2]])


def geom(path, s, recipes):
    top = parse_fbx(path); objs = find(top, "Objects")[0][2]
    g = [g for g in find(objs, "Geometry") if g[1][2] == b"Mesh"][0]
    V = np.array(find(g[2], "Vertices")[0][1][0]).reshape(-1, 3); I = find(g[2], "PolygonVertexIndex")[0][1][0]
    lm = find(g[2], "LayerElementMaterial"); mats = find(lm[0][2], "Materials")[0][1][0] if lm else [0]
    T, M, poly, pi = [], [], [], 0
    for k in I:
        if k < 0:
            poly.append(-k - 1); T += [(poly[0], poly[j], poly[j + 1]) for j in range(1, len(poly) - 1)]
            M += [mats[pi] if len(mats) > 1 else mats[0]] * (len(poly) - 2); poly = []; pi += 1
        else: poly.append(k)
    n = RZ(s["front_blender"]); r = RZ(s["right_blender"]); u = np.cross(n, r)
    P = np.stack([V @ r, V @ u], 1) * 1000; D = V @ n                                  # mm in the sign plane, depth toward the viewer
    cols = [srgb(recipes[s["slots"][m]]["Tint"]) for m in M]
    return P, np.array(T), D, cols, [s["slots"][m] for m in M]


def draw(s, path, recipes, box, scale, centre):
    P, T, D, cols, slots = geom(path, s, recipes)
    W, H = box; im = Image.new("RGB", (W * SS, H * SS), (0, 0, 0)); d = ImageDraw.Draw(im)
    ink = [c for c, sl in zip(cols, slots) if "Ink" in sl]
    lum = np.mean([.2126 * c[0] + .7152 * c[1] + .0722 * c[2] for c in ink]) if ink else 0
    d.rectangle([0, 0, W * SS, H * SS], fill=(52, 60, 64) if lum > 128 else (196, 200, 200))     # stand-in mount surface
    order = np.argsort(D[T].mean(1))
    for i in order:
        q = [((P[v][0] - centre[0]) * scale * SS + W * SS / 2, (centre[1] - P[v][1]) * scale * SS + H * SS / 2) for v in T[i]]
        d.polygon(q, fill=cols[i])
    return im.resize((W, H), Image.LANCZOS)


rows = []
for n in CHG:
    s, o = NEW[n], OLD[n]
    Pn = geom(os.path.join(NB, "fbx", n + ".fbx"), s, NJ["recipes"])[0]; Po = geom(os.path.join(OFBX, n + ".fbx"), o, OJ["recipes"])[0]
    lo = np.minimum(Pn.min(0), Po.min(0)); hi = np.maximum(Pn.max(0), Po.max(0)); ext = hi - lo + 24
    scale = min(560 / ext[0], 150 / ext[1], 3.0); centre = (lo + hi) / 2
    rows.append((n, s, o, scale, centre, (int(ext[0] * scale) + 16, int(ext[1] * scale) + 16)))
CW = 600; pad = 14; head = 54
Hs = [max(r[5][1], 60) + head + pad for r in rows]
img = Image.new("RGB", (2 * CW + 3 * pad, sum(Hs) + 150), (14, 20, 24)); d = ImageDraw.Draw(img)
fr = lambda w, z: ImageFont.truetype(os.path.join(FONTS, "HarmonyOS_Sans_SC_%s.ttf" % w), z)
d.text((pad, 14), "标牌重出网格 · v132（左）与第三批（右）", font=fr("Medium", 22), fill=(232, 239, 236))
d.text((pad, 46), "取自交付 FBX 的实际三角面，按各牌自身的右、上方向正视绘制，材质槽按配方线性色转 sRGB；无光照、无渲染。印在原表面上的牌以中性色示意底面。",
       font=fr("Regular", 13), fill=(169, 188, 186))
y = 80
for (n, s, o, scale, centre, box), h in zip(rows, Hs):
    lh = lambda x: max(l["v_mm"][1] - l["v_mm"][0] for l in x["layout"]["lines"])          # tallest line, glyph extent
    d.text((pad, y), n, font=fr("Medium", 16), fill=(232, 239, 236))
    d.text((pad + 250, y + 2), "最高一行字高 %.1f → %.1f mm · 比例 %.2f px/mm" % (lh(o), lh(s), scale), font=fr("Regular", 13), fill=(169, 188, 186))
    d.text((pad, y + 24), " / ".join(l["text"] for l in o["layout"]["lines"]), font=fr("Regular", 14), fill=(150, 160, 160))
    d.text((CW + 2 * pad, y + 24), " / ".join(l["text"] for l in s["layout"]["lines"]), font=fr("Regular", 14), fill=(94, 211, 197))
    a = draw(o, os.path.join(OFBX, n + ".fbx"), OJ["recipes"], box, scale, centre)
    b = draw(s, os.path.join(NB, "fbx", n + ".fbx"), NJ["recipes"], box, scale, centre)
    img.paste(a, (pad, y + head)); img.paste(b, (CW + 2 * pad, y + head))
    y += h
d.text((pad, y + 10), "CPU 几何对照图（非渲染、非实机验收）", font=fr("Medium", 18), fill=(232, 239, 236))
d.text((pad, y + 40), "左：freight-art-v132/staging/signage/fbx（已交付，只读）；右：本批 fbx。同一行两侧比例相同。", font=fr("Regular", 13), fill=(169, 188, 186))
img = img.crop((0, 0, img.width, y + 70))
img.save(OUT, optimize=True)
print("BOARD", OUT, img.size, len(rows))
