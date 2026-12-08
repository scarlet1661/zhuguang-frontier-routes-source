# ART-FUT-TRANSIT-01 (Claude): stage-6 hardware silhouettes for the concept - the K-01 as it is (current exterior collections of
# Starship-Unity-Lab/ArtSource/Exterior/KestrelExterior.blend, read-only dump: "02 Exterior P2 - export" + "05 Drives P4a - export"),
# three CANDIDATE jump-core pod positions drawn as schematic outlines (position, 4U occupancy and power are NOT approved - 总体策划 6.3),
# and the lane facilities as same-scale silhouettes: beacon buoy, entrance marker pylon, navigation anchor station.
# CPU only (numpy + PIL polygon rasterising of the real triangles). Usage: python transit_hardware.py <k01_tris.npz> <k01.json> <out dir> <font ttf>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
NPZ, JS, OUT, FONT = sys.argv[1:5]; F = lambda s: ImageFont.truetype(FONT, s); os.makedirs(OUT, exist_ok=True)
T = np.load(NPZ)["tris"].astype(np.float64); OB = json.load(open(JS, encoding="utf-8"))["objects"]
KEEP = ("02 Exterior P2 - export", "05 Drives P4a - export"); sel, k = [], 0
for o in OB:
    if o["collections"][0] in KEEP: sel.append(np.arange(k, k + o["triangles"]))
    k += o["triangles"]
assert k == len(T); S = T[np.concatenate(sel)]; P = S.reshape(-1, 3); lo, hi = P.min(0), P.max(0)
print("K01 export collections", len(S), "triangles; bounds", lo.round(2).tolist(), hi.round(2).tolist())
def top_at(x0, x1, y0, y1, up=True):
    m = (P[:, 0] >= x0) & (P[:, 0] <= x1) & (P[:, 1] >= y0) & (P[:, 1] <= y1); return float(P[m, 2].max() if up else P[m, 2].min())
# candidate pods (schematic size 4.0 x 1.8 x 1.1 m - an outline to compare placements, not a frozen volume or a 4U claim)
L, Wd, Ht = 4.0, 1.8, 1.1
ztopA = top_at(-.9, .9, -8.5, -4.5); zbotB = top_at(-.9, .9, -3.0, 1.0, up=False); yaft = float(lo[1])
POD = {"JC-A 背脊": {"x": (-Wd / 2, Wd / 2), "y": (-8.5, -8.5 + L), "z": (ztopA - .2, ztopA - .2 + Ht),
                     "effects": ["外形顶面加高约 0.9 m：泊位 / 机库净高要复核", "检修需外部登顶，或在舱顶开检修口（影响内舱顶部管线）", "离起落架、舷梯和货口最远"]},
       "JC-B 腹部龙骨": {"x": (-Wd / 2, Wd / 2), "y": (-3.0, -3.0 + L), "z": (zbotB + .2 - Ht, zbotB + .2),
                         "effects": ["着陆离地净空减少约 0.9 m：起落架长度 / 地表坪面要复核", "必须避开起落架舱门与舷梯扫掠（全行程需 Codex 核）", "从货舱地板下检修最近"]},
       "JC-C 尾部双推进之间": {"x": (-Wd / 2, Wd / 2), "y": (yaft - 1.2, yaft - 1.2 + L), "z": (.3, .3 + Ht),
                             "effects": ["总长增加约 1.2 m：泊位长度 / 离场走廊要复核", "靠近主推进尾流与散热区：需热防护", "外形最不显眼；对内舱影响最小"]}}
def raster(axes, scale, pad=20, flipx=False):
    a, b = axes; A = S[:, :, a] * (-1 if flipx else 1); B = S[:, :, b]; amin, amax, bmin, bmax = A.min(), A.max(), B.min(), B.max()
    w, h = int((amax - amin) * scale) + 2 * pad, int((bmax - bmin) * scale) + 2 * pad; im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    for t in zip(A, B):
        pts = [(pad + (u - amin) * scale, pad + (bmax - v) * scale) for u, v in zip(*t)]; d.polygon(pts, fill=255)
    return im, (amin, bmax, pad, scale, flipx)
def to_px(frame, u, v): amin, bmax, pad, scale, flipx = frame; u = -u if flipx else u; return pad + (u - amin) * scale, pad + (bmax - v) * scale
SC = 22.0; views = {"侧视（机头向右）": ((1, 2), False), "顶视（机头向右）": ((1, 0), False), "前视": ((0, 2), False)}
panels = {}
for name, (ax, fx) in views.items():
    m, fr = raster(ax, SC, flipx=fx); rgb = Image.new("RGB", m.size, (246, 246, 242)); rgb.paste((70, 76, 84), mask=m); panels[name] = (rgb, fr, ax)
