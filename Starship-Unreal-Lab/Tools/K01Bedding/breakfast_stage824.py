"""Cook the breakfast revisions over the previously verified model and finishes."""
from pathlib import Path
import json
import os
import runpy
import shutil
import sys

LAB = Path(__file__).resolve().parents[2]
EV = LAB / "Automation/Evidence"
OUT, BASE = EV / "K01Breakfast824", EV / "K01Breakfast823"
TEXTILE = EV / "K01BeddingStudy/galley-dining-b/seat-b-fine/textile"
PART, MESH = "part_00180", "/Game/Wayfarer/Meshes/batch_001_part_00180"
MATERIAL = "M_K01_Breakfast"
CONTAINER = "z"*67 + "K01Breakfast_824_P"
NEXT = EV / "K01Breakfast825"
THICK = EV / "K01Breakfast826"
PREVIOUS = {OUT:BASE, NEXT:OUT, THICK:NEXT}
CONTAINERS = {OUT:CONTAINER, NEXT:"z"*68+"K01Breakfast_825_P", THICK:"z"*69+"K01Breakfast_826_P"}
BC = "/Game/Wayfarer/K01Breakfast823/T_K01_Breakfast_BC"
TEXTURE_SCRIPT = Path(__file__).with_name("breakfast_texture825.py")


def editor(phase,out):
    import unreal as ue
    assert phase in ("import", "reopen")
    # The standard LOD importer reads our normalized R2 input contract, then the
    # section verifier resolves any retained UE material-slot assignments.
    tool = Path(__file__).with_name("duty_tablet_stage.py")
    verify = runpy.run_path(str(tool))["editor_meshes"]
    if out == NEXT:
        runpy.run_path(str(TEXTURE_SCRIPT))["editor_texture"](phase)
    report = verify(phase,out)
    mesh = ue.EditorAssetLibrary.load_asset(MESH)
    assert mesh.get_num_lods() == 1
    (out / f"sections-{phase}.json").write_text(json.dumps(report,indent=2),encoding="utf8")


