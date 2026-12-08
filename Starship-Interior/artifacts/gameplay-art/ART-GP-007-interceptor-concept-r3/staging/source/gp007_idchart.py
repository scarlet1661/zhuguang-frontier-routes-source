# ART-GP-007 (Claude, concept) board 2: identification chart.
#   A  pixel-size ladder on a space-dark panel: the interceptor (3/4, head-on, tail-chase) and K-01 at 128 / 64 / 32 / 16 / 8 px
#      (area-averaged downsamples of a CPU render; <= 32 px also shown 4x nearest-neighbour). Example distances assume a 1920 px wide
#      view with a 90 deg horizontal FOV (focal 960 px) - visibility geometry only, NOT weapon ranges.
#   B  component map on three views: where propulsion / sensor / power / cooling / weapon sit (the player may pick a target system,
#      总体策划 7.2) - these are also the identification features.
#   C  target markers (gp007_icons.py) mono and tinted, plus the one physical cue (gun bay stowed / deployed).
# Usage: python gp007_idchart.py <k01_tris.npz> <k01.json> <icons dir> <out dir> <font ttf>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gp007_common as C
NPZ, JS, ICD, OUT, FONT = sys.argv[1:6]; F = lambda s: ImageFont.truetype(FONT, s)
K = C.k01(NPZ, JS); IT, ITAG = C.soup(C.interceptor()); FOCAL = 960.0
SPACE = (14, 16, 20)
def lit(tris, tags, cols, v, longest=1024):
    R = C.view(v); V = tris.reshape(-1, 3) @ R.T; ext = max(np.ptp(V[:, 0]), np.ptp(V[:, 1])); sc = longest / ext
    img, cov, zb, fr = C.render(tris, R, sc, tags, colours=cols, pad=0); return C.to_image(img, cov, bg=SPACE), ext
def shrink(im, px):
    k = px / max(im.size); return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.BOX)
W, H = 1900, 1400; bd = Image.new("RGB", (W, H), (246, 246, 242)); d = ImageDraw.Draw(bd)
d.text((20, 14), "ART-GP-007 · 截击艇识别图（概念；设计预览，非 Unreal 实机）", font=F(24), fill=(20, 30, 34))
d.text((20, 50), "A 像素尺寸阶梯 · B 部件位置（也是识别特征与可选目标系统）· C 目标标记：先靠形状区分，颜色只是运行时着色", font=F(15), fill=(70, 80, 84))
# ---------------------------------------------------------------- A: ladder
AX, AY = 20, 90; SIZES = (128, 64, 32, 16, 8); COLW = {128: 150, 64: 96, 32: 190, 16: 110, 8: 70}
ROWS = [("截击艇 3/4", IT, ITAG, C.TAGCOL, (.75, .55, .45)), ("截击艇 迎面", IT, ITAG, C.TAGCOL, "front"), ("截击艇 尾追", IT, ITAG, C.TAGCOL, "rear"), ("K-01 3/4（对照）", K, None, C.K01COL, (.75, .55, .45))]
AW = 160 + sum(COLW.values()) + 20; RH = 150; d.rectangle((AX, AY, AX + AW, AY + 60 + RH * len(ROWS) + 24), fill=SPACE)
d.text((AX + 12, AY + 8), "A  同一物体在屏幕上占多少像素（最长边）", font=F(16), fill=(230, 232, 235)); x = AX + 160
for px in SIZES: d.text((x, AY + 34), "%d px" % px, font=F(14), fill=(200, 204, 210)); x += COLW[px]
dist_rows = {}
for r, (name, tris, tags, cols, v) in enumerate(ROWS):
    y0 = AY + 60 + r * RH; d.text((AX + 12, y0 + 10), name, font=F(15), fill=(230, 232, 235)); big, ext = lit(tris, tags, cols, v); x = AX + 160; dist_rows[name] = {}
    for px in SIZES:
        s = shrink(big, px); bd.paste(s, (x, y0 + 8)); dm = ext * FOCAL / px; dist_rows[name][px] = round(dm)
        if px <= 32: e = s.resize((s.width * 4, s.height * 4), Image.NEAREST); bd.paste(e, (x + s.width + 8, y0 + 8)); d.text((x + s.width + 8, y0 + 8 + e.height + 2), "×4", font=F(11), fill=(150, 156, 164))
        d.text((x, y0 + RH - 26), "≈ %s m" % format(round(dm, -1 if dm < 1000 else -2), ",.0f"), font=F(12), fill=(170, 176, 182)); x += COLW[px]
