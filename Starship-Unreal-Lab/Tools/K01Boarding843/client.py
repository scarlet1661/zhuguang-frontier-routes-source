"""Import two fixed exterior skins, then photograph them on the R7 inspection build."""
from contextlib import ExitStack, contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01RoofTurret842 import client as art

game, exterior, evidence = art.game, art.exterior, art.EVIDENCE
OUT = evidence/HERE.name
PRIOR = evidence/"K01RoofTurret842R7"
BASE = Path(game.read(PRIOR/"selected-assets.json")["directory"])/"mounted"
OBSERVER = evidence/"K01RoofTurret841Scope/observer"
OLD = evidence/"K01RoofTurret841Scope/shipping/after/1080"
LAYER = "zzzzzzzzzzzzzzK01Boarding843_19_P"
BODY, FRAME = "part_02484","SM_K01_ForwardShell829"


@contextmanager
def park_canopy_sources(targets, dest):
    """Keep the known host-only input packages while importing their inspection overlays."""
    parked = {}
    try:
        for target in targets:
            if not target.exists():
                continue
            rel = target.relative_to(game.host)
            digest = game.digest(art.LAB/rel)
            assert game.digest(target) == digest, target
            backup = dest/"host-originals"/rel
            backup.parent.mkdir(parents=True,exist_ok=True)
            if not backup.exists():
                shutil.copy2(target,backup)
            assert game.digest(backup)==digest
            target.unlink()
            parked[target]=(backup,digest)
        yield
    finally:
        for target,(backup,digest) in parked.items():
            shutil.copy2(backup,target)
            assert game.digest(target)==digest