def native_phases(out):
    from service_wall_client import exterior, game
    for phase in ("import","reopen"):
        i=1
        while (out / f"{phase}-{i}.log").is_file():
            i+=1
        args = [str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
                "-script="+str(Path(__file__).resolve()),*game.guard.FLAGS]
        env = dict(os.environ, WF_DECK_LAB=str(LAB),WF_DECK_PHASE=phase,
                   WF_VISUAL_STUDY_DIR=str(out),WF_BREAKFAST824_PHASE=phase,
                   WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
        with exterior.reserve("texture"):
            game.run_tool(args,game.host,f"{phase}-{i}",out,env)
    keys = ("native","sections","texture") if out == NEXT else ("native","sections")
    for key in keys:
        assert game.read(out/f"{key}-import.json") == game.read(out/f"{key}-reopen.json")


def prepare(model):
    from duty_tablet_stage import pinned, snapshot
    from galley_dining_b_finish_stage import stage_dependencies
    from service_wall_client import exterior, game
    model = model.resolve(strict=True)
    out = model.parent.parent
    assert out in PREVIOUS and model == out / "model/geometry.json"
    previous_dir = PREVIOUS[out]
    paths = [MESH,BC] if out == NEXT else [MESH]
    container = CONTAINERS[out]
    spec = game.read(model)
    assert list(spec["assets"]) == [PART]
    row = spec["assets"][PART].copy()
    old = game.read(previous_dir/"native-reopen.json")[PART]
    assert row["asset"] == MESH and row["bindings"] == dict(old["materials"])
    assert set(row["slots"]) == set(row["bindings"]) and row["uvChannels"] == old["lods"][0]["uv"]
    sections = old.get("sections") or game.read(previous_dir/"sections-reopen.json")[PART]["sections"]
    old_sections = dict(zip(sections,old["lods"][0]["counts"]))
    assert set(old_sections) == set(row["sectionTrianglesBySlot"])
    assert all(n == row["sectionTrianglesBySlot"][slot] for slot,n in old_sections.items() if slot != MATERIAL)
    rel = exterior.relative(MESH)
    previous = previous_dir/"native"/rel
    assert game.digest(previous) == game.read(previous_dir/"native-ready.json")[rel.as_posix()]
    row.update(sourceTriangles=sum(old["lods"][0]["counts"]),sourceSlots=[k for k,_ in old["materials"]],
               sourceUassetSha256=game.digest(previous))
    fbx = model.parent/"fbx"/(Path(MESH).name+".fbx")
    assert game.digest(fbx) == row["sha256"]
    (out/"fbx").mkdir(parents=True,exist_ok=True)
    manifest = out/"bundle/files.json"
    pins = dict(authoredEvidence=str(model.relative_to(LAB)),geometry=game.digest(model),model=row["sha256"],
                stock=game.digest(previous),finish=game.digest(BASE/"finish/native-ready.json"),
                importer=game.digest(LAB/"Tools/CargoDeck753/native.py"),sections=game.digest(Path(__file__).with_name("duty_tablet_stage.py")))
    if out == NEXT:
        pins["eggWhiteColour"] = runpy.run_path(str(TEXTURE_SCRIPT))["verify_source"]()
        pins["textureCommandlet"] = game.digest(TEXTURE_SCRIPT)
    if out == THICK:
        pins["verified825BaseColor"] = game.read(NEXT/"native-ready.json")[exterior.relative(BC).as_posix()]
    if (out/"inputs.json").is_file():
        assert game.read(out/"inputs.json") == pins
    game.write(out/"geometry.json",{"assets":{PART:row}})
    shutil.copy2(fbx,out/"fbx"/fbx.name)
    published = {}
    for folder in (BASE/"finish",TEXTILE):
        for path,sha in game.read(folder/"native-ready.json").items():
            src = folder/"native"/path
            assert game.digest(src) == sha
            published["/Game/"+Path(path).relative_to("Content").with_suffix("").as_posix()] = src
    if out == THICK:
        published[BC] = NEXT / "native" / exterior.relative(BC)
        assert game.digest(published[BC]) == pins["verified825BaseColor"]
    shared = set(row["bindings"].values()) - published.keys()
    files = exterior.dependencies(dict(enumerate([MESH,*sorted(shared)])))
    assert all(exterior.relative(a) in files for a in shared)
    files[rel] = previous
    saved = pinned(out,pins)
    if not manifest.is_file():
        exterior.OUT = out
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        if out == NEXT:
            assert not (game.host / exterior.relative(BC)).exists()
        with stage_dependencies(files,published):
            if saved:
                for path in paths:
                    staged = exterior.relative(path)
                    shutil.copy2(out/"native"/staged,game.host/staged)
            else:
                native_phases(out)
                if out == NEXT:
                    runpy.run_path(str(TEXTURE_SCRIPT))["verify_roundtrip"]()
                assert game.read(out/"native-stock.json")[PART] == {k:v for k,v in old.items() if k!="sections"}
                snapshot(paths,out,pins)
            if out == NEXT:
                assert all(game.digest(game.host / exterior.relative(p)) == game.digest(src)
                           for p,src in published.items() if p != BC)
                assert game.digest(game.host / exterior.relative(BC)) != game.digest(published[BC])
            if out == THICK:
                assert all(game.digest(game.host / exterior.relative(p)) == game.digest(src)
                           for p,src in published.items())
            game.write(out/"asset.json",dict(asset=MESH,cookSinglePackageNoRefs=True))
            game.bundle(out,Path(MESH[6:]),out.name+"-"+game.digest(out/"native-ready.json")[:12],
                        assets_only=True,extra_assets=paths[1:],container_name=container)
    contents = game.read(manifest)
    assert set(contents) == {container+s for s in (".pak",".ucas",".utoc")}
    assert all(game.digest(manifest.parent/k)==v for k,v in contents.items())
    cooked = (manifest.parent/"io.txt").read_text("utf8").splitlines()
    names = {line.split(' "../../../HostProject/Content/')[1].strip('"').rsplit(".",1)[0] for line in cooked}
    assert names == {path[6:] for path in paths}
    record = dict(baseMesh=game.digest(previous),cookPackages=sorted(names),
                  native=game.digest(out/"native-reopen.json"),delta=contents,installed=False)
    if out == NEXT:
        record.update(baseFinish=pins["finish"],replacedBaseColor=BC,
                      unchangedMaterialAndRoughness={p:game.digest(src) for p,src in published.items()
                                                     if p.startswith("/Game/Wayfarer/K01Breakfast823/") and p!=BC},
                      reopenedRGB=game.digest(out/"finish/source-check.json"))
    elif out == THICK:
        new_mesh = game.read(out/"native-ready.json")[rel.as_posix()]
        assert new_mesh != game.digest(previous)
        record.update(authoredFBX=pins["model"],reopenedMeshPackage=new_mesh)
        record["reusedFoodAssets"] = {p:game.digest(src) for p,src in published.items()
                                     if p.startswith("/Game/Wayfarer/K01Breakfast823/")}
    else:
        record["reuseFinish"] = pins["finish"]
    game.write(out/"stage.json",record)
    return manifest


if __name__ == "__main__":
    if phase := os.environ.get("WF_BREAKFAST824_PHASE"):
        output = Path(os.environ["WF_VISUAL_STUDY_DIR"]).resolve()
        assert output in PREVIOUS
        editor(phase,output)
    else:
        from service_wall_b3_client import background_scope
        from galley_upper_client import use_host_shell
        if shell := shutil.which("pwsh.exe"):
            os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
        use_host_shell()
        model = Path(sys.argv[1]).resolve(strict=True)
        assert model.parent.parent in PREVIOUS
        with background_scope(model.parent.parent,task="K01 isolated breakfast revision"):
            print(prepare(model),flush=True)
