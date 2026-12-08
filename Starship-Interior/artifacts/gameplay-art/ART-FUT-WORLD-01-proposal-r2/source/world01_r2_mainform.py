# ART-FUT-WORLD-01 r2 (Claude, MAIN-186 low-priority concept evidence): keeps the r1 colour far-silhouettes and adds, on the SAME framing,
# a black / white MAIN-FORM mask of each place (black = ground mass + structures + landmarks; white = everything else: sky, stars, steam,
# work lights, window lights, data lines), at 64 and 32 px. Two metrics, both without a pass threshold:
#   整幅色彩差异 (whole-image colour difference) = the r1 "silhouetteDistinctness": mean |RGB| difference at 64 x 20 px, sky included
#   主形差异     (main-form difference)          = mean |coverage| difference of the masks at 64 x 20 and 32 x 10 px
# plus Codex's diagnostic: the share of the colour difference coming from the upper 30 % strip (mostly sky).
# r2 colour variants only where MAIN-186 asked (local value / landmark volume, no added clutter, no decorative glow):
#   border colony  - lighter domes with a dark base ring (domes no longer the ground's colour); the comm mast as a heavier landmark
#                    (thicker, a dish and a base hut)
#   survey frontier - the anchor station and the survey mast as larger, light-valued masses (cold star-light grey) instead of orange dots;
#                    orange stays a small marker
# The scene code is the r1 world01_boards.draw_region, restructured so every random draw happens in the same order in every mode - the r1
# colour images are reproduced bit-exactly (checked against the r1 board). The anomaly slot stays a data / instrument layer: no main form.
# Usage: python world01_r2_mainform.py <r1 far-silhouettes board png> <r1 world-01-proposal.json> <out dir> <font>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
R1BOARD, R1JSON, OUT, FONT = sys.argv[1:5]; F = lambda s: ImageFont.truetype(FONT, s); os.makedirs(OUT, exist_ok=True)
R1 = json.load(open(R1JSON, encoding="utf-8")); REG = R1["regions"]; RID = {r["id"]: r for r in REG}
def hexc(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
W, H = 960, 300
def sky(top, bot):
    t = np.linspace(0, 1, H)[:, None, None]; a, b = np.array(hexc(top), float), np.array(hexc(bot), float); return (a * (1 - t) + b * t).repeat(W, 1)
def terrain(rng, base, amp, rough):
    x = np.arange(W); y = np.full(W, float(base))
    for k in range(1, 6): y += amp / k ** rough * np.sin(x / W * 2 * math.pi * k * rng.uniform(.6, 1.4) + rng.uniform(0, 6.28))
    return y
def scene(r, seed, mode, variant="r1"):
    """mode 'color' -> RGB like r1; mode 'mask' -> L, 255 = main form. Same random sequence in every mode / variant."""
    rng = np.random.default_rng(seed); color = mode == "color"
    im = Image.fromarray(sky(*r["sky"]).astype(np.uint8)) if color else Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
    g = hexc(r["ground"]); dark = tuple(int(v * .45) for v in g)
    def c(col, form=True):                                    # fill for this mode; None = not drawn (non-form element in a mask)
        return col if color else (255 if form else None)
    def poly(pts, col, form=True):
        f = c(col, form)
        if f is not None: d.polygon(pts, fill=f)
    def rect(b, col, form=True):
        f = c(col, form)
        if f is not None: d.rectangle(b, fill=f)
    def ell(b, col, form=True, outline=False, width=1):
        f = c(col, form)
        if f is None: return
        d.ellipse(b, outline=f, width=width) if outline else d.ellipse(b, fill=f)
    def line(pts, col, width, form=True):
        f = c(col, form)
        if f is not None: d.line(pts, fill=f, width=width)
    def chord(b, col, form=True):
        f = c(col, form)
        if f is not None: d.chord(b, 180, 360, fill=f)
    if r["id"] == "start":
        yb = terrain(rng, 230, 6, 1.2); poly([(0, H)] + [(x, yb[x]) for x in range(W)] + [(W, H)], g)
        for k, (r0, h) in enumerate(((320, 26), (520, 40), (700, 52))): poly([(r0 - 10, H), (r0 + 260, H), (r0 + 260, H - h), (r0 + 20, H - h)], tuple(int(v * (.9 - .1 * k)) for v in g))
        for x in range(80, 260, 22): rect((x, 212, x + 16, 230), (60, 80, 76))
        ell((560, 150, 640, 186), dark, outline=True, width=6)
        for i in range(5): rect((420 + i * 14, 180, 430 + i * 14, 232), dark)
    elif r["id"] == "industrial":
        yb = terrain(rng, 250, 4, 1.5); poly([(0, H)] + [(x, yb[x]) for x in range(W)] + [(W, H)], g)
        for k in range(38):
            x = rng.uniform(0, W); w = rng.uniform(6, 26); h = rng.uniform(30, 150) * (1.2 if rng.random() < .2 else 1); typ = rng.random()
            if typ < .35: rect((x, 250 - h, x + w * .5, 252), dark)
            elif typ < .55: poly([(x - w, 252), (x + w * 2, 252), (x + w * 1.6, 250 - h * .6), (x - w * .6, 250 - h * .6)], dark)
            elif typ < .75: rect((x, 250 - h * .5, x + w * 3, 252), dark)
            else: line((x, 252, x, 250 - h), dark, 3); line((x, 250 - h, x + w * 3, 250 - h), dark, 3)
        for k in range(60): x, y = rng.uniform(0, W), rng.uniform(140, 248); ell((x - 1.5, y - 1.5, x + 1.5, y + 1.5), hexc("#C98B3B"), form=False)
        for k in range(5): x = rng.uniform(100, 860); ell((x - 40, 60 + k * 6, x + 40, 90 + k * 6), (150, 140, 130), form=False)
        ell((640, 30, 900, 70), (90, 84, 80), outline=True, width=4)
    elif r["id"] == "border":
        yb = terrain(rng, 240, 14, 1.1); poly([(0, H)] + [(x, yb[x]) for x in range(W)] + [(W, H)], g); domes = []
        for k in range(7):
            x = rng.uniform(80, 880); s = rng.uniform(14, 34); y0 = yb[int(min(max(x, 0), W - 1))]; domes.append((x, s, y0))
            if variant == "r2": chord((x - s, y0 - s - 2, x + s, y0 + s - 2), hexc("#4B4F52")); chord((x - s + 3, y0 - s + 1, x + s - 3, y0 + s - 5), hexc("#DAD6CB"))   # dark base ring, lighter shell
            else: chord((x - s, y0 - s, x + s, y0 + s), hexc(r["palette"][0]))
            if rng.random() < .6: ell((x - 2, y0 - s * .5, x + 2, y0 - s * .5 + 4), hexc("#E9C27A"), form=False)
        for k in range(9): x = 120 + k * 26; line((x, yb[x] - 2, x - 6, yb[x] - 22), dark, 3)
        for x0 in (700, 760):
            line((x0, yb[x0], x0, yb[x0] - 70), dark, 2)
            for a in (0, 2.1, 4.2): line((x0, yb[x0] - 70, x0 + 18 * math.cos(a), yb[x0] - 70 + 18 * math.sin(a)), dark, 2)
        if variant == "r2":
            rect((500, yb[520] - 26, 540, yb[520] + 2), hexc("#4B4F52")); line((520, yb[520], 520, 58), hexc("#4B4F52"), 6)                  # base hut + heavier mast
            chord((496, 84, 544, 132), hexc("#4B4F52")); ell((514, 52, 526, 64), hexc("#E9C27A"), form=False)                                    # dish; warm light stays a light
        else: line((520, yb[520], 520, 80), dark, 3); ell((514, 74, 526, 86), hexc("#E9C27A"), form=False)
    elif r["id"] == "frontier":
        stars = rng.random((900, 2)) * [W, 200]
        if color:
            for x, y in stars: d.point((x, y), fill=(220, 225, 235))
        yb = terrain(rng, 262, 10, 1.3); poly([(0, H)] + [(x, yb[x]) for x in range(W)] + [(W, H)], g)
        for x, y, solid in ((300, 150, False), (420, 140, False), (540, 135, True), (660, 130, True)):
            if solid: ell((x - 7, y - 7, x + 7, y + 7), hexc("#E0662A"))
            else: ell((x - 7, y - 7, x + 7, y + 7), hexc("#E0662A"), outline=True, width=2)
        if variant == "r2":
            LIGHT = hexc("#8FA3B8"); rect((160, yb[180] - 22, 204, yb[180] + 2), LIGHT); line((180, yb[180] - 20, 180, 140), LIGHT, 7); rect((168, 134, 192, 142), hexc("#E0662A"))   # hut + mast, orange cap only
            rect((770, 66, 930, 78), LIGHT); ell((815, 36, 885, 106), LIGHT, outline=True, width=7); rect((842, 60, 858, 84), LIGHT)            # larger anchor station mass
        else:
            line((180, yb[180], 180, 160), (30, 34, 38), 4); rect((168, 156, 192, 164), hexc("#E0662A"))
            rect((820, 70, 900, 76), (60, 66, 74)); ell((845, 55, 875, 91), (60, 66, 74), outline=True, width=3)
    else:                                                                                                                    # anomaly: instruments + data only
        yb = terrain(rng, 255, 5, 1.4); poly([(0, H)] + [(x, yb[x]) for x in range(W)] + [(W, H)], g)
        for k in range(6): x = 260 + k * 70; line((x, yb[x], x, yb[x] - 26), (70, 78, 84), 3); chord((x - 14, yb[x] - 46, x + 14, yb[x] - 18), (70, 78, 84))
        if color:
            xs = np.arange(100, 860); a = 120 + 18 * np.sin(xs / 37.0); b = a + np.where(xs > 520, 9 * np.sin((xs - 520) / 11.0), 0)
            d.line(list(zip(xs, a)), fill=hexc("#5FC4D0"), width=2); d.line(list(zip(xs, b)), fill=hexc("#A23B3B"), width=1); d.text((560, 150), "记录 A / 记录 B 不一致（仅数据）", font=F(13), fill=(200, 205, 210))
    return im
SEED = {r["id"]: 100 + i for i, r in enumerate(REG)}
# ---------------------------------------------------------------- 1. the r1 colour images must reproduce bit-exactly (crop from the r1 board)
board = Image.open(R1BOARD).convert("RGB"); REPRO = {}
for i, r in enumerate(REG):
    y = 44 + i * (H + 26); a = np.asarray(board.crop((12, y, 12 + W, y + H))); b = np.asarray(scene(r, SEED[r["id"]], "color"))
    REPRO[r["id"]] = int(np.abs(a.astype(int) - b.astype(int)).max())
assert all(v == 0 for v in REPRO.values()), REPRO
PLACES = ["start", "industrial", "border", "frontier"]
def metrics(var):
    cimg = {p: scene(RID[p], SEED[p], "color", var.get(p, "r1")) for p in PLACES}; mimg = {p: scene(RID[p], SEED[p], "mask", var.get(p, "r1")) for p in PLACES}
    c64 = {p: np.asarray(cimg[p].resize((64, 20), Image.BOX).convert("RGB"), np.float64) / 255 for p in PLACES}
    m = {s: {p: np.asarray(mimg[p].resize(s, Image.BOX), np.float64) / 255 for p in PLACES} for s in ((64, 20), (32, 10))}
    out = {}
    for i, a in enumerate(PLACES):
        for b in PLACES[i + 1:]:
            dc = np.abs(c64[a] - c64[b]); top = dc[:6].sum() / dc.sum()
            out["%s~%s" % (a, b)] = {"整幅色彩差异 (wholeImageColourDifference, 64x20)": round(float(dc.mean()), 3), "上部 30% 条带贡献 (upper30PercentShare)": round(float(top), 3),
                                     "主形差异 64x20 (mainFormDifference)": round(float(np.abs(m[(64, 20)][a] - m[(64, 20)][b]).mean()), 3),
                                     "主形差异 32x10 (mainFormDifference)": round(float(np.abs(m[(32, 10)][a] - m[(32, 10)][b]).mean()), 3)}
    return out, cimg, mimg
M1, C1, K1 = metrics({}); M2, C2, K2 = metrics({"border": "r2", "frontier": "r2"})
r1dist = next(v for k, v in R1.items() if k.startswith("silhouetteDistinctness"))
assert all(abs(M1[k]["整幅色彩差异 (wholeImageColourDifference, 64x20)"] - v) < 1e-9 for k, v in r1dist.items()), "r1 metric must reproduce"
for p in PLACES:
    for tag, c_, k_ in (("r1", C1, K1), ("r2", C2, K2)): c_[p].save(os.path.join(OUT, "colour-%s-%s.png" % (p, tag))); k_[p].save(os.path.join(OUT, "mainform-%s-%s.png" % (p, tag)))
# ---------------------------------------------------------------- board
ROWS = [("start", "r1", "起始星系（参照，未改）"), ("industrial", "r1", "工业星系（未改）"), ("border", "r1", "边境殖民地 r1"), ("border", "r2", "边境殖民地 r2：穹顶加深色底环、通信桅加体量"),
        ("frontier", "r1", "勘探前沿 r1"), ("frontier", "r2", "勘探前沿 r2：锚站 / 测绘桅改为浅色主体，橙色只作小标记")]
BW = 1900; bd = Image.new("RGB", (BW, 1900), (246, 246, 242)); d = ImageDraw.Draw(bd)
d.text((16, 12), "ART-FUT-WORLD-01 r2 · 同背景、同景别的黑白主形对照（远期储备；CPU 程序绘制示意，不是远景资产；不设通过门槛）", font=F(21), fill=(20, 30, 34))
d.text((16, 46), "黑 = 地面主体 + 构筑物 + 地标；白 = 天空、星点、蒸汽、工作灯、窗光、数据线。左两列 1/2 尺寸原图；右侧为 64 / 32 px 缩图（最近邻放大）。“未解释异常”是数据层，不是地点，不参与。", font=F(14), fill=(80, 88, 94))
hdr = [(16, "彩色（r1 / r2）"), (520, "黑白主形"), (1024, "64 px 彩色 / 主形"), (1460, "32 px 彩色 / 主形")]
for x, t in hdr: d.text((x, 84), t, font=F(14), fill=(20, 30, 34))
y = 110
for p, var, label in ROWS:
    ci = (C1 if var == "r1" else C2)[p]; mi = (K1 if var == "r1" else K2)[p]
    bd.paste(ci.resize((480, 150), Image.LANCZOS), (16, y)); bd.paste(Image.eval(mi, lambda v: 255 - v).convert("RGB").resize((480, 150), Image.LANCZOS), (520, y))
    for k, (s, z, x0) in enumerate((((64, 20), 6, 1024), ((32, 10), 12, 1460))):
        bd.paste(ci.resize(s, Image.BOX).resize((s[0] * z // 2, s[1] * z // 2), Image.NEAREST), (x0, y))
        bd.paste(Image.eval(mi.resize(s, Image.BOX), lambda v: 255 - v).convert("RGB").resize((s[0] * z // 2, s[1] * z // 2), Image.NEAREST), (x0, y + s[1] * z // 2 + 6))
    d.text((16, y + 152), label, font=F(13), fill=(170, 90, 20) if var == "r2" else (20, 30, 34)); y += 186
def table(x, y, M, title):
    d.text((x, y), title, font=F(15), fill=(20, 30, 34)); y += 26; cols = ["组合", "整幅色彩差异", "上部 30% 贡献", "主形差异 64", "主形差异 32"]; cx = [0, 230, 380, 520, 650]
    for i, h in enumerate(cols): d.text((x + cx[i], y), h, font=F(12), fill=(90, 98, 104))
    y += 20
    for k, v in M.items():
        vals = list(v.values())
        for i, t in enumerate([k] + ["%.3f" % vals[0], "%.0f%%" % (100 * vals[1]), "%.3f" % vals[2], "%.3f" % vals[3]]): d.text((x + cx[i], y), t, font=F(12), fill=(20, 30, 34))
        y += 19
    return y
ya = table(16, y + 6, M1, "r1（复现，数值与 r1 一致）"); yb_ = table(960, y + 6, M2, "r2（边境、前沿换成 r2 变体）")
y = max(ya, yb_) + 12
for t in ["“整幅色彩差异”就是 r1 的 silhouetteDistinctness，包含天空与背景，只说明整幅观感不同，不是剪影可辨识的证明，也不作阈值。",
          "“主形差异”只比黑白主形（同一背景、同一景别），两类数值分开看，不合成一个分数。",
          "r2 只改局部明暗和主地标体量：没有加密零件、没有装饰霓虹；起始星系和工业星系未改。异常槽位仍只在仪器 / 数据层。"]:
    d.text((16, y), "· " + t, font=F(13), fill=(30, 40, 44)); y += 22
bd = bd.crop((0, 0, BW, y + 20)); bd.save(os.path.join(OUT, "WORLD-01-r2-main-form.png"))
json.dump({"task": "MAIN-186 WORLD01 low-priority concept evidence", "r1ColourReproducedBitExact": REPRO, "r1MetricReproduced": True,
           "metricNames": {"整幅色彩差异": "r1 silhouetteDistinctness renamed: mean |RGB| difference at 64 x 20 px, sky / background included", "主形差异": "mean |coverage| difference of black / white main-form masks, same background and framing",
                           "上部 30% 贡献": "share of the colour difference from the upper 6 of 20 rows (mostly sky; not a semantic segmentation)"},
           "noThreshold": True, "maskRule": "form = ground mass, structures, landmarks (incl. the orbital ring and the anchor station); not form = sky, stars, steam, work lights, window lights, data lines",
           "r1": M1, "r2": M2, "r2Changes": {"border": ["domes lighter (#DAD6CB) with a dark base ring (#4B4F52)", "comm mast 6 px with a dish and a base hut; the warm light kept as a light"],
                                              "frontier": ["survey mast 7 px with a light hut (#8FA3B8), orange only as the cap", "anchor station larger (ring 70 px, deck 160 px) in the same light grey"],
                                              "unchanged": ["start", "industrial", "anomaly (data layer only)"]}},
          open(os.path.join(OUT, "world-01-r2-mainform.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("WORLD01_R2_OK", json.dumps({k: [v[x] for x in v] for k, v in M2.items()}, ensure_ascii=False))
print("R1", json.dumps({k: [v[x] for x in v] for k, v in M1.items()}, ensure_ascii=False))
