# ART-GP-007 r3 (Claude, MAIN-187): (1) the composite icon set "r1 base + r2 overlay + r3 overlay" resolved path by path with SHA and
# audited (26 glyphs x 64 / 48 px, strict 2 px border, unique masks); (2) GP007-r3-icon-margin.png - the 20 repaired files before / after,
# the rejected bracket option and the alpha table; (3) GP007-r3-sightline.png - x = 0 plane sections with the pivots, the deployed-barrel
# bounding circle (contact), the azimuth-180 sampled rays (sightline) and the six witness rays, plus the five-things table. CPU, numpy + PIL.
# Usage: python gp007_r3_boards.py <r1 icons> <r2 icons> <r3 icons> <rejected r3 icons> <sightline-r3.json> <k01_tris.npz> <k01.json>
#                                  <reference-membership.json> <out dir> <font>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
I1, I2, I3, IREJ, SJ, NPZ, JS, MEMB, OUT, FONT = sys.argv[1:11]; os.makedirs(OUT, exist_ok=True)
def F(s): return ImageFont.truetype(FONT, s)
BG, INK, MUTE, RED = (246, 246, 242), (20, 30, 34), (90, 98, 104), (190, 50, 40)
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def alpha(p): return np.asarray(Image.open(p).getchannel("A")).astype(int)
def border(a, n): return int(max(a[:n].max(), a[-n:].max(), a[:, :n].max(), a[:, -n:].max()))
def wrap(d, t, f, w):
    out, ln = [], ""
    for ch in t:
        if d.textlength(ln + ch, font=f) > w and ln: out.append(ln); ln = ch
        else: ln += ch
    return out + ([ln] if ln else [])
def para(d, xy, t, f, w, fill=INK, gap=5):
    x, y = xy
    for ln in wrap(d, t, f, w): d.text((x, y), ln, font=f, fill=fill); y += f.size + gap
    return y
# ================================================================ 1. composite resolution + audit
names = sorted(f[:-4] for f in os.listdir(os.path.join(I1, "48")) if f.endswith(".png")); RES = {}; masks = {64: [], 48: []}
for px in (64, 48):
    for nm in names:
        p3, p2, p1 = os.path.join(I3, str(px), nm + ".png"), os.path.join(I2, str(px), nm + ".png"), os.path.join(I1, str(px), nm + ".png")
        layer, p = ("r3", p3) if os.path.isfile(p3) else (("r2", p2) if os.path.isfile(p2) else ("r1", p1))
        a = alpha(p); RES["icons/%d/%s.png" % (px, nm)] = {"layer": layer, "sha256": sha(p), "border2pxMaxAlpha": border(a, 2), "edge1pxMaxAlpha": border(a, 1)}; masks[px].append(a.tobytes())
AUD = {"composite": "r1 base (ART-GP-007-interceptor-concept/staging/icons) + r2 overlay (ART-GP-007-interceptor-concept-r2/staging/icons, 8 files) + r3 overlay (this package, 20 files)",
       "files": RES, "count": len(RES), "allStrict2pxZero": all(v["border2pxMaxAlpha"] == 0 for v in RES.values()),
       "uniqueAlphaMasks": {str(px): len(set(masks[px])) == len(names) for px in (64, 48)}, "layers": {l: sum(v["layer"] == l for v in RES.values()) for l in ("r1", "r2", "r3")}}
