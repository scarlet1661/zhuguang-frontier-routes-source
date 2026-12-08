# ART-FUT-SHIP-C03 / S02 (Claude, concept layout study): loading paths, maintenance reach, gear stowage, door / stair / lift
# envelopes and wing-tip clearance for the two CONFIRMED stage-7A directions (Snowy Owl C-03 v2.1, Swift S-02 v1), measured on their
# own hull definitions (c03_hull.py / s02_hull.py, imported read-only; the shapes are not changed). Everything is a concept candidate:
# no length, cargo slots, speed, price, mass, mounts or collision envelope is frozen by this study.
# Blender axes of both concepts: X starboard, Y nose (+), Z up, metres; landed ground = GEAR padZ.
# Usage: python ship_layout_study.py <ship-concepts dir> <out dir> <font ttf>
import sys, os, json, math, importlib.util
from PIL import Image, ImageDraw, ImageFont
SC_DIR, OUT, FONT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
def load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
F = lambda s: ImageFont.truetype(FONT, s)
def x_at(sec, z, side=1):
    """Outer half-width of the closed section polygon at height z (largest |x| of the edge crossings on one side)."""
    best = None
    for (x0, z0), (x1, z1) in zip(sec, sec[1:] + sec[:1]):
        if (z0 - z) * (z1 - z) <= 0 and z0 != z1:
            x = x0 + (x1 - x0) * (z - z0) / (z1 - z0)
            if x * side >= 0 and (best is None or abs(x) > abs(best)): best = x
    return abs(best) if best is not None else 0.0
def belly(H, x, y):
    s = H.section(y); kz, (wb, zb), (ws, zl) = s[0][1], s[1], s[2]; ax = abs(x)
    return kz + (zb - kz) * ax / wb if ax <= wb else zb + (zl - zb) * (ax - wb) / (ws - wb)
class Board:
    def __init__(s, W, Hh, title, sub):
        s.im = Image.new("RGB", (W, Hh), (246, 246, 242)); s.d = ImageDraw.Draw(s.im, "RGBA")
        s.d.text((40, 20), title, font=F(30), fill=(20, 30, 34)); s.d.text((40, 62), sub, font=F(18), fill=(70, 80, 84))
    def panel(s, ox, oy, sc, u0, v1, label):
        s.p = (ox, oy, sc, u0, v1); s.d.text((ox, oy - 30), label, font=F(20), fill=(20, 30, 34))
    def P(s, u, v): ox, oy, sc, u0, v1 = s.p; return (ox + (u - u0) * sc, oy + (v1 - v) * sc)
    def poly(s, pts, fill=None, outline=(30, 60, 70, 255), w=2): s.d.polygon([s.P(*p) for p in pts], fill=fill, outline=outline, width=w)
    def rect(s, u0, v0, u1, v1, col, tag=None, w=2, fill_a=70):
        a, b = s.P(min(u0, u1), max(v0, v1)), s.P(max(u0, u1), min(v0, v1)); s.d.rectangle((*a, *b), fill=col + (fill_a,), outline=col + (255,), width=w)
        if tag: s.d.text((a[0] + 3, a[1] + 2), tag, font=F(15), fill=col + (255,))
    def line(s, pts, col=(40, 40, 40), w=2): s.d.line([s.P(*p) for p in pts], fill=col + (255,), width=w)
    def text(s, u, v, t, col=(20, 30, 34), size=15): s.d.text(s.P(u, v), t, font=F(size), fill=col)
    def notes(s, x, y, lines, size=19):
        for i, t in enumerate(lines): s.d.text((x, y + i * (size + 9)), t, font=F(size), fill=(20, 30, 34) if not t.startswith("!") else (180, 40, 30))
def plan_outline(H, ys):
    R = []
    for y in ys: R.append((max(abs(p[0]) for p in H.section(y)), y))
    return [(w, y) for w, y in R] + [(-w, y) for w, y in reversed(R)]
def profile(H, ys):
    top = [(y, max(p[1] for p in H.section(y))) for y in ys]; bot = [(y, min(p[1] for p in H.section(y))) for y in reversed(ys)]
    return top + bot