W = max(sum(p[0].width for p in panels.values()) + 80, 1900); H = 1700; im = Image.new("RGB", (W, H), (246, 246, 242)); d = ImageDraw.Draw(im)   # (first draw: 1498 px cut the third pod's notes off)
d.text((20, 14), "TRANSIT-01 · 阶段 6 跃迁核心候选位置与航道设施剪影（设计预览，非 Unreal；位置 / 4U 占用 / 功率均未批准，见总体策划 6.3）", font=F(22), fill=(20, 30, 34))
d.text((20, 48), "K-01 剪影 = 当前外壳 Exterior P2 + Drives P4a 的真实三角投影（KestrelExterior.blend 只读）；候选舱为 4.0 × 1.8 × 1.1 m 示意轮廓，只用于比较位置，不是冻结体积", font=F(15), fill=(70, 80, 84))
x0 = 20; COLS = {"JC-A 背脊": (210, 120, 20), "JC-B 腹部龙骨": (40, 120, 200), "JC-C 尾部双推进之间": (170, 60, 150)}
for name, (rgb, fr, ax) in panels.items():
    im.paste(rgb, (x0, 90)); dd = ImageDraw.Draw(im); dd.text((x0, 70), name + "  · 1 m = %d px" % SC, font=F(15), fill=(20, 30, 34))
    for pn, pod in POD.items():
        ka = "xyz"[ax[0]]; kb = "xyz"[ax[1]]; (u0, u1), (v0, v1) = pod[ka], pod[kb]; p0, p1 = to_px(fr, u0, v1), to_px(fr, u1, v0)
        dd.rectangle((x0 + min(p0[0], p1[0]), 90 + min(p0[1], p1[1]), x0 + max(p0[0], p1[0]), 90 + max(p0[1], p1[1])), outline=COLS[pn], width=3)
    x0 += rgb.width + 20
ty = 90 + max(p[0].height for p in panels.values()) + 20
for i, (pn, pod) in enumerate(POD.items()):
    xx = 20 + i * 620; d.rectangle((xx, ty, xx + 16, ty + 16), outline=COLS[pn], width=3); d.text((xx + 24, ty - 2), pn, font=F(17), fill=COLS[pn])
    for j, e in enumerate(pod["effects"]): d.text((xx, ty + 26 + j * 22), "· " + e, font=F(14), fill=(30, 40, 44))
# ---------------------------------------------------------------- jump-core pod appearance (form language only, shared by all three positions)
PS = 55.0; PX, PY = 1510, 112; GREY, RING, FIN, LINE = (70, 76, 84), (110, 116, 124), (90, 96, 104), (160, 160, 160)
def dashed_rect(x0, y0, x1, y1):
    for a in np.arange(x0, x1, 8): d.line((a, y0, min(a + 4, x1), y0), fill=LINE); d.line((a, y1, min(a + 4, x1), y1), fill=LINE)
    for b in np.arange(y0, y1, 8): d.line((x0, b, x0, min(b + 4, y1)), fill=LINE); d.line((x1, b, x1, min(b + 4, y1)), fill=LINE)
RINGS_U, FINS_U = (2.5, 2.9, 3.3), (.4, .6, .8, 1.0)
sv = lambda u, v: (PX + u * PS, PY + (Ht - v) * PS)                                    # side: along length (aft 0 -> front 4), height
dashed_rect(*sv(0, Ht), *sv(L, 0)); d.polygon([sv(*p) for p in ((.2, .1), (.2, .85), (.35, 1.0), (3.5, 1.0), (3.8, .75), (3.8, .35), (3.5, .1))], fill=GREY)
for c in RINGS_U: d.rectangle((*sv(c - .06, 1.05), *sv(c + .06, .05)), fill=RING)
for f in FINS_U: d.rectangle((*sv(f - .025, .9), *sv(f + .025, .2)), fill=FIN)
d.rectangle((*sv(1.4, .8), *sv(2.1, .35)), outline=(150, 156, 164), width=2); d.rectangle((*sv(.4, .1), *sv(3.4, 0)), fill=FIN)
for u, t in ((.7, "散热鳍"), (1.75, "检修口"), (2.9, "发射环 ×3")): w_ = d.textlength(t, font=F(12)); d.text((sv(u, 0)[0] - w_ / 2, sv(u, 0)[1] + 4), t, font=F(12), fill=(30, 40, 44))
d.text((PX, PY - 40), "跃迁核心舱外观候选（只定造型语言）", font=F(16), fill=(20, 30, 34)); d.text((PX, PY - 20), "侧 / 顶 / 前视 · 1 m = %d px · 虚线 = 示意包络" % PS, font=F(12), fill=(70, 80, 84))
TY = PY + Ht * PS + 30; tv = lambda u, w: (PX + u * PS, TY + (Wd / 2 - w) * PS)           # top: along length, across width
dashed_rect(*tv(0, Wd / 2), *tv(L, -Wd / 2)); d.polygon([tv(*p) for p in ((.2, -.75), (.2, .75), (3.5, .75), (3.8, .5), (3.8, -.5), (3.5, -.75))], fill=GREY)
for c in RINGS_U: d.rectangle((*tv(c - .06, .8), *tv(c + .06, -.8)), fill=RING)
for f in FINS_U:
    for s in (1, -1): d.rectangle((*tv(f - .025, max(s * .75, s * .9)), *tv(f + .025, min(s * .75, s * .9))), fill=FIN)
