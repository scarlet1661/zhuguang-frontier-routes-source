"""Writes README.md, source/known-gaps.json, receipt.json and SHA256SUMS.txt from check.json and the change list.

python seat_receipt.py <package dir>      (system Python; run last, after the check and the previews)
"""
import hashlib
import json
from pathlib import Path
import sys

TICKET = "ZG-K01-HAB-H22-SEAT-LOAD"
BAR = "H23 | Table retained | mat_0233 [table link bar X 250.87-251.63]"


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    package = Path(sys.argv[1]).resolve()
    check = json.loads((package / "check.json").read_text(encoding="utf8"))
    changes = json.loads((package / "changes-h22-seat.json").read_text(encoding="utf8"))
    library = package / changes["library"]
    if check["fails"] or digest(library) != check["librarySHA256"] or check["librarySHA256"] != changes["librarySHA256"]:
        raise SystemExit("check.json does not describe this library, or it failed")
    rows = []
    for item in check["oldOverlaps"]:
        before, steps = item["before"], item.get("allSteps") or item["now"]["allSteps"]
        rows.append(dict(oldPair=item["pair"], nowPair=item["nowPair"], beforePairs=before["pairs"], beforeCrossing=before["crossing"],
                         beforeTouching=before["touching"], beforeCutCm=before["cutLengthCm"],
                         nowCrossingAllSteps=steps["crossing"], nowCutCmAllSteps=steps["cutLengthCm"]))
    left = [r for r in rows if r["nowCrossingAllSteps"]]
    gaps = dict(ticket=TICKET, unresolved=[
        dict(what="fixed link bar through the seat corner", source=BAR, editable=False,
             detail="One of the four table link bars rises 0.75 cm above the pan top (Z 47.00 to 47.75) at X 250.87-251.63, Y 188.96-191.08. "
                    "It crossed the old cushion and old welt in the baseline and still crosses the new cushion and edge strip. "
                    "The bar has no vertex inside either new part and does not show in the author corner view; it is buried under the seat corner. "
                    "Clearing it needs the bar shortened or the bar moved, which is a neighbour this order may not edit.",
             now=left),
        dict(what="neighbour-to-neighbour overlaps", editable=False,
             detail="Measured in the baseline between objects this order may not edit (seat rim, pan plate, piping, link bars); listed in check.json unchangedNeighbours. They remain."),
        dict(what="not seen in a client", detail="No import, cook or run. Twill direction, weave scale and how the load pose reads under client light are unverified."),
        dict(what="load pose is authored, not simulated", detail="The loaded positions come from the load model in changes-h22-seat.json (sit bones, thighs, front edge, side bulge), fitted to the measured clearance. No cloth or soft-body solver was run."),
        dict(what="one load case", detail="Centred sitter only. No off-centre, one-sided or kneeling case."),
        dict(what="author previews", detail="Flat author colours and author lights, 1280x720, 32 samples. They show form and contact only.")])
    (package / "source/known-gaps.json").write_text(json.dumps(gaps, ensure_ascii=False, indent=1) + "\n", encoding="utf8")

    load, per = check["load"], check["integrity"]["perObject"]
    renders = sorted(str(p.relative_to(package)).replace("\\", "/") for p in (package / "renders").rglob("*.png"))
    receipt = dict(ticket=TICKET, order=TICKET + ".1", author="Claude", installed=False, clientVerified=False,
                   installedNote="Nothing was installed, imported into Unreal, cooked or run. The baseline .blend was read only and never saved. Every measurement is offline.",
                   library=changes["library"], librarySHA256=changes["librarySHA256"], collection=changes["collection"], frame=changes["frame"],
                   baseline=changes["baseline"], deleteOldObjects=[d["object"] for d in changes["delete"]], appendNewObjects=changes["append"],
                   keepUntouched=changes["keep"], triangles=check["triangles"],
                   objects={k: dict(vertices=v["vertices"], triangles=v["triangles"], movedByLoad=v["movedByLoad"]) for k, v in per.items()},
                   load=dict(files=changes["load"]["files"], arrays=changes["load"]["arrays"], blend=changes["load"]["blend"], shapeKeysInLibrary=check["integrity"]["shapeKeys"],
                             deepestSinkCm=load["deepestSinkCm"], frontEdgeSinkCm=load["frontEdgeSinkCm"], largestSideBulgeCm=load["largestSideBulgeCm"],
                             cushionLeftOverThePanCm=load["cushionLeftOverThePanCm"], volumeCm3=load["volumeCm3"]),
                   loadWalk=dict(steps=check["loadWalk"]["steps"], blend=check["loadWalk"]["blend"]),
                   oldOverlaps=rows, bearing=check["bearing"], proportions=check["proportions"],
                   checks=dict(result="SEAT CHECK PASSED", log="logs/check.log", fails=check["fails"], testedAgainst=check["testedAgainst"]),
                   resumed="The first run stopped after build and check. On resume the library, load arrays, change list and check were verified against their hashes and reused; previews, sections, README, known gaps, receipt and sums were added.",
                   renders=renders, knownGaps="source/known-gaps.json", unresolved=[g["what"] for g in gaps["unresolved"]])
    (package / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=1) + "\n", encoding="utf8")

    table = "\n".join(f"| {r['oldPair'].replace(' | ', ' · ')} | {r['beforePairs']}（穿插 {r['beforeCrossing']}，接触 {r['beforeTouching']}），交线 {r['beforeCutCm']} cm | "
                      f"穿插 {r['nowCrossingAllSteps']}，交线 {r['nowCutCmAllSteps']} cm |" for r in rows)
    bearing = "\n".join(f"| {c['what']} | {c['rest']} | {c['full']} | {c['limitCm']} |" for c in check["bearing"]["contacts"])
    cushion, strip = per["H22 | Folding seat | seat cushion"], per["H22 | Folding seat | edge strip"]
    readme = f"""# {TICKET} · 红隼生活舱折椅承压坐垫和边条（可接入库）

状态：**未安装**（`installed=false`）。没有导入 Unreal、没有烹制、没有运行游戏，也没有在客户端里看过。
基线 `{changes['baseline']['model']}`（sha256 `{changes['baseline']['modelSHA256']}`）只读，未保存。

## 交付了什么

`{changes['library']}`（sha256 `{changes['librarySHA256']}`），集合 `{changes['collection']}`，两个对象，库内没有形态键：

| 对象 | 顶点 | 三角形 | 饰面 | 替换 |
|---|---|---|---|---|
| H22 · Folding seat · seat cushion | {cushion['vertices']} | {cushion['triangles']} | Satin1033 | `H23 | Table retained | mat_0023`（整件删除，一个闭合壳，无其他内容） |
| H22 · Folding seat · edge strip | {strip['vertices']} | {strip['triangles']} | Twill1036 | `H14 | Dining | upholstery welt`（整件删除，一个闭合环） |

两个旧对象实测都只含要替换的那一件，没有需要逐面保留的无关件。白色滚边、座盘、座圈、铰链、连杆、椅腿、靠背、其他餐桌、帘子、毛巾都没有动。
三角形：新增 {check['triangles']['added']}，删除 {check['triangles']['deleted']}。精确的 delete / append / changes / zone / finish / bounds 在 `changes-h22-seat.json`。

## 承压姿态

`loads/seat-cushion.npz`、`loads/edge-strip.npz`，各含 `position`（静态）和 `loaded`（满压），船体厘米，按库对象的顶点序。
插值 `p(t) = position + (loaded - position) * t`，t 取 0 到 1。边条不随载荷移动（{strip['movedByLoad']} 个顶点移动），坐垫 {cushion['movedByLoad']} 个顶点移动。

- 最深下沉 {load['deepestSinkCm']} cm（坐骨处），前缘下沉 {load['frontEdgeSinkCm']} cm，侧壁最大外鼓 {load['largestSideBulgeCm']} cm。
- 坐骨下方垫厚由 {load['cushionLeftOverThePanCm']['rest']} cm 压到 {load['cushionLeftOverThePanCm']['underTheSitBones']} cm；体积 {load['volumeCm3']['rest']} → {load['volumeCm3']['full']} cm³。
- 姿态是按载荷模型写出来的（臀腿双峰、前缘、侧鼓），不是布料或软体解算结果。

## 原穿插逐项（`check.json`，`logs/check.log`：`SEAT CHECK PASSED`）

实网格走 0→1 共 21 步加回弹 21 步，每步重测。“现在”列是全部 {check['loadWalk']['steps']} 步里的最大值。

| 原来的一对 | 基线 | 现在 |
|---|---|---|
{table}

原因判断（来自 `analysis.json` 的原始三角形）：旧坐垫底面在 Z 46.73，沉进座盘顶面（Z 47.00）0.27 cm，所以和座盘、滚边、包边都是整圈深穿插；旧坐垫自身的 13 对检查归为接触，不是穿插。新坐垫底面落在座盘顶面上，侧壁开了一道槽让白色滚边坐进去，边条立在座盘上贴住坐垫侧壁。

## 贴合

间隙是顶点到对方表面的距离（上界），单位厘米。

| 接触 | 静态 | 满压 | 限值 |
|---|---|---|---|
{bearing}

比例：外轮廓变化 {check['proportions']['outlineChangeCm']} cm，顶面高度变化 {check['proportions']['crownChangeCm']} cm，底面上移 {check['proportions']['undersideChangeCm']} cm。坐高、铰点和坐姿空间不变。

## 没解决的

- **一根固定连杆仍穿过座角。** 四根桌子连杆中的一根（X 250.87–251.63，Y 188.96–191.08）高出座盘顶面 0.75 cm，埋在坐垫右后角下。基线里它就穿过旧坐垫和旧包边；它是不可改的邻件。现在它与新坐垫 20 对、与新边条 36 对三角形相交，交线 5.1 和 6.4 cm。它没有顶点落在新件内部，作者角落特写里看不到它露出。要清掉需要改连杆。
- 邻件之间原有的重叠（座圈、座盘、滚边、连杆之间）没有处理，列在 `check.json` 的 `unchangedNeighbours`。
- 其余限制逐条写在 `source/known-gaps.json`。

## 预览（作者离线渲染，纯色和作者灯光，只看形体和接触）

- `renders/load-sections.png`：四个剖面的受力截面，静态、满压、旧件和邻件叠画，1 格 1 厘米。
- `renders/clay-000`、`renders/clay-100`：灰模，静态和满压，三个机位加连杆角落特写。
- `renders/before-000`、`renders/after-000`：换件前后同机位。机位在 `cameras.json`，各目录有 `frames.json`。

## 怎么重建

`source/seat_context.py`（读基线）→ `seat_analyse.py`（原穿插）→ `seat_build.py`（库和承压数组）→ `seat_check.py` → `seat_section.py`、`seat_section_draw.py`、`seat_photo.py`（预览）→ `seat_receipt.py`。Blender 步骤用 `source/go.ps1` 在后台按项目预算运行，遇到客户端或 Unreal 进程会让行。
"""
    (package / "README.md").write_text(readme, encoding="utf8")
    files = sorted(p for p in package.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")
    (package / "SHA256SUMS.txt").write_text("".join(f"{digest(p)}  {p.relative_to(package).as_posix()}\n" for p in files), encoding="utf8")
    print("RECEIPT", len(files), "files;", len(left), "old pairs still crossing")


if __name__ == "__main__":
    main()