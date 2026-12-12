"""ZG-K01-FIRSTHAUL-CRADLE-01 包围盒核验（只读，纯 CPU，标准库）。

按 WayfarerCargo.cpp 的 ProfileFor 排出每种装载，按交付的 .nofloat.cpp 里 K01Cradle 常量算出
新增件的盒子，再与原件包围盒（runtime-cargo-bindings.json）、标签位、舱内 C02 束带/钳口、
泊位导轨和搬运车逐项比对。只能证明包围盒层面的接点与空位，不能代替实机画面。

用法（任意目录）：
  python -B -X utf8 cradle_check.py [--lab <Starship-Unreal-Lab>] [--out <json>]
"""
import argparse, itertools, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EPS = 1e-4

# 舱内 C02 固定件，托盘局部厘米。来源：交付包/Antigravity-逐光美术/K01-CARGO-RESTRAINT-FIT/results.json
# 的 restraintMeshes.bay0_*（实网格顶点包围盒），减去 0 号货位原点 (-380,-222,30)。
C02_STRAP_X = (44.35, 51.15)          # 前排；后排取镜像
C02_STRAP_FACE = 55.75                # 束带内面贴箱侧；外侧斜拉到 |Y|=88.25（按两侧都斜拉取保守包络）
C02_STRAP_REACH = 88.25
C02_STRAP_Z0 = -14.3                  # 顶带贴垛顶，厚 0.7
C02_JAW = [((54.0, -33.0, 3.6), (62.2, 33.0, 11.5)), ((-62.2, -33.0, 3.6), (-54.0, 33.0, 11.5))]
BAY0 = (-380.0, -222.0, 30.0)


def box(lo, hi):
    return tuple(float(v) for v in lo), tuple(float(v) for v in hi)


def depth(a, b):
    """两盒互相嵌入的最小轴向深度；<=0 表示不相交或只是贴合。"""
    return min(min(a[1][i], b[1][i]) - max(a[0][i], b[0][i]) for i in range(3))


def shift(b, d):
    return tuple(b[0][i] + d[i] for i in range(3)), tuple(b[1][i] + d[i] for i in range(3))


def constants(cpp):
    text = cpp.read_text(encoding="utf-8")
    block = text[text.index("namespace K01Cradle"):]
    block = block[:block.index("\n}\n")]
    found = {k: float(v) for k, v in re.findall(r"constexpr double (\w+)=([-\d.]+);", block)}
    need = "DeckTop CaseBase LayerGap Inset BandOffset BandHalf BandTopGap BandThick BandSpanY BandInnerY BandOuterY FootHalf FootHigh FootThick".split()
    missing = [k for k in need if k not in found]
    if missing:
        raise SystemExit("常量缺失: %s" % missing)
    return found


