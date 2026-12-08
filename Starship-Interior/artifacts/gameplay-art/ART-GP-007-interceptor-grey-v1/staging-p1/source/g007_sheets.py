# ART-GP-007-P1 (Claude): the two CPU preview sheets, drawn from the exported FBX + assembly / marker data (what is delivered, not the
# Blender scene).  1) three-view scale sheet beside the read-only K-01 reference (real exterior triangles from the ART-FUT-TRANSIT-01
# dump, same collections as the frozen GP007 concept); 2) three-quarter component / pivot sheet with markers and the hinge proposals.
# CPU numpy rasteriser (g007_raster.py) + PIL text; no Blender, no GPU.  Not an Unreal image.
# Usage: python g007_sheets.py <work out dir> <k01_tris.npz> <k01.json> <font .ttc> <previews dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import g007_raster as R
OUT, NPZ, KJS, FONT, PV = sys.argv[1:6]; os.makedirs(PV, exist_ok=True)
A, P = R.load_assembly(OUT); MK = json.load(open(os.path.join(OUT, "data", "markers.json"), encoding="utf-8"))
def font(sz): return ImageFont.truetype(FONT, sz)
BG = (246, 246, 242); INK = (30, 30, 30); MID = (110, 110, 110); RED = (200, 60, 50)
MATCOL = {"M_GP007_Grey_Hull": (.80, .78, .73), "M_GP007_Grey_Metal": (.56, .56, .57), "M_GP007_Grey_Dark": (.14, .14, .16)}
def bl(v): return np.array([v[0], -v[1], v[2]], float)                # UE -> Blender render frame
# ---------------------------------------------------------------- K-01 (read only)
KEEP = ("02 Exterior P2 - export", "05 Drives P4a - export")
Tk = np.load(NPZ)["tris"].astype(np.float64); OBJ = json.load(open(KJS, encoding="utf-8"))["objects"]; sel, k = [], 0
for o in OBJ:
    if o["collections"][0] in KEEP: sel.append(np.arange(k, k + o["triangles"]))
    k += o["triangles"]
assert k == len(Tk); Tk = Tk[np.concatenate(sel)]
Kb = np.stack([Tk[..., 1] * 100, -Tk[..., 0] * 100, Tk[..., 2] * 100], -1)    # concept frame (x stbd, y fwd, z up, m) -> Blender cm (rotation)
kmn, kmx = Kb.reshape(-1, 3).min(0), Kb.reshape(-1, 3).max(0); Kb = Kb - (kmn + kmx) / 2; ksz = kmx - kmn
Tg = np.vstack([P[c][0] for c in P]); Cg = np.array([MATCOL[m] for c in P for m in P[c][1]]); gmn, gmx = Tg.reshape(-1, 3).min(0), Tg.reshape(-1, 3).max(0); gsz = gmx - gmn
Ck = np.tile(np.array([120, 134, 148]) / 255.0, (len(Kb), 1))
# ---------------------------------------------------------------- sheet 1: three views at one scale
SC = 0.5                                                              # px per cm
def shot(T, C, vname, frame, cull):
    img, cov, zb, fr = R.render(T, R.view(vname), SC, C, frame=frame, pad=6, cull=cull); return R.to_image(img, cov, bg=BG, lines=R.edges(zb, cov, SC, 4.0), line_rgb=(70, 70, 70)), fr
def frame_for(lo, hi, vname):                                         # one frame for both craft: same scale and centre lines
    Rv = R.view(vname); c = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) @ Rv.T
    pad = 6; return (c[:, 0].min() - pad / SC, c[:, 1].max() + pad / SC, int((c[:, 0].max() - c[:, 0].min()) * SC) + 2 * pad, int((c[:, 1].max() - c[:, 1].min()) * SC) + 2 * pad)