CYAN, ORANGE, GREEN, RED, BLUE, PURPLE, GREY = (20, 130, 160), (210, 110, 20), (40, 140, 60), (200, 40, 40), (40, 90, 200), (130, 60, 170), (110, 110, 110)
# ======================================================================= C-03
def c03():
    H = load("c03_hull", os.path.join(SC_DIR, "snowowl-c03-v2", "c03_hull.py")); ys = H.stations(); G = H.GEAR; GZ = G["padZ"]; DK = H.DECK_Z
    M = {"ship": "Snowy Owl C-03 v2.1 (concept)", "groundZ": GZ, "deckZ": DK}
    # cargo hatches (build_snowowl_v2.py: framed opening z .05 .. 2.05, y centre +- 1.45, port side only)
    hz0, hz1, hl = .05, 2.05, 2.9; C = H.CONTAINERS; ncol, nrow = C["cols"], C["rows"]
    cl = (C["y1"] - C["y0"] - (ncol - 1) * C["gap"]) / ncol; rw = (C["x1"] - C["x0"] - (nrow - 1) * C["gap"]) / nrow
    cols = [(C["y0"] + k * (cl + C["gap"]), C["y0"] + k * (cl + C["gap"]) + cl) for k in range(ncol)]
    rows = [(C["x0"] + k * (rw + C["gap"]), C["x0"] + k * (rw + C["gap"]) + rw) for k in range(nrow)]
    hatches = [(yc - hl / 2, yc + hl / 2) for yc in H.HATCH_Y]
    direct = [any(h0 <= a + 1e-9 and b <= h1 + 1e-9 for h0, h1 in hatches) for a, b in cols]
    M["cargo"] = {"containerCandidate": {"alongY": round(cl, 3), "acrossX": round(rw, 3), "height": C["height"], "grid": "%d rows x %d columns (positions only, NOT cargo slots)" % (nrow, ncol)},
                  "hatchClearOpening": {"lengthY": hl, "z": [hz0, hz1], "clearHeight": round(hz1 - hz0, 2), "sillAboveDeck": round(hz0 - DK, 2), "sillAboveGround": round(hz0 - GZ, 2)},
                  "containerFitsHatchHeight": C["height"] <= hz1 - hz0, "containerFitsHatchLength": cl <= hl,
                  "columnsDirectlyInFrontOfAHatch": direct, "innerRowReachableOnlyThroughOuterRow": True,
                  "deckAboveGround": round(DK - GZ, 2)}
    # maintenance corridor: clear width at deck + 0.1 / + 1.9 and headroom, along its length
    cw = []; Cr = H.CORRIDOR
    for y in [Cr["y0"] + k * .5 for k in range(int((Cr["y1"] - Cr["y0"]) / .5) + 1)]:
        s = H.section(y); inner = min(x_at(s, DK + .1), x_at(s, DK + 1.9)) - H.WALL; cw.append((round(y, 2), round(inner - Cr["x0"], 3)))
    M["corridor"] = {"x": [Cr["x0"], Cr["x1"]], "drawnWidth": round(Cr["x1"] - Cr["x0"], 2), "clearWidthMinM": min(w for _, w in cw), "atY": min(cw, key=lambda t: t[1])[0],
                     "serviceFacesOnCorridor": "inner row only (x %.2f faces the corridor); outer-row containers have no service face on a walkable side" % rows[-1][1]}
    # gear stowage
    nx, ny = G["nose"]; nb0, nb1, nhw = G["noseBay"]; nbel = belly(H, nx, ny); nstrut = nbel - GZ
    mb = G["mainBay"]; mbel = belly(H, G["mainX"], G["mainY"]); mstrut = mbel - GZ
    M["gear"] = {"nose": {"bellyZ": round(nbel, 3), "strutDeployedM": round(nstrut, 2), "bayLengthY": nb1 - nb0, "underFloorDepthM": round(DK - nbel, 2),
                          "foldsFlatInBay": nstrut + .2 <= (nb1 - nb0), "raisedFloorNeededM": round(max(0.0, .9 - (DK - nbel)), 2)},
                 "main": {"bellyZ": round(mbel, 3), "strutDeployedM": round(mstrut, 2), "bayLengthY": round(mb[1] - mb[0], 2), "underFloorDepthM": round(DK - mbel, 2),
                          "foldsFlatInBay": mstrut + .2 <= (mb[1] - mb[0]), "clearOfContainersM": round(C["y0"] - mb[1], 2)}}
    # crew airlock door + stair (build: door y 1.03 .. 2.17, z -0.02 .. 2.12, starboard)
    dy0, dy1, dz0, dz1 = 1.03, 2.17, -.02, 2.12; s = H.section((dy0 + dy1) / 2); dxs = x_at(s, dz0 + .5); rise = dz0 - GZ; run = rise / math.tan(math.radians(38))
    stair = (dxs, dy0, dxs + run, dy1)
    pads = [(nx, ny, G["padR"] * .8)] + [(sx * G["mainX"], G["mainY"], G["padR"]) for sx in (-1, 1)]
    M["crewDoor"] = {"side": "starboard", "clearOpening": [round(dy1 - dy0, 2), round(dz1 - dz0, 2)], "sillAboveGround": round(rise, 2), "stairRunAt38degM": round(run, 2),
                     "stairFootprintXY": [round(v, 2) for v in stair], "minDistToGearPadM": round(min(math.hypot(max(stair[0] - px, 0, px - stair[2]), max(stair[1] - py, 0, py - stair[3])) - r for px, py, r in pads), 2),
                     "crossesCargoSide": False}
    lz = (-(x_at(H.section(-6), DK + 1.0)) - 4.0, hatches[0][0], -x_at(H.section(-6), DK + 1.0), hatches[-1][1])
    M["groundLoadingZonePort"] = {"xyRect": [round(v, 2) for v in lz], "note": "4 m deep apron outside the port hatches for a loader; starboard stair zone is on the other side - the two never meet"}
    # ---------------------------------------------------------------- board
    B = Board(2400, 1700, "雪鸮 C-03 v2.1 · 功能布局研究（概念，沿用已确认 v2 方向；尺寸、货位、质量均未冻结）",
              "由 c03_hull.py 截面函数实测；Blender 米：X 右舷、Y 船首、Z 上；着陆地面 z = %.2f；只画候选包络，不是工程契约" % GZ)
    B.panel(80, 150, 34, -19.0, 9.0, "俯视（着陆）：左舷 = 下方。蓝 = 货柜候选位，绿 = 维修通道，橙 = 舱口 / 门梯 / 装卸区，紫 = 起落架舱")
    # plan: u = y (nose right), v = x (starboard up)
    B.poly([(y, w) for w, y in plan_outline(H, ys)], fill=(200, 205, 205, 120))
    for i, (a, b) in enumerate(cols):
        for j, (c, d) in enumerate(rows): B.rect(a, c, b, d, BLUE, "C%d%s" % (i + 1, "外内"[j]), fill_a=60)
    B.rect(Cr["y0"], Cr["x0"], Cr["y1"], Cr["x1"], GREEN, "维修通道 %.2f m" % (Cr["x1"] - Cr["x0"]))
    for h0, h1 in hatches: B.rect(h0, -x_at(H.section((h0 + h1) / 2), DK + 1.0) - .25, h1, -x_at(H.section((h0 + h1) / 2), DK + 1.0) + .1, ORANGE, "货口")
    B.rect(lz[1], lz[0], lz[3], lz[2], ORANGE, "无站台装卸区（装载车，舱口槛离地 %.2f m）" % (hz0 - GZ), fill_a=25)
    B.rect(dy0, stair[0], dy1, stair[2], ORANGE, "气闸梯 %.1f m" % run)
    B.rect(nb0, -nhw, nb1, nhw, PURPLE, "前起落架舱"); [B.rect(mb[0], sx * mb[2], mb[1], sx * mb[3], PURPLE, "主起落架舱") for sx in (-1, 1)]
    for px, py, r in pads: B.d.ellipse((*B.P(py - r, px + r), *B.P(py + r, px - r)), outline=PURPLE + (255,), width=2)
    for nm, y0, y1, x0, x1 in H.INTERIOR:
        B.text((y0 + y1) / 2 - 1.0, 0.3 if x1 > 0 else -2, nm, col=(60, 60, 60), size=14)
    # side elevation (starboard view): u = y, v = z
    B.panel(80, 820, 34, -19.0, 6.0, "右舷侧视（着陆）：地面、起落架、气闸门与梯")
    B.poly(profile(H, ys), fill=(200, 205, 205, 120)); B.line([(-19, GZ), (13, GZ)], GREY, 3)
    B.rect(dy0, dz0, dy1, dz1, ORANGE, "气闸门"); B.line([(dy1, dz0), (dy1, GZ)], ORANGE, 2)
    for px, py, r in pads: B.line([(py, belly(H, px, py)), (py, GZ)], PURPLE, 4)
    B.line([(-19, DK), (12, DK)], GREEN, 1); B.text(-18.8, DK + .15, "甲板 z %.2f（离地 %.2f m）" % (DK, DK - GZ), col=GREEN, size=15)
    # transverse section through the reefer block (y -5): u = x, v = z
    ysec = -5.0; s = H.section(ysec)
    B.panel(1600, 820, 45, -6.5, 6.0, "横剖面 y = %.1f（朝船首看，右舷在右）：两排货柜 + 右舷通道" % ysec)
    B.poly([(x, z) for x, z in s], fill=(200, 205, 205, 120)); B.line([(-6.5, GZ), (6.5, GZ)], GREY, 3)
    for c, d in rows: B.rect(c, DK, d, DK + C["height"], BLUE, None, fill_a=60)
    B.rect(Cr["x0"], DK, Cr["x1"], DK + 2.0, GREEN, "通道"); B.rect(-x_at(s, 1.0) - .05, hz0, -x_at(s, 1.0) + .25, hz1, ORANGE, "货口净高 %.2f" % (hz1 - hz0))
    B.line([(-6.5, DK), (6.5, DK)], GREEN, 1)
    cg = M["cargo"]; gr = M["gear"]; cd = M["crewDoor"]
    B.notes(80, 1240, [
        "装卸路径：左舷 2 个货口各 %.1f m 长、净高 %.2f m；候选货柜 %.2f（沿船长）× %.2f（横向）× %.2f m，%s。" % (hl, hz1 - hz0, cl, rw, C["height"], "高度可通过" if cg["containerFitsHatchHeight"] else "!高度 %.2f m 大于货口净高 %.2f m：要么把货口下沿降到甲板（净高可到约 %.2f m），要么柜高降到 1.9 m 以下" % (C["height"], hz1 - hz0, 2.25 - DK)),
        ("!4 列候选位都不完全落在货口范围内（货口中心 y %s 与 %.2f m 列距没有对齐），每列都要舱内纵向移位轨；" % (" / ".join("%.1f" % v for v in H.HATCH_Y), cl + C["gap"]) if not any(direct) else "!4 列中只有 %d 列正对货口，其余需舱内纵向移位轨；" % sum(direct)) + "内排只能经外排位置进出，形成先进后出，装卸需整排顺序。",
        "!维修可达：只有内排货柜的检修面朝右舷通道（通道最窄 %.2f m @ y %.1f）；外排货柜没有可走到的检修面 —— 建议改为单排 + 通道，或外排检修面朝舱口侧并由舱口维修。" % (M["corridor"]["clearWidthMinM"], M["corridor"]["atY"]),
        "无站台装卸：舱口槛离地 %.2f m、甲板离地 %.2f m，地面需要举升装载车（或站台）；左舷装卸区与右舷气闸梯分居两侧，互不干涉。" % (hz0 - GZ, DK - GZ),
        "起落架收纳：前起落架支柱展开约 %.2f m，舱长 %.1f m%s；主起落架支柱约 %.2f m，舱长 %.1f m%s，距货柜区 %.2f m。" % (gr["nose"]["strutDeployedM"], gr["nose"]["bayLengthY"], "，可平收" if gr["nose"]["foldsFlatInBay"] else "，!平收不下，需两段折叠或局部抬高地板约 %.2f m" % max(gr["nose"]["raisedFloorNeededM"], .3),
                                                                     gr["main"]["strutDeployedM"], gr["main"]["bayLengthY"], "，可平收" if gr["main"]["foldsFlatInBay"] else "，!需两段折叠", gr["main"]["clearOfContainersM"]),
        "门梯：右舷气闸净开口 %.2f × %.2f m，门槛离地 %.2f m，38° 梯长约 %.1f m，与最近起落架接地盘相距 %.1f m；固定顶肩散热器不进入门梯和装卸区。" % (cd["clearOpening"][0], cd["clearOpening"][1], cd["sillAboveGround"], cd["stairRunAt38degM"], cd["minDistToGearPadM"]),
        "不做：不把 2 × 4 当正式货位，不加展开散热翼，不建最终外壳 / 内饰 / 碰撞 / 机构动画（等阶段 7A 工程契约）。"])
    B.im.save(os.path.join(OUT, "C03-layout-study.png")); return M
