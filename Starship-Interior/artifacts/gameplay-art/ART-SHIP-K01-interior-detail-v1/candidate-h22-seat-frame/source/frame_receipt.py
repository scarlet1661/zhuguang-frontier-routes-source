"""Writes README.md, source/known-gaps.json, receipt.json and SHA256SUMS.txt from check.json, kept.json and the change list.

python frame_receipt.py <package dir>      (system Python; run last)
"""
import hashlib
import json
from pathlib import Path
import sys

TICKET = "ZG-K01-HAB-H22-SEAT-FRAME"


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
    still = check["after"]["stillCrossing"]
    support, walk = check["cushionSupport"], check["loadWalk"]
    gaps = dict(ticket=TICKET, unresolved=[
        dict(what="locking link eyes stand into the pan underside", editable="the pan is this order's; the relief was not cut",
             detail="Each H14 locking link's eye stands 0.61 cm above the pan underside (Z 45.00), as in the baseline. It is a moving joint, so it needs a relief slot. "
                    "Two attempts to cut pockets with Blender's exact boolean gave an open or an empty mesh and were dropped; the slot has to be built into the pan's outline loft.",
             pairs={k: v for k, v in still.items() if "locking link" in k}),
        dict(what="hinge leaves and leg sockets set into the pan underside", detail="Fixed joints, as in the baseline (1.03 and 0.4 cm). They read as recessed fittings; no pocket was cut.",
             pairs={k: v for k, v in still.items() if "fold hinge" in k or ("seat pan" in k and "mat_0233" in k)}),
        dict(what="table ends of the links", editable=False,
             detail="The bars run into the read-only pedestal part_00181 and through the table-end hanger plates and pivot bosses, as in the baseline. The table side was not rebuilt.",
             pairs={k: v for k, v in still.items() if "link bar" in k}),
        dict(what="cushion and strip over the corner reliefs", detail="The pan's two table-side corners are cut back for the links. The seat-load cushion and edge strip, which this order does not edit, overhang them.",
             measured=support),
        dict(what="fold motion not run", detail=check["foldMotion"]["reason"]),
        dict(what="forward link pair moved in X", detail="The forward long bar moved from X 250.87-251.63 to 252.97-253.73 and the short one from 253.04-253.80 to 250.80-251.56 (mirror of the aft pair). Pivot axes (Y, Z) are unchanged."),
        dict(what="shadow line under the rim", detail="The rim's inner faces stand 0.06 to 0.13 cm off the pan bevel; from below this shows as a thin dark line between rim and pan."),
        dict(what="UVs of the new parts", detail=changes["uvNote"] + ". Scale and direction were not matched to the factory layout."),
        dict(what="not seen in a client", detail="No import, cook or run. Two author grey previews only.")])
    (package / "source/known-gaps.json").write_text(json.dumps(gaps, ensure_ascii=False, indent=1) + "\n", encoding="utf8")

    renders = sorted(p.relative_to(package).as_posix() for p in (package / "renders").rglob("*.png"))
    receipt = dict(ticket=TICKET, order=TICKET + ".1", author="Claude", installed=False, clientVerified=False,
                   installedNote="Nothing was installed, imported into Unreal, cooked or run. The baseline .blend was read only and never saved. Every measurement is offline.",
                   library=changes["library"], librarySHA256=changes["librarySHA256"], collection=changes["collection"], frame=changes["frame"],
                   baseline=changes["baseline"], dependsOn=changes["dependsOn"], deleteOldObjects=[d["object"] for d in changes["delete"]],
                   appendNewObjects=changes["append"], triangles=changes["triangles"], assembly=changes["assembly"],
                   objects={k: dict(vertices=v["vertices"], triangles=v["triangles"], closed=v["closed"], materials=v["materials"], uvLayers=v["uvLayers"]) for k, v in check["integrity"].items()},
                   keptFaceCheck=kept["objects"],
                   overlaps=dict(method=check["method"], before=check["before"]["total"], after=check["after"]["total"], stillCrossing=still, unexpected=check["after"]["unexpected"]),
                   loadWalk=dict(steps=walk["steps"], blend=walk["blend"], mostCrossingTrianglesAtAnyStep=max(r[2] for r in walk["crossingByStep"]), cushionBackAtRestCm=walk["cushionBackAtRestCm"]),
                   cushionSupport=support, clearancesCm=check["clearancesCm"], foldMotion=check["foldMotion"],
                   checks=dict(result="FRAME CHECK PASSED; KEPT CHECK PASSED", logs=["logs/check.log", "logs/kept.log"], fails=check["fails"]),
                   renders=renders, knownGaps="source/known-gaps.json", unresolved=[g["what"] for g in gaps["unresolved"]])
    (package / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=1) + "\n", encoding="utf8")

    obj_rows = "\n".join(f"| {r['object'].replace(' | ', ' · ')} | {r['triangles']} | {r['finish']} / {r['uvLayer']} | {r['zone']} | {str(r.get('replaces', '')).replace(' | ', ' · ')} |" for r in changes["changes"])
    still_rows = "\n".join(f"| {k.replace(' | ', ' · ')} | {v['crossing']} | {v['cutLengthCm']} | {v['reason']} |" for k, v in still.items())
    c = check["clearancesCm"]
    b, a = check["before"]["total"], check["after"]["total"]
    readme = f"""# {TICKET} · 红隼生活舱折椅底盘和支架（可接入库）

状态：**未安装**（`installed=false`）。没有导入 Unreal、没有烹制、没有运行游戏，也没有在客户端里看过。
基线 `{changes['baseline']['model']}`（sha256 `{changes['baseline']['modelSHA256']}`）只读，未保存。
依赖上一单 `ZG-K01-HAB-H22-SEAT-LOAD`（回执 sha256 `{changes['dependsOn']['receiptSHA256']}`，状态 complete）；本库不含也不改坐垫和边条。

## 实测到的问题

- **船头侧连杆是平移复制，不是镜像。** 船尾侧长杆在承盘外（X 202.27–203.03），短杆在内；船头侧却是长杆在内（X 250.87–251.63），于是从承盘底穿到顶面以上 0.75 cm，扎进滚边和坐垫角。这是错误穿透。
- **上销轴轴心（Y 191.8，Z 45.2）在承盘厚度中间。** 基线用直径 3.3 cm 的圆鼓和 4.1 × 11.7 × 1.6 cm 的方块表示销轴和支座，同时穿过连杆、承盘和座圈。
- **座圈**内侧嵌进承盘斜边 0.5–0.9 cm，并被四根连杆穿过。
- 固定连接（按基线保留）：腿座嵌入承盘底 0.4 cm，铰链页嵌入 1.03 cm。

## 交付了什么

`{changes['library']}`（sha256 `{changes['librarySHA256']}`），集合 `{changes['collection']}`，13 个对象，无形态键。新增 {changes['triangles']['added']} 三角，删除 {changes['triangles']['deleted']}。

| 对象 | 三角 | 饰面 / UV 层 | zone | 替换 |
|---|---|---|---|---|
{obj_rows}

删除三个基线对象：`H23 | Table retained | mat_0233`、`H23 | Table retained | mat_0002`、`H14 | Dining | seat rim`。前两个是整张桌子的合并网格，只取出折椅的 11 个壳（清单在 `changes-h22-frame.json` 各行的 `cut`），其余面原样保留在两个 `H22 | Table retained` 对象里。
逐面核对（`kept.json`，`logs/kept.log`：`KEPT CHECK PASSED`）：mat_0233 保留 {kept['objects']['H22 | Table retained | mat_0233']['keptFaces']} 面、mat_0002 保留 {kept['objects']['H22 | Table retained | mat_0002']['keptFaces']} 面，位置、UV、平滑标记和材质槽与基线一致；取出的面全部落在列出的壳内。

装配关系：
- **承盘**：截面和外轮廓按实测重做，靠桌一侧的两个角各切出一个让位口（距侧边 2.5 cm 以内、Y 189.6 以外），短杆眼、上销轴和支座耳片不再站在板里。顶面 Z 47.00 不变，仍承托坐垫和边条。
- **座圈**：分成通道侧和靠桌侧两段，在两个连杆角断开；内侧面贴着承盘斜边走，留 0.06–0.13 cm。
- **连杆**：船尾侧两根是基线原顶点，单独成对象；船头侧两根是它们关于 X 228 的镜像。轴线（Y，Z）不变。
- **支座**：底脚铆在承盘底（Z 44.72–45.00，两个铆钉头），立板在两根连杆之间（X 203.55–203.85）同时带两根销轴，耳片伸进让位口托住上销轴。
- **销轴件**：每根轴一个轴帽、一个垫片、一段外露轴身和一个铆头；连杆到立板的 0.52 和 0.59 cm 间隙由垫片和轴身占掉。

## 复验（`check.json`，`logs/check.log`：`FRAME CHECK PASSED`）

每一对对象只计一次；“穿过”指一个三角穿过另一个，接触和共面不计。
- 改前这套总成与周围：{b['pairsOfObjects']} 对对象相互穿过，{b['crossingTriangles']} 个三角对，交线 {b['cutLengthCm']} cm。
- 改后：{a['pairsOfObjects']} 对，{a['crossingTriangles']} 个三角对，交线 {a['cutLengthCm']} cm；新件对坐垫、边条、滚边、座圈为 0，意外穿插 0。
- 坐垫 0→1 共 21 步加回弹 21 步：新底盘与坐垫、边条每一步穿过 0；回到原位偏差 {walk['cushionBackAtRestCm']} cm。
- 间隙（cm，顶点到面，上界）：长杆到承盘 {c['link bar, long, aft / seat pan']}，短杆到承盘 {c['link bar, short, aft / seat pan']}，长杆到通道侧座圈 {c['link bar, long, aft / seat rim, aisle side']}，短杆到靠桌侧座圈 {c['link bar, short, aft / seat rim, table side']}，销轴件到承盘 {c['pivot hardware, aft / seat pan']}；短杆到边条 {c['link bar, short, aft / H22 | Folding seat | edge strip (rest)']}（静态和满压相同），到坐垫 {c['link bar, short, aft / H22 | Folding seat | seat cushion (rest)']}。
- **折叠动作：未验。** 仓库里没有这把折椅的轴、角度或轨迹数据；轴线和杆长未变，摆动本身没有跑。

仍然穿过的 {a['pairsOfObjects']} 对，全部与基线相同：

| 一对 | 三角对 | 交线 cm | 性质 |
|---|---|---|---|
{still_rows}

## 没解决的

- **两根锁杆的眼顶进承盘底 0.61 cm。** 这是活动关节，不是固定连接，需要让位槽。用布尔切沉槽两次都得到有开口或为空的网格，没有采用；要在承盘轮廓放样里直接做。
- **让位口上方的坐垫和边条悬空一小段。** 坐垫底面 {support['H22 | Folding seat | seat cushion']['overTheCornerReliefs']} 个顶点、边条底面 {support['H22 | Folding seat | edge strip']['overTheCornerReliefs']} 个顶点在让位口上方，其余都在承盘上。
- 连杆上端扎进只读底座 `part_00181`，并穿过桌端吊板和销轴，桌子一侧没有重做。
- 其余逐条写在 `source/known-gaps.json`。

## 预览和重建

`renders/clay-000/aisle-standing.png`（通道站姿视距）、`renders/clay-000/underside-link-corner.png`（底部连杆角近景）。作者离线灰模，作者灯光，不是客户端画面。机位在 `cameras.json`。

重建：`source/frame_build.py`（打开基线，只读）→ `frame_check.py`（打开本库）→ `frame_kept.py`（打开基线）→ `frame_photo.py` → `frame_receipt.py`。Blender 步骤用 `source/go.ps1` 在后台按项目预算运行。需要同级 `candidate-h22-seat-load` 的 `context/`、`loads/` 和库。
"""
    (package / "README.md").write_text(readme, encoding="utf8")
    files = sorted(p for p in package.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")
    (package / "SHA256SUMS.txt").write_text("".join(f"{digest(p)}  {p.relative_to(package).as_posix()}\n" for p in files), encoding="utf8")
    print("RECEIPT", len(files), "files;", len(still), "pairs still crossing")


if __name__ == "__main__":
    main()