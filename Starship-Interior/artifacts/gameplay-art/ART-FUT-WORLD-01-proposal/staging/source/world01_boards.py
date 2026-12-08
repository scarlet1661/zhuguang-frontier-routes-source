# ART-FUT-WORLD-01 (Claude): FAR-FUTURE RESERVE - a visual-language / far-silhouette PROPOSAL PLACEHOLDER for the stage-6/7 regions of
# 总体策划 (start system as reference, industrial system = trunk-line end, border colony = branch line, survey frontier = unsurveyed lane,
# unexplained anomaly = undecided). Original, procedural, CPU only (numpy + PIL); no installable asset, no model, no texture for the game.
# "Unknown civilisation" stays undecided (总体策划 3.4): the anomaly slot is drawn only as instruments and measurement artefacts, never as
# alien structures. Writes boards/*.png and data/world-01-proposal.json. Usage: python world01_boards.py <out dir> <font ttf>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
OUT, FONT = sys.argv[1:3]; F = lambda s: ImageFont.truetype(FONT, s)
for d in ("boards", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
def hexc(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
REG = [
 {"id": "start", "name": "起始星系（现有，作参照）", "stage": "阶段 0–5（已在做）", "status": "参照，不属本提案",
  "keywords": ["农业 / 加工 / 中转", "台地、温室、环形站", "整洁但已显旧"], "palette": ["#55532F", "#766D53", "#7F7464", "#43432B", "#45524D"],   # measured, not picked:
  "paletteNames": ["耕地均色（006D）", "干土均色（006D）", "岩层均色（006D）", "湿地均色（006D）", "G1 玻璃（006D r4）"],                        # 006D r1 texture-stats / r4 G1
  "shape": "低平的同心台地、规则的温室列、环形站与筒仓：水平线条为主", "light": "晴朗、偏暖的日光；大气轻雾", "signs": "统一编号牌（现有 006 / NAV-01 语言）",
  "avoid": "—（现状保持，不因本提案改动）", "sky": ("#B4C2C4", "#EAE5D4"), "ground": "#6F6A4E"},
 {"id": "industrial", "name": "工业星系（阶段 6 干线终点）", "stage": "阶段 6", "status": "远期储备",
  "keywords": ["冶炼 / 制造 / 大宗", "高密度、昼夜不停", "成熟干线：窗口频繁、救援完善"], "palette": ["#2F2E2C", "#8A4B2A", "#C98B3B", "#E2C34A", "#D8D4CC"],
  "paletteNames": ["煤烟深灰", "氧化锈红", "钠灯工作光", "警示黄", "蒸汽白"],
  "shape": "高耸的竖向剪影：烟囱、冷却塔、龙门吊、轨道铸造环；重复的工业节奏但高度错落", "light": "低饱和的褐灰雾，大量点状工作灯；夜面常亮",
  "signs": "联航署式统一标准标识（暂名）：大号编号、危险等级色带", "avoid": "不做可进入的工厂内景；不做城市漫游；不以闪烁光污染表现“繁忙”",
  "sky": ("#6E625A", "#B9A58E"), "ground": "#3B3631"},
 {"id": "border", "name": "边境殖民地（阶段 6 支线）", "stage": "阶段 6", "status": "远期储备",
  "keywords": ["稀疏、自给、修修补补", "窗口少、补给有限、资料旧", "边境维修与补给"], "palette": ["#B8B2A2", "#5B7A93", "#A87F4F", "#E9C27A", "#4B4F52"],
  "paletteNames": ["风化浅板", "褪色蓝", "尘土赭", "暖窗光", "补丁深灰"],
  "shape": "低矮分散的穹顶与舱体、拼接的太阳 / 风力阵列、一根高通信桅；大片空地",
  "light": "空气清冷稀薄，天空偏冷；零星暖窗光", "signs": "自治港盟式本地标识（暂名）：手工补写、颜色不统一但仍可读",
  "avoid": "不做废土化的破败堆砌；居民有自己的生活与计划，不是“等待拯救”的布景", "sky": ("#5E82AE", "#E4EAEE"), "ground": "#B39F7C"},   # (first: #7C9BB8 / #8D7A5D read like the start system at 64 px)
 {"id": "frontier", "name": "勘探前沿（未充分测绘航道）", "stage": "阶段 6 末–7", "status": "远期储备",
  "keywords": ["测绘、科研、新路线", "出口与稳定性不确定", "设施极少"], "palette": ["#E0662A", "#1E2226", "#8FA3B8", "#F2F2EE", "#3E4A57"],
  "paletteNames": ["测绘高可视橙", "仪器哑黑", "冷星光", "标记白", "深空蓝灰"],
  "shape": "孤立的点状设施：信标浮标、测绘桅、远处的锚站；大面积空白是主体", "light": "冷、硬、高反差；以星光与设施自身照明为主",
  "signs": "测绘编号与置信度标记（与 TRANSIT-01 的信标形状语言一致：虚线环 = 未确认，实心 = 已确认）", "avoid": "不在未测绘区预制大量设施；不暗示答案",
  "sky": ("#0F141B", "#2B3442"), "ground": "#22262B"},
 {"id": "anomaly", "name": "未解释异常（性质未定，仅占位）", "stage": "远期（真相表之后）", "status": "远期储备 · 不定性",
  "keywords": ["可复核的测量偏差", "档案与回传不一致", "是否涉及其他文明：未定"], "palette": ["#7F8A90", "#2A2F33", "#5FC4D0", "#C9CFD2", "#A23B3B"],
  "paletteNames": ["中性仪器灰", "暗底", "HUD 数据青（沿用）", "读数白", "偏差红（仅数据）"],
  "shape": "只出现在仪器与数据层面：观测阵列、读数曲线、两份不一致的记录；不设计任何异形建筑或外星形象",
  "light": "同所在地点的正常光照；异常只体现在读数里", "signs": "测量值 + 资料时间 + 来源（3.2 节的信息规则）",
  "avoid": "在真相表建立前，不交可暗示答案的实体资产：不做外星遗迹、外星舰队、发光符文", "sky": ("#11161C", "#1F2730"), "ground": "#1A1E22"}]
# ---------------------------------------------------------------- far silhouettes (procedural, deterministic)
W, H = 960, 300
def sky(top, bot):
    t = np.linspace(0, 1, H)[:, None, None]; a, b = np.array(hexc(top), float), np.array(hexc(bot), float); return (a * (1 - t) + b * t).repeat(W, 1)
def terrain(rng, base, amp, rough):
    x = np.arange(W); y = np.full(W, float(base))
    for k in range(1, 6): y += amp / k ** rough * np.sin(x / W * 2 * math.pi * k * rng.uniform(.6, 1.4) + rng.uniform(0, 6.28))
    return y
def draw_region(r, seed):
    rng = np.random.default_rng(seed); im = Image.fromarray(sky(*r["sky"]).astype(np.uint8)); d = ImageDraw.Draw(im); g = hexc(r["ground"]); dark = tuple(int(v * .45) for v in g)
    if r["id"] == "start":
        yb = terrain(rng, 230, 6, 1.2); d.polygon([(0, H)] + [(x, yb[x]) for x in range(W)] + [(W, H)], fill=g)
        for k, (r0, h) in enumerate(((320, 26), (520, 40), (700, 52))): d.polygon([(r0 - 10, H), (r0 + 260, H), (r0 + 260, H - h), (r0 + 20, H - h)], fill=tuple(int(v * (.9 - .1 * k)) for v in g))
        for x in range(80, 260, 22): d.rectangle((x, 212, x + 16, 230), fill=(60, 80, 76))
        d.ellipse((560, 150, 640, 186), outline=dark, width=6); [d.rectangle((420 + i * 14, 180, 430 + i * 14, 232), fill=dark) for i in range(5)]
    elif r["id"] == "industrial":
        yb = terrain(rng, 250, 4, 1.5); d.polygon([(0, H)] + [(x, yb[x]) for x in range(W)] + [(W, H)], fill=g)
        for k in range(38):
            x = rng.uniform(0, W); w = rng.uniform(6, 26); h = rng.uniform(30, 150) * (1.2 if rng.random() < .2 else 1); typ = rng.random()
            if typ < .35: d.rectangle((x, 250 - h, x + w * .5, 252), fill=dark)                                                   # stack
            elif typ < .55: d.polygon([(x - w, 252), (x + w * 2, 252), (x + w * 1.6, 250 - h * .6), (x - w * .6, 250 - h * .6)], fill=dark)   # cooling tower
            elif typ < .75: d.rectangle((x, 250 - h * .5, x + w * 3, 252), fill=dark)                                               # hall
            else: d.line((x, 252, x, 250 - h), fill=dark, width=3); d.line((x, 250 - h, x + w * 3, 250 - h), fill=dark, width=3)       # gantry
        for k in range(60): x, y = rng.uniform(0, W), rng.uniform(140, 248); d.ellipse((x - 1.5, y - 1.5, x + 1.5, y + 1.5), fill=hexc("#C98B3B"))
        for k in range(5): x = rng.uniform(100, 860); d.ellipse((x - 40, 60 + k * 6, x + 40, 90 + k * 6), fill=(150, 140, 130))  # steam
        d.ellipse((640, 30, 900, 70), outline=(90, 84, 80), width=4)                                                                # orbital foundry ring
    elif r["id"] == "border":
        yb = terrain(rng, 240, 14, 1.1); d.polygon([(0, H)] + [(x, yb[x]) for x in range(W)] + [(W, H)], fill=g)
        for k in range(7):
            x = rng.uniform(80, 880); s = rng.uniform(14, 34); y0 = yb[int(min(max(x, 0), W - 1))]; d.chord((x - s, y0 - s, x + s, y0 + s), 180, 360, fill=hexc(r["palette"][0]))
            if rng.random() < .6: d.ellipse((x - 2, y0 - s * .5, x + 2, y0 - s * .5 + 4), fill=hexc("#E9C27A"))
        for k in range(9): x = 120 + k * 26; d.line((x, yb[x] - 2, x - 6, yb[x] - 22), fill=dark, width=3)                          # solar rows
        for x0 in (700, 760): d.line((x0, yb[x0], x0, yb[x0] - 70), fill=dark, width=2); [d.line((x0, yb[x0] - 70, x0 + 18 * math.cos(a), yb[x0] - 70 + 18 * math.sin(a)), fill=dark, width=2) for a in (0, 2.1, 4.2)]
        d.line((520, yb[520], 520, 80), fill=dark, width=3); d.ellipse((514, 74, 526, 86), fill=hexc("#E9C27A"))                     # comm mast
    elif r["id"] == "frontier":
        stars = rng.random((900, 2)) * [W, 200]; [d.point((x, y), fill=(220, 225, 235)) for x, y in stars]
        yb = terrain(rng, 262, 10, 1.3); d.polygon([(0, H)] + [(x, yb[x]) for x in range(W)] + [(W, H)], fill=g)
        for x, y, solid in ((300, 150, False), (420, 140, False), (540, 135, True), (660, 130, True)):
            (d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=hexc("#E0662A")) if solid else d.ellipse((x - 7, y - 7, x + 7, y + 7), outline=hexc("#E0662A"), width=2))
        d.line((180, yb[180], 180, 160), fill=(30, 34, 38), width=4); d.rectangle((168, 156, 192, 164), fill=hexc("#E0662A"))           # survey mast
        d.rectangle((820, 70, 900, 76), fill=(60, 66, 74)); d.ellipse((845, 55, 875, 91), outline=(60, 66, 74), width=3)              # distant anchor station
    else:                                                                                                                          # anomaly: instruments + data only
        yb = terrain(rng, 255, 5, 1.4); d.polygon([(0, H)] + [(x, yb[x]) for x in range(W)] + [(W, H)], fill=g)
        for k in range(6): x = 260 + k * 70; d.line((x, yb[x], x, yb[x] - 26), fill=(70, 78, 84), width=3); d.chord((x - 14, yb[x] - 46, x + 14, yb[x] - 18), 180, 360, fill=(70, 78, 84))
        xs = np.arange(100, 860); a = 120 + 18 * np.sin(xs / 37.0); b = a + np.where(xs > 520, 9 * np.sin((xs - 520) / 11.0), 0)
        d.line(list(zip(xs, a)), fill=hexc("#5FC4D0"), width=2); d.line(list(zip(xs, b)), fill=hexc("#A23B3B"), width=1)
        d.text((560, 150), "记录 A / 记录 B 不一致（仅数据）", font=F(13), fill=(200, 205, 210))
    return im
SIL = {r["id"]: draw_region(r, 100 + i) for i, r in enumerate(REG)}
# ---------------------------------------------------------------- board 1: visual-language matrix
cw = [210, 230, 300, 380, 280]; bw = sum(cw) + 40; rh = 210; im = Image.new("RGB", (bw, 90 + len(REG) * rh + 70), (246, 246, 242)); d = ImageDraw.Draw(im)
d.text((12, 10), "ART-FUT-WORLD-01 · 视觉语言提案占位（远期储备；不交可安装资产；地点 / 阵营名均为暂名，叙事身份与可访问范围未定）", font=F(18), fill=(20, 30, 34))
for j, t in enumerate(("区域槽位", "关键词", "色彩（sRGB）", "形体 / 光照 / 标识", "远景剪影（示意）")): d.text((20 + sum(cw[:j]), 50), t, font=F(14), fill=(20, 30, 34))
def wrap(t, n): return [t[k:k + n] for k in range(0, len(t), n)]
for i, r in enumerate(REG):
    y = 80 + i * rh; d.rectangle((10, y - 4, bw - 10, y + rh - 10), outline=(210, 210, 206)); x = 20
    d.text((x, y), r["name"], font=F(14), fill=(20, 30, 34)); d.text((x, y + 24), r["stage"], font=F(12), fill=(90, 98, 106)); d.text((x, y + 42), r["status"], font=F(12), fill=(170, 100, 30)); x += cw[0]
    for k, kw in enumerate(r["keywords"]): d.text((x, y + k * 22), "· " + kw, font=F(12), fill=(30, 40, 44))
    x += cw[1]
    for k, (h, nm) in enumerate(zip(r["palette"], r["paletteNames"])): d.rectangle((x, y + k * 36, x + 46, y + k * 36 + 30), fill=hexc(h)); d.text((x + 54, y + k * 36 + 6), "%s  %s" % (h, nm), font=F(11), fill=(30, 40, 44))
    x += cw[2]; lines = ["形体：" + r["shape"], "光照：" + r["light"], "标识：" + r["signs"], "不做：" + r["avoid"]]; yy = y
    for ln in lines:
        for k, part in enumerate(wrap(ln, 30)[:3]): d.text((x, yy), part, font=F(11), fill=(170, 60, 40) if ln.startswith("不做") else (30, 40, 44)); yy += 15
        yy += 3
    x += cw[3]; im.paste(SIL[r["id"]].resize((cw[4] - 10, int((cw[4] - 10) * H / W)), Image.LANCZOS), (x, y))
d.text((12, 80 + len(REG) * rh), "共同规则：沿用 K-01 / 现有港站的工业语言（平板、倒角、检修口、常亮信标，不发光装饰）；区域差异靠形体节奏、色彩温度与标识方言，不靠堆碎件；远景只做剪影 / 远景层，不做可进入建筑。", font=F(12), fill=(30, 40, 44))
d.text((12, 100 + len(REG) * rh), "“未解释异常”一行只占位：是否涉及其他文明在总体策划 3.4 中未定，真相表建立前不交任何暗示答案的实体资产。", font=F(12), fill=(170, 60, 40))
im.save(os.path.join(OUT, "boards", "WORLD-01-visual-language.png"))
# ---------------------------------------------------------------- board 2: far silhouettes full size + readability at 64 / 32 px
im = Image.new("RGB", (W + 360, 70 + len(REG) * (H + 26)), (246, 246, 242)); d = ImageDraw.Draw(im)
d.text((12, 10), "ART-FUT-WORLD-01 · 远景剪影示意（CPU 程序绘制、原创；只示意剪影节奏，不是可用的远景资产）· 右侧 = 缩到 64 / 32 px 时的可辨度", font=F(16), fill=(20, 30, 34))
lum = {}
for i, r in enumerate(REG):
    y = 44 + i * (H + 26); im.paste(SIL[r["id"]], (12, y)); d.text((12, y + H + 4), r["name"], font=F(13), fill=(20, 30, 34))
    for k, w in enumerate((64, 32)):
        t = SIL[r["id"]].resize((w, int(w * H / W)), Image.BOX); im.paste(t.resize((w * 4 if w == 64 else w * 8, int(w * H / W) * (4 if w == 64 else 8)), Image.NEAREST), (W + 30, y + k * 120))
    lum[r["id"]] = np.asarray(SIL[r["id"]].resize((64, 20), Image.BOX).convert("RGB"), np.float64) / 255   # colour, not luminance: hue is what separates them
    if r["id"] == "anomaly": d.text((W + 30, y + 250), "异常不是一种地点，没有自己的远景；\n只是叠在所在地点之上的仪器 / 数据层，\n不参与远景可辨度比较", font=F(12), fill=(170, 60, 40), spacing=4)
im.save(os.path.join(OUT, "boards", "WORLD-01-far-silhouettes.png"))
ids = [r["id"] for r in REG if r["id"] != "anomaly"]; dist = {"%s~%s" % (a, b): round(float(np.abs(lum[a] - lum[b]).mean()), 3) for i, a in enumerate(ids) for b in ids[i + 1:]}
json.dump({"deliveryId": "ART-FUT-WORLD-01-proposal", "status": "远期储备 - visual-language / far-silhouette proposal placeholder; NOT installable, NOT a model / texture / location",
           "source": "总体策划 3.1-3.5, 4.1, 9.2, 阶段6 / 7; ArtRequests 未来美术储备 row 10 (ART-FUT-WORLD-01)",
           "regions": REG, "commonRules": ["reuse the K-01 / port industrial language: flat panels, chamfers, service hatches, steady beacons, no decorative glow", "difference by shape rhythm, colour temperature and signage dialect - not by clutter",
                                            "far content = silhouettes / far layers only; no enterable buildings; no whole-planet cities", "faction and place names are placeholders (总体策划 15)"],
           "splitConditions": "a region becomes a resource ticket only with a formal location, a contract or a narrative task, plus Codex's interfaces (sizes, far-layer budget, LOD, collision none / far-only)",
           "notToDo": ["no full-galaxy prefab", "no alien fleets, alien ruins or glyphs before the truth table (总体策划 3.4 / 15)", "no MMORPG map", "no installable meshes or textures in this slot"],
           "openQuestions": ["names of factions / systems (总体策划 15)", "truth table for the lane anomalies", "far-layer technical budget per system (Codex)", "how much of the industrial / border look is seen from the local approach vs only in the system map"],
           "silhouetteDistinctness (mean abs RGB difference at 64 x 20 px, 0..1; the anomaly slot is a data layer, not a place, and is left out)": dist,
           "startPaletteSource": "measured: 006D r1 data/texture-stats.json meanBaseColorSRGB8 (Field 85,83,47 / Base 118,109,83 / Rock 127,116,100 / Wet 67,67,43) and r4 G1 base colour linear (0.060, 0.085, 0.075) -> sRGB 69,82,77"},
          open(os.path.join(OUT, "data", "world-01-proposal.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("WORLD01_OK", json.dumps(dist))