# ======================================================================= S-02
def s02():
    H = load("s02_hull", os.path.join(SC_DIR, "swift-s02", "s02_hull.py")); ys = H.stations(); G = H.GEAR; GZ = G["padZ"]
    ym = -2.0; DK = H.params(ym)[3]                                                       # deck = lower fold at mid bay (concept)
    M = {"ship": "Swift S-02 v1 (concept)", "groundZ": GZ, "deckZ": round(DK, 3)}
    BAY = (H.ZONES["aft"], H.ZONES["fore"])
    s = H.section(ym); ridge = max(p[1] for p in s); inner = x_at(s, DK + .1) - .3
    M["bay"] = {"y": list(BAY), "clearHeightCentreM": round(ridge - .15 - DK, 2), "clearHeightAtHalfWidthM": round(H.params(ym)[6] - .15 - DK, 2),
                "floorHalfWidthM": round(inner, 2), "floorAreaM2": round(2 * inner * (BAY[1] - BAY[0]), 1)}
    # dorsal hatch (split, y -5.8 .. -1.2) between the roof shoulders
    hy0, hy1 = H.HATCH["y"]; hw = H.params((hy0 + hy1) / 2)[5] - .15
    M["dorsalHatch"] = {"y": [hy0, hy1], "clearLengthM": round(hy1 - hy0, 2), "clearWidthM": round(2 * hw, 2), "use": "station crane / automatic loader from above"}
    # reefer (small, inside the bay, takes real floor)
    rf = (-inner + .1, BAY[1] - 1.2, -inner + 1.3, BAY[1] - .1); M["reefer"] = {"xyRect": [round(v, 2) for v in rf], "heightM": 1.1, "serviceStripM": .6,
        "floorShare": round(((rf[2] - rf[0]) * (rf[3] - rf[1]) + .6 * (rf[2] - rf[0])) / M["bay"]["floorAreaM2"], 3), "note": "occupies real cargo floor + a 0.6 m service strip; U count is engineering's"}
    # T1: ventral aft lift platform (no-station loading); main gear pads at (+-1.75, -6.6)
    lp = (-.8, -6.25, .8, -4.45); lbel = belly(H, 0, (lp[1] + lp[3]) / 2); gpx = G["mainX"] - G["padR"]
    M["liftPlatformT1"] = {"xyRect": list(lp), "sizeM": [1.6, 1.8], "travelM": round(DK - GZ, 2), "underFloorDepthM": round(DK - lbel, 2), "lateralClearToMainGearPadM": round(gpx - lp[2], 2),
                           "yClearToMainGearM": round(lp[1] - G["mainY"], 2), "note": "folding platform in the bay floor aft end, lowers to the ground between the main gear"}
    # T2: true stern door between the main nozzles
    nx, nz, nr = H.NOZZLES["main"]; gap = 2 * (nx - nr)
    M["sternDoorT2"] = {"gapBetweenNozzleRimsM": round(gap, 2), "passageThroughDriveBayM": round(BAY[0] - (-10.0), 2), "verdict": "conflicts: < 0.9 m between the two main drives and a 3.5 m passage through the drive bay"}
    # crew side door (starboard, forebody) + short ladder, vs the v1 ventral hatch
    dyc = 2.8; sd = H.section(dyc); p = H.params(dyc); zl, zu, zc = p[3], p[4], p[6]; strk = H.strake(dyc); Hs = zu - zl
    M["sideDoor"] = {"y": [2.3, 3.3], "deckZ": round(zl, 2), "aboveStrakeOnlyM": round(zu - (zl + .4 * Hs), 2), "throughStrakeToRoofShoulderM": round(zc - .05 - zl, 2),
                     "strakeOutreachHereM": round(strk, 2), "sillAboveGroundM": round(zl - GZ, 2), "ladderRungs": int(math.ceil((zl - GZ) / .3)),
                     "verdict": "a walk-in door needs the leaf to carry the strake segment and wrap into the roof shoulder (gull / canopy hinge); above the strake alone it is too short"}
    M["ventralHatchV1"] = {"y": list(H.DOOR["y"]), "verticalLadderM": round(belly(H, 0, sum(H.DOOR["y"]) / 2) - GZ, 2), "clearOfNoseGearM": round(G["nose"][1] - H.DOOR["y"][1], 2)}
    # wing tips (strake / winglet) - widest point and its height above the ground
    best = max(((max(abs(q[0]) for q in H.section(y)), y) for y in ys)); sw = H.section(best[1]); tip = max(sw, key=lambda q: abs(q[0]))
    M["wingTips"] = {"spanM": round(2 * best[0], 2), "atY": best[1], "tipZ": round(tip[1], 3), "groundClearanceM": round(tip[1] - GZ, 2), "personClear2m": tip[1] - GZ >= 2.0,
                     "auxThrusterAtTip": True, "note": "a 2 m person / loader passing under the tip has %.2f m; keep ground crew outside the tip line" % (tip[1] - GZ - 2.0)}
    M["conflicts"] = {"crewDoorVsLift": round(M["sideDoor"]["y"][0] - lp[3], 2), "liftVsWingTipZone": "lift works under the hull centre (|x| < 0.8); the tip zone starts at |x| ~ %.1f" % (H.params(best[1])[1] + 0.5)}
    B = Board(2400, 1700, "雨燕 S-02 v1 · 功能布局研究（概念，沿用已确认 v1 方向：低、窄、后掠小翼保留；尺寸、货位、质量均未冻结）",
              "由 s02_hull.py 截面函数实测；Blender 米：X 右舷、Y 船首、Z 上；着陆地面 z = %.2f；甲板取货舱中段下折线 z = %.2f（候选）" % (GZ, DK))
    B.panel(80, 150, 40, -11.0, 6.6, "俯视（着陆）：蓝 = 货舱 / 背部货盖，绿 = 小冷柜，橙 = 升降台 T1 / 乘员侧门与短梯，红 = 尾门 T2，紫 = 起落架")
    B.poly([(y, w) for w, y in plan_outline(H, ys)], fill=(200, 205, 205, 120))
    B.rect(BAY[0], -inner, BAY[1], inner, BLUE, "货舱 %.1f m²" % M["bay"]["floorAreaM2"], fill_a=30); B.rect(hy0, -hw, hy1, hw, BLUE, "背部对开货盖", fill_a=50)
    B.rect(rf[1], rf[0], rf[3], rf[2], GREEN, "小冷柜"); B.rect(lp[1], lp[0], lp[3], lp[2], ORANGE, "T1 折叠升降台")
    B.rect(-10.0, -(nx - nr), BAY[0], nx - nr, RED, "T2 尾门通道（穿过推进舱）", fill_a=40)
    sdx = x_at(sd, zl + .5); B.rect(2.3, sdx, 3.3, sdx + 1.4, ORANGE, "侧门短梯"); B.rect(H.DOOR["y"][0], -H.DOOR["x"], H.DOOR["y"][1], H.DOOR["x"], GREY, "腹部舱口(备选)", fill_a=30)
    pads = [(G["nose"][0], G["nose"][1], G["padR"] * .8)] + [(sx * G["mainX"], G["mainY"], G["padR"]) for sx in (-1, 1)]
    for px, py, r in pads: B.d.ellipse((*B.P(py - r, px + r), *B.P(py + r, px - r)), outline=PURPLE + (255,), width=2)
    B.text(best[1] - 1.5, best[0] + .2, "翼尖 离地 %.2f m" % (tip[1] - GZ), col=RED, size=16)
    B.panel(80, 820, 40, -11.0, 4.0, "右舷侧视（着陆）")
    B.poly(profile(H, ys), fill=(200, 205, 205, 120)); B.line([(-11, GZ), (11, GZ)], GREY, 3); B.line([(-11, DK), (10, DK)], GREEN, 1)
    B.rect(2.3, zl, 3.3, zc - .05, ORANGE, "侧门"); B.line([(2.8, zl), (2.8 + .3, GZ)], ORANGE, 3)
    B.rect(lp[1], GZ, lp[3], DK, ORANGE, "T1 行程 %.2f m" % (DK - GZ), fill_a=30)
    for px, py, r in pads: B.line([(py, belly(H, px, py)), (py, GZ)], PURPLE, 4)
    B.line([(best[1], tip[1]), (best[1], GZ)], RED, 1)
    for k, (yy, lab) in enumerate(((dyc, "侧门 y %.1f" % dyc), (-5.35, "升降台 y -5.4"), (best[1], "翼尖 y %.1f" % best[1]))):
        B.panel(1060 + k * 430, 820, 36, -5.4, 3.2, lab); sk = H.section(yy)
        B.poly([(x, z) for x, z in sk], fill=(200, 205, 205, 120)); B.line([(-5.2, GZ), (5.2, GZ)], GREY, 3)
        if k == 0: B.rect(x_at(sk, zl + .5) - .3, zl, x_at(sk, zl + .5), zc - .05, ORANGE, None)
        if k == 1: B.rect(-.8, GZ, .8, DK, ORANGE, None, fill_a=40); B.rect(-hw, DK, hw, ridge, BLUE, None, fill_a=20)
        if k == 2: B.line([(tip[0], tip[1]), (tip[0], GZ)], RED, 2); B.rect(tip[0] - .25, GZ, tip[0] + .25, GZ + 2.0, RED, None, fill_a=30)
    b = M["bay"]; dh = M["dorsalHatch"]; t1 = M["liftPlatformT1"]; sdm = M["sideDoor"]; wt = M["wingTips"]
    B.notes(80, 1240, [
        "货舱：y %.1f…%.1f，地板约 %.1f m²，中线净高约 %.2f m（侧边约 %.2f m）；背部对开货盖 %.1f × %.1f m 供站台吊装 / 自动装卸。" % (BAY[0], BAY[1], b["floorAreaM2"], b["clearHeightCentreM"], b["clearHeightAtHalfWidthM"], dh["clearLengthM"], dh["clearWidthM"]),
        "无站台装卸（候选 T1）：货舱尾端地板折叠升降台 1.6 × 1.8 m，行程 %.2f m 落地；在两主起落架之间，横向离接地盘 %.2f m；地板下深度 %.2f m 需容纳收起的剪叉机构。" % (t1["travelM"], t1["lateralClearToMainGearPadM"], t1["underFloorDepthM"]),
        "!真正的尾门（候选 T2）不成立：两台主推进器喷口之间只有 %.2f m，且要穿过 %.1f m 推进舱；除非拉开喷口改变轮廓。建议“尾部小货门”取 T1 的腹部尾端形式。" % (gap, M["sternDoorT2"]["passageThroughDriveBayM"]),
        "乘员登船：右舷侧门优先 —— 只在侧缘刃以上开门净高仅 %.2f m；门扇需带走该段侧缘刃并上翻进顶肩，净高可到 %.2f m；门槛离地 %.2f m，约 %d 级短梯。腹部舱口 + 竖梯（%.2f m）保留为备选。" % (sdm["aboveStrakeOnlyM"], sdm["throughStrakeToRoofShoulderM"], sdm["sillAboveGroundM"], sdm["ladderRungs"], M["ventralHatchV1"]["verticalLadderM"]),
        "小冷柜：放在货舱前端，%s；占地含 0.6 m 检修带约占货舱地板 %.0f%%，占实际货位。" % ("1.2 × 1.1 m、高 1.1 m", 100 * M["reefer"]["floorShare"]),
        "%s翼尖：翼展 %.1f m，翼尖离地 %.2f m（含姿控小推进口），2 m 高的人员 / 装载车从翼尖下通过余量 %.2f m —— 地面作业须在翼尖线以内；升降台位于船体中线，与翼尖区不交。" % ("!" if not wt["personClear2m"] else "", wt["spanM"], wt["groundClearanceM"], wt["groundClearanceM"] - 2.0),
        "登船与装卸：侧门（y 2.3…3.3）与升降台（y -6.25…-4.45）相距 %.1f m，背部货盖在上方，三者互不干涉。不先按草模封死低船身高度，不建最终模型。" % M["conflicts"]["crewDoorVsLift"]])
    B.im.save(os.path.join(OUT, "S02-layout-study.png")); return M
res = {"study": "ART-FUT-SHIP-C03 / S02 layout r1", "status": "concept study - nothing frozen, NOT for install", "C03": c03(), "S02": s02()}
json.dump(res, open(os.path.join(OUT, "layout-measurements.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SHIP_LAYOUT_OK", json.dumps({k: res["C03"][k] for k in ("cargo", "gear")}, ensure_ascii=False)[:900]); print(json.dumps({k: res["S02"][k] for k in ("bay", "sideDoor", "wingTips", "liftPlatformT1")}, ensure_ascii=False)[:900])