def stage(previous=None, *, flush=None, repair=False, shoulder_joint=False, curved_frame=False, access=False, canopy=False, hull_joints=False):
    case="K01Boarding846" if shoulder_joint else "K01Boarding845" if repair else "K01Boarding844"
    if curved_frame:
        case="K01Boarding847" if curved_frame is True else curved_frame
        assert case in {"K01Boarding847","K01Boarding848","K01Boarding849"}
    if access:
        case="K01Access850"
    arc_case=hull_joints in ("arcs","arc-crowns","arc-finish")
    if hull_joints:
        case={"hard-folds":"K01HardFolds869","fold-lines":"K01FoldLines868"}.get(hull_joints,"K01HullArcs867" if arc_case else "K01HullJoints866")
        if hull_joints=="shoulder-landing":
            case="K01ShoulderLanding870"
        elif hull_joints=="shoulder-heel":
            case="K01ShoulderJoint871"
        elif hull_joints=="shoulder-shell":
            case="K01EngineShell872"
        elif hull_joints=="engine-return":
            case="K01EngineReturn873"
        elif hull_joints=="cowl-blend":
            case="K01CowlBlend874"
        elif hull_joints=="cowl-crease":
            case="K01CowlCrease875"
        elif hull_joints=="cowl-crown":
            case="K01CowlCrown876"
        elif hull_joints=="cowl-inboard":
            case="K01CowlInboard877"
        elif hull_joints=="cowl-root":
            case="K01CowlRoot878"
        elif hull_joints=="cowl-fillet":
            case="K01CowlFillet879"
        elif hull_joints=="cowl-corner":
            case="K01CowlCorner880"
        elif hull_joints=="cowl-fair":
            case="K01CowlFair881"
        elif hull_joints=="cowl-seam":
            case="K01CowlSeam882"
        elif hull_joints=="nose-cheek":
            case="K01NoseCheek883"
        elif hull_joints=="nose-joints":
            case="K01NoseJoints884"
        elif hull_joints=="sill-clip":
            case="K01SillClip885"
        elif hull_joints=="sill-return":
            case="K01SillReturn886"
        elif hull_joints=="rub-rail":
            case="K01RubRail887"
        elif hull_joints=="beam-foot":
            case="K01BeamFoot888"
        elif hull_joints=="jamb-shoe":
            case="K01JambShoe889"
        elif hull_joints=="jamb-blend":
            case="K01JambBlend890"
        elif hull_joints=="rail-turn":
            case="K01RailTurn891"
        elif hull_joints=="rail-face":
            case="K01RailFace892"
        elif hull_joints=="fore-shoe":
            case="K01ForeShoe893"
        elif hull_joints=="fore-saddle":
            case="K01ForeShoe894"
    if canopy:
        case="K01Canopy851"
        if canopy in ("brow852","flush853","recess854","retainer855","glazing856","integral857","fold858","seat859","even860","bend861","outer862","heel863","rim864","joints865"):
            case={"brow852":"K01Brow852","flush853":"K01Flush853","recess854":"K01Recess854","retainer855":"K01Retainer855","glazing856":"K01Glazing856","integral857":"K01Integral857","fold858":"K01Fold858","seat859":"K01Seat859","even860":"K01Even860","bend861":"K01Bend861","outer862":"K01Outer862","heel863":"K01Heel863","rim864":"K01Rim864","joints865":"K01Joints865"}[canopy]
    model=HERE/"model" if flush is None else HERE.parent/case/"model"
    if canopy=="glass":
        model=model.parent/"glass"
    output=OUT if flush is None else evidence/case
    rows = game.read(model/"manifest.json")["parts"]
    mount=BASE
    layer=LAYER
    if flush is not None:
        targets={FRAME,*("batch_005_part_011"+n for n in ("26","27","28"))}
        expected={FRAME,"part_02488"} if shoulder_joint else targets|{BODY} if repair else targets
        if curved_frame:
            expected={FRAME,"part_02488"} if case=="K01Boarding849" else {FRAME}
        if access:
            ids=(281,294,301,308,315,322,375,382,389,396,403,335,342,355,362,416,423,436,443)
            expected={FRAME,*(f"batch_002_part_{i:05d}" for i in ids)}
        if canopy:
            expected={FRAME,"part_02463",*(f"batch_010_part_{i:05d}" for i in (1821,1823,1838,1839,2242)),
                      *(f"batch_013_part_{i:05d}" for i in (*range(2454,2459),2460,2461,2462,2464,2465,2466))}
            if canopy=="glass":
                expected={"batch_010_part_01821","batch_010_part_01823"}
            if canopy=="brow852":
                expected.difference_update(("batch_013_part_02454","batch_013_part_02458"))
                expected.update(("batch_010_part_01822","batch_011_part_02244"))
            if canopy in ("flush853","retainer855","glazing856","integral857","fold858","seat859","even860","bend861","outer862","heel863","rim864","joints865"):
                expected={FRAME}
            if canopy=="recess854":
                expected={FRAME,"part_02463","part_02241","batch_010_part_01838","batch_010_part_02242","batch_011_part_02244",
                          *(f"batch_013_part_{i:05d}" for i in (2454,2455,2456,2457,2458,2460,2461,2462,2464,2465,2466))}
        if hull_joints:
            expected={BODY,FRAME}
        if hull_joints in ("fold-lines","hard-folds"):
            expected={BODY,"part_02487","part_02488"}
        if hull_joints=="shoulder-landing":
            expected={"part_02488"}
        elif hull_joints=="shoulder-heel":
            expected={BODY,"part_02488"}
        elif hull_joints=="cowl-crease":
            expected={BODY,"part_02478","part_02479"}
        elif hull_joints=="cowl-crown":
            expected={BODY}
        elif hull_joints=="cowl-inboard":
            expected={BODY}
        elif hull_joints=="cowl-root":
            expected={BODY}
        elif hull_joints=="cowl-fillet":
            expected={BODY}
        elif hull_joints=="cowl-corner":
            expected={BODY}
        elif hull_joints in ("nose-cheek","nose-joints","sill-clip","sill-return","beam-foot","jamb-shoe","jamb-blend","rail-turn","rail-face"):
            expected={FRAME}
        elif hull_joints=="rub-rail":
            expected={FRAME,"part_02487","part_02488"}
        elif hull_joints in ("fore-shoe","fore-saddle"):
            expected={FRAME,"part_02218"}
        elif hull_joints in ("cowl-fair","cowl-seam"):
            expected={BODY}
        elif hull_joints in ("shoulder-shell","engine-return","cowl-blend"):
            expected={BODY,"part_02478","part_02479","part_02487","part_02488"}
        if arc_case:
            audit=game.read(output/"exterior-curves.json")
            expected={k.removeprefix("batch_013_") for k in rows}
            assert expected=={k for k,v in audit.items() if v.get("curvedParents",0)}
            if hull_joints=="arc-crowns":
                rows={BODY:rows[BODY]}
            elif hull_joints=="arc-finish":
                delta=game.read(output/"reuse-other-meshes.json")
                rows={k:rows[k] for k in delta["changed"]}|delta["restore"]
            expected=set(rows)
        assert set(rows)==expected
        mount=flush/"mounted"
        layer="zzzzzzzzzzzzzzzzzK01Boarding845_22_P" if repair else "zzzzzzzzzzzzzzzzK01Boarding844Flush_21_P"
        if shoulder_joint:
            layer="zzzzzzzzzzzzzzzzzzK01Boarding846_23_P"
        if curved_frame:
            layer={"K01Boarding847":"zzzzzzzzzzzzzzzzzzzK01Boarding847_24_P",
                   "K01Boarding848":"zzzzzzzzzzzzzzzzzzzzK01Boarding848_25_P",
                   "K01Boarding849":"zzzzzzzzzzzzzzzzzzzzzK01Boarding849_26_P"}[case]
        if access:
            layer="zzzzzzzzzzzzzzzzzzzzzzK01Access850_27_P"
        if canopy:
            layer="zzzzzzzzzzzzzzzzzzzzzzzK01Canopy851_28_P"
            if canopy=="glass":
                layer="zzzzzzzzzzzzzzzzzzzzzzzzK01CanopyGlass851_29_P"
            if canopy=="brow852":
                layer="zzzzzzzzzzzzzzzzzzzzzzzzzK01Brow852_30_P"
            if canopy=="flush853":
                layer="zzzzzzzzzzzzzzzzzzzzzzzzzzK01Flush853_31_P"
            if canopy=="recess854":
                layer="zzzzzzzzzzzzzzzzzzzzzzzzzzzK01Recess854_32_P"
            if canopy=="retainer855":
                layer="zzzzzzzzzzzzzzzzzzzzzzzzzzzzK01Retainer855_33_P"
            if canopy=="glazing856":
                layer="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzK01Glazing856_34_P"
            if canopy=="integral857":
                layer="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzK01Integral857_35_P"
            if canopy=="fold858":
                layer="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzK01Fold858_36_P"
            if canopy=="seat859":
                layer="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzK01Seat859_37_P"
            if canopy=="even860":
                layer="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzK01Even860_38_P"
            if canopy=="bend861":
                layer="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzK01Bend861_39_P"
            if canopy=="outer862":
                layer="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzK01Outer862_40_P"
            if canopy=="heel863":
                layer="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzK01Heel863_41_P"
            if canopy=="rim864":
                layer="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzK01Rim864_42_P"
            if canopy=="joints865":
                layer="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzK01Joints865_43_P"
        if hull_joints:
            layer="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzK01HullJoints866_44_P"
        if hull_joints=="arcs":
            layer="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzK01HullArcs867_45_P"
        elif hull_joints=="arc-crowns":
            layer="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzK01HullArcCrowns867_46_P"
        elif hull_joints=="arc-finish":
            layer="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzK01HullArcFinish867_46_P"
        elif hull_joints=="fold-lines":
            layer="z"*42+"K01FoldLines868_47_P"
        elif hull_joints=="hard-folds":
            layer="z"*43+"K01HardFolds869_48_P"
        elif hull_joints=="shoulder-landing":
            layer="z"*42+"K01ShoulderLanding870_47_P"
        elif hull_joints=="shoulder-heel":
            layer="z"*43+"K01ShoulderJoint871_48_P"
        elif hull_joints=="shoulder-shell":
            layer="z"*44+"K01EngineShell872_49_P"
        elif hull_joints=="engine-return":
            layer="z"*45+"K01EngineReturn873_50_P"
        elif hull_joints=="cowl-blend":
            layer="z"*46+"K01CowlBlend874_51_P"
        elif hull_joints=="cowl-crease":
            layer="z"*47+"K01CowlCrease875_52_P"
        elif hull_joints=="cowl-crown":
            layer="z"*48+"K01CowlCrown876_53_P"
        elif hull_joints=="cowl-inboard":
            layer="z"*49+"K01CowlInboard877_54_P"
        elif hull_joints=="cowl-root":
            layer="z"*50+"K01CowlRoot878_55_P"
        elif hull_joints=="cowl-fillet":
            layer="z"*51+"K01CowlFillet879_56_P"
        elif hull_joints=="cowl-corner":
            layer="z"*52+"K01CowlCorner880_57_P"
        elif hull_joints=="cowl-fair":
            layer="z"*53+"K01CowlFair881_58_P"
        elif hull_joints=="cowl-seam":
            layer="z"*54+"K01CowlSeam882_59_P"
        elif hull_joints=="nose-cheek":
            layer="z"*55+"K01NoseCheek883_60_P"
        elif hull_joints=="nose-joints":
            layer="z"*56+"K01NoseJoints884_61_P"
        elif hull_joints=="sill-clip":
            layer="z"*57+"K01SillClip885_62_P"
        elif hull_joints=="sill-return":
            layer="z"*58+"K01SillReturn886_63_P"
        elif hull_joints=="rub-rail":
            layer="z"*59+"K01RubRail887_64_P"
        elif hull_joints=="beam-foot":
            layer="z"*60+"K01BeamFoot888_65_P"
        elif hull_joints=="jamb-shoe":
            layer="z"*61+"K01JambShoe889_66_P"
        elif hull_joints=="jamb-blend":
            layer="z"*62+"K01JambBlend890_67_P"
        elif hull_joints=="rail-turn":
            layer="z"*63+"K01RailTurn891_68_P"
        elif hull_joints=="rail-face":
            layer="z"*64+"K01RailFace892_69_P"
        elif hull_joints=="fore-shoe":
            layer="z"*65+"K01ForeShoe893_70_P"
        elif hull_joints=="fore-saddle":
            layer="z"*66+"K01ForeShoe894_71_P"
    elif previous is not None:
        rows={BODY:rows[BODY]}
        mount=previous/"mounted"
        layer="zzzzzzzzzzzzzzzK01Boarding843Sheet_20_P"
    else:
        assert set(rows)=={BODY,FRAME}
    assert game.digest(BASE/"files.json")==game.read(PRIOR/"playable.json")["bundleSha256"]
    return stage_rows(rows, model, output, mount, layer, canopy=canopy, arc_case=arc_case)