FX = PX + L * PS + 40; fv = lambda w, v: (FX + (w + Wd / 2) * PS, PY + (Ht - v) * PS)    # front: across width, height
dashed_rect(*fv(-Wd / 2, Ht), *fv(Wd / 2, 0)); d.polygon([fv(*p) for p in ((-.8, .05), (.8, .05), (.8, .9), (.65, 1.05), (-.65, 1.05), (-.8, .9))], fill=RING)
d.polygon([fv(*p) for p in ((-.75, .1), (.75, .1), (.75, .85), (.6, 1.0), (-.6, 1.0), (-.75, .85))], fill=GREY); d.rectangle((*fv(-.5, .75), *fv(.5, .35)), fill=(100, 106, 114))
for s in (1, -1): d.rectangle((*fv(min(s * .75, s * .9), .9), *fv(max(s * .75, s * .9), .2)), fill=FIN)
d.rectangle((*fv(-.3, .1), *fv(.3, 0)), fill=FIN)
for j, n in enumerate(["· 前段三道褶皱场发射环，后段散热鳍，侧面检修口，底部安装导轨", "· 全部细节在 4.0 × 1.8 × 1.1 m 示意包络内", "· 外壳不发光、不带状态灯：状态只在 HUD / NAV 图标显示",
                       "· 三个候选位置共用同一外形；尺寸随阶段 6 规则小样冻结"]):
    d.text((PX - 10, TY + Wd * PS + 14 + j * 19), n, font=F(12), fill=(30, 40, 44))
# ---------------------------------------------------------------- lane facilities, same scale panels
def k01_side(scale):
    m, fr = raster((1, 2), scale, pad=2); return m
fy = ty + 110; d.text((20, fy), "航道设施剪影（与 K-01 同比例；造型语言沿用现有港站：桁架、检修模块、常亮信标，不发光装饰）", font=F(18), fill=(20, 30, 34))
def draw_buoy(dd, x, base, s):           # 8 m: pontoon 3 m, mast, ring of panels at 4 m (6 m), light head
    dd.rectangle((x - 1.5 * s, base - 1.2 * s, x + 1.5 * s, base), fill=(70, 76, 84)); dd.rectangle((x - .15 * s, base - 8 * s, x + .15 * s, base), fill=(70, 76, 84))
    dd.rectangle((x - 3 * s, base - 4.3 * s, x + 3 * s, base - 3.9 * s), fill=(70, 76, 84)); dd.ellipse((x - .35 * s, base - 8.6 * s, x + .35 * s, base - 7.9 * s), fill=(230, 150, 60))
def draw_pylon(dd, x, base, s):          # 40 m triangular truss with ring light bands every 10 m and a dish on top
    for k in range(4):
        z0, z1 = base - k * 10 * s, base - (k + 1) * 10 * s; w0, w1 = (3 - k * .5) * s, (3 - (k + 1) * .5) * s
        dd.line([(x - w0, z0), (x - w1, z1)], fill=(70, 76, 84), width=2); dd.line([(x + w0, z0), (x + w1, z1)], fill=(70, 76, 84), width=2)
        dd.line([(x - w0, z0), (x + w1, z1)], fill=(110, 116, 124), width=1); dd.line([(x + w0, z0), (x - w1, z1)], fill=(110, 116, 124), width=1)
        dd.rectangle((x - w1 - .4 * s, z1 - .3 * s, x + w1 + .4 * s, z1 + .3 * s), fill=(230, 150, 60))
    dd.chord((x - 4 * s, base - 44 * s, x + 4 * s, base - 38 * s), 180, 360, fill=(70, 76, 84))