gc = (gmn + gmx) / 2; Tg0 = Tg - gc
klo, khi = -ksz / 2, ksz / 2; glo, ghi = gmn - gc, gmx - gc
lo = np.minimum(klo, glo); hi = np.maximum(khi, ghi)
W1, H1 = 2600, 2000; S1 = Image.new("RGB", (W1, H1), BG); d1 = ImageDraw.Draw(S1)
d1.text((40, 24), "ART-GP-007-P1 拦截艇 12 m 分件灰模 · 三视尺度对照（右：本灰模；左：K-01 只读参考，真实外壳三角形）", font=font(30), fill=INK)
d1.text((40, 66), "同一比例 0.5 px/cm（1 m = 50 px）；CPU 光栅化，非 Unreal 画面；灰模 = 交付 FBX 按 assembly.json 拼装的闭合姿态（炮舱门关闭），单面剔除下无破洞", font=font(20), fill=MID)
def ruler(x, y, metres=5):
    d1.line((x, y, x + metres * 100 * SC, y), fill=INK, width=3)
    for m in range(metres + 1): d1.line((x + m * 100 * SC, y - 8, x + m * 100 * SC, y + 8), fill=INK, width=2); d1.text((x + m * 100 * SC - 6, y + 10), str(m), font=font(16), fill=INK)
    d1.text((x + metres * 100 * SC + 12, y - 2), "m", font=font(18), fill=INK)
def dim_h(x0, x1, y, text):
    d1.line((x0, y, x1, y), fill=RED, width=2); d1.line((x0, y - 7, x0, y + 7), fill=RED, width=2); d1.line((x1, y - 7, x1, y + 7), fill=RED, width=2)
    tw = d1.textlength(text, font=font(18)); d1.text(((x0 + x1) / 2 - tw / 2, y - 26), text, font=font(18), fill=RED)
def dim_v(x, y0, y1, text):
    d1.line((x, y0, x, y1), fill=RED, width=2); d1.line((x - 7, y0, x + 7, y0), fill=RED, width=2); d1.line((x - 7, y1, x + 7, y1), fill=RED, width=2)
    d1.text((x + 10, (y0 + y1) / 2 - 10), text, font=font(18), fill=RED)
rows = [("top", "俯视（机头向右，左舷在上）"), ("side", "侧视（自右舷看，机头向右）"), ("front", "正视（迎面，左舷在图右）")]
y = 120; xk, xg = 60, 60 + int(ksz[0] * SC) + 220
for vname, title in rows:
    ik, frk = shot(Kb, Ck, vname, frame_for(lo, hi, vname), False); ig, frg = shot(Tg0, Cg, vname, frame_for(lo, hi, vname), True)
    d1.text((xk, y), "K-01（只读）· " + title, font=font(20), fill=INK); d1.text((xg, y), "GP007 灰模 · " + title, font=font(20), fill=INK)
    yy = y + 34; S1.paste(ik, (xk, yy)); S1.paste(ig, (xg, yy))
    def px(fr, p, vname=vname):
        u, v = R.project(np.array(p, float), R.view(vname), SC, fr); return u, v
    if vname == "top":
        (u0, v0), (u1, v1) = px(frg, [glo[0], glo[1], 0]), px(frg, [ghi[0], ghi[1], 0]); dim_h(xg + u0, xg + u1, yy + max(v0, v1) + 26, "长 %.1f cm" % gsz[0]); dim_v(xg + u1 + 30, yy + min(v0, v1), yy + max(v0, v1), "宽 %.1f cm" % gsz[1])
        (u0, v0), (u1, v1) = px(frk, [klo[0], klo[1], 0]), px(frk, [khi[0], khi[1], 0]); dim_h(xk + u0, xk + u1, yy + max(v0, v1) + 26, "长 %.0f cm" % ksz[0]); dim_v(xk + u1 + 30, yy + min(v0, v1), yy + max(v0, v1), "宽 %.0f cm" % ksz[1])
    if vname == "side":
        (u0, v0), (u1, v1) = px(frg, [glo[0], 0, glo[2]]), px(frg, [ghi[0], 0, ghi[2]]); dim_v(xg + u1 + 30, yy + min(v0, v1), yy + max(v0, v1), "高 %.1f cm（闭合）" % gsz[2])
        (u0, v0), (u1, v1) = px(frk, [klo[0], 0, klo[2]]), px(frk, [khi[0], 0, khi[2]]); dim_v(xk + u1 + 30, yy + min(v0, v1), yy + max(v0, v1), "高 %.0f cm" % ksz[2])
    y = yy + ig.height + (70 if vname == "top" else 40)