def profile(cells, upper):
    """WayfarerCargo.cpp FWayfarerCargo::ProfileFor；返回 UE 托盘局部的箱位。"""
    cases, j = [], 0
    packed = [c for c in cells if c]
    while j < len(packed):
        kind, role = packed[j]
        large = (not upper) and j % 4 == 0 and kind == "equipment" and j + 4 <= len(packed) and all(packed[k] == packed[j] for k in range(j, j + 4))
        n = 4 if large else 1
        col, level, row = j % 2, (0 if upper else (j // 2) % 2), (j // 2 if upper else j // 4)
        ux, uy, uz = (0.0 if large else (col - .5) * .575), .18 + level * .535, -(row - .5) * .525
        size = (1.115 if large else .54, 1.035 if large else .50, .50)
        cases.append({"kind": kind, "role": role, "units": n, "at": (uz * 100, ux * 100, uy * 100),
                      "half": (size[2] * 50, size[0] * 50), "high": size[1] * 100})
        j += n
    return cases


def fit(model, lo, hi):
    """与 C++ 的 Fit 相同的缩放/平移，再作用回原包围盒，确认落在目标盒上。"""
    o, b0, b1 = model["origin"], model["boundsMin"], model["boundsMax"]
    scale = [(hi[i] - lo[i]) / (b1[i] - b0[i]) for i in range(3)]
    loc = [(lo[i] + hi[i]) * .5 - scale[i] * ((b0[i] + b1[i]) * .5 - o[i]) for i in range(3)]
    got = tuple(loc[i] + scale[i] * (b0[i] - o[i]) for i in range(3)), tuple(loc[i] + scale[i] * (b1[i] - o[i]) for i in range(3))
    assert all(s > 0 for s in scale) and all(abs(got[k][i] - (lo, hi)[k][i]) < 1e-6 for k in range(2) for i in range(3))
    return got, scale


def cradle(cases, secured, ship_strap, K, parts):
    """交付 .nofloat.cpp 里 Visual() 的 K01 段。"""
    out, scales = [], []

    def add(name, pid, lo, hi, **extra):
        b, s = fit(parts[pid], lo, hi)
        out.append(dict(name=name, part=pid, box=b, **extra)); scales.append(s)

    rows = [dict(small=0, low=0, large=0, tied=True, x=0.0, top=0.0) for _ in range(2)]
    foot = None
    for c in cases:
        ax, ay, az = c["at"]; hx, hy = c["half"]; stacked = az > K["CaseBase"] + 1
        r = rows[0 if ax > 0 else 1]
        r["x"] = ax; r["top"] = max(r["top"], az + c["high"]); r["tied"] &= secured or c["role"] == "trade"
        if c["units"] == 4:
            r["large"] += 1
        else:
            r["small"] += 1; r["low"] += 0 if stacked else 1
        if stacked:
            add("pad", "cpart_00456", (ax - hx + K["Inset"], ay - hy + K["Inset"], az - K["LayerGap"]), (ax + hx - K["Inset"], ay + hy - K["Inset"], az))
        else:
            lo, hi = (ax - hx, ay - hy), (ax + hx, ay + hy)
            foot = (lo, hi) if foot is None else ((min(foot[0][0], lo[0]), min(foot[0][1], lo[1])), (max(foot[1][0], hi[0]), max(foot[1][1], hi[1])))
    if foot:
        add("mat", "cpart_00002", (foot[0][0] + K["Inset"], foot[0][1] + K["Inset"], K["DeckTop"]), (foot[1][0] - K["Inset"], foot[1][1] - K["Inset"], K["CaseBase"]))
    lash = []
    for index, r in enumerate(rows):
        whole = (r["small"] == 0) if r["large"] == 1 else (r["large"] == 0 and (r["small"] == 4 or (r["small"] == 2 and r["low"] == 2)))
        r["whole"] = whole
        if not whole or not r["tied"]:
            continue
        for side in (-1.0, 1.0):
            outer = side * r["x"] > 0
            if ship_strap and outer:
                lash.append((index, side * K["BandOffset"], "c02")); continue
            x, top = r["x"] + side * K["BandOffset"], r["top"]
            lash.append((index, side * K["BandOffset"], "pallet"))
            tag = dict(row=index, x=x)
            add("band_top", "cpart_00514", (x - K["BandHalf"], -K["BandSpanY"], top + K["BandTopGap"]), (x + K["BandHalf"], K["BandSpanY"], top + K["BandTopGap"] + K["BandThick"]), **tag)
            add("band_side", "cpart_00515", (x - K["BandHalf"], -K["BandOuterY"], K["DeckTop"]), (x + K["BandHalf"], -K["BandInnerY"], top), **tag)
            add("band_side", "cpart_00516", (x - K["BandHalf"], K["BandInnerY"], K["DeckTop"]), (x + K["BandHalf"], K["BandOuterY"], top), **tag)
            add("foot", "cpart_00510", (x - K["FootHalf"], -K["BandOuterY"] - K["FootThick"], K["DeckTop"]), (x + K["FootHalf"], -K["BandOuterY"], K["DeckTop"] + K["FootHigh"]), **tag)
            add("foot", "cpart_00512", (x - K["FootHalf"], K["BandOuterY"], K["DeckTop"]), (x + K["FootHalf"], K["BandOuterY"] + K["FootThick"], K["DeckTop"] + K["FootHigh"]), **tag)
    return out, rows, lash, scales


def existing(cases, secured, models):
    """托盘、各箱原型零件和标签位（WayfarerCargoMounts.cpp）的盒子。"""
    out = [dict(name="pallet", part=m["id"], box=box(m["boundsMin"], m["boundsMax"])) for m in models if m["id"] in ("cpart_00002", "cpart_00003", "cpart_00004", "cpart_00005")]
    labels = []
    for n, c in enumerate(cases):
        prefix = "CasePrototypes/%s_%s_%s/" % (c["kind"], "L4" if c["units"] == 4 else "S1", "secured" if secured or c["role"] == "trade" else "loose")
        mine = [m for m in models if m["sourcePath"].startswith(prefix) and m["kind"] == "visual" and not m["id"].startswith("text_")]
        if not mine:
            raise SystemExit("缺原型 " + prefix)
        for m in mine:
            strap = "cmat_0004" in m["slots"]
            out.append(dict(name="case_strap" if strap else "case", part=m["id"], case=n, box=shift(box(m["boundsMin"], m["boundsMax"]), c["at"])))
        large = c["units"] == 4
        half_y, side_z, end_z = (55.75, 51.858, 51.75) if large else (27.0, 25.375, 25.0)
        for s in (1, -1):
            y = s * (half_y + .1)
            labels.append(dict(face="Y", case=n, box=shift(box((-13, y - .05, side_z - 4.5), (13, y + .05, side_z + 4.5)), c["at"])))
            x = s * 25.1
            labels.append(dict(face="X", case=n, box=shift(box((x - .05, -15, end_z - 10), (x + .05, 15, end_z + 10)), c["at"])))
    return out, labels


def check(name, cells, upper, secured, berth, K, models, parts, rover, rails):
    cases = profile(cells, upper)
    ship_strap = berth and not upper
    added, rows, lash, scales = cradle(cases, secured, ship_strap, K, parts)
    old, labels = existing(cases, secured, models)
    fails, notes = [], []
    high = max([.18] + [(c["at"][2] + c["high"]) / 100 for c in cases])
    envelope = box((-55, -60, 0), (55, 60, (high + .02) * 100))

    for a in added:
        b = a["box"]
        if any(b[0][i] < envelope[0][i] - EPS or b[1][i] > envelope[1][i] + EPS for i in range(3)):
            fails.append("%s 超出原碰撞盒 %s" % (a["name"], b))
        for o in old:
            d = depth(b, o["box"])
            if d > EPS:
                # 下层箱的顶带（厚 1.2）本来就在层间缝里，垫板压在它上面。
                if a["name"] == "pad" and o["name"] == "case_strap" and o["box"][1][2] <= b[1][2] + EPS and o["box"][0][2] >= b[0][2] - EPS:
                    notes.append("pad_over_strap"); continue
                fails.append("%s 嵌入 %s %s %.3f cm" % (a["name"], o["name"], o["part"], d))
        for lab in labels:
            axis = 1 if lab["face"] == "Y" else 0
            others = [i for i in range(3) if i != axis]
            centre = cases[lab["case"]]["at"][axis]
            plus = lab["box"][0][axis] > centre
            outside = (b[0][axis] >= lab["box"][0][axis] - EPS) if plus else (b[1][axis] <= lab["box"][1][axis] + EPS)
            if not (outside and all(min(b[1][i], lab["box"][1][i]) - max(b[0][i], lab["box"][0][i]) > EPS for i in others)):
                continue
            away = (b[0][axis] - lab["box"][1][axis]) if plus else (lab["box"][0][axis] - b[1][axis])
            # 朝向另一排、被邻箱整面挡住的标签本来就看不见。
            hidden = any(k != lab["case"] and all(c["at"][i] - h <= lab["box"][0][i] + EPS and c["at"][i] + h >= lab["box"][1][i] - EPS for i, h in ((others[0], c["half"][others[0]]),))
                         and c["at"][2] <= lab["box"][0][2] + EPS and c["at"][2] + c["high"] >= lab["box"][1][2] - EPS
                         and 0 < ((c["at"][axis] - lab["box"][1][axis]) if plus else (lab["box"][0][axis] - c["at"][axis])) < 60
                         for k, c in enumerate(cases))
            if hidden:
                continue
            if away < 2:
                fails.append("%s 贴在 %s 面标签上" % (a["name"], lab["face"]))
            else:
                notes.append("%s 在 %s 面标签前方 %.1f cm 处横过（未贴面）" % (a["name"], lab["face"], away))
    for a, b in itertools.combinations(added, 2):
        d = depth(a["box"], b["box"])
        if d > EPS:
            fails.append("新增件互嵌 %s / %s %.3f cm" % (a["name"], b["name"], d))

    tops = [c["at"][2] + c["high"] for c in cases]; bases = [c["at"][2] for c in cases]
    for a in added:
        lo, hi = a["box"]
        if a["name"] == "pad" and not (any(abs(lo[2] - t) < EPS for t in tops) and any(abs(hi[2] - z) < EPS for z in bases)):
            fails.append("层间垫未同时贴住上下箱")
        if a["name"] == "mat" and not (abs(lo[2] - K["DeckTop"]) < EPS and abs(hi[2] - K["CaseBase"]) < EPS):
            fails.append("垫面未贴托盘面和箱底")
        if a["name"] == "band_side" and not (abs(lo[2] - K["DeckTop"]) < EPS and abs(hi[2] - rows[a["row"]]["top"]) < EPS):
            fails.append("侧带未从托盘面到垛顶")
        if a["name"] == "foot" and not (abs(lo[2] - K["DeckTop"]) < EPS and min(abs(lo[1]), abs(hi[1])) - K["BandOuterY"] < EPS):
            fails.append("压板未落在托盘面并压住侧带")

    # 对称受力：每个完整且已固定的行，两侧都要有约束（托盘带或舱内 C02 带），关于行中心对称。
    for index, r in enumerate(rows):
        mine = sorted(off for i, off, _ in lash if i == index)
        if r["whole"] and r["tied"] and not (len(mine) == 2 and abs(mine[0] + mine[1]) < EPS):
            fails.append("第 %d 行约束不对称 %s" % (index, mine))

    if ship_strap:
        for index, r in enumerate(rows):
            if not r["whole"]:
                continue
            s = 1 if r["x"] > 0 else -1
            xs = sorted((s * C02_STRAP_X[0], s * C02_STRAP_X[1]))
            hoop = [box((xs[0], -C02_STRAP_REACH, r["top"]), (xs[1], C02_STRAP_REACH, r["top"] + .7)),
                    box((xs[0], C02_STRAP_FACE, C02_STRAP_Z0), (xs[1], C02_STRAP_REACH, r["top"] + .7)),
                    box((xs[0], -C02_STRAP_REACH, C02_STRAP_Z0), (xs[1], -C02_STRAP_FACE, r["top"] + .7))]
            for a in added:
                if any(depth(a["box"], h) > EPS for h in hoop):
                    fails.append("%s 与舱内 C02 束带重叠" % a["name"])
        for jaw in C02_JAW + rails:
            for a in added:
                if depth(a["box"], jaw) > EPS:
                    fails.append("%s 与泊位钳口/导轨相交" % a["name"])
    elif not berth:
        # 车上：托盘比车体原点高 12 cm（WayfarerCargo.cpp At/Base 的 .12）。
        for pod in rover["pods"]:
            p = shift(pod, (0, 0, -12))
            for a in added + [o for o in old if o["name"] == "pallet"]:
                if depth(a["box"], p) > EPS:
                    fails.append("%s 与搬运车侧舱相交" % a["name"])
                if all(min(a["box"][1][i], p[1][i]) - max(a["box"][0][i], p[0][i]) > EPS for i in (0, 2)):
                    gap = min(abs(p[0][1]), abs(p[1][1])) - max(abs(a["box"][0][1]), abs(a["box"][1][1]))
                    rover["sideGap"] = min(rover.get("sideGap", 99.0), round(gap, 3))
    count = {}
    for a in added:
        count[a["name"]] = count.get(a["name"], 0) + 1
    return dict(id=name, units=sum(c["units"] for c in cases), cases=len(cases), upper=upper, secured=secured,
                state="berth" if berth else "carrier", rows=[dict(whole=r["whole"], tied=r["tied"], top=r["top"]) for r in rows if r["small"] + r["large"]],
                lash=[dict(row=i, offset=o, by=b) for i, o, b in lash], added=count, addedComponents=len(added),
                scaleRange=[min(min(s) for s in scales), max(max(s) for s in scales)] if scales else None,
                padOverStrap=notes.count("pad_over_strap"), notes=sorted(set(n for n in notes if n != "pad_over_strap")), fails=sorted(set(fails)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab", type=Path, default=HERE.parents[5] / "Starship-Unreal-Lab")
    ap.add_argument("--cpp", type=Path, default=HERE.parent / "WayfarerCargoPresentation.nofloat.cpp")
    ap.add_argument("--out", type=Path, default=HERE.parent / "check_results.json")
    args = ap.parse_args()
    K = constants(args.cpp)
    data = json.loads((args.lab / "SourceData/runtime-cargo-bindings.json").read_text(encoding="utf-8"))
    models = data["models"]
    parts = {m["id"]: m for m in models}
    for pid, mat in (("cpart_00002", "cmat_0000"), ("cpart_00456", "cmat_0000"), ("cpart_00510", "cmat_0001"), ("cpart_00512", "cmat_0001"),
                     ("cpart_00514", "cmat_0004"), ("cpart_00515", "cmat_0004"), ("cpart_00516", "cmat_0004")):
        assert parts[pid]["slots"] == [mat] and parts[pid]["triangles"] == 12 and parts[pid]["kind"] == "visual", pid

    # 搬运车：侧舱与托举叉（车体空间，厘米）。
    pods = [box(parts[i]["boundsMin"], parts[i]["boundsMax"]) for i in ("cpart_00566", "cpart_00569", "cpart_00570", "cpart_00587", "cpart_00590", "cpart_00591")]
    tines = [m for m in models if m["sourcePath"].startswith("CargoRover/ForkCarriage/") and m["kind"] == "visual"]
    deck_under = 12 + parts["cpart_00002"]["boundsMin"][2]
    runners = [(parts[i]["boundsMin"][0], parts[i]["boundsMax"][0]) for i in ("cpart_00003", "cpart_00004", "cpart_00005")]
    stage = {}
    for row in data["motion"]["rover"]["tines"]:
        m = next(t for t in tines if t["sourcePath"].endswith(row["id"].split("/")[-1]))
        top = m["boundsMax"][2] - 2 + 12          # 叉座静止在 y=.02，载货时抬到 .12
        lane = (min(abs(m["boundsMin"][0]), abs(m["boundsMax"][0])), max(abs(m["boundsMin"][0]), abs(m["boundsMax"][0])))
        reach_centre = 66.5 - 13 * row["stage"]   # PoseRover：.665-.13*stage，Loaded 且 Reach=1
        half = (m["boundsMax"][1] - m["boundsMin"][1]) / 2
        s = stage.setdefault(row["stage"], dict(gapToDeck=round(deck_under - top, 3), xLane=lane, innerTipY=round(reach_centre - half, 3)))
        for a, b in runners:                      # 叉走滑木之间的空道
            lo, hi = (0.0, max(abs(a), abs(b))) if a < 0 < b else (min(abs(a), abs(b)), max(abs(a), abs(b)))
            assert lane[1] < lo or lane[0] > hi, "叉与滑木同道"
        s["clearToRunner"] = round(min(min(abs(lane[0] - max(abs(a), abs(b))), abs(min(abs(a), abs(b)) - lane[1])) for a, b in runners), 3)
    rover = dict(pods=pods)
    pod_inner = min(min(abs(p[0][1]), abs(p[1][1])) for p in pods)

    # 0 号泊位导轨（舱内绑定，可见件），换到托盘局部。
    rails = []
    cabin = args.lab / "SourceData/runtime-cabin-bindings.json"
    if cabin.exists():
        for it in json.loads(cabin.read_text(encoding="utf-8"))["items"]:
            if it["sourcePath"].startswith("MissionFixtures/CargoBerths/Berth0/") and it["id"].startswith("part_"):
                rails.append(shift(box(it["boundsMin"], it["boundsMax"]), tuple(-v for v in BAY0)))

    S, E, T = ("supplies", "contract"), ("equipment", "contract"), ("trade", "trade")
    loads = [("S%d" % n, [S] * n, False) for n in range(1, 9)]
    loads += [("L4", [E] * 4, False), ("L4+S2", [E] * 4 + [S] * 2, False), ("L4+S4", [E] * 4 + [S] * 4, False), ("L4x2", [E] * 8, False), ("T4", [T] * 4, False)]
    loads += [("U%d" % n, [S] * n, True) for n in range(1, 5)]
    results = []
    for name, cells, upper in loads:
        for secured, berth in ((True, True), (False, True), (True, False)):
            tag = "%s/%s/%s" % (name, "berth" if berth else "carrier", "secured" if secured else "loose")
            results.append(check(tag, cells, upper, secured, berth, K, models, parts, rover, rails))
    failed = [r for r in results if r["fails"]]
    report = dict(schema=1, ticket="ZG-K01-FIRSTHAUL-CRADLE-01", method="AABB only; not a client capture",
                  constants=K, scenarios=results, failed=len(failed),
                  rover=dict(deckUndersideAboveRoverOrigin=deck_under, tineStages=stage, podInnerY=pod_inner,
                             minSideGapToPods=rover.get("sideGap"), palletHalfY=parts["cpart_00002"]["boundsMax"][1], berthRailsChecked=len(rails)),
                  maxAddedComponents=max(r["addedComponents"] for r in results))
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in results:
        print("%-22s %dU 新增 %2d 件 约束 %s%s" % (r["id"], r["units"], r["addedComponents"], [(l["row"], l["offset"], l["by"]) for l in r["lash"]] or "无", ("  FAIL " + "; ".join(r["fails"]) if r["fails"] else "") + ("  注 " + "; ".join(r["notes"]) if r["notes"] else "")))
    print("搬运车：叉顶到托盘底 %s cm；叉尖伸到距中线 %s cm；与侧舱最小侧隙 %s cm；泊位件 %d 个" % ({k: v["gapToDeck"] for k, v in sorted(stage.items())}, {k: v["innerTipY"] for k, v in sorted(stage.items())}, rover.get("sideGap"), len(rails)))
    print("%d 组工况，失败 %d" % (len(results), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