def draw_anchor(dd, x, y, s):            # ~600 m: spine, habitat ring, sensor dishes, docking arms, radiators
    c = (70, 76, 84); dd.rectangle((x - 300 * s, y - 6 * s, x + 300 * s, y + 6 * s), fill=c); dd.ellipse((x - 90 * s, y - 90 * s, x + 90 * s, y + 90 * s), outline=c, width=max(2, int(10 * s)))
    for sx in (-1, 1):
        dd.chord((x + sx * 240 * s - 45 * s, y - 80 * s, x + sx * 240 * s + 45 * s, y - 10 * s), 180, 360, fill=c); dd.rectangle((x + sx * 150 * s - 4 * s, y + 6 * s, x + sx * 150 * s + 4 * s, y + 70 * s), fill=c)
        dd.rectangle((x + sx * 60 * s - 25 * s, y + 100 * s, x + sx * 60 * s + 25 * s, y + 104 * s), fill=(150, 156, 164))
s1 = 4.0; base = fy + 260; k1 = k01_side(s1); im.paste((70, 76, 84), (40, base - k1.height), mask=k1); d.text((40, base + 8), "K-01（约 23 m）", font=F(14), fill=(30, 40, 44))
draw_buoy(d, 240, base, s1); d.text((205, base + 8), "信标浮标 约 8 m", font=F(14), fill=(30, 40, 44)); draw_pylon(d, 420, base, s1); d.text((370, base + 8), "入口标定塔 约 40 m", font=F(14), fill=(30, 40, 44))
d.line((30, base, 560, base), fill=(160, 160, 160), width=1); d.text((30, fy + 40), "同比例 1 m = 4 px", font=F(14), fill=(70, 80, 84))
s2 = .9; ax_ = 1150; ay_ = fy + 190; draw_anchor(d, ax_, ay_, s2); d.text((ax_ - 300 * s2, fy + 40), "导航锚站 约 600 m（1 m = 0.9 px）：观测天线、居住环、对接臂、散热板", font=F(14), fill=(70, 80, 84))
draw_pylon(d, ax_ + 330 * s2, ay_ + 60, s2); d.ellipse((ax_ + 300 * s2, ay_ + 58, ax_ + 300 * s2 + 3, ay_ + 61), fill=(200, 60, 40)); d.text((ax_ + 300 * s2 - 10, ay_ + 66), "红点 = K-01", font=F(13), fill=(170, 60, 40))
notes = ["设施只显示站点自己知道的状态：信标常亮；窗口开启改变信标形状（虚线环 → 实心），不靠闪烁或只换颜色", "锚站失效不等于航道消失（总体策划 9.x）：失效时信标降为暗常亮并在 HUD 标注资料时间，不做“熄灭即关闭”的误导",
         "入口本身是测得的空间褶皱，不是人造门环；人造物只有信标、标定塔与锚站", "全部仅剪影：没有可安装网格、碰撞或挂点；正式尺寸、位置随阶段 6 规则小样冻结"]
for j, n in enumerate(notes): d.text((20, fy + 330 + j * 24), "· " + n, font=F(15), fill=(30, 40, 44))
im = im.crop((0, 0, im.width, fy + 330 + len(notes) * 24 + 30)); im.save(os.path.join(OUT, "TRANSIT-01-hardware.png"))
json.dump({"k01Source": "Starship-Unity-Lab/ArtSource/Exterior/KestrelExterior.blend (read-only), collections " + ", ".join(KEEP), "k01Triangles": int(len(S)), "k01BoundsM": [lo.round(3).tolist(), hi.round(3).tolist()],
           "podSchematicM": [L, Wd, Ht], "podAppearance": {"emitterRingsAtMFromAft": list(RINGS_U), "coolingFinsAtMFromAft": list(FINS_U), "serviceHatchM": [1.4, 2.1, .35, .8],
                                                          "mountRailM": [.4, 3.4], "rule": "all detail inside the schematic envelope; no emissive surfaces or status lights on the hull - state is HUD / NAV icon only"}, "pods": {k: {kk: (list(v) if isinstance(v, tuple) else v) for kk, v in p.items()} for k, p in POD.items()},
           "status": "candidates only - position, 4U occupancy and power not approved (总体策划 6.3 / 204); no installable mesh"}, open(os.path.join(OUT, "hardware.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("HARDWARE_OK", im.size)