d.text((AX + 12, AY + 60 + RH * len(ROWS) + 2), "示例距离按 1920 px 宽、水平 FOV 90°（焦距 960 px）换算，只是可见尺寸，不是射程；实际以 Codex 相机为准。", font=F(12), fill=(170, 176, 182))
LAD = ["128 px：部件可辨（炮舱、散热板、座舱、背鳍）", "64 px：三叉 / H 形和背鳍清楚，炮管是否伸出勉强可见", "32 px：双外挂推进舱 + 长机头的比例仍可辨，部件不可辨",
       "16 px：只剩“横向三点”或一条短线，与其他小船难分 —— 交给 HUD 标记", "8 px：一个亮点 —— 身份只能靠目标标记的形状"]
ly = AY + 60 + RH * len(ROWS) + 40
for i, t in enumerate(LAD): d.text((AX, ly + i * 22), "· " + t, font=F(14), fill=(30, 40, 44))
d.text((AX, ly + len(LAD) * 22 + 2), "（以上为 CPU 缩图的目测判断；实机抗锯齿、泛光、星空背景下的可读性待验）", font=F(12), fill=(90, 98, 106))
# ---------------------------------------------------------------- B: component map
BX, BY, BS, SS = AX + AW + 40, 90, 30, 2
d.text((BX, BY), "B  部件位置 = 识别特征 = 可选目标系统（总体策划 7.2）· 1 m = %d px" % BS, font=F(16), fill=(20, 30, 34))
PARTS = C.interceptor(); CALL = {"propulsion": ("①", "推进", "双外挂推进舱 + 中央主推进"), "sensor": ("②", "传感器", "背部后掠传感器鳍"), "power": ("③", "供电", "背部反应堆隆起"),
                                 "cooling": ("④", "冷却", "塔架上的散热板 ×4"), "weapon": ("⑤", "武器", "机腹双管炮舱（唯一武器）")}
def centroid_px(tag, R, fr, scale):
    pts = np.concatenate([np.array(t).reshape(-1, 3) for n, (tg, t) in PARTS.items() if tg == tag]); c = pts.mean(0) @ R.T; umin, vmax, _, _ = fr
    return ((c[0] - umin) * scale / SS, (vmax - c[1]) * scale / SS)
y = BY + 30
for label, v in (("侧视", "side"), ("顶视", "top"), ("前视", "front")):
    R = C.view(v); img, cov, zb, fr = C.render(IT, R, BS * SS, ITAG, colours=C.COMPCOL, pad=24); im = C.to_image(img, cov); im = im.resize((im.width // SS, im.height // SS), Image.LANCZOS)
    d.text((BX, y), label, font=F(14), fill=(30, 40, 44)); bd.paste(im, (BX + 50, y)); dd = ImageDraw.Draw(bd)
    for tag, (num, cn, _) in CALL.items():
        cx, cy = centroid_px(tag, R, fr, BS * SS); cx += BX + 50; cy += y
        OFF = {("top", "propulsion"): (0, -4.2), ("front", "propulsion"): (-4.2, 0), ("top", "cooling"): (0, -2.45), ("front", "cooling"): (-2.45, 0),
               ("front", "sensor"): (0, -.55), ("front", "power"): (.9, 0)}                     # mirrored parts average to the centre line: point at one side
        ox, oy = OFF.get((v, tag), (0, 0)); cx += ox * BS; cy += oy * BS
        dd.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), fill=(255, 255, 255), outline=C.COMPCOL[tag], width=3); dd.text((cx - 7, cy - 11), num, font=F(15), fill=(20, 30, 34))
    y += im.height + 14
def tinted(key, px, col):
    a = Image.open(os.path.join(ICD, "64", key + ".png")).getchannel("A").resize((px, px), Image.LANCZOS); t = Image.new("RGB", (px, px), col); return t, a
for i, (tag, (num, cn, desc)) in enumerate(CALL.items()):
    yy = y + 6 + i * 34; d.ellipse((BX, yy, BX + 22, yy + 22), fill=(255, 255, 255), outline=C.COMPCOL[tag], width=3); d.text((BX + 4, yy), num, font=F(15), fill=(20, 30, 34))
    t, a = tinted("dmg_%s_normal" % tag, 28, (30, 40, 44)); bd.paste(t, (BX + 32, yy - 3), a); d.text((BX + 70, yy + 1), "%s：%s" % (cn, desc), font=F(15), fill=(30, 40, 44))
