"""Writes README.md, source/known-gaps.json, receipt.json and SHA256SUMS.txt from check.json, kept.json and the change list.

python frame_receipt.py <package dir>      (system Python; run last)
"""
import hashlib
import json
from pathlib import Path
import sys

TICKET, FIRST = "ZG-K01-HAB-H22-SEAT-FRAME-R2", "candidate-h22-seat-frame"


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    package = Path(sys.argv[1]).resolve()
    check = json.loads((package / "check.json").read_text(encoding="utf8"))
    kept = json.loads((package / "kept.json").read_text(encoding="utf8"))
    changes = json.loads((package / "changes-h22-frame.json").read_text(encoding="utf8"))
    library = package / changes["library"]
    if check["fails"] or not kept["passed"] or len({digest(library), check["librarySHA256"], kept["librarySHA256"], changes["librarySHA256"]}) != 1:
        raise SystemExit("check.json or kept.json does not describe this library, or one failed")
    first = package.parent / FIRST
    first_check = json.loads((first / "check.json").read_text(encoding="utf8"))
    still, eyes, solid = check["after"]["stillCrossing"], check["lockingLinkEyes"], check["panSolid"]
    support, walk = check["cushionSupport"], check["loadWalk"]
    pan_row = next(r for r in changes["changes"] if r["object"].endswith("| seat pan"))
    slots = pan_row["reliefSlots"]
    fixed = {k: v for k, v in still.items() if "seat pan" in k}
    table_end = {k: v for k, v in still.items() if "link bar" in k}
    gaps = dict(ticket=TICKET, resolvedSinceFirstDelivery=[
        dict(what="locking link eyes stood 0.61 cm into the pan underside", now="relief slot per eye; crossing, touching and coplanar triangles 0 for both", measured=eyes),
        dict(what="first delivery's own error: the two aisle-side corners of the pan were notched like the table-side ones (its README said table side only)",
             now="aisle corners follow the measured outline again"),
        dict(what="first delivery's own error: the pan crossed itself at the corner reliefs (a 0.31 cm outline edge turned inside out under the underside inset; that delivery did not test for it)",
             now="self-crossing triangles 0; the outline passes 0.08 cm inside one measured corner point at each relief", measured=solid)],
        unresolved=[
        dict(what="fold motion not run", detail=check["foldMotion"]["reason"] + " The slots clear the link end for any turn about its pin (radius 1.59 against 1.80); "
             "the rod beyond its end, the cheeks and everything else were measured at rest only."),
        dict(what="slot side walls have no chamfer", detail="The slot is as wide as the gap between the two link seat cheeks (X 208.5 to 210.3, 0.075 cm from the rod each side); "
             "those two mouth edges lie under the cheeks. The cheeks are not this order's to move, so the side allowance could not be made larger."),
        dict(what="hinge leaves and leg sockets set into the pan underside", fixedJoint=True,
             detail="Fixed joints, as in the baseline (up to 1.03 and 0.4 cm). No pocket was cut; the leaf and socket faces inside the plate are hidden.", pairs=fixed),
        dict(what="table ends of the links", editable=False,
             detail="Reviewed, not changed. After the forward pair was mirrored the table end is symmetric: each hanger plate (retained mat_0233, 1.8 cm thick) sits between its two bars and "
                    "stands 0.23 cm into the long bar's face and 0.16 cm into the short one's (hidden contact faces, no gap); the pivot bosses (retained mat_0002) run through both bars as pins. "
                    "The bars' upper ends also run inside the read-only pedestal part_00181. Thinning the hangers would mean cutting the table mesh and adding objects, which this order rules out.", pairs=table_end),
        dict(what="cushion and strip over the corner reliefs", detail="Unchanged from the first delivery: the seat-load cushion and edge strip, which this order does not edit, overhang the two table-side reliefs.", measured=support),
        dict(what="shadow line under the rim", detail="The rim's inner faces stand 0.06 to 0.13 cm off the pan bevel; from below this shows as a thin dark line between rim and pan."),
        dict(what="UVs of the new parts", detail=changes["uvNote"] + ". Scale and direction were not matched to the factory layout."),
        dict(what="not seen in a client", detail="No import, cook or run. Three author grey previews only.")])
    (package / "source/known-gaps.json").write_text(json.dumps(gaps, ensure_ascii=False, indent=1) + "\n", encoding="utf8")

    renders = sorted(p.relative_to(package).as_posix() for p in (package / "renders").rglob("*.png"))
    receipt = dict(ticket=TICKET, order=TICKET + ".1", author="Claude", installed=False, clientVerified=False,
                   installedNote="Nothing was installed, imported into Unreal, cooked or run. The baseline .blend was read only and never saved. Every measurement is offline.",
                   supersedes=dict(ticket="ZG-K01-HAB-H22-SEAT-FRAME", package=FIRST, sha256SumsSHA256=digest(first / "SHA256SUMS.txt"), librarySHA256=first_check["librarySHA256"],
                                   note="complete replacement; the first package is left as it was"),
                   library=changes["library"], librarySHA256=changes["librarySHA256"], collection=changes["collection"], frame=changes["frame"],
                   baseline=changes["baseline"], dependsOn=changes["dependsOn"], deleteOldObjects=[d["object"] for d in changes["delete"]],
                   appendNewObjects=changes["append"], triangles=changes["triangles"], assembly=changes["assembly"],
                   objects={k: dict(vertices=v["vertices"], triangles=v["triangles"], closed=v["closed"], materials=v["materials"], uvLayers=v["uvLayers"]) for k, v in check["integrity"].items()},
                   keptFaceCheck=kept["objects"], panSolid=solid, lockingLinkEyes=eyes, reliefSlots=slots,
                   overlaps=dict(method=check["method"], before=check["before"]["total"], firstDelivery=first_check["after"]["total"], after=check["after"]["total"],
                                 stillCrossing=still, unexpected=check["after"]["unexpected"]),
                   loadWalk=dict(steps=walk["steps"], blend=walk["blend"], mostCrossingTrianglesAtAnyStep=max(r[2] for r in walk["crossingByStep"]), cushionBackAtRestCm=walk["cushionBackAtRestCm"]),
                   cushionSupport=support, clearancesCm=check["clearancesCm"], foldMotion=check["foldMotion"],
                   checks=dict(result="FRAME CHECK PASSED; KEPT CHECK PASSED", logs=["logs/check.log", "logs/kept.log"], fails=check["fails"]),
                   renders=renders, knownGaps="source/known-gaps.json", unresolved=[g["what"] for g in gaps["unresolved"]])
    (package / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=1) + "\n", encoding="utf8")

    obj_rows = "\n".join(f"| {r['object'].replace(' | ', ' · ')} | {r['triangles']} | {r['finish']} / {r['uvLayer']} | {r['zone']} | {str(r.get('replaces', '')).replace(' | ', ' · ')} |" for r in changes["changes"])
    still_rows = "\n".join(f"| {k.replace(' | ', ' · ')} | {v['crossing']} | {v['cutLengthCm']} | {v['reason']} |" for k, v in still.items())
    eye_rows = "\n".join(f"| {k.replace(' | ', ' · ')} | {v['crossingTriangles']} | {v['touching']} / {v['coplanar']} | {v['verticesInsideThePan']} | {v['gapAtRestCm']} | {v['endFarthestFromPinCm']} / {v['slotRadiusCm']} | {v['radialAllowanceCm']} | {v['plateLeftAboveRoofCm']} |" for k, v in eyes.items())
    c, s0 = check["clearancesCm"], slots["slots"][0]
    b, f, a = check["before"]["total"], first_check["after"]["total"], check["after"]["total"]
    readme = f"""# {TICKET} · 红隼生活舱折椅底盘和支架，返修二（完整替代件）

状态：**未安装**（`installed=false`）。没有导入 Unreal、没有烹制、没有运行游戏，也没有在客户端里看过。
本包完整替代 `{FIRST}`（上一包原样保留，未覆盖）。库名、对象名、材质、UV 层和替换协议与上一包相同。
基线 `{changes['baseline']['model']}`（sha256 `{changes['baseline']['modelSHA256']}`）只读，未保存。
依赖 `ZG-K01-HAB-H22-SEAT-LOAD`（回执 sha256 `{changes['dependsOn']['receiptSHA256']}`）；本库不含也不改坐垫和边条。

## 这一轮改了什么

只改了 `H22 | Folding seat | seat pan` 一个对象；其余 12 个对象的生成代码没有动。

1. **锁杆眼让位槽（本单要求）。** 锁杆是直径 1.65 cm 的圆杆，夹在两片耳座之间（内侧面 X 208.5 和 210.3），销轴在（Y {slots['pin']['yz'][0]}，Z {slots['pin']['yz'][1]}），杆端离销轴最远 1.59 cm，静止时顶到 Z 45.61，高出盘底 0.61 cm。
   现在承盘底面在两处各有一条向内成形的槽：截面是以销轴为圆心、半径 {s0['roofZ'] - slots['pin']['yz'][1]:.2f} cm 的拱，槽顶 Z {s0['roofZ']}，槽口 Y {s0['mouthY'][0]}–{s0['mouthY'][1]}，槽宽等于两片耳座的间距。
   杆端绕销轴转到任何角度都留 0.21 cm；槽顶以上板厚 {s0['plateLeftAboveRoofCm']} cm。槽口两个 Y 向边有 {slots['mouthChamferCm']} cm 倒角。
   做法：底面写成通道带、靠桌带和两条桥线之间的三块桥面，槽的拱面和侧壁逐环写出（`frame_build.py` 的 `slotted_pan`）；没有用布尔，没有贴遮片。
2. **改正上一包我自己的两个错。**
   - 上一包把承盘通道一侧的两个角也切了让位口（README 写的是只切靠桌一侧）。现在通道侧两个角恢复为实测轮廓。
   - 上一包承盘在让位口处自交（轮廓上一条 0.31 cm 的短边在底面内缩后翻转；上一包没有测自交）。现在自交三角 0；代价是每个让位口处轮廓比一个实测角点内收 0.08 cm。

## 交付

`{changes['library']}`（sha256 `{changes['librarySHA256']}`），集合 `{changes['collection']}`，13 个对象，无形态键。新增 {changes['triangles']['added']} 三角，删除 {changes['triangles']['deleted']}。

| 对象 | 三角 | 饰面 / UV 层 | zone | 替换 |
|---|---|---|---|---|
{obj_rows}

删除三个基线对象：`H23 | Table retained | mat_0233`、`H23 | Table retained | mat_0002`、`H14 | Dining | seat rim`。前两个是整张桌子的合并网格，只取出折椅的 11 个壳，其余面原样保留。
逐面核对（`kept.json`：`KEPT CHECK PASSED`）：mat_0233 保留 {kept['objects']['H22 | Table retained | mat_0233']['keptFaces']} 面、mat_0002 保留 {kept['objects']['H22 | Table retained | mat_0002']['keptFaces']} 面，位置、UV、平滑标记和材质槽与基线一致。

**固定连接（不是活动件）：** {"；".join(changes['assembly']['fixedJoints'])}。

## 复验（`check.json`，`logs/check.log`：`FRAME CHECK PASSED`）

每一对对象只计一次；“穿过”指一个三角穿过另一个，接触和共面另计。

活动锁杆眼对承盘：

| 锁杆 | 穿过三角 | 接触 / 共面 | 杆顶点在板内 | 静止间隙 cm | 杆端扫掠半径 / 槽半径 cm | 径向余量 cm | 槽顶余厚 cm |
|---|---|---|---|---|---|---|---|
{eye_rows}

静止间隙 0.075 cm 是杆到槽侧壁，也就是基线里杆到耳座的间隙。

承盘本身：闭合 {solid['closed']}，体积 {solid['signedVolumeCm3']} cm³（为正），朝向一致 {solid['consistentlyOriented']}，翻面 {solid['flippedFaces']}，自交三角 {solid['selfCrossingTriangles']}，底面和槽上方最薄处 {solid['thinnestPlateOverUndersideCm']} cm（在槽顶）。

- 总成与周围的穿插：基线 {b['pairsOfObjects']} 对 / {b['crossingTriangles']} 三角对；上一包 {f['pairsOfObjects']} 对 / {f['crossingTriangles']}；本包 {a['pairsOfObjects']} 对 / {a['crossingTriangles']}，交线 {a['cutLengthCm']} cm。意外穿插 0。
- 坐垫 0→1 共 21 步加回弹 21 步：与坐垫、边条每一步穿过 0；回到原位偏差 {walk['cushionBackAtRestCm']} cm。
- 上一包的间隙全部不变（cm）：长杆到承盘 {c['link bar, long, aft / seat pan']}，短杆到承盘 {c['link bar, short, aft / seat pan']}，长杆到通道侧座圈 {c['link bar, long, aft / seat rim, aisle side']}，短杆到靠桌侧座圈 {c['link bar, short, aft / seat rim, table side']}，销轴件到承盘 {c['pivot hardware, aft / seat pan']}，短杆到边条 {c['link bar, short, aft / H22 | Folding seat | edge strip (rest)']}。
- **折叠动作：未验。** 仓库里没有这把折椅的轴、角度或轨迹数据，我没有编轨迹。槽对杆端绕销轴的任意转角都留有余量；杆身、耳座和其余部分只在静止位置测过。

仍然穿过的 {a['pairsOfObjects']} 对，全部与基线相同：

| 一对 | 三角对 | 交线 cm | 性质 |
|---|---|---|---|
{still_rows}

## 复核过、没有改的

- **连杆到桌端的接头。** 船头侧连杆改成镜像后，桌端两侧对称：吊板（保留网格 mat_0233，厚 1.8 cm）夹在两根杆之间，嵌进长杆侧面 0.23 cm、短杆侧面 0.16 cm，是贴合面内的重叠，没有缝也没有脱节；销轴鼓（mat_0002）穿过两根杆，属于销轴配合。把吊板削薄需要切桌面网格并新增对象，本单不允许，所以没动。
- 连杆上端仍在只读底座 `part_00181` 的包围范围内。
- 铰链页和腿座嵌入盘底，按固定连接保留。

## 没解决的

- 槽的两个 X 向槽口没有倒角，侧向余量只有 0.075 cm：槽宽被两片耳座限定，耳座不在本单范围。
- 让位口上方坐垫 {support['H22 | Folding seat | seat cushion']['overTheCornerReliefs']} 个、边条 {support['H22 | Folding seat | edge strip']['overTheCornerReliefs']} 个底面顶点悬空，与上一包相同。
- 座圈和承盘之间从底下看有一条细暗缝（间隙 0.06–0.13 cm）。
- 新件 UV 是盒式投影，没有对齐原厂布局。
- 其余逐条写在 `source/known-gaps.json`。

## 预览和重建

`renders/clay-000/underside-lock-slot.png`（底部锁杆槽近景）、`underside-link-corner.png`（底部连杆角）、`aisle-standing.png`（通道站姿视距）。作者离线灰模，作者灯光，不是客户端画面。机位在 `cameras.json`。

重建：`source/frame_build.py`（打开基线，只读）→ `frame_check.py`（打开本库）→ `frame_kept.py`（打开基线）→ `frame_photo.py` → `frame_receipt.py`。Blender 步骤用 `source/go.ps1` 在后台按项目预算运行。需要同级 `candidate-h22-seat-load` 的 `context/`、`loads/` 和库，以及同级 `{FIRST}` 的 `check.json`（只用于对比数字）。
"""
    (package / "README.md").write_text(readme, encoding="utf8")
    files = sorted(p for p in package.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")
    (package / "SHA256SUMS.txt").write_text("".join(f"{digest(p)}  {p.relative_to(package).as_posix()}\n" for p in files), encoding="utf8")
    print("RECEIPT", len(files), "files;", len(still), "pairs still crossing")


if __name__ == "__main__":
    main()