assert AUD["allStrict2pxZero"] and all(AUD["uniqueAlphaMasks"].values()) and AUD["layers"] == {"r1": 24, "r2": 8, "r3": 20}, AUD["layers"]
json.dump(AUD, open(os.path.join(OUT, "icon-composite-r3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# ================================================================ 2. icon board
R3J = json.load(open(os.path.join(I3, "r3-icons.json"), encoding="utf-8")); rows = {(r["key"], r["size"]): r for r in R3J["rows"]}
def tile(path, px, z):
    a = Image.open(path).getchannel("A"); base = Image.new("RGB", (px, px), (32, 36, 42)); base.paste(Image.new("RGB", (px, px), (238, 238, 238)), (0, 0), a)
    big = base.resize((px * z, px * z), Image.NEAREST); dd = ImageDraw.Draw(big, "RGBA"); b = 2 * z; s = px * z
    for r_ in ((0, 0, s - 1, b - 1), (0, s - b, s - 1, s - 1), (0, b, b - 1, s - b - 1), (s - b, b, s - 1, s - b - 1)): dd.rectangle(r_, fill=(220, 60, 60, 70))
    return big
bd = Image.new("RGB", (1900, 2200), BG); d = ImageDraw.Draw(bd)
d.text((20, 14), "ART-GP-007 r3 · 20 张组件图标的 2 px 全透明边框（只改修饰线留白；设计预览）", font=F(22), fill=INK)
d.text((20, 50), "红 = 最外 2 px。下划线 / 斜杠内收 1 单位（64 单位坐标，笔画 4.2 不变）；方括号内收 2.5、笔画 4.2 → 3.6。图形主体（0.66 比例）不变，没有清除任何边框像素，r2 的“>8 拒绝”护栏不动、也没用上。", font=F(14), fill=MUTE)
COMPS = ["propulsion", "sensor", "power", "cooling", "weapon"]; y = 90
for st, px, z, lab in (("degraded", 48, 3, "降级（下划线）48 px"), ("failed", 48, 3, "失效（斜杠）48 px"), ("isolated", 48, 3, "已隔离（方括号）48 px"), ("isolated", 64, 2, "已隔离（方括号）64 px")):
    d.text((20, y + 60), lab, font=F(14), fill=INK); x = 230
    for ck in COMPS:
        k = "dmg_%s_%s" % (ck, st); r = rows[(k, px)]
        bd.paste(tile(os.path.join(I1, str(px), k + ".png"), px, z), (x, y)); bd.paste(tile(os.path.join(I3, str(px), k + ".png"), px, z), (x + px * z + 6, y))
        d.text((x, y + px * z + 2), "r1 边2px %d" % r["before"]["border2px"], font=F(11), fill=RED if r["before"]["border2px"] else MUTE)
        d.text((x + px * z + 6, y + px * z + 2), "r3 边2px %d" % r["after"]["border2px"], font=F(11), fill=MUTE); x += 2 * px * z + 26
    y += px * z + 34
d.text((20, y), "被否决的方案（保留在 history/）：方括号笔画 4.2 不变、内收 3.0 也能让边框为 0，但推进图标的左方括号与舱体之间只剩 alpha 105/255 的低谷——两者粘连，削弱“隔离”符号。", font=F(14), fill=INK); y += 26
rk = "dmg_propulsion_isolated"; bd.paste(tile(os.path.join(I1, "48", rk + ".png"), 48, 4), (230, y)); bd.paste(tile(os.path.join(IREJ, "48", rk + ".png"), 48, 4), (430, y)); bd.paste(tile(os.path.join(I3, "48", rk + ".png"), 48, 4), (630, y))
for xx, t in ((230, "r1（边框 9）"), (430, "否决：4.2 / 内收 3（低谷 105）"), (630, "采用：3.6 / 内收 2.5（低谷 %d）" % rows[(rk, 48)]["bracketBodyValley"]["after"])): d.text((xx, y + 196), t, font=F(12), fill=INK)
y += 230
d.text((20, y), "合成清单审计（r1 底包 + r2 覆盖 + r3 覆盖）：26 种 × 64 / 48 px = %d 张，最外 2 px 全为 0：%s；alpha 掩码两两不同：64 %s / 48 %s；来源层 r1 %d、r2 %d、r3 %d。"
       % (AUD["count"], "是" if AUD["allStrict2pxZero"] else "否", AUD["uniqueAlphaMasks"]["64"], AUD["uniqueAlphaMasks"]["48"], AUD["layers"]["r1"], AUD["layers"]["r2"], AUD["layers"]["r3"]), font=F(14), fill=INK); y += 30
d.text((20, y), "alpha 前后（最外 1 px / 2 px 最大值；24 px 仅诊断，不是交付尺寸）", font=F(14), fill=INK); y += 24
cx = [20, 330, 400, 560, 720, 900]
for i, h in enumerate(("文件", "尺寸", "r1：1 / 2 px", "r3：1 / 2 px", "方括号—主体低谷", "交付")): d.text((cx[i], y), h, font=F(12), fill=MUTE)
y += 18
for r in R3J["rows"]:
    v = r.get("bracketBodyValley"); cells = [r["key"], str(r["size"]), "%d / %d" % (r["before"]["edge1px"], r["before"]["border2px"]), "%d / %d" % (r["after"]["edge1px"], r["after"]["border2px"]),
                                           "" if not v else "%d → %d" % (v["before"], v["after"]), "是" if r["delivered"] else "诊断"]
    for i, t in enumerate(cells): d.text((cx[i], y), t, font=F(11), fill=INK if r["delivered"] else MUTE)
    y += 16
y += 8
for t in ["24 px 诊断：边框仍有 alpha 2–3，推进图标的已隔离方括号在 24 px 与舱体粘连（低谷 129）。24 px 暂不作正式 HUD 尺寸；真要用时需单独定边距。",
          "正常态、敌意族和其余尺寸都没有重画；降级 / 失效的 64 px 仍用 r1 文件（已通过），所以这两种状态的 64 与 48 px 修饰线位置相差 1 单位（48 px 下 0.75 px）。"]:
    y = para(d, (20, y), "· " + t, F(13), 1860) + 2
bd = bd.crop((0, 0, 1900, y + 20)); bd.save(os.path.join(OUT, "GP007-r3-icon-margin.png"))
# ================================================================ 3. sightline board
SL = json.load(open(SJ, encoding="utf-8")); T = np.load(NPZ)["tris"].astype(np.float64); OB = json.load(open(JS, encoding="utf-8"))["objects"]; MB = {o["referenceObject"]: o for o in json.load(open(MEMB, encoding="utf-8"))["objects"]}
OBJ = np.concatenate([np.full(o["triangles"], k) for k, o in enumerate(OB)]); CUR = T[np.array([MB[o["name"]]["currentImportedAndBound"] for o in OB])[OBJ]]
d_ = CUR[:, :, 0]; s_ = np.sign(d_); m_ = ~((s_ > 0).all(1) | (s_ < 0).all(1)); SEG = []
for t, dd in zip(CUR[m_], d_[m_]):
    pts = []
    for i in range(3):
        a, b = i, (i + 1) % 3
        if dd[a] == 0: pts.append(t[a])
        if (dd[a] < 0 < dd[b]) or (dd[b] < 0 < dd[a]): pts.append(t[a] + dd[a] / (dd[a] - dd[b]) * (t[b] - t[a]))
    if len(pts) >= 2: SEG.append(((pts[0][1], pts[0][2]), (pts[1][1], pts[1][2])))
bd = Image.new("RGB", (1900, 1700), BG); d = ImageDraw.Draw(bd)
d.text((20, 14), "ART-GP-007 r3 · 炮管接触 ≠ 射线遮挡（x = 0 剖面，当前导入参考；方位 180° 采样射线，不是射界；设计预览，非 Unreal 实机）", font=F(21), fill=INK)
d.text((20, 48), "灰实线 = 当前导入参考面在 x = 0 的精确剖切（方位 180° 的射线正好在这个平面里）；虚线圆 = 已展开直炮管的包围球（半径 %.3f m）；红 = 候选舱成为新的首个遮挡物；灰 = 先碰到船壳；浅 = 无遮挡。候选框不含收口裙边。" % SL["barrel"]["boundingRadiusM"], font=F(13), fill=MUTE)
K = 70; Y0, Y1, Z0, Z1 = -13.4, 3.2, -0.2, 5.8; PW, PH = int((Y1 - Y0) * K), int((Z1 - Z0) * K)
def P(px0, py0, y, z): return ((y - Y0) * K, PH - (z - Z0) * K)                     # panel-local pixels (each panel has its own canvas, clipped)
PC = {"A2": (40, 130, 210), "A2f": (30, 160, 120), "C2": (225, 115, 25)}
for j, tur in enumerate(("T2", "T1")):
    top = 110 + j * (PH + 60); d.text((30, top - 30), "%s（枢轴 y %+.1f, z %.3f m）" % (tur, SL["pivotsBlenderM"][tur][1], SL["pivotsBlenderM"][tur][2]), font=F(16), fill=INK)
    panel = Image.new("RGB", (PW, PH), (252, 252, 250)); bd_, d = bd, ImageDraw.Draw(panel); px0, py0 = 0, 0
    for a, b in SEG: d.line((P(px0, py0, *a), P(px0, py0, *b)), fill=(80, 86, 96), width=2)
    o = SL["pivotsBlenderM"][tur]
    for pod in ("A2", "C2"):
        rr = SL["azimuth180Sweep"]["%s+%s" % (tur, pod)]["rows"]
        for r in rr:
            e = math.radians(r["el"]); dy, dz = -math.cos(e), math.sin(e); L = r["podEntryDistanceM"] if r["state"] == "podNewFirstBlocker" else (r["hullFirstDistanceM"] or 16.0)
            col = (220, 70, 60) if r["state"] == "podNewFirstBlocker" else ((150, 150, 150) if r["state"] == "hullFirst" else (205, 210, 216))
            if pod == "C2" and r["state"] != "podNewFirstBlocker": continue
            d.line((P(px0, py0, o[1], o[2]), P(px0, py0, o[1] + dy * L, o[2] + dz * L)), fill=col, width=1)
    for r in SL["azimuth180Sweep"]["%s+A2" % tur]["rows"]:
        if r["state"] != "podNewFirstBlocker":
            e = math.radians(r["el"]); L = r["hullFirstDistanceM"] or 16.0; col = (150, 150, 150) if r["state"] == "hullFirst" else (205, 210, 216)
            d.line((P(px0, py0, o[1], o[2]), P(px0, py0, o[1] - math.cos(e) * L, o[2] + math.sin(e) * L)), fill=col, width=1)
    for pod in ("A2", "A2f", "C2"):
        b = SL["pods"][pod]; (x0, y0_), (x1, y1_) = P(px0, py0, b["y"][0], b["z"][1]), P(px0, py0, b["y"][1], b["z"][0]); d.rectangle((x0, y0_, x1, y1_), outline=PC[pod], width=3 if pod != "A2f" else 2)
        d.text((x0, (y0_ - 18) if pod != "A2f" else y1_ + 2), pod, font=F(13), fill=PC[pod])
    cx_, cy_ = P(px0, py0, o[1], o[2]); rb = SL["barrel"]["boundingRadiusM"] * K
    for k_ in range(0, 360, 8): a0, a1 = math.radians(k_), math.radians(k_ + 4); d.line((cx_ + rb * math.cos(a0), cy_ + rb * math.sin(a0), cx_ + rb * math.cos(a1), cy_ + rb * math.sin(a1)), fill=(40, 40, 40), width=2)
    d.ellipse((cx_ - 5, cy_ - 5, cx_ + 5, cy_ + 5), fill=(20, 20, 20))
    for w in SL["witnessRays"]:
        if w["turret"] != tur: continue
        e = math.radians(w["elevationDeg"]); L = w["podEntryDistanceM"] if w["podIsNewFirstBlocker"] else w["hullFirstDistanceM"]; end = P(px0, py0, o[1] - math.cos(e) * L, o[2] + math.sin(e) * L)
        d.line((cx_, cy_, *end), fill=(120, 20, 120), width=3); d.ellipse((end[0] - 4, end[1] - 4, end[0] + 4, end[1] + 4), outline=(120, 20, 120), width=2)
    for zz in (0, 1, 2, 3, 4, 5):
        a = P(px0, py0, Y0, zz); d.line((0, a[1], 8, a[1]), fill=MUTE); d.text((10, a[1] - 7), "z %d" % zz, font=F(11), fill=MUTE)
    for yy in (-12, -10, -8, -6, -4, -2, 0, 2):
        a = P(px0, py0, yy, Z0); d.line((a[0], PH - 8, a[0], PH), fill=MUTE); d.text((a[0] + 3, PH - 18), "y %d" % yy, font=F(11), fill=MUTE)
    d.rectangle((0, 0, PW - 1, PH - 1), outline=(196, 198, 204)); bd_.paste(panel, (30, top)); d = ImageDraw.Draw(bd_)
FV = SL["fiveThings"]; y = 110 + 2 * (PH + 60) - 20
d.text((30, y), "五件事分开（每格只说本格已查范围）", font=F(16), fill=INK); y += 28
cols = [30, 160, 360, 640, 1100, 1390, 1620]; hd = ["组合", "座圈投影（XY）", "已展开炮管接触", "射线遮挡（方位 180° 采样）", "收纳全行程", "热区 / 尾流", ""]
for i, h in enumerate(hd[:-1]): d.text((cols[i], y), h, font=F(13), fill=MUTE)
y += 22
for k, v in FV.items():
    band = v["sightline"]["azimuth180BandPodNewFirstBlockerDeg"]
    cells = [k, "%+.2f m" % v["ringFootprintXY"]["gapM"], "间隙 %+.3f m（只限这根直炮管）" % v["deployedBarrelContact"]["gapM"],
             ("仰角 %+.1f° 至 %+.1f° 被候选舱新挡" % tuple(band)) if band else "本剖面采样未见新遮挡（不代表全角度）", "未定义，待Codex", "D5 = null，待Codex"]
    for i, t in enumerate(cells): d.text((cols[i], y), t, font=F(12), fill=RED if (i == 3 and band) else INK)
    y += 20
y += 8
for t in ["“不碰炮管”不等于“不挡射线”：T2 与 A2 / A2f 的已展开炮管包围球间隙只有 0.197 / 0.223 m 但不接触，同时方位 180° 上仰角约 −24.5° 至 −5° / −6° 的射线被候选舱新挡住；T1 在 −4.5° 至 −1° / −1.5°。",
          "紫线 = Codex MAIN-187 的 6 条样本射线，r3 逐条复跑：首次命中距离与 Codex 相同（差 0），C2 两条都先碰 Hull_Main——只证明这两条，不宣称 C2 全角度无影响。",
          "保留 C2 优先、A2 备选；不挪现船、不压扁候选、不限制炮塔角度来“修平”证据。收纳、热区、承力仍待 Codex；阶段 6 键 null，MAIN-183 不变。"]:
    y = para(d, (30, y), "· " + t, F(13), 1840) + 2
bd = bd.crop((0, 0, 1900, y + 20)); bd.save(os.path.join(OUT, "GP007-r3-sightline.png")); print("R3_BOARDS_OK", AUD["layers"], AUD["allStrict2pxZero"])