d.text((BX, y + 6 + 5 * 34 + 4), "部件颜色只用于本图标注；实际外观为统一暖灰（图板 1）。损伤图标见图板 3。", font=F(13), fill=(90, 98, 106))
BEND = y + 6 + 5 * 34 + 30
# ---------------------------------------------------------------- C: target markers + the physical cue
CY = max(ly + len(LAD) * 22 + 40, BEND + 20); d.rectangle((20, CY, W - 20, CY + 330), fill=(30, 34, 40))
d.text((36, CY + 10), "C  目标标记（画在目标周围的 HUD 标记；单色即可区分 = 先靠形状；下排为运行时着色示例）", font=F(16), fill=(230, 232, 235))
ICONS = {r["key"]: r for r in json.load(open(os.path.join(ICD, "icons.json"), encoding="utf-8"))}
TOK = {"info": (150, 190, 220), "caution": (235, 170, 60), "danger": (235, 80, 60), "ok": (120, 200, 140)}
MK = [("tgt_unknown", "未识别", "有接触，\n身份与意图未判明"), ("tgt_neutral", "已识别·无敌意", "巡逻 / 民用 / 中立；\n身份文字由运行时给出"), ("tgt_hostile", "敌意", "已判明拦截意图，\n武器未展开"),
      ("tgt_hostile_armed", "敌意·武器展开", "炮舱打开 / 正在瞄准"), ("tgt_retreating", "撤退", "脱离接触，\n不代表已无威胁"), ("tgt_disabled", "失能", "无推进 / 无武器，漂移")]
for i, (k, n, cap) in enumerate(MK):
    x = 40 + i * 190; t, a = tinted(k, 64, (240, 240, 240)); bd.paste(t, (x, CY + 46), a); t, a = tinted(k, 24, (240, 240, 240)); bd.paste(t, (x + 84, CY + 66), a)
    t, a = tinted(k, 64, TOK[ICONS[k]["semantic"]]); bd.paste(t, (x, CY + 126), a); t, a = tinted(k, 24, TOK[ICONS[k]["semantic"]]); bd.paste(t, (x + 84, CY + 146), a)
    d.text((x, CY + 200), n, font=F(15), fill=(230, 232, 235)); d.multiline_text((x, CY + 226), cap, font=F(12), fill=(170, 176, 182), spacing=5)
RULES = ["· 隶属先看外框：虚线方 = 未识别，实线方 = 已识别无敌意，菱形 = 敌意；敌意的子状态只加一个记号（尖刺 / 缺口箭头 / 叉）",
         "· 标记不闪烁；状态切换只做一次约 0.3 s 的描边加粗过渡；名称、距离、威胁说明全部是运行时文字", "· 阶段 4 尚未实现：这些是提案键名，没有运行时键"]
gx = 40 + 6 * 190 + 10
for j, (gs, lab) in enumerate((("stowed", "炮舱收起"), ("deployed", "炮舱展开"))):
    T2, G2 = C.soup(C.interceptor(guns=gs)); sc = 80; img, cov, zb, fr = C.render(T2, C.view("side"), sc, G2, colours=C.TAGCOL, pad=4)   # side close-up of the nose
    umin, vmax = fr[0], fr[1]; box = (int((1.8 - umin) * sc), int((vmax - 2.4) * sc), int((8.9 - umin) * sc), int((vmax + .85) * sc))   # (oblique crops showed a pod,
    full = C.to_image(img, cov, bg=(30, 34, 40)); box = (max(box[0], 0), max(box[1], 0), min(box[2], full.width), min(box[3], full.height))   #  then mostly the nose)
    im = full.crop(box); im.thumbnail((300, 200), Image.LANCZOS)
    bd.paste(im, (gx + j * 320, CY + 46)); d.text((gx + j * 320, CY + 46 + im.height + 4), lab, font=F(14), fill=(230, 232, 235))
d.text((gx, CY + 270), "唯一的外形状态线索：炮管伸出、舱门下翻（≥ 64 px 才看得出）；更远只靠标记", font=F(12), fill=(170, 176, 182))
for i, r in enumerate(RULES): d.text((20, CY + 342 + i * 22), r, font=F(14), fill=(30, 40, 44))
bd = bd.crop((0, 0, W, CY + 342 + len(RULES) * 22 + 20)); bd.save(os.path.join(OUT, "GP007-id-chart.png"))
json.dump({"exampleCamera": {"widthPx": 1920, "hFovDeg": 90, "focalPx": FOCAL, "note": "visibility geometry only, not ranges"}, "distanceM": dist_rows},
          open(os.path.join(OUT, "id-ladder.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("IDCHART_OK", bd.size)
