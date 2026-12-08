"""Stage only the hot-surface mark on the most recent verified warmer mesh."""
import json
import os
from pathlib import Path
import runpy
import shutil

LAB = Path(__file__).resolve().parents[2]
BASE = LAB / "Automation/Evidence/K01BeddingStudy/galley-dining-b/mess-warming-c"
PRIOR = BASE / "indicator-r1"
OUT = BASE / "hot-icon"
PART = "part_00197"


def editor(phase):
    import unreal as ue
    assert Path(ue.Paths.project_dir()).resolve() == LAB / "Automation/Work/Release382Assets"
    assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
    assert phase in ("import", "reopen")
    runpy.run_path(str(LAB/"Tools/CargoDeck753/native.py"), run_name="__main__")
    mesh = ue.EditorAssetLibrary.load_asset("/Game/Wayfarer/Meshes/batch_001_part_00197")
    reference = json.loads((PRIOR/"native-reopen.json").read_bytes())
    slots = [[str(s.material_slot_name), s.material_interface.get_path_name().split(".")[0]] for s in mesh.static_materials]
    assert slots == reference["materials"]
    sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)
    lens, section = reference["slot"], reference["section"]
    def mapping():
        return [sub.get_lod_material_slot(mesh, 0, i) for i in range(mesh.get_num_sections(0))]
    if phase == "import" and mapping()[section] != lens:
        assert slots[mapping()[section]][0] == "mat_0000"
        sub.set_lod_material_slot(mesh, lens, 0, section)
        assert ue.EditorAssetLibrary.save_loaded_asset(mesh, False)
    indices = mapping()
    assert indices == reference["after"]
    counts = [len(ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, i)[1])//3 for i in range(len(indices))]
    difference = [a-b for a,b in zip(counts,reference["triangleCounts"],strict=True)]
    changed = [(slots[indices[i]][0],n) for i,n in enumerate(difference) if n]
    assert len(changed) == 1 and changed[0][0] == "mat_0130" and changed[0][1] > 0, changed
    (OUT/f"mark-{phase}.json").write_text(json.dumps(dict(index=indices,changed=changed,counts=counts,
                                          lensSection=section,lensSlot=lens),indent=2),encoding="utf8")


def stage():
    from galley_dining_b_finish_stage import stage_dependencies
    from mess_wall_a2_client import PRINTS
    from service_wall_client import exterior, game
    from service_wall_b3_client import packet
    spec = OUT/"model/geometry.json"
    assets = game.read(spec)["assets"]
    assert set(assets) == {PART}
    row = assets[PART]
    asset = row["asset"]
    assert asset == "/Game/Wayfarer/Meshes/batch_001_part_00197"
    stock = game.read(BASE/"native-reopen.json")[PART]
    slots = {s:row.get("bindings",{}).get(s,"/Game/Wayfarer/Materials/Instances/MI_" + s) for s in row["slots"]}
    assert list(slots.items()) == [tuple(a) for a in stock["materials"]]
    assert row["sourceTriangles"] == sum(stock["lods"][0]["counts"])
    texture_inputs = {}
    for area in (PRINTS,BASE):
        for r, sha in game.read(area/"native-ready.json").items():
            name = "/Game/" + Path(r).relative_to("Content").with_suffix("").as_posix()
            if name != asset:
                path = area/"native"/r
                assert game.digest(path) == sha
                texture_inputs[name] = path
    rel = exterior.relative(asset)
    files = exterior.dependencies(dict(enumerate([asset,*sorted(set(slots.values())-texture_inputs.keys())])))
    source = PRIOR/"native"/rel
    assert game.digest(source) == game.read(PRIOR/"native-ready.json")[rel.as_posix()]
    files[rel] = source
    fbx = spec.parent/"fbx"/(rel.stem+".fbx")
    assert game.digest(fbx) == row["sha256"]
    (OUT/"fbx").mkdir(exist_ok=True)
    shutil.copy2(fbx,OUT/"fbx"/fbx.name)
    shutil.copy2(spec,OUT/"geometry.json")
    pins = dict(model=game.digest(spec),fbx=row["sha256"],base=game.digest(source),
                importer=game.digest(LAB/"Tools/CargoDeck753/native.py"),command=game.digest(Path(__file__)))
    receipt = OUT/"native-ready.json"
    if not (OUT/"bundle/files.json").exists():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        exterior.OUT = OUT
        with stage_dependencies(files,texture_inputs):
            saved = OUT/"native"/rel
            if receipt.exists():
                assert game.read(OUT/"inputs.json") == pins and game.digest(saved) == game.read(receipt)[rel.as_posix()]
                shutil.copy2(saved,game.host/rel)
            else:
                for phase in ("import","reopen"):
                    attempt = 1
                    while (OUT/f"{phase}-{attempt}.log").exists():
                        attempt+=1
                    args = [str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
                            "-script="+str(Path(__file__).resolve()),*game.guard.FLAGS]
                    env = dict(os.environ, WF_MARK_PHASE=phase, WF_DECK_PHASE=phase, WF_DECK_LAB=str(LAB),
                               WF_VISUAL_STUDY_DIR=str(OUT), WAYFARER_COMMANDLET="1", PYTHONDONTWRITEBYTECODE="1")
                    with exterior.reserve("texture"):
                        game.run_tool(args, game.host, f"{phase}-{attempt}", OUT, env)
                    assert (OUT/f"mark-{phase}.json").is_file()
                assert game.read(OUT/"native-stock.json")[PART] == stock
                for prefix in ("native","mark"):
                    assert game.read(OUT/f"{prefix}-import.json") == game.read(OUT/f"{prefix}-reopen.json")
                saved.parent.mkdir(exist_ok=True,parents=True)
                shutil.copy2(game.host/rel,saved)
                game.write(OUT/"inputs.json",pins)
                game.write(receipt,{rel.as_posix():game.digest(saved)})
            game.write(OUT/"asset.json",dict(asset=asset,cookSinglePackageNoRefs=True))
            game.bundle(OUT,Path(asset[6:]),"K01WarmerHotIcon-"+game.digest(receipt)[:12],assets_only=True,
                        container_name="z"*60+"K01WarmSurfaceIcon_820_P")
    assert game.read(OUT/"inputs.json") == pins
    return packet(PRIOR/"mounted",OUT/"bundle",OUT/"mounted")


if __name__=="__main__":
    if phase:=os.environ.get("WF_MARK_PHASE"):
        editor(phase)
    else:
        from galley_upper_client import use_host_shell
        from service_wall_b3_client import background_scope
        if shell:=shutil.which("pwsh.exe"):
            os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
        use_host_shell()
        with background_scope(OUT,task="K01 warmer hazard symbol isolated model"):
            print(stage(),flush=True)
