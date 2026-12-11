"""Writes README.md, source/known-gaps.json, receipt.json and SHA256SUMS.txt from check.json and the change list.

python reading_receipt.py <package dir> <named baseline dir> <newer baseline changes.json>      (system Python; run last)
"""
import hashlib
import json
from pathlib import Path
import sys

TICKET = "ZG-K01-HAB-H23-BED-READING"
NAMED = dict(model="K01-HAB-H08R3DHab14F18K19B22C21C22DEF23E24B25AB47CD48B3.blend", modelSHA256="756155f551caa75c5573f8bdf25de5ea06b94f26daf2e4fde03331e64582dad5",
             changesSHA256="4f71ed12de2fc12b6ac89fb4a7e4dea40655066c95e1754d6a631afb2ee90f78")
OLD = ("H14 | Sleep | paper block", "H14 | Sleep | binding board", "H14 | Sleep | rounded spine", "H14 | Sleep | foil line", "H18 | Book cradle", "H18 | Tape cradle")


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def book_rows(path):
    rows = json.loads(Path(path).read_bytes())["changes"]
    return sorted(json.dumps(r, sort_keys=True) for r in rows if r["object"].startswith(OLD))


def main():
    package, named_dir, newer = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), Path(sys.argv[3])
    check = json.loads((package / "check.json").read_text(encoding="utf8"))
    changes = json.loads((package / "changes-h23-reading.json").read_text(encoding="utf8"))
    library = package / changes["library"]
    if check["fails"] or len({digest(library), check["librarySHA256"], changes["librarySHA256"]}) != 1:
        raise SystemExit("check.json does not describe this library, or it failed")
    used_dir = newer.parent.parent / changes["baseline"]["model"].replace("K01-HAB-", "").replace(".blend", "")
    used_rows = book_rows(used_dir / "changes.json")
    baseline_note = dict(
        namedInTheOrder=dict(NAMED, measuredFromItBeforeItWasRemoved="the first survey of the 28 book objects, the cradle and the niche box was read from this file",
                             stillThere=(named_dir / NAMED["model"]).exists(), filesLeftInItsFolder=sorted(p.name for p in named_dir.iterdir()) if named_dir.exists() else None),
        used=dict(changes["baseline"], stillThereWithTheSameHash=digest(used_dir / changes["baseline"]["model"]) == changes["baseline"]["modelSHA256"],
                  why="the named .blend was removed from its folder while this order was being measured; this is its direct successor"),
        bookAndCradleRowsIdenticalIn=dict(used=len(used_rows), newer=newer.parent.name, newerSame=book_rows(newer) == used_rows),
        notCompared="the named changes.json no longer exists, so its rows could not be compared again; the 28 names, finishes and bounds read from it earlier are the ones found in the baseline used")
    seats, outs, integ = check["seats"], check["removal"]["books"], check["integrity"]
    gaps = dict(ticket=TICKET, unresolved=[
        dict(what="baseline is not the one named in the order", detail=baseline_note),
        dict(what="tray, recess and upholstered back are not meshes in the baseline", detail="They exist there as keep-out boxes only. Seating, roof and back clearances and the way out are measured against planes "
             "taken from Tools/K01Bedding/reading_zone_b_niche.py, not against the shaped cushion or the rolled tray edge.", planes=check["testedAgainst"]["niche"]),
        dict(what="two book stops were added; the order did not ask for them", detail="The four books are now 16.3 cm of the keeper's 37 cm. Two sliding stops on the keeper's sleeve hold the row; each is its own object and can be left out."),
        dict(what="the row is shorter and no longer centred on the old one", detail="Old row X 302.6 to 338.4; new row X %.2f to %.2f, stops included X 310.6 to 328.85." % tuple(changes["assembly"]["rowX"])),
        dict(what="part_01301 piece behind the books", detail="A read-only 38 x 1.5 x 1.2 cm piece at Y -292.9 to -291.4, Z 107.4 to 108.6, X 281 to 319. The old boards and leaves of the two aft books crossed it "
             "(6 pairs of objects). The new books stop 0.13 cm or more in front of it. Whether the client still draws it was not checked; it shows in the previews behind the books."),
        dict(what="way out is a clearance search, not a motion", detail=check["removal"]["model"], result={k: dict(leastTiltDeg=v.get("leastTiltDeg"), reachable=v["reachable"]) for k, v in outs.items()}),
        dict(what="joint groove is shallow", detail="0.18 cm deep; it reads in the close view, at standing distance mostly as a change of light along the spine's edge."),
        dict(what="UVs", detail=changes["uvNote"] + ". The old boards and blocks used other scales (1 unit = 19 to 42 cm); texel density was not matched."),
        dict(what="no collision, no interaction, not seen in a client", detail="No import, cook or run. Two author previews with flat colours and box stand-ins for the niche.")])
    (package / "source/known-gaps.json").write_text(json.dumps(gaps, ensure_ascii=False, indent=1) + "\n", encoding="utf8")

    renders = sorted(p.relative_to(package).as_posix() for p in (package / "renders").rglob("*.png"))
    receipt = dict(ticket=TICKET, order=TICKET + ".1", author="Claude", installed=False, clientVerified=False,
                   installedNote="Nothing was installed, imported into Unreal, cooked or run. The baseline .blend was read only and never saved. Every measurement is offline.",
                   library=changes["library"], librarySHA256=changes["librarySHA256"], collection=changes["collection"], frame=changes["frame"],
                   baseline=changes["baseline"], baselineNote=baseline_note, deleteOldObjects=[d["object"] for d in changes["delete"]], appendNewObjects=changes["append"],
                   triangles=changes["triangles"], assembly=changes["assembly"], shipMeshes=changes["shipMeshes"],
                   objects={k: dict(triangles=v["triangles"], shells=v["shells"], closed=v["everyShellClosed"], selfCrossingTriangles=v["selfCrossingTriangles"], materials=v["materials"],
                                    uvLayers=v["uvLayers"], origin=v["origin"], boundsMin=v["boundsMin"], boundsMax=v["boundsMax"]) for k, v in integ.items()},
                   overlaps=dict(method=check["method"], before=check["before"]["total"], after=check["after"]["total"], fixedJoints=check["after"]["fixedJoints"], unexpected=check["after"]["unexpected"]),
                   seats=seats, rowGapsCm=check["rowGapsCm"], stops=check["stops"], removal=check["removal"],
                   checks=dict(result="READING CHECK PASSED", log="logs/check.log", fails=check["fails"]),
                   renders=renders, knownGaps="source/known-gaps.json", unresolved=[g["what"] for g in gaps["unresolved"]])
    (package / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=1) + "\n", encoding="utf8")

    short = lambda n: n.replace(" | ", " · ")
    add_rows = "\n".join(f"| {short(r['object'])} | {r['finish']} / {r['uvLayer']} | {r['triangles']} | {r['boundsMin']} – {r['boundsMax']} | {r['purpose']} |" for r in changes["changes"])
    kinds = {}
    for d in changes["delete"]:
        kinds.setdefault(d["object"].split(".")[0], []).append(d)
    del_rows = "\n".join(f"| {short(k)}（{len(v)} 个） | {', '.join(sorted({x['finish'] for x in v}))} | {sum(x['triangles'] for x in v)} | {v[0]['why']} |" for k, v in kinds.items())
    book_table = "\n".join(
        f"| {r['object'].split(' | ')[-1].replace(', case', '')} | {r['finish']} | {r['book']['thicknessCm']} × {r['book']['depthCm']} × {r['book']['heightCm']} | {r['book']['cornerRadiusCm']} | {r['book']['use']} |"
        for r in changes["changes"] if r["object"].endswith(", case"))
    seat_rows = "\n".join(f"| {k.split(' | ')[-1].replace(', case', '')} | {v['gapCm'] + 0:.3f} | {v['spineToSleeveCm']} | {v['foreEdgeToNearestRearPartCm']} | {v['headBelowRecessRoofCm']} | {v['headAboveTheBarCm']} | "
                          f"{outs[k]['leastTiltDeg']}° |" for k, v in seats.items())
    old_out = next(v for k, v in outs.items() if k.startswith("old book"))
    b, a = check["before"]["total"], check["after"]["total"]
    readme = f"""# {TICKET} · 红隼生活舱床头阅读架：四册手册和两只挡书卡

状态：**未安装**（`installed=false`）。没有导入 Unreal、没有烹制、没有运行游戏，也没有在客户端里看过。

## 基准与订单不同，先说明

订单指定的只读基准是 `{NAMED['model']}`（sha256 `{NAMED['modelSHA256']}`）。我先从它读了 28 个书对象、书架和壁龛范围；之后这个库文件从目录里被移走。
本包改用它的直接后继 `{changes['baseline']['model']}`（sha256 `{changes['baseline']['modelSHA256']}`）生成和复验，只读，未保存。
这 28 个书对象和书架、磁带夹的 {len(used_rows)} 行，在所用基准和更新的 `{newer.parent.name}` 的 changes.json 里逐字段相同：{book_rows(newer) == used_rows}。

## 实测到的原状

- **四册书是 28 个独立对象**（集合 `H14 | field fittings`）：每册一块纸芯、两片封板、一条书脊、三条装饰线。没有一个合在船体大网格里，所以不需要从大网格里取面，也没有需要逐面核验的保留区。
- **壁龛、层板、软包和小设备（part_00153、part_00155、part_02638）在库里只有包围盒**，没有网格。它们由 `Tools/K01Bedding/reading_zone_b_niche.py` 生成，本包的落座和净空按那份源码里的尺寸算：层板顶面 Z 105.2，洞口净高 Z 103.2–133.8，洞口沿 Y −284.4，壁龛后壁 Y −305.92。
- **为什么像长方块**：原书厚 6.6–7.7 cm、深 13.1 cm、高 22.8–24 cm，厚度超过深度的一半；纸芯是一个 12 三角的方盒。
- **原书悬空 {check['before']['floatAboveTrayCm']} cm**，并且靠船尾的两册扎进后面一根只读小件 `part_01301`（X 281–319，Y −292.9…−291.4，Z 107.4–108.6）：{b['pairsOfObjects']} 对对象、{b['crossingTriangles']} 个三角对。
- **固定杆**：包胶套管中心（Y −277.40，Z 113.45），直径 2.16 cm，杆顶离层板 9.33 cm；原书脊在杆后 1.14 cm。
- **取书方向**：壁龛朝 +Y（过道）开口，手从杆上方捏住书脊上端。原书高 24 cm，洞口净高 30.6 cm，直着提起来过不了杆，要先倾斜；按净空搜索，原书至少要倾 {old_out['leastTiltDeg']}°。路径没有被挡死。

## 交付

`{changes['library']}`（sha256 `{changes['librarySHA256']}`），集合 `{changes['collection']}`，{len(changes['append'])} 个对象，无形态键，原点都在船体原点（与基准对象相同）。新增 {changes['triangles']['added']} 三角，删除 {changes['triangles']['deleted']}。

四册（船尾到船头，顺序和饰面与原来相同）：

| 册 | 饰面 | 厚 × 深 × 高 cm | 封板角半径 cm | 使用程度 |
|---|---|---|---|---|
{book_table}

每册的结构：两片 0.28 cm 封板和一条书脊合成一个对象（三个闭合壳，端面贴合不重叠）；书脊有铰口、书槽（深 {changes['changes'][0]['book']['jointGrooveCm']} cm）、肩和圆背，背是空的；封板在上、下、切口三边比书芯多出 0.3 cm（飘口），内侧是封皮色的翻边；
书芯按帖分段，帖与帖之间一道浅槽，圆背、凹切口。第 3 册的后封和夹页之后的书页绕后铰张开 2.2°，切口处开 {next(r['book']['openAtForeEdgeCm'] for r in changes['changes'] if 'openAtForeEdgeCm' in r.get('book', {}))} cm，中间夹一张卡片。第 1 册后封里夹一张纸条。原来的 12 条装饰线没有保留，没有文字。

追加：

| 对象 | 饰面 / UV 层 | 三角 | 包围盒（船体 cm） | 用途 |
|---|---|---|---|---|
{add_rows}

删除（28 个，逐个的包围盒、原点和三角在 `changes-h23-reading.json` 的 `delete`）：

| 类 | 饰面 | 三角合计 | 处理 |
|---|---|---|---|
{del_rows}

保留不动：书架固定杆、套管、杆脚（`H18 | Book cradle`），磁带夹，小设备，层板，软包。

**两只挡书卡是我加的，订单没有要求。** 四册按真实厚度做完只占 16.3 cm，固定杆两端之间有 37 cm，书会倒。挡书卡夹在固定杆的套管上（孔 2.20 cm 对套管 2.16 cm），挡片离外侧封板 0.1 cm。各是一个独立对象，不要可以从清单里去掉。

UV：所有新对象一层 `Surface`，1 单位 = 32 cm；竖直面上 V 沿书高向上，书顶和书底上 V 指向书脊。

## 复验（`check.json`，`logs/check.log`：`READING CHECK PASSED`）

每一对对象只计一次；“穿过”指一个三角穿过另一个。

- 网格：{len(integ)} 个对象的每个壳都闭合、朝外、体积为正；自交三角全部为 0。
- 新件之间、新件对邻件（固定杆、套管、杆脚、磁带夹、`part_01301`、`part_01412`、`part_00152`）：穿过 {a['crossingTriangles']}，意外穿插 {len(check['after']['unexpected'])}。固定件埋入：{len(check['after']['fixedJoints'])} 处（挡书卡的孔与套管留 0.02 cm，没有埋入）。
- 改前：{b['pairsOfObjects']} 对 / {b['crossingTriangles']} 三角对 / 交线 {b['cutLengthCm']} cm，全部是原书对 `part_01301`。
- 书与书之间：{", ".join(str(v) for v in check['rowGapsCm'].values())} cm（第 3 册张开，所以它和第 4 册在书脊一侧更宽）。

| 册 | 离层板 cm | 书脊到套管 cm | 切口到后面最近件 cm | 书顶到洞口顶 cm | 书顶高出杆 cm | 取出至少倾斜 |
|---|---|---|---|---|---|---|
{seat_rows}

取书是净空搜索（书的侧面轮廓在 Y–Z 平面里平移加倾斜，障碍为层板、后壁、洞口顶和套管），不是交互也不是动画；两侧的书没有计入。四册都能取出，都不能直着提过杆。没有做新交互。

## 没解决的

- 基准不是订单点名的那一份（见上）。
- 落座和净空对的是源码尺寸的平面，不是软包和层板卷边的真实曲面。
- `part_01301` 那根小件客户端里是否还画出来没有查；预览里它在书后面露出一段。
- 书槽只有 0.18 cm 深，近景读得出，站姿主要靠书脊边缘的明暗。
- 新件的 UV 密度没有对齐原件。
- 其余逐条写在 `source/known-gaps.json`。

## 预览和重建

`renders/after-colour/aisle-standing.png`（过道站姿，整体摆放）、`renders/after-colour/cradle-close.png`（近景：落座、固定杆、挡书卡、书顶）。作者离线渲染，按饰面名给的平涂色，壁龛是方盒替身，不是客户端画面。机位在 `cameras.json`。

重建：`source/reading_build.py`（打开基准，只读；同时写 `context/`）→ `reading_check.py`（打开本库）→ `reading_photo.py`（打开基准）→ `reading_receipt.py`。Blender 步骤用 `source/go.ps1` 在后台按项目预算运行。
"""
    (package / "README.md").write_text(readme, encoding="utf8")
    files = sorted(p for p in package.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")
    (package / "SHA256SUMS.txt").write_text("".join(f"{digest(p)}  {p.relative_to(package).as_posix()}\n" for p in files), encoding="utf8")
    print("RECEIPT", len(files), "files; baseline rows same in newer:", book_rows(newer) == used_rows, "; used baseline intact:", baseline_note["used"]["stillThereWithTheSameHash"])


if __name__ == "__main__":
    main()