"""Import the furnished B reading wall, preserving every unrelated cooked room export."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import sys

LAB = Path(__file__).resolve().parents[2]
STUDY = LAB / "Automation/Evidence/K01BeddingStudy"
OUT = STUDY / "berth-reading-zone-b"
BEFORE = STUDY / "berth-header-fabric-continuous"
MASTER = "/Game/Wayfarer/K01BerthOptics/M_K01_BerthOptics"
MASK = "/Game/Wayfarer/K01GalleyUpperA/M_GalleyDoorRetired"
INITIAL = OUT / "initial"


def revision():
    return (INITIAL/"paired.json").exists()


def archive():
    from service_wall_client import game
    assert not INITIAL.exists() and (OUT/"paired.json").is_file()
    pairs=game.read(OUT/"paired.json")
    assert len(pairs["captures"])==3 and len(pairs["details"])==2
    INITIAL.mkdir()
    names={"geometry.json","fbx","mounted","shipping","native","bundle","paired.json","input-hashes.json",
           "mount-changes.json","asset.json","ray-clearance.json","grey"}
    names.update(p.name for p in OUT.glob("retained-*"))
    names.update(p.name for p in OUT.glob("native-*.json"))
    names.update(p.name for p in OUT.glob("retired-*.json"))
    names.update(p.name for p in OUT.glob("relocated-optics-*.json"))
    for name in sorted(names):
        src=(OUT/name).resolve()
        dst=(INITIAL/name).resolve()
        assert src.parent==OUT.resolve() and dst.parent==INITIAL.resolve() and not dst.exists()
        if src.exists(): src.rename(dst)


def retired():
    plan = json.loads((OUT/"geometry.json").read_bytes())
    ids = set(plan["retiredIds"])
    if revision():
        ids -= set(json.loads((INITIAL/"geometry.json").read_bytes())["retiredIds"])
    manifest = json.loads((LAB/"SourceData/import-manifest.json").read_bytes())
    paths = {r["id"]: "/Game/Wayfarer/Meshes/" + Path(r["fbx"]).stem + "_" + r["id"]
             for r in manifest["parts"] if r["id"] in ids}
    assert ids == paths.keys() and not ids.intersection(plan["assets"])
    return paths


def editor():
    import unreal as ue
    sys.path.insert(0,str(Path(__file__).parent))
    from berth_reading_b_optics import update
    phase = os.environ["WF_DECK_PHASE"]
    if not revision():
        update(OUT,phase)
    lib = ue.EditorAssetLibrary
    mask = lib.load_asset(MASK)
    assert mask.blend_mode == ue.BlendMode.BLEND_MASKED
    assert ue.MaterialEditingLibrary.get_material_property_input_node(mask, ue.MaterialProperty.MP_OPACITY_MASK).get_editor_property("r") == 0
    result = {}
    for key, name in retired().items():
        mesh = lib.load_asset(name)
        assert isinstance(mesh,ue.StaticMesh) and mesh.static_materials
        if phase=="import":
            for i in range(len(mesh.static_materials)):
                mesh.set_material(i,mask)
            assert lib.save_loaded_asset(mesh,False)
        assert all(mesh.get_material(i)==mask for i in range(len(mesh.static_materials)))
        count = sum(len(ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,s)[1])//3
                    for s in range(mesh.get_num_sections(0)))
        result[key] = dict(asset=name, maskedSlots=len(mesh.static_materials), triangles=count)
    (OUT/f"retired-{phase}.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    runpy.run_path(str(LAB/"Tools/CargoDeck753/native.py"),run_name="__main__")


def stage():
    from service_wall_client import exterior,game
    full=game.read(OUT/"geometry.json")
    geometry=full["assets"]
    inputs_folder=OUT
    if revision():
        previous=game.read(INITIAL/"geometry.json")
        assert previous["newLensCm"]==full["newLensCm"]
        geometry={k:v for k,v in geometry.items() if previous["assets"].get(k)!=v}
        assert 0<len(geometry)<len(full["assets"]) and retired()
        inputs_folder=OUT/"changed-input"
        (inputs_folder/"fbx").mkdir(exist_ok=True,parents=True)
        for data in geometry.values():
            p=OUT/"fbx"/(Path(data["asset"]).name+".fbx")
            shutil.copyfile(p,inputs_folder/"fbx"/p.name)
        game.write(inputs_folder/"geometry.json",dict(assets=geometry))
    names = [r["asset"] for r in geometry.values()] + list(retired().values()) + ([] if revision() else [MASTER])
    bindings = {r.get("bindings",{}).get(s,"/Game/Wayfarer/Materials/Instances/MI_"+s)
                for r in geometry.values() for s in r["slots"]}
    dirs = ["bedside-wall-b","bedside-wall-b-weave-r2","berth-postcard-c","galley-upper-locker-a",
            "berth-reading-lamp-c/reference-fit","berth-reading-lamp-c/reference-fit/opal-calibrated",
            "shelf-and-ceiling-a/projection-focus","berth-header-plain-a","berth-reading-zone-b/left/opal"]
    choices = {}
    for directory in dirs:
        root = STUDY/directory
        pins = root/"native-ready.json"
        if not pins.exists():
            continue
        for rel, sha in game.read(pins).items():
            if "/Meshes/" not in rel and Path(rel).name.startswith(("M_","MI_","T_")):
                choices["/Game/"+Path(rel).with_suffix("").as_posix().removeprefix("Content/")] = (root/"native"/rel,sha)
    required={MASK} if revision() else {MASK,MASTER}
    pending = list(bindings | required)
    private = {}
    while pending:
        n = pending.pop()
        if n in private or n not in choices:
            continue
        source,sha = choices[n]
        assert game.digest(source)==sha
        private[n]=source
        pending.extend(dep.decode() for dep in re.findall(rb"/Game/[a-zA-Z0-9_/-]+",source.read_bytes()))
    assert required<=private.keys() and all(n in private or (LAB/exterior.relative(n)).is_file() for n in bindings), (bindings-private.keys())
    deps = {dep.decode() for p in private.values() for dep in re.findall(rb"/Game/[a-zA-Z0-9_/-]+",p.read_bytes())}
    originals = exterior.dependencies(dict(enumerate([*names,*bindings,*deps])))
    inputs = {p.name:game.digest(p) for p in [OUT/"geometry.json",*(OUT/"fbx").glob("*.fbx")]}
    inputs.update({n:game.digest(p) for n,p in private.items()})
    assert all(inputs[Path(r["asset"]).name+".fbx"]==r["sha256"] for r in geometry.values())
    if (OUT/"bundle/files.json").exists():
        assert game.read(OUT/"input-hashes.json")==inputs
        return
    exterior.OUT=OUT
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(originals))
        for n,p in private.items():
            rel=exterior.relative(n)
            assert rel not in originals and not (game.host/rel).exists(),rel
            (game.host/rel).parent.mkdir(exist_ok=True,parents=True)
            stack.callback((game.host/rel).unlink,missing_ok=True)
            shutil.copy2(p,game.host/rel)
        receipt=OUT/"native-ready.json"
        if not receipt.exists():
            for phase in ("import","reopen"):
                i=1
                while (OUT/f"{phase}-{i}.log").exists(): i+=1
                env=dict(os.environ,WF_DECK_LAB=str(LAB),WF_VISUAL_STUDY_DIR=str(inputs_folder),WF_DECK_PHASE=phase,
                         WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
                with exterior.reserve("texture"):
                    game.run_tool([str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
                                   "-script="+str(Path(__file__)),*game.guard.FLAGS],game.host,f"{phase}-{i}",OUT,env)
            if revision():
                for tag in ("import","reopen","stock"):
                    shutil.copy2(inputs_folder/("native-"+tag+".json"),OUT/("native-"+tag+".json"))
            for label in (("native","retired") if revision() else ("native","retired","relocated-optics")):
                assert game.read(OUT/f"{label}-import.json")==game.read(OUT/f"{label}-reopen.json")
            pins={}
            for n in names:
                rel=exterior.relative(n)
                dst=OUT/"native"/rel
                dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(game.host/rel,dst)
                pins[rel.as_posix()]=game.digest(dst)
            game.write(OUT/"input-hashes.json",inputs)
            game.write(receipt,pins)
        else:
            assert inputs==game.read(OUT/"input-hashes.json")
            for rel,sha in game.read(receipt).items():
                assert game.digest(OUT/"native"/rel)==sha
                shutil.copy2(OUT/"native"/rel,game.host/rel)
        game.write(OUT/"asset.json",dict(asset=names[0],cookSinglePackageNoRefs=True))
        game.bundle(OUT,Path(names[0][6:]),"K01ReadingB804-"+inputs["geometry.json"][:10],assets_only=True,
                    extra_assets=names[1:],container_name="z"*44+("K01BerthReadingBTrim_805_P" if revision() else "K01BerthReadingB_804_P"))


def mount():
    from service_wall_client import game
    import berth_fold_a_client as folded
    folded.OUT=OUT
    old=(INITIAL if revision() else BEFORE)/"mounted"
    active=game.read(old/"files.json")
    obsolete={Path(n).stem for n in game.read(OUT/"native-ready.json")}
    oldmap = game.read((OUT/"left/light/bundle/files.json") if revision()
                       else (STUDY/"berth-reading-lamp-c/reference-fit/light/bundle/files.json"))
    assert all(active[n]==sha for n,sha in oldmap.items())
    skip=set(oldmap)
    add=[]
    seen=set()
    for response in STUDY.rglob("io.txt"):
        directory=response.parent
        manifest=directory/"files.json"
        if (directory.is_relative_to(OUT) and not directory.is_relative_to(INITIAL)) or not manifest.exists(): continue
        package=game.read(manifest)
        match=tuple(n for n,s in package.items() if n.endswith(".pak") and active.get(n)==s)
        if len(package)!=3 or not match or match[0] in seen: continue
        seen.add(match[0])
        exports={Path(line.split('"')[3]).stem for line in response.read_text("utf8").splitlines()}
        if not obsolete.intersection(exports): continue
        skip.update(package)
        if exports-obsolete:
            add.append(folded.repack(directory,obsolete,Path(match[0]).stem.lstrip("z")))
    # An isolated overlay may contain historical package names; check all prior rooms
    # containing replaced exports have been examined.
    relevant=(("K01BerthReadingB_804",) if revision() else ("LampReferenceWithoutOpal","BerthPostcard","WallBRetained","BerthOpticsARetained","BerthPlainHeaderRetained"))
    for token in relevant:
        assert any(token in n for n in seen),token
    add += ([OUT/"bundle",OUT/"left/r2/light/bundle"] if revision() else [OUT/"bundle",OUT/"left/light/bundle",OUT/"left/opal/bundle"])
    dest=OUT/"mounted"
    dest.mkdir(exist_ok=True)
    rows={}
    for folder,omit in [(old,skip)]+[(d,set()) for d in add]:
        for n,s in game.read(folder/"files.json").items():
            if n in omit: continue
            assert n not in rows and game.digest(folder/n)==s
            if not (dest/n).is_file(): os.link(folder/n,dest/n)
            assert game.digest(dest/n)==s
            rows[n]=s
    assert {p.name for p in dest.iterdir() if p.suffix in (".pak",".ucas",".utoc")} == rows.keys()
    game.write(dest/"files.json",rows)
    game.write(OUT/"mount-changes.json", dict(previous=str(old),removed=sorted(skip),add=[str(d) for d in add]))


def photo():
    from service_wall_client import game
    import berth_header_client as previous
    from berth_reading_b_camera import photograph
    previous.OUT=OUT
    retired_data=game.read(OUT/"retired-reopen.json")
    if revision(): retired_data=game.read(INITIAL/"retired-reopen.json")|retired_data
    light=game.read(OUT/("left/r2/light/placement.json" if revision() else "left/light/placement.json"))["locationUEcm"]
    def adjust(sample):
        for key,data in retired_data.items():
            if key in sample["partTriangles"]: sample["partTriangles"][key]=data["triangles"]
        if "lensMaterial" in sample:
            sample["lensMaterial"]="MI_K01_ReadingOpal"
            sample["lightLocal"]=" ".join(f"{a}={v:.3f}" for a,v in zip("XYZ",light))
    pairs={}
    for h,upper in ((720,False),(1080,False),(720,True)):
        pairs[("upper" if upper else "berth")+str(h)]=previous.photo(h,upper,BEFORE/"shipping",adjust)
        print("completed",h,upper,flush=True)
    details=photograph()
    game.write(OUT/"paired.json",dict(captures=pairs,details=details,detailAfter="shipping/detail-framed/1080",
               detailBefore="before/detail-framed/1080",desktopInstalled=False,rollback=str(BEFORE/"mounted")))


if __name__=="__main__":
    if os.environ.get("WF_DECK_PHASE"):
        editor()
    else:
        from service_wall_b3_client import background_scope
        from galley_upper_client import use_host_shell
        use_host_shell()
        with background_scope(OUT,task="K01 B reading wall and standing closeups"):
            for step in ([stage,mount,photo] if len(sys.argv)==1 else [dict(stage=stage,mount=mount,photo=photo,archive=archive)[sys.argv[1]]]):
                step()