def stage_rows(rows, model, output, mount, layer, *, canopy=False, arc_case=False):
    dep_index = game.read(evidence/"K01Cowl834/assets/1b938bf40934/recipe.json")
    donor_roots = {"K01Windshield831":evidence/"K01Windshield831/assets/2e27fa1a4817/native",
                   "K01ShellMatch830":evidence/"K01ShellMatch830/assets/539f2259009c/native",
                   "K01Cowl833":evidence/"K01Cowl833/assets/3b53afa9fb52/native"}
    if arc_case:
        donor_roots["K01Nozzle832"]=evidence/"K01Nozzle832/assets/c7eba00c0a80/native"
    deps = {Path(p):art.LAB/p for p in dep_index["dependencies"]}
    assert all(game.digest(v)==dep_index["dependencies"][k.as_posix()] for k,v in deps.items())
    bound = set()
    for key,row in rows.items():
        src = model/row["fbx"]
        assert game.digest(src)==row["sha256"]
        row["fbx"]=str(src)
        for lod in row.get("extraLods",()):
            path=model/lod["fbx"]
            assert game.digest(path)==lod["sha256"]
            lod["fbx"]=str(path)
        bound.update(row["slotAssets"].values())
    atlases = {k:v for k,v in dep_index["atlases"].items() if k in bound}
    bound.update(v["baseColor"] for v in atlases.values())
    donors = {}
    for asset in bound:
        owner,rel = asset.removeprefix("/Game/").split("/",1)
        if owner in donor_roots:
            donors[asset] = (donor_roots[owner]/rel).with_suffix(".uasset")
        else:
            deps.update(exterior.dependencies({asset:asset}))
            assert exterior.relative(asset) in deps,asset
    recipe = dict(rows=rows,atlases=atlases,baseMounted=game.digest(mount/"files.json"),
                  donors={k:game.digest(v) for k,v in donors.items()},native=game.digest(HERE/"native.py"))
    key = hashlib.sha256(json.dumps(recipe,sort_keys=True).encode()).hexdigest()[:12]
    dest = output/"assets"/key
    dest.mkdir(exist_ok=True,parents=True)
    # Keep the precise input beside its native build even if the Blender
    # authoring directory is reused for another iteration.
    for row in [part for mesh in rows.values() for part in (mesh,*mesh.get("extraLods",()))]:
        src=Path(row["fbx"])
        pin=dest/"input"/src.name
        pin.parent.mkdir(exist_ok=True)
        if not pin.exists():
            shutil.copy2(src,pin)
        assert game.digest(pin)==row["sha256"]
    game.write(dest/"recipe.json",recipe)
    bundle=dest/"bundle"
    assets=[r["asset"] for r in rows.values()]
    if not (bundle/"files.json").exists():
        exterior.OUT=dest
        with exterior.reserve("cook"), ExitStack() as host_inputs:
            exterior.observe_stop_request()
            game.guard.idle(game.host)
            content=game.host/"Content"
            owners=({a.split("/")[2] for a in assets}|{a.split("/")[2] for a in donors})-{"Wayfarer"}
            stock_targets=[game.host/exterior.relative(a) for a in assets if a.startswith("/Game/Wayfarer/")]
            if canopy or arc_case:
                host_inputs.enter_context(park_canopy_sources(stock_targets,dest))
            assert all(not target.exists() for target in stock_targets),stock_targets
            assert all(not (content/owner).exists() for owner in owners),owners
            with exterior.stage(deps), ExitStack() as cleanup:
                for owner in owners:
                    folder=content/owner
                    folder.mkdir()
                    cleanup.callback(folder.rmdir)
                for folder in sorted({(game.host/exterior.relative(a)).parent for a in donors}):
                    folder.mkdir()
                    cleanup.callback(folder.rmdir)
                for asset,src in donors.items():
                    target=game.host/exterior.relative(asset)
                    shutil.copy2(src,target)
                    cleanup.callback(target.unlink)
                try:
                    for phase in ("import","reopen"):
                        env=dict(os.environ,WF_K01_BOARDING843=str(dest),WF_EXTERIOR_PHASE=phase,
                                 WF_EXTERIOR_LAB=str(art.LAB),WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
                        args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
                              "-script="+str(HERE/"native.py"),*game.guard.FLAGS]
                        game.run_tool(args,game.host,phase,dest,env)
                        assert (dest/(phase+".json")).is_file(),phase
                    assert game.read(dest/"import.json")==game.read(dest/"reopen.json")
                    game.write(dest/"asset.json",dict(asset=assets[0],cookSinglePackageNoRefs=True))
                    game.bundle(dest,Path(assets[0][6:]),output.name+"_"+key,assets_only=True,
                                extra_assets=assets[1:],container_name=layer)
                finally:
                    for owner in {a.split("/")[2] for a in assets}-{"Wayfarer"}:
                        made=content/owner/"Meshes"
                        if made.exists():
                            root=dest/("native" if (bundle/"files.json").exists() else f"partial-{os.getpid()}")
                            root.mkdir(exist_ok=True)
                            made.rename(root/owner)
                    for target in stock_targets:
                        if target.exists():
                            root=dest/("native" if (bundle/"files.json").exists() else f"partial-{os.getpid()}")/"Wayfarer"
                            root.mkdir(exist_ok=True,parents=True)
                            target.rename(root/target.name)
    entries={s.split(' "../../../HostProject/Content/')[1].rstrip('"').rsplit('.',1)[0]
             for s in (bundle/"io.txt").read_text("utf8").splitlines()}
    assert entries=={s.removeprefix("/Game/") for s in assets},entries
    art.packet(mount,bundle,dest/"mounted")
    game.write(output/"selected-assets.json",dict(directory=str(dest),base=str(mount),overlay=layer))
    return dest


