"""Stage the cumulative mess desk and only the right breakfast's own mesh and finish."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import runpy
import shutil
import sys

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/K01Breakfast823"
FINISH = OUT / "finish"
BASE = LAB / "Automation/Evidence/K01DutyTablet822/normal/static.json"
STOCK = LAB / "Automation/Evidence/K01BeddingStudy/galley-dining-b/seat-b-fine"
MESH = "/Game/Wayfarer/Meshes/batch_001_part_00180"
MAT_SCRIPT = Path(__file__).with_name("breakfast_finish823.py")
MESH_SCRIPT = Path(__file__).with_name("breakfast_native823.py")
CONTAINER = "z" * 66 + "K01Breakfast_823_P"


def phases(kind, folder, script):
    from service_wall_client import exterior, game
    for phase in ("import", "reopen"):
        index = 1
        while (folder / f"{kind}-{phase}-{index}.log").exists():
            index += 1
        args = [str(game.engine / "UnrealEditor-Cmd.exe"), game.project, "-run=pythonscript",
                "-script="+str(script), *game.guard.FLAGS]
        env = dict(os.environ, WF_BREAKFAST_PHASE=phase, WAYFARER_COMMANDLET="1", PYTHONDONTWRITEBYTECODE="1")
        with exterior.reserve("texture"):
            game.run_tool(args, game.host, f"{kind}-{phase}-{index}", folder, env)
    assert game.read(folder / (kind+"-import.json")) == game.read(folder / (kind+"-reopen.json"))


def finish():
    import breakfast_finish823 as material
    from duty_tablet_stage import pinned, snapshot
    from service_wall_client import exterior, game
    inputs = dict(source=game.digest(MAT_SCRIPT), atlas=material.inputs())
    if not pinned(FINISH, inputs):
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        with ExitStack() as stack:
            for asset in material.ASSETS:
                rel = exterior.relative(asset)
                host = game.host / rel
                assert not host.exists() and not (LAB / rel).exists()
                host.parent.mkdir(parents=True,exist_ok=True)
                stack.callback(host.unlink,missing_ok=True)
            phases("materials",FINISH,Path(__file__).resolve())
            snapshot(material.ASSETS,FINISH,inputs)
    return {p:FINISH / "native" / exterior.relative(p) for p in material.ASSETS}


def stage():
    import breakfast_finish823 as material
    from duty_tablet_stage import pinned, snapshot
    from galley_dining_b_finish_stage import stage_dependencies
    from service_wall_client import exterior, game
    public = finish()
    for path, sha in game.read(STOCK / "textile/native-ready.json").items():
        source = STOCK / "textile/native" / path
        assert game.digest(source) == sha
        public["/Game/"+Path(path).relative_to("Content").with_suffix("").as_posix()] = source
    geometry = OUT / "model-r2/geometry.json"
    rows = game.read(geometry)["assets"]
    assert list(rows) == ["part_00180"]
    row = rows["part_00180"]
    old = dict(game.read(STOCK / "native-reopen.json")["materials"])
    removed = {"mat_0116","mat_0025","mat_0035"}
    assert row["asset"] == MESH and set(old) - set(row["bindings"]) == removed
    assert all(row["bindings"][k] == path for k,path in old.items() if k not in removed)
    assert set(row["bindings"].values()) - set(old.values()) == {material.MATERIAL}
    assert len(row["bindings"]) == len(old) - len(removed) + 1
    assert game.digest(geometry.parent/"fbx"/(Path(MESH).name+".fbx")) == row["sha256"]
    rel = exterior.relative(MESH)
    stock = STOCK / "native" / rel
    assert game.digest(stock) == game.read(STOCK/"native-ready.json")[rel.as_posix()]
    dependencies = exterior.dependencies(dict(enumerate([MESH,*sorted(set(old.values()) - public.keys())])))
    assert all(exterior.relative(p) in dependencies or p in public for p in old.values())
    dependencies[rel] = stock
    paths = [MESH, *material.ASSETS]
    manifest = OUT / "bundle/files.json"
    inputs = dict(geometry=game.digest(geometry), stock=game.digest(stock), finish=game.digest(FINISH/"native-ready.json"),
                  materialSources=game.digest(STOCK/"textile/native-ready.json"), commandlet=game.digest(MESH_SCRIPT),
                  base822=game.digest(BASE))
    saved = pinned(OUT, inputs)
    if not manifest.is_file():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        exterior.OUT = OUT
        with stage_dependencies(dependencies, public):
            if saved:
                shutil.copy2(OUT/"native"/rel,game.host/rel)
            else:
                phases("native",OUT,MESH_SCRIPT)
                snapshot([MESH],OUT,inputs)
            game.write(OUT/"asset.json", dict(asset=MESH,cookSinglePackageNoRefs=True))
            game.bundle(OUT,Path(MESH[6:]),"K01Breakfast823-"+game.digest(OUT/"native-ready.json")[:12],
                        assets_only=True, extra_assets=material.ASSETS, container_name=CONTAINER)
    contents = game.read(manifest)
    assert set(contents) == {CONTAINER+suffix for suffix in (".pak",".ucas",".utoc")}
    assert all(game.digest(manifest.parent / k) == v for k,v in contents.items())
    cooked = (manifest.parent/"io.txt").read_text("utf8").splitlines()
    names = {line.split(' "../../../HostProject/Content/')[1].strip('"').rsplit(".",1)[0] for line in cooked}
    assert names == {p[6:] for p in paths}
    game.write(OUT/"stage.json",dict(base=822, staticSHA=game.digest(BASE), delta=contents,
               mountedPackages=sorted(names), reopenedMesh=game.digest(OUT/"native-reopen.json"),
               reopenedFinish=game.digest(FINISH/"materials-reopen.json"),desktopInstalled=False))
    return manifest


def playable():
    from galley_open_client import prepare_playable
    from service_wall_client import game
    manifest = stage()
    base = game.read(BASE)
    prepare_playable(Path(base["exe"]), output=OUT,build_name="K01-Breakfast-A-"+game.digest(manifest)[:8],
                     release_manifest=BASE,overlay=manifest.parent)
    receipt = OUT / "playable.json"
    info = game.read(receipt)
    launcher = Path(base["root"]) / "逐光.exe"
    target = Path(info["workingDirectory"]) / launcher.name
    sha = base["hashes"][launcher.name]
    assert game.digest(launcher) == sha
    if not target.exists():
        shutil.copy2(launcher,target)
    assert game.digest(target) == sha
    game.write(receipt,dict(info,launcher=str(target),launcherSha256=sha,baseVersion=822))
    return target


if __name__ == "__main__":
    if phase := os.environ.get("WF_BREAKFAST_PHASE"):
        import unreal as ue
        assert Path(ue.Paths.project_dir()).resolve() == LAB / "Automation/Work/Release382Assets"
        assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
        record = runpy.run_path(str(MAT_SCRIPT))["editor_finishes"](phase)
        (FINISH / f"materials-{phase}.json").write_text(json.dumps(record,indent=2),encoding="utf8")
    else:
        from galley_upper_client import use_host_shell
        from service_wall_b3_client import background_scope
        if shell := shutil.which("pwsh.exe"):
            os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
        use_host_shell()
        with background_scope(OUT,task="K01 cumulative MAIN822 breakfast"):
            print({"materials":finish,"stage":stage,"playable":playable}[sys.argv[1]](),flush=True)