ruler(xg, y + 10); ruler(xk, y + 10)
notes = ["GP007 灰模实测闭合包络 %.1f × %.1f × %.1f cm（契约上限 1200 × 666 × 272，长度按 12 m 等比例：概念 17.35 m × 0.69164）。" % tuple(gsz),
         "K-01 实测 %.0f × %.0f × %.0f cm（KestrelExterior 导出两集合，TRANSIT-01 只读转储 k01_tris.npz，SHA b9c469cf…d45b，双面绘制）；K-01 未缩放、未修改。" % tuple(ksz),
         "灰模高度不含展开的炮舱门（开启候选时门下垂约 24 cm，见分件图）；尺寸、碰撞、射界与战斗数值均未冻结。"]
for i, t in enumerate(notes): d1.text((40, y + 60 + 30 * i), t, font=font(19), fill=INK)
S1 = S1.crop((0, 0, W1, min(H1, y + 60 + 30 * len(notes) + 30))); S1.save(os.path.join(PV, "GP007-grey-scale-threeview.png"), optimize=True)
print("SHEET1", S1.size, flush=True)
# ---------------------------------------------------------------- sheet 2: component / pivot three-quarter sheet
COMPCOL = {"hull": (.80, .80, .78), "drive_l": (.86, .50, .20), "drive_r": (.95, .66, .32), "drive_main": (.72, .38, .12), "sensor": (.25, .52, .80), "power": (.76, .30, .60),
           "cooling_l": (.16, .62, .55), "cooling_r": (.36, .76, .68), "weapon_body": (.80, .26, .22), "weapon_barrels": (.30, .30, .36), "weapon_door_l": (.95, .60, .82), "weapon_door_r": (.66, .58, .96)}
def comp_soup(parts):
    T = np.vstack([parts[c][0] for c in parts]); C = []
    for c in parts:
        for m in parts[c][1]: C.append(np.array(COMPCOL[c]) * (.38 if m == "M_GP007_Grey_Dark" else 1.0))
    return T, np.array(C)
def open_parts():                                                     # proposal pose: doors at 90 deg, barrels at full slide
    Q = dict(P); H = A["hinges"]
    for cid in ("weapon_door_l", "weapon_door_r"):
        h = H[cid]; a = bl(h["pointCm"]); fe = bl(h["freeEdgeMidClosedCm"]); sy = np.sign((fe - a)[1])
        Rm = np.array([[1, 0, 0], [0, 0, sy], [0, -sy, 0]], float); T = P[cid][0]; Q[cid] = ((T - a) @ Rm.T + a, P[cid][1])
    Q["weapon_barrels"] = (P["weapon_barrels"][0] + np.array([H["weapon_barrels"]["rangeCm"][1], 0, 0]), P["weapon_barrels"][1]); return Q
W2, H2 = 2800, 2400; S2 = Image.new("RGB", (W2, H2), BG); d2 = ImageDraw.Draw(S2)
d2.text((40, 24), "ART-GP-007-P1 分件 / 轴心 / 挂点 拼板（12 个部件 ID、轴心三轴、推力 / 炮口 / 传感器挂点、铰链与滑移提案）", font=font(30), fill=INK)
d2.text((40, 66), "CPU 光栅化，非 Unreal 画面；轴心三轴按 UE：红 +X 前、绿 +Y 右（右舷）、蓝 +Z 上；挂点箭头只是 JSON 数据，不是引擎插槽；开合 / 滑移为提案，未认证", font=font(20), fill=MID)
def P2(p, view, sc, fr, ox, oy): u, v = R.project(bl(p), R.view(view), sc, fr); return (ox + float(u), oy + float(v))
def arrow(dr, a, b, col, w=4):
    dr.line((a, b), fill=col, width=w); ang = math.atan2(b[1] - a[1], b[0] - a[0]); L = 14
    dr.polygon([b, (b[0] - L * math.cos(ang - .4), b[1] - L * math.sin(ang - .4)), (b[0] - L * math.cos(ang + .4), b[1] - L * math.sin(ang + .4))], fill=col)
def tripod(dr, p, view, sc, fr, ox, oy, L=55):
    c = P2(p, view, sc, fr, ox, oy)
    for ax, col in (((L, 0, 0), (215, 40, 40)), ((0, L, 0), (40, 160, 60)), ((0, 0, L), (40, 80, 220))): arrow(dr, c, P2(np.array(p) + ax, view, sc, fr, ox, oy), col, 3)
    dr.ellipse((c[0] - 6, c[1] - 6, c[0] + 6, c[1] + 6), fill=(20, 20, 20)); return c
