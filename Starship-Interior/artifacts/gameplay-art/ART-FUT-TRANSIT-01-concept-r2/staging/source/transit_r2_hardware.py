# ART-FUT-TRANSIT-01 r2 (Claude, MAIN-182 item 5): local SECTIONS of the K-01 hull at the three candidate jump-core pods with three separate
# datums, replacing r1's loose "~0.9 m" notes:
#   1 global   - the exported hull's AABB (collections "02 Exterior P2 - export" + "05 Drives P4a - export")
#   2 local    - the hull surface right at the pod footprint (max / min z, aft-most y of the triangles inside the footprint)
#   3 ground   - actual ground clearance needs the landing-gear pose and contact points: NOT established. The reference collection
#                "01b Reference - current exterior (do not export)" holds four gear legs whose foot pads all end at z = -1.635 m (and the
#                boarding ladder heel pads / lowered cargo-lift platform at -1.635 / -1.645 m); IF that is the landed pose, the ground plane
#                is z = -1.635 m. Shown as a candidate inference only - pose not verified.
# Same read-only triangle dump as r1 (dump_k01.py of TRANSIT-01 r1; .blend never saved). Pods and their schematic size are r1's, unapproved.
# Usage: python transit_r2_hardware.py <k01_tris.npz> <k01.json> <r1 hardware.json> <out dir> <font ttf>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
NPZ, JS, HJ, OUT, FONT = sys.argv[1:6]; F = lambda s: ImageFont.truetype(FONT, s)
for d in ("boards", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
T = np.load(NPZ)["tris"].astype(np.float64); OB = json.load(open(JS, encoding="utf-8"))["objects"]; H1 = json.load(open(HJ, encoding="utf-8"))
def pick(pred):
    sel, k = [], 0
    for o in OB:
        if pred(o): sel.append(np.arange(k, k + o["triangles"]))
        k += o["triangles"]
    return T[np.concatenate(sel)]
HULL = pick(lambda o: o["collections"][0] in ("02 Exterior P2 - export", "05 Drives P4a - export")); GEAR = pick(lambda o: "LandingMechanisms/Node_" in o["name"])
P = HULL.reshape(-1, 3); lo, hi = P.min(0), P.max(0); ZG = float(GEAR.reshape(-1, 3)[:, 2].min())
PODS = {k: {a: tuple(v[a]) for a in "xyz"} for k, v in H1["pods"].items()}
def inside(pod, axes="xy"):
    m = np.ones(len(P), bool)
    for a in axes: i = "xyz".index(a); m &= (P[:, i] >= pod[a][0]) & (P[:, i] <= pod[a][1])
    return m
A, B, C = PODS["JC-A 背脊"], PODS["JC-B 腹部龙骨"], PODS["JC-C 尾部双推进之间"]
localTopA = float(P[inside(A), 2].max()); localBellyB = float(P[inside(B), 2].min()); mC = inside(C, "xz"); localAftC = float(P[mC, 1].min())
D = {"globalAabbM": {"min": lo.round(3).tolist(), "max": hi.round(3).tolist()},
     "JC-A 背脊": {"podTopZ": round(A["z"][1], 3), "aboveGlobalMaxZ": round(A["z"][1] - hi[2], 3), "localHullTopZ": round(localTopA, 3), "aboveLocalHull": round(A["z"][1] - localTopA, 3),
                 "berthHangarHeadroom": "not established - needs the berth / hangar envelopes"},
     "JC-B 腹部龙骨": {"podBottomZ": round(B["z"][0], 3), "belowGlobalMinZ": round(lo[2] - B["z"][0], 3), "localBellyZ": round(localBellyB, 3), "belowLocalBelly": round(localBellyB - B["z"][0], 3),
                     "groundClearance": None, "groundClearanceStatus": "not established - needs the verified landed gear pose and contact points",
                     "candidateInference": {"groundZ": round(ZG, 3), "source": "lowest point of the four LandingMechanisms gear legs in collection '01b Reference - current exterior (do not export)' (all four end at the same z; ladder heel pads -1.635, lowered cargo-lift platform -1.645)",
                                            "podBottomAboveGround": round(B["z"][0] - ZG, 3), "hullBellyAboveGround": round(lo[2] - ZG, 3), "caveat": "only IF that reference is the landed pose; not verified"}},
     "JC-C 尾部双推进之间": {"podAftY": round(C["y"][0], 3), "behindGlobalMinY": round(lo[1] - C["y"][0], 3), "localAftY_at_pod_band": round(localAftC, 3), "behindLocalAft": round(localAftC - C["y"][0], 3),
                          "interiorImpact": "not established (r1's 'least interior impact' was not checked - withdrawn)", "thermal": "near the main drive exhaust: heat shield needed (design note, not analysed)"},
     "status": "concept candidates only - position, 4U occupancy and power not approved; no mount point, landing gear or interior change may be derived from this"}
def section(axis, c):
    """triangle soup cut by the plane coordinate[axis] = c -> list of 2D segments in the other two axes (front cut: (x, z); side cut x: (y, z))"""
    i = "xyz".index(axis); keep = [j for j in range(3) if j != i]; s = HULL[:, :, i] - c; segs = []
    sg = np.sign(s); cross = (sg.max(1) > 0) & (sg.min(1) < 0); Tc, sc = HULL[cross], s[cross]
    for t, d in zip(Tc, sc):
        pts = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if (d[a] > 0) != (d[b] > 0): u = d[a] / (d[a] - d[b]); pts.append(t[a] + (t[b] - t[a]) * u)
        if len(pts) == 2: segs.append([(pts[0][keep[0]], pts[0][keep[1]]), (pts[1][keep[0]], pts[1][keep[1]])])
    return segs
W_, H_ = 1800, 1180; im = Image.new("RGB", (W_, H_), (246, 246, 242)); d = ImageDraw.Draw(im)
d.text((12, 10), "TRANSIT-01 r2 · 跃迁核心候选舱的局部截面与三种基准（全船 AABB / 本处壳面 / 实际离地净空）· 候选，未批准 · K-01 剪影来自 KestrelExterior.blend 只读导出", font=F(18), fill=(20, 30, 34))
def panel(x0, y0, w, h, ua, va, segs, title, scale, extra):
    d.rectangle((x0, y0, x0 + w, y0 + h), outline=(200, 200, 196)); d.text((x0 + 8, y0 + 6), title, font=F(15), fill=(20, 30, 34))
    U = lambda u: x0 + w / 2 + (u - ua) * scale; V = lambda v: y0 + h * .55 - (v - va) * scale
    for (a, b), (c_, e) in segs: d.line((U(a), V(b), U(c_), V(e)), fill=(70, 76, 84), width=2)
    extra(U, V); return U, V
def dash(p0, p1, col, n=9):
    (x0, y0), (x1, y1) = p0, p1; L = max(abs(x1 - x0), abs(y1 - y0)); k = int(L // n)
    for i in range(0, k, 2): t0, t1 = i / k, min((i + 1) / k, 1); d.line((x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1), fill=col, width=2)
def hline(U, V, z, u0, u1, col, lab, dy=-16): dash((U(u0), V(z)), (U(u1), V(z)), col); d.text((U(u1) + 4, V(z) + dy), lab, font=F(12), fill=col)
def podrect(U, V, uu, vv, col): d.rectangle((U(uu[0]), V(vv[1]), U(uu[1]), V(vv[0])), outline=col, width=3)
def dim(U, V, u, v0, v1, col, lab):
    d.line((U(u), V(v0), U(u), V(v1)), fill=col, width=2); d.line((U(u) - 5, V(v0), U(u) + 5, V(v0)), fill=col, width=2); d.line((U(u) - 5, V(v1), U(u) + 5, V(v1)), fill=col, width=2); d.text((U(u) + 8, (V(v0) + V(v1)) / 2 - 8), lab, font=F(12), fill=col)
GL, GR, GG = (200, 60, 40), (40, 120, 200), (150, 110, 20); CUT = .013   # cut planes 13 mm off: x = 0 / whole-metre y hit vertices exactly (first draw lost those triangles)
# side section x = 0, whole ship, gear legs as light silhouettes (they sit at x = +-1.69 / +-3.59, not on the cut)
def ex_side(U, V):
    for t in GEAR: d.polygon([(U(p[1]), V(p[2])) for p in t], fill=(214, 206, 186))
    hline(U, V, hi[2], lo[1], hi[1], GL, "全船 AABB 最高 z %.3f" % hi[2]); hline(U, V, lo[2], lo[1], hi[1], GL, "全船 AABB 最低 z %.3f" % lo[2], 4); hline(U, V, ZG, lo[1] - 2, hi[1], GG, "推定地面 z %.3f（未核）" % ZG, 4)
    dash((U(lo[1]), V(-1.8)), (U(lo[1]), V(4.4)), GL); d.text((U(lo[1]) - 60, V(4.4) - 16), "最尾 y %.2f" % lo[1], font=F(12), fill=GL)
    for k, pod in PODS.items(): podrect(U, V, pod["y"], pod["z"], (210, 120, 20) if "JC-A" in k else (40, 120, 200) if "JC-B" in k else (170, 60, 150))
panel(12, 44, 1776, 470, 0, 1.2, section("x", CUT), "侧剖 x = 0（机头向右）· 浅色 = 参考集合里的起落架（在 x = ±1.69 / ±3.59，不在剖面上）· 方框 = 三个候选舱（4.0 × 1.8 × 1.1 m 示意）", 66, ex_side)
def ex_A(U, V):
    podrect(U, V, A["x"], A["z"], (210, 120, 20)); hline(U, V, hi[2], -6.5, 6.5, GL, "全船最高 %.3f" % hi[2]); hline(U, V, localTopA, -6.5, 4.5, GR, "本处壳顶 %.3f" % localTopA, 4)
    dim(U, V, 1.4, hi[2], A["z"][1], GL, "+%.3f m（相对全船 AABB）" % D["JC-A 背脊"]["aboveGlobalMaxZ"]); dim(U, V, -1.4, localTopA, A["z"][1], GR, "+%.2f m（相对本处壳顶）" % D["JC-A 背脊"]["aboveLocalHull"])
yA = (A["y"][0] + A["y"][1]) / 2; yB = (B["y"][0] + B["y"][1]) / 2
panel(12, 530, 580, 560, 0, 1.5, section("y", yA + CUT), "前剖 y = %.1f · JC-A 背脊" % yA, 52, ex_A)
def ex_B(U, V):
    podrect(U, V, B["x"], B["z"], (40, 120, 200)); hline(U, V, lo[2], -6.5, 3.5, GL, "全船最低 %.3f" % lo[2], -16); hline(U, V, localBellyB, -6.5, 3.5, GR, "本处腹面 %.3f" % localBellyB, -16); hline(U, V, ZG, -6.5, 3.5, GG, "推定地面 %.3f（未核）" % ZG, 4)
    dim(U, V, 1.5, lo[2], B["z"][0], GL, "−%.3f m（相对全船 AABB）" % D["JC-B 腹部龙骨"]["belowGlobalMinZ"]); dim(U, V, -1.5, localBellyB, B["z"][0], GR, "−%.2f m（相对本处腹面）" % D["JC-B 腹部龙骨"]["belowLocalBelly"])
panel(604, 530, 580, 560, 0, 0.6, section("y", yB + CUT), "前剖 y = %.1f · JC-B 腹部龙骨" % yB, 52, ex_B)
def ex_C(U, V):
    podrect(U, V, C["y"], C["z"], (170, 60, 150)); dash((U(lo[1]), V(-1.2)), (U(lo[1]), V(3.0)), GL); dash((U(localAftC), V(-1.2)), (U(localAftC), V(3.0)), GR)
    d.text((U(lo[1]) - 120, V(3.0) - 18), "全船最尾 %.2f" % lo[1], font=F(12), fill=GL); d.text((U(localAftC) + 4, V(3.0) - 34), "本处尾面 %.2f" % localAftC, font=F(12), fill=GR)
    d.line((U(C["y"][0]), V(.2), U(lo[1]), V(.2)), fill=GL, width=2); d.text((U(C["y"][0]), V(.2) + 4), "+%.3f m（相对全船 AABB）" % D["JC-C 尾部双推进之间"]["behindGlobalMinY"], font=F(12), fill=GL)
panel(1196, 530, 592, 560, -11.0, 1.0, section("x", CUT), "侧剖 x = 0 局部 · JC-C 尾部（机头向右）", 52, ex_C)
notes = ["· JC-A：高出全船 AABB 最高点 %.3f m（即 Codex 复核的 +0.848），高出本处壳顶 %.2f m；泊位 / 机库净高未核" % (D["JC-A 背脊"]["aboveGlobalMaxZ"], D["JC-A 背脊"]["aboveLocalHull"]),
         "· JC-B：低于全船 AABB 最低点 %.3f m（即 0.555），低于本处腹面 %.2f m；r1 写的“离地净空减少约 0.9 m”混淆了两种基准，撤回" % (D["JC-B 腹部龙骨"]["belowGlobalMinZ"], D["JC-B 腹部龙骨"]["belowLocalBelly"]),
         "· 实际离地净空：没有核实的着陆姿态，记为待核。推断：若参考集合的起落架姿态就是着陆姿态，地面在 z = %.3f，JC-B 底面比地面还低 %.3f m，船腹离地 %.3f m" % (ZG, -(B["z"][0] - ZG), lo[2] - ZG),
         "· JC-C：超出全船最尾 %.3f m；对内舱的影响未核（r1 的“对内舱影响最小”撤回）；靠近主推进尾流，需热防护（设计提示，未分析）" % D["JC-C 尾部双推进之间"]["behindGlobalMinY"],
         "· 以上不能据此定挂点、改起落架或内饰；位置 / 4U / 功率仍未批准，等阶段 6 规则小样"]
for j, n in enumerate(notes): d.text((12, 1100 + j * 15), n, font=F(12), fill=(30, 40, 44))
im.save(os.path.join(OUT, "boards", "TRANSIT-01-r2-hardware-datums.png"))
json.dump(D, open(os.path.join(OUT, "data", "hardware-datums.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("HW_OK", json.dumps({k: v for k, v in D.items() if k.startswith("JC")}, ensure_ascii=False)[:600])