def shoot(which,mount,native=None, *, output=OUT, reference=None, height=1080, shipping_symbols=None):
    assert height in (720,1080)
    folder=output/"shipping"/which/str(height)
    old=game.read((reference or (OLD if which=="before" else OUT/"shipping/before/1080"))/"captures.json")
    build=game.read(OBSERVER/"build.json")
    binary=OBSERVER/build["binary"]
    assert game.digest(binary)==build["sha256"]==old["clientSha256"]
    names=art.WIDE+([art.ROOF] if height==1080 else [])
    inputs=dict(mountedSHA256=game.digest(mount/"files.json"),seedSHA256=game.digest(art.SEED))
    def verify(metric):
        assert metric["passed"] and metric["normalEntry"] and metric["normalSessionUnchanged"]
        assert [s["file"] for s in metric["samples"]]==names
        previous=old["samples"] if height==1080 else [v for v in old["samples"] if v["file"] in names]
        for sample,prior in zip(metric["samples"],previous,strict=True):
            assert all(sample[k]==prior[k] for k in ("file","camera","rotation","exposure","fov"))
            assert (sample["vpHeight"],sample["vpWidth"])==(height,height*16//9)
            assert sample["dockedAt"]=="haven"
            a,b=sample["meshParts"],prior["meshParts"]
            assert a.keys()==b.keys()
            for k in a:
                part=FRAME if k=="forward" else k
                if native and part not in native and "batch_013_"+part in native:
                    part="batch_013_"+part
                if not native or part not in native:
                    assert a[k]==b[k],k
                    continue
                row=native[part]
                assert a[k]["triangles"]==row["triangles"] and a[k]["mesh"].split(".")[0]==row["asset"]
                assert all(a[k][f]==b[k][f] for f in ("materials","collision","visible","location","rotation","scale"))
            if which!="before":
                if height==prior["vpHeight"]:
                    assert sample["turret"]==prior["turret"]
                else:
                    scale=height/prior["vpHeight"]
                    for a,b in zip(sample["turret"],prior["turret"],strict=True):
                        assert a.keys()==b.keys()
                        for field in a:
                            if field in ("screenX","screenY"):
                                assert abs(a[field]-scale*b[field])<.01,field
                            else:
                                assert a[field]==b[field],field
    if not (folder/"captures.json").exists():
        os.environ[art.BASE_ONLY]="0"
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=mount,seed=art.SEED,
                     base_version=821,height=height,fixed_step=True,expected_images=names,distribution_check=verify,
                     shipping_symbols=shipping_symbols)
        game.write(folder/"inputs.json",inputs)
    assert game.read(folder/"inputs.json")==inputs
    phase=game.read(folder/"phase-110.json")
    verify(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("nativeWindow","osInput","personalSaveAccessed"))
    shots=game.read(folder/"captures.json")
    assert all(game.digest(folder/k)==v for k,v in shots["images"].items())


if __name__=="__main__":
    if exe:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",exe)
    art.use_host_shell()
    with art.background_scope(OUT,task="K01 boarding side sheet and stationary doorway isolated Shipping review"):
        shoot("before",BASE)
        initial=OUT/"assets/d1bc098493b0"
        revision="--sheet" in sys.argv
        dest=stage(initial if revision else None)
        meshes=game.read(initial/"reopen.json") if revision else {}
        meshes.update(game.read(dest/"reopen.json"))
        shoot("after-r2" if revision else "after",dest/"mounted",meshes)
        art.playable(dest,output=OUT,prior_case=PRIOR,prefix="K01-Boarding-843-")
        print(OUT,flush=True)