NAMES = {"hull": "hull 船壳（含座舱罩、两侧塔架）", "drive_l": "drive_l 左推进舱", "drive_r": "drive_r 右推进舱", "drive_main": "drive_main 主推进", "sensor": "sensor 传感器鳍",
         "power": "power 反应堆隆起", "cooling_l": "cooling_l 左散热板 ×2", "cooling_r": "cooling_r 右散热板 ×2", "weapon_body": "weapon_body 炮舱壳", "weapon_barrels": "weapon_barrels 炮管 + 滑座",
         "weapon_door_l": "weapon_door_l 左舱门", "weapon_door_r": "weapon_door_r 右舱门"}
VA = (1.0, -1.25, .75); sA = 1.2                                      # from the starboard bow, above
TA, CA = comp_soup(P); imgA, covA, zbA, frA = R.render(TA, R.view(VA), sA, CA, pad=170)
iA = R.to_image(imgA, covA, bg=BG, lines=R.edges(zbA, covA, sA, 5.0), line_rgb=(60, 60, 60)); oxA, oyA = (W2 - iA.width) // 2, 110; S2.paste(iA, (oxA, oyA))
items = []
for cid in A["components"]:
    if cid in ("weapon_barrels", "weapon_door_l", "weapon_door_r"): continue
    items.append((tripod(d2, A["components"][cid]["localTransform"]["translationCm"], VA, sA, frA, oxA, oyA), NAMES[cid] + "（轴心）"))
def place(items, xl, xr, top, bot, sz=20, gap=40):                   # labels in two margin columns, ordered by anchor height, with leader lines
    f = font(sz); mid = (xl + xr) / 2
    for side in (0, 1):
        sel = sorted([it for it in items if (it[0][0] >= mid) == bool(side)], key=lambda it: it[0][1]); yprev = top - gap
        for (ax, ay), text in sel:
            yl = max(ay - sz / 2, yprev + gap); yl = min(yl, bot); yprev = yl; tw = d2.textlength(text, font=f)
            x = xl - tw - 14 if side == 0 else xr + 14; edge = (xl - 6 if side == 0 else xr + 6, yl + sz * .65)
            d2.line(((ax, ay), edge), fill=(110, 110, 110), width=1); d2.rectangle((x - 5, yl - 3, x + tw + 5, yl + sz + 8), fill=(255, 255, 255), outline=(150, 150, 150)); d2.text((x, yl), text, font=f, fill=INK)
place(items, oxA + 60, oxA + iA.width - 60, oyA + 20, oyA + iA.height - 40)
MC = {"thrust": (230, 120, 20), "muzzle": (200, 30, 30), "sensor": (20, 150, 190)}
for k, m in MK["markers"].items():
    if k.startswith("muzzle"): continue
    a = P2(m["positionCm"], VA, sA, frA, oxA, oyA); b = P2(np.array(m["positionCm"]) + 150 * np.array(m["forward"]), VA, sA, frA, oxA, oyA)
    arrow(d2, a, b, MC[k.split("_")[0]], 5); d2.text((b[0] - (40 if k.startswith("thrust") else -8), b[1] - 32), k, font=font(19), fill=MC[k.split("_")[0]], stroke_width=2, stroke_fill=(255, 255, 255))
