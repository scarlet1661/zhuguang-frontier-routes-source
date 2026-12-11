"""Writes README.md, source/known-gaps.json, receipt.json and SHA256SUMS.txt from the check files and the change lists.

python under_receipt.py <package dir>      (system Python; run last)
"""
import hashlib
import json
from pathlib import Path
import sys

TICKET = "ZG-K01-HAB-H22-SEAT-UNDERCARRIAGE"


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    package = Path(sys.argv[1]).resolve()
    load = lambda name: json.loads((package / name).read_text(encoding="utf8"))
    check, relieved, kept, changes = load("check.json"), load("check-with-pedestal.json"), load("kept.json"), load("changes-h22-undercarriage.json")
    ped, ped_kept, section, frames = load("optional-pedestal/changes-h22-pedestal.json"), load("optional-pedestal/kept.json"), load("renders/section/section.json"), load("renders/clay/frames.json")
    library, ped_library = package / changes["library"], package / "optional-pedestal" / ped["library"]
    same = {digest(library), check["librarySHA256"], relieved["librarySHA256"], kept["librarySHA256"], changes["librarySHA256"], section["librarySHA256"], frames["librarySHA256"]}
    same_ped = {digest(ped_library), ped["librarySHA256"], ped_kept["librarySHA256"], section["pedestalLibrarySHA256"], frames["pedestalLibrarySHA256"]}
    if check["fails"] or relieved["fails"] or not kept["passed"] or not ped_kept["passed"] or len(same) != 1 or len(same_ped) != 1 or digest(ped_library) not in relieved["pedestal"]:
        raise SystemExit("a check failed, or the check files do not describe these two libraries")
    b, a, r = check["before"]["total"], check["after"], relieved["after"]
    still, holes, contact, links, walk, clear = a["stillCrossing"], check["holesAndPins"], check["contact"], check["lockingLinks"], check["loadWalk"], check["clearancesCm"]
    fixed = {k: v for k, v in still.items() if v["class"] == "fixed"}
    real = {k: v for k, v in still.items() if v["class"] == "real"}
    was = ped["partialReplacement"]["was"]
    sec = section["states"]
    gaps = dict(ticket=TICKET, unresolved=[
        dict(what="pedestal part_00181", detail="Without the optional library the bars, lugs and pins still stand in the pedestal's shoulder (class 'real' below), as their predecessors did: the pivot axes are locked "
             "and lie inside it. The optional library removes all of it. In the baseline .blend part_00181 carries ship_client_state = 'replaced'; which mesh the client draws for it was not "
             "checked here, so the main developer has to confirm that before using the optional library.", pairs=real, withOptionalPedestal=r["real"]),
        dict(what="fixed joints that still cross", fixedJoint=True, detail="As in the baseline: the leg's top inside its socket block, the fold barrel, its hinge leaf, and the two solid swage discs on each tube. "
             "Those objects are not edited here; the faces involved are inside the joints.", pairs=fixed),
        dict(what="locking link pin", detail="The link is read only and its lower end is a solid rod end, not an eye. The new pin is two stubs that end at the fork's slot faces, 0.075 cm from the rod; "
             "nothing passes through the rod. From outside it reads as one pin with a low head on each side."),
        dict(what="fold motion not run", detail=check["foldMotion"]["reason"]),
        dict(what="pedestal slot edges", detail="The two slots of the optional pedestal have plain edges, no chamfer and no liner; the part has no UVs and none were added."),
        dict(what="UVs of the new parts", detail=changes["uvNote"] + ". Scale and direction were not matched to the factory layout."),
        dict(what="shading", detail="New parts are smooth shaded with edges over 35 degrees marked sharp. Whether the import keeps sharp edges was not checked."),
        dict(what="not seen in a client", detail="No import, cook or run. Author grey previews and an offline section only.")])
    (package / "source/known-gaps.json").write_text(json.dumps(gaps, ensure_ascii=False, indent=1) + "\n", encoding="utf8")

    renders = sorted(p.relative_to(package).as_posix() for p in (package / "renders").rglob("*.png"))
    receipt = dict(ticket=TICKET, author="Claude", installed=False, clientVerified=False,
                   installedNote="Nothing was installed, imported into Unreal, cooked or run. The baseline .blend was read only and never saved. Every measurement is offline.",
                   library=changes["library"], librarySHA256=changes["librarySHA256"], collection=changes["collection"], frame=changes["frame"], baseline=changes["baseline"],
                   dependsOn=changes["dependsOn"], deleteOldObjects=[d["object"] for d in changes["delete"]], appendNewObjects=changes["append"], triangles=changes["triangles"],
                   mustGoInTogether=dict(objects=changes["append"], deletes=[d["object"] for d in changes["delete"]],
                                         why="the two factory meshes mat_0233 and mat_0002 each hold table-end and leg shells of the stool, so the table end and the legs cannot be swapped separately"),
                   independent=dict(optionalPedestal=dict(library="optional-pedestal/" + ped["library"], librarySHA256=ped["librarySHA256"], changes="optional-pedestal/changes-h22-pedestal.json",
                                                          retire=ped["retire"], append=ped["append"], triangles=ped["triangles"], keptCheck=ped_kept,
                                                          note="can be used with or without the main library, or left out; the baseline bars and bosses also fit its slots")),
                   objects={k: dict(vertices=v["vertices"], triangles=v["triangles"], closed=v["closed"], selfCrossingTriangles=v["selfCrossingTriangles"], materials=v["materials"], uvLayers=v["uvLayers"])
                            for k, v in check["integrity"].items()},
                   keptFaceCheck=kept["objects"], holesAndPins=holes, contact=contact, lockingLinks=links,
                   overlaps=dict(method=check["method"], before=b, after=a["total"], afterFixedJoints=a["fixed"], afterReal=a["real"], withOptionalPedestal=dict(total=r["total"], fixed=r["fixed"], real=r["real"]),
                                 stillCrossing=still, unexpected=a["unexpected"]),
                   loadWalk=dict(steps=walk["steps"], blend=walk["blend"], mostCrossingTrianglesAtAnyStep=max(x[2] for x in walk["crossingByStep"])),
                   clearancesCm=clear, clearancesWithOptionalPedestalCm={k: v for k, v in relieved["clearancesCm"].items() if "pedestal" in k}, envelope=check["envelope"],
                   section=dict(image="renders/section/table-joint-section.png", states=sec), foldMotion=check["foldMotion"],
                   checks=dict(result="UNDER CHECK PASSED (with and without the optional pedestal); KEPT CHECK PASSED; PEDESTAL PASSED",
                               logs=["logs/check.log", "logs/check-with-pedestal.log", "logs/kept.log", "logs/pedestal.log"], fails=check["fails"]),
                   renders=renders, knownGaps="source/known-gaps.json", unresolved=[g["what"] for g in gaps["unresolved"]])
    (package / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=1) + "\n", encoding="utf8")

    tidy = lambda s: str(s).replace(" | ", " · ")
    obj_rows = "\n".join(f"| {tidy(x['object'])} | {x['triangles']} | {x['finish']} / {x['uvLayer']} | {x['zone']} | {tidy(x.get('replaces', ''))} |" for x in changes["changes"])
    del_rows = "\n".join(f"| {tidy(x['object'])} | {x['triangles']} | {'、'.join(tidy(n).replace('H22 · Seat undercarriage · ', '').replace('H22 · Undercarriage retained · ', '保留 ') for n in x['replacedBy'])} |" for x in changes["delete"])
    still_rows = "\n".join(f"| {tidy(k).replace('H22 · Seat undercarriage · ', '')} | {'固定安装' if v['class'] == 'fixed' else '真实穿插'} | {v['crossing']} | {v['cutLengthCm']} | "
                           f"{str(v.get('deepestCm', '')) if v['class'] == 'real' else ''} | {v['reason']} |" for k, v in still.items())
    hole_rows = "\n".join(f"| {k} | {v['holeRadiusCm'] * 2:.2f} | {v['shankRadiusCm'] * 2:.2f} | {v['radialClearanceCm']} | {v['crossingTriangles']} |" for k, v in holes.items() if "aft" in k)
    k01 = kept["objects"]
    la, lf = links["H14 | Dining | locking link"], contact["foot, aft"]
    asm = changes["assembly"]
    collar = next(x for x in changes["changes"] if "leg hardware, aft" in x["object"])["collars"]
    ped_clear = {k: v for k, v in relieved["clearancesCm"].items() if "pedestal" in k}
    readme = f"""# {TICKET} · 红隼生活舱折椅第二段：桌端吊耳、连杆和落地腿

状态：**未安装**（`installed=false`）。没有导入 Unreal、没有烹制、没有运行游戏，也没有在客户端里看过。所有数字都是离线量的。
基线 `{changes['baseline']['model']}`（sha256 `{changes['baseline']['modelSHA256']}`）和同级 `changes.json` 只读，未保存。
基线里已含 seat-load 和 frame-r2；坐垫、包边、座盘、座端让位槽、座端支架和销轴件不在本库里，也没有动。每个铰轴位置不变。

## 先回答工单的核实项：桌下两端的大方块是谁

是 `H22 | Table retained | mat_0233` 里的壳，不是独立对象。每端四个壳：方块（284 三角）、吊板（12 三角，厚 1.8 cm）、两个垫圈（各 28 三角）。
方块下面的浅色垫块和两只直径 3.3 cm、长 3.6 cm 的销轴鼓在 `H22 | Table retained | mat_0002` 里。socket 图里向外突出的银色短圆柱是 `H14 | Dining | link transverse`。
桌板底面是 `H23 | Table retained | mat_0020` 的平面，Z {asm['tableUndersideZ']}。

## 交付

`{changes['library']}`（sha256 `{changes['librarySHA256']}`），集合 `{changes['collection']}`，{len(changes['append'])} 个对象，无形态键。新增 {changes['triangles']['added']} 三角，删除 {changes['triangles']['deleted']}。

| 对象 | 三角 | 饰面 / UV 层 | zone | 替换 |
|---|---|---|---|---|
{obj_rows}

删除 {len(changes['delete'])} 个基线对象（对象级清单、原三角数、包围盒在 `changes-h22-undercarriage.json` 的 `delete`）：

| 删除 | 原三角 | 由谁接替 |
|---|---|---|
{del_rows}

两个合并网格只取出折椅的壳，其余面原样保留，逐面核对通过（`kept.json`：`KEPT CHECK PASSED`）：
mat_0233 保留 {k01['H22 | Undercarriage retained | mat_0233']['keptFaces']} 面（取出 {k01['H22 | Undercarriage retained | mat_0233']['removedFaces']} 面），mat_0000 保留 {k01['H22 | Undercarriage retained | mat_0000']['keptFaces']} 面（取出 {k01['H22 | Undercarriage retained | mat_0000']['removedFaces']} 面），位置、UV、平滑标记和材质槽与基线一致。
`H22 | Table retained | mat_0002` 的 9 个壳全部属于折椅，整个对象删除。

## 哪些能独立接入，哪些必须成组

- **必须成组：本库的 {len(changes['append'])} 个对象和上表 {len(changes['delete'])} 个删除，一次替换。** 原因是 mat_0233 和 mat_0002 两个合并网格各自同时装着桌端的壳和落地腿的壳，拆成“只换桌端”或“只换腿”会留下半个旧网格。`changes` 里每行的 `group` 标了它属于桌端、腿还是保留网格，仅供查看，不代表可以分开装。
- **可以独立：`optional-pedestal/`（可选桌柱让位）。** 可以和本库一起用、单独用，或者不用。基线的旧连杆和旧销轴鼓也落在它的两条槽内。详见下面“桌柱”一节。

## 做了什么

**一、桌端（每端）。** 方块、吊板、垫圈、垫块和销轴鼓换成：
- 一对背靠背的折弯吊耳，腹板各厚 {asm['webX']['outer'][1] - asm['webX']['outer'][0]:.2f} cm，夹在两根连杆之间；两个轴位是半径 1.6 cm 的圆肩，孔是真孔（直径 {asm['holeCm']:.2f} cm）；内弯半径 0.35 cm；翻边贴在桌板底面，每片两颗螺钉头；两片腹板共开一条减重长孔。
- 每个轴一根车制销：连杆外侧是 0.25 cm 高的低头，杆部直径 {asm['shankCm']:.2f} cm 穿过连杆和两片腹板，连杆和腹板之间有 0.20 cm 的定距环，远端是收口头。
- 四根连杆沿用基线轮廓和厚度（0.76 cm），桌端轴位开真孔，棱边倒 0.06 cm。座端与 frame-r2 相同。

**二、落地腿（每条）。**
- 腿管改成 32 边，半径和两端不变（1.64 / 1.48 / 1.72 cm，Z 3.12–44.70）；下部缩径处加一道滚压凸环。
- 锁杆销位做成与腿管同宽的叉口（X {asm['knuckle']['x'][0]}–{asm['knuckle']['x'][1]}，槽宽 {asm['slotX'][1] - asm['slotX'][0]:.2f} cm），锁杆端头落在槽里；外突的银色短圆柱换成两侧各一个 0.16 cm 高的低头销帽。
- 两根横撑与腿相交处各一只带真孔的八角卡箍（对边 {collar['acrossCm']} cm，腿管直径 2.96 cm），两侧各一个低头。上横撑端头加一道凸环；踏脚横撑端头由直径 3.28 缩口到 2.10 cm 再进卡箍。旧横撑是从一条腿的轴线直通到另一条腿的轴线。
- 脚：原来是垫子里套一个杯，现在是一只整体防滑脚套，底面在甲板上（Z {lf['soleZ']}），裙边直径 5.96 cm（旧垫 6.64），腿端落在脚套的盲孔底。

没有加装饰件。腿、脚和五金全部在被替换件的包围盒以内：`check.json` 的 `envelope`，旧 {check['envelope']['legsRemoved']}，新 {check['envelope']['legsNew']}。

## 复核（`check.json`，`logs/check.log`：`UNDER CHECK PASSED`）

每一对对象只计一次；“穿过”指一个三角穿过另一个，接触和共面另计。

孔和轴（船尾侧；船头侧为镜像，数值相同）：

| 孔 / 轴 | 孔径 cm | 杆径 cm | 径向间隙 cm | 销穿过实面的三角 |
|---|---|---|---|---|
{hole_rows}

- **吊板切入连杆 0.16 / 0.23 cm：已消除。** 长杆到吊耳 {clear['link bar, long, aft / table hanger, aft']} cm、短杆到吊耳 {clear['link bar, short, aft / table hanger, aft']} cm，中间是定距环；两根杆之间 {clear['link bar, long, aft / link bar, short, aft']} cm。
- **销轴穿实面：已消除。** 上表每一处销与被穿件的穿过三角为 0，销的顶点没有一个在被穿件内部。
- **与桌面接触：** 翻边顶面 Z {contact['table hanger, aft']['flangeTopZ']}，{contact['table hanger, aft']['flangeTopVertices']} 个顶点全部在桌板底面之下，间隙 {contact['table hanger, aft']['gapToTableUndersideCm']} cm。
- **与地面接触：** 脚底 Z {lf['soleZ']}，{lf['soleVertices']} 个顶点全部落在甲板上，间隙 {lf['gapToDeckCm']} cm。触地高度：旧件最低 {contact['touchdownHeight']['oldLowestZ']}，新件最低 {contact['touchdownHeight']['newLowestZ']}。
- **锁杆（活动件）对腿：** 穿过 {la['crossingTheLeg']}，接触 {la['touchingOrCoplanarWithLeg']}，间隙 {la['gapToLegCm']} cm（即杆到槽壁，两侧各 {la['sideAllowanceCm'][0]}）；杆端绕销转动的扫掠半径 {la['eyeSweepRadiusCm']} cm，叉口背壁在 {la['knuckleWallAtCm']} cm、底桥在 {la['knuckleBridgeAtCm']} cm。
- **42 步受压：** 坐垫 0→1 共 21 步加回弹 21 步，新件与坐垫、边条每一步穿过 {max(x[2] for x in walk['crossingByStep'])}。连杆到边条最近 {clear['link bar, short, aft / H22 | Folding seat | edge strip (rest)']} cm，与 frame-r2 相同。
- **折叠动作：未验。** 仓库里没有这把折椅的轴、角度或轨迹，我没有编轨迹。

穿插合计：基线里被替换的部分 {b['pairsOfObjects']} 对 / {b['crossingTriangles']} 三角对 / 交线 {b['cutLengthCm']} cm；本包 {a['total']['pairsOfObjects']} 对 / {a['total']['crossingTriangles']} / {a['total']['cutLengthCm']} cm，
其中固定安装 {a['fixed']['pairsOfObjects']} 对，真实穿插 {a['real']['pairsOfObjects']} 对（全部是与桌柱）。加上可选桌柱后真实穿插 {r['real']['pairsOfObjects']} 对。未列入清单的穿插 0。

剩余交线逐对：

| 一对 | 性质 | 三角对 | 交线 cm | 最深 cm | 说明 |
|---|---|---|---|---|---|
{still_rows}

接触（不算穿插）的各对在 `check.json` 的 `after.contacts`：脚与甲板、脚与腿端、卡箍与腿和横撑、销头与连杆、销与吊耳、翻边与桌板、横撑端与套管和挡盘。

## 桌柱 part_00181：真实限制和可选包

铰轴位置锁定，而两个桌端轴本来就落在桌柱肩部里面（船头侧最深 {max(v.get('deepestCm', 0) for v in real.values())} cm）。只改我这边的件消不掉这处穿插，所以主库交付后它仍然在，性质是真实穿插，和基线一样。

`optional-pedestal/K01-HAB-H22-pedestal-relief.blend`（sha256 `{ped['librarySHA256']}`）是单独的可选包，对象 `{ped['append'][0]}`：
- 做法：复制 part_00181，在每对连杆下方各减去一条槽（宽 {ped['partialReplacement']['slots']['aft']['x'][1] - ped['partialReplacement']['slots']['aft']['x'][0]:.1f} cm，槽底沿长连杆下缘留 0.8 cm，端壁 Y {ped['partialReplacement']['slots']['aft']['endWallY']}）。没有整体删除或重做桌柱。
- 部分替换说明：原件 {was['polygons']} 个多边形，{ped_kept['identicalPolygons']} 个原样保留；被槽切到的 {ped_kept['baselinePolygonsCut']} 个换成 {ped_kept['newPolygonsInAPlaneOfACutBaselinePolygon']} 个仍在原平面内的面，加 {ped_kept['newPolygonsOnASlotWall']} 个槽壁面；槽以外没有任何面变化（`optional-pedestal/kept.json`）。原点、包围盒、材质槽（{was['materialSlots'][0]}）不变，闭合，体积少 {ped_kept['volumeCm3']['removed']} cm³。三角 {was['triangles']} → {ped['triangles']['added']}。原件没有 UV，没有新增。
- 接入方式：停用 part_00181 并追加该对象；或者不用这个库，part_00181 保持原样。
- 用上以后：连杆、吊耳、销与桌柱的穿过三角全部为 0，最近间隙 {min(ped_clear.values())}–{max(ped_clear.values())} cm（`check-with-pedestal.json`）。
- **需要主开发确认的一点：** 基线 .blend 里 part_00181 带 `ship_client_state = replaced`。客户端实际用哪个网格画桌柱我没有核对；如果客户端画的不是这个网格，这个可选包就不该直接用。碰撞、导航和按 id 或三角数引用 part_00181 的地方也没有查。

## 预览

作者离线灰模（Blender Cycles，CPU，全部表面同一种灰，作者灯光），不是客户端画面。带“客户端机位”的三张沿用 chair50 实拍记录的眼点、朝向和视场角。机位在 `cameras.json`。

- 第一组，桌端吊耳：`renders/clay/eye-before.png` / `eye-after.png` / `eye-relief.png`（客户端 eye 机位），`hanger-close-*.png`（近景）。
- 第二组，腿上的销位和横撑：`socket-before.png` / `socket-after.png`（客户端 socket 机位），`leg-close-*.png`、`foot-close-*.png`（近景）。
- 第三组，通道视距：`aisle-before.png` / `aisle-after.png`（客户端 aisle 机位）。
- 关键截面：`renders/section/table-joint-section.png`，船头侧桌端接头过两个轴的真实横切面，改前、改后、改后加可选桌柱各一张；红色是两件占同一处。
  过长杆轴：改前 {sec['before / long pivot']['areaSharedByTwoCategoriesCm2']} cm²，改后 {sec['after / long pivot']['areaSharedByTwoCategoriesCm2']}，加可选桌柱 {sec['relief / long pivot']['areaSharedByTwoCategoriesCm2']}；过短杆轴：{sec['before / short pivot']['areaSharedByTwoCategoriesCm2']} / {sec['after / short pivot']['areaSharedByTwoCategoriesCm2']} / {sec['relief / short pivot']['areaSharedByTwoCategoriesCm2']}。
  加可选桌柱后过长杆轴剩下的那一小块在图的右缘，是桌柱与旁边一件不属于本单的现有配件，三种状态里都有。每个切面有约 100 行射线没有闭合（经过不封闭的网格），这些行不上色，不影响上面几件。

## 没解决的

- 不用可选桌柱时，连杆上端、吊耳圆肩和销仍在 part_00181 肩部里。
- 腿顶在座下插座块、折叠轴筒和铰链页里，腿管上的四个压环是实心盘：都是基线原有的固定安装，这些对象不在本单范围，没有动。
- 锁杆是只读件，下端是实心杆头而不是带孔的眼；新销是两段短销，止于槽壁，并没有穿过杆头。
- 可选桌柱的槽口是直边，没有倒角和衬套。
- 新件 UV 是盒式投影（1 单位 = 32 cm），没有对齐原厂布局；新件为平滑着色加 35° 以上硬边，导入后是否保留硬边没有验证。
- 折叠动作未验；没有进过客户端。逐条见 `source/known-gaps.json`。

## 重建

`source/under_build.py`（打开基线，只读）→ `under_pedestal.py`（打开基线）→ `under_check.py`（打开本库；再带可选桌柱库跑一次）→ `under_kept.py`（打开基线）→ `under_photo.py`（打开基线）→ `under_section.py`（打开基线）→ `under_section_draw.py` → `under_receipt.py`。
Blender 步骤用 `source/go.ps1` 在后台按项目预算运行。需要同级 `candidate-h22-seat-load` 的 `loads/`、库和回执（只用于 42 步受压）。
"""
    (package / "README.md").write_text(readme, encoding="utf8")
    files = sorted(p for p in package.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")
    (package / "SHA256SUMS.txt").write_text("".join(f"{digest(p)}  {p.relative_to(package).as_posix()}\n" for p in files), encoding="utf8")
    print("RECEIPT", len(files), "files;", len(fixed), "fixed joints,", len(real), "real crossings;", r["real"]["pairsOfObjects"], "with the optional pedestal")


if __name__ == "__main__":
    main()