# panels B / C: underside of the chin bay, closed pose and the open / deployed proposal
VB = (.8, -1.0, -.9); sB = 2.6
lo_b, hi_b = bl([140, 75, -165]), bl([550, -75, -55]); lo_b, hi_b = np.minimum(lo_b, hi_b), np.maximum(lo_b, hi_b)
Rv = R.view(VB); cc = np.array([[x, y, z] for x in (lo_b[0], hi_b[0]) for y in (lo_b[1], hi_b[1]) for z in (lo_b[2], hi_b[2])]) @ Rv.T
frB = (cc[:, 0].min() - 20 / sB, cc[:, 1].max() + 20 / sB, int((cc[:, 0].max() - cc[:, 0].min()) * sB) + 40, int((cc[:, 1].max() - cc[:, 1].min()) * sB) + 40)
oyB = oyA + iA.height + 20; titles = ("B 机腹炮舱 · 闭合姿态（交付默认）", "C 同视角 · 开启候选：舱门 90°、炮管滑出 %.1f cm（提案，未认证）" % A["hinges"]["weapon_barrels"]["rangeCm"][1])
NUM = {"weapon_body": "①", "weapon_barrels": "②", "weapon_door_l": "③", "weapon_door_r": "④"}
for k, parts in enumerate((P, open_parts())):
    T, Cc = comp_soup(parts); img, cov, zb, fr = R.render(T, R.view(VB), sB, Cc, frame=frB); im = R.to_image(img, cov, bg=BG, lines=R.edges(zb, cov, sB, 3.0), line_rgb=(60, 60, 60))
    ox = 40 + k * (im.width + 60); oy = oyB + 34; S2.paste(im, (ox, oy)); d2.text((ox, oyB), titles[k], font=font(22), fill=INK)
    for cid in ("weapon_door_l", "weapon_door_r"):
        h = A["hinges"][cid]; a = np.array(h["pointCm"]); d2.line((P2(a - [76, 0, 0], VB, sB, fr, ox, oy), P2(a + [76, 0, 0], VB, sB, fr, ox, oy)), fill=(235, 190, 20), width=7)
    for cid in NUM:
        p = np.array(A["components"][cid]["localTransform"]["translationCm"], float)
        if k == 1 and cid == "weapon_barrels": p = p + [A["hinges"]["weapon_barrels"]["rangeCm"][1], 0, 0]
        c = tripod(d2, p, VB, sB, fr, ox, oy, 30); no = {"weapon_body": (-230, -40), "weapon_barrels": (-110, -200), "weapon_door_l": (90, 110), "weapon_door_r": (120, -170)}[cid]
        t = (c[0] + no[0], c[1] + no[1]); d2.line((c, (t[0] + 15, t[1] + 20)), fill=(60, 60, 60), width=2)
        d2.text(t, NUM[cid], font=font(34), fill=INK, stroke_width=4, stroke_fill=(255, 255, 255))
    for kk in ("muzzle_l", "muzzle_r"):
        m = MK["markers"][kk]; p0 = np.array(m["positionCm"] if k == 0 else m["deployedCandidateCm"]); a = P2(p0, VB, sB, fr, ox, oy); b = P2(p0 + 70 * np.array(m["forward"]), VB, sB, fr, ox, oy)
        arrow(d2, a, b, MC["muzzle"], 4); lp = (b[0] + 8, b[1] - 4) if kk.endswith("l") else (b[0] - 96, b[1] - 36)
        d2.text(lp, kk, font=font(18), fill=MC["muzzle"], stroke_width=2, stroke_fill=(255, 255, 255))
    yb = oy + im.height + 8
lg = ["① weapon_body 炮舱壳（轴心 = 包围盒中心取整）　② weapon_barrels 炮管 + 滑座（轴心 = 滑座中心，候选滑移沿 +X）　③ weapon_door_l 左舱门　④ weapon_door_r 右舱门（轴心 = 铰链中点）",
      "黄线 = 舱门铰链轴（沿 +X，在开口外侧下缘；开启时内侧自由边向下 −Z）；门开到 90° 下垂约 24 cm；滑座行程末端距舱前壁 10.8 cm；抽样 5–90° / 25–100% 行程无穿插（仅数据提案）",
      "主图：颜色 = 部件 ID；暗色面 = 凹槽 / 喷口内壁 / 舱内壁（M_GP007_Grey_Dark）；黑点 + 三色轴 = 部件轴心（非移动件取包围盒中心取整到 1 cm）",
      "橙箭头 thrust_* 指向喷出方向（−X）；红箭头 muzzle_* 指向候选射击方向（+X）；青箭头 sensor_origin（鳍内参考点，指向 +X）"]
for i, t in enumerate(lg): d2.text((40, yb + 10 + 30 * i), t, font=font(19), fill=INK)
S2 = S2.crop((0, 0, W2, min(H2, yb + 10 + 30 * len(lg) + 24))); S2.save(os.path.join(PV, "GP007-grey-components-pivots.png"), optimize=True)
print("SHEET2", S2.size, flush=True)
