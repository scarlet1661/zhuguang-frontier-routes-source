"""Stage the C warming surface over the A2 mess in the isolated host."""
import argparse
from contextlib import ExitStack
import os
from pathlib import Path
import shutil

from galley_dining_b_finish_stage import stage_dependencies
from galley_open_client import LAB, game, exterior
from galley_upper_client import use_host_shell
from mess_wall_a2_client import OUT as PREVIOUS, PRINTS
from mess_warming_c_gratin import MATERIAL, TEXTURE
from service_wall_b3_client import background_scope, packet


OUT = PREVIOUS.parent / "mess-warming-c"
PART = "part_00197"
CONTAINER = "z" * 58 + "K01MessWarmingC_819_P"
COMMANDLET = Path(__file__).with_name("mess_warming_c_gratin.py")


def editor(phase):
    attempt = 1
    while (OUT / f"{phase}-{attempt}.log").exists():
        attempt += 1
    args = [str(game.engine / "UnrealEditor-Cmd.exe"), game.project, "-run=pythonscript",
            "-script=" + str(COMMANDLET.resolve()), *game.guard.FLAGS]
    env = dict(os.environ, WF_DECK_LAB=str(LAB), WF_VISUAL_STUDY_DIR=str(OUT), WF_DECK_PHASE=phase,
               WAYFARER_COMMANDLET="1", PYTHONDONTWRITEBYTECODE="1")
    with exterior.reserve("texture"):
        game.run_tool(args, game.host, f"{phase}-{attempt}", OUT, env)
    assert (OUT / f"native-{phase}.json").is_file()


def stage():
    spec = OUT / "model/geometry.json"
    assets = game.read(spec)["assets"]
    row = assets[PART]
    asset = row["asset"]
    assert set(assets) == {PART} and asset == "/Game/Wayfarer/Meshes/batch_001_part_00197"
    slots = {s: row.get("bindings", {}).get(s, "/Game/Wayfarer/Materials/Instances/MI_" + s) for s in row["slots"]}
    assert slots["K01_Gratin"] == MATERIAL
    private = {}
    for rel, sha in game.read(PRINTS / "native-ready.json").items():
        source = PRINTS / "native" / rel
        assert game.digest(source) == sha
        name = Path(rel).relative_to("Content").with_suffix("").as_posix()
        private["/Game/" + name] = source
    shared = set(slots.values()) - {MATERIAL} - private.keys()
    files = exterior.dependencies(dict(enumerate([asset, *sorted(shared)])))
    rel = exterior.relative(asset)
    base = PREVIOUS / "native" / rel
    stock = game.read(PREVIOUS / "native-reopen.json")[PART]
    assert game.digest(base) == game.read(PREVIOUS / "native-ready.json")[rel.as_posix()]
    assert row["sourceSlots"] == [m[0] for m in stock["materials"]]
    assert row["sourceTriangles"] == sum(stock["lods"][0]["counts"])
    assert all(exterior.relative(p) in files for p in shared)
    files[rel] = base
    fbx = spec.parent / "fbx" / (rel.stem + ".fbx")
    assert game.digest(fbx) == row["sha256"]
    (OUT / "fbx").mkdir(exist_ok=True)
    shutil.copy2(fbx, OUT / "fbx" / fbx.name)
    shutil.copy2(spec, OUT / "geometry.json")
    pins = dict(model=game.digest(spec), mesh=row["sha256"], stock=game.digest(base), native=game.digest(COMMANDLET),
                importer=game.digest(LAB / "Tools/CargoDeck753/native.py"), image=game.digest(OUT / "finish/T_K01_Gratin.png"),
                prints=game.digest(PRINTS / "native-ready.json"))
    ready = OUT / "native-ready.json"
    if not (OUT / "bundle/files.json").exists():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        exterior.OUT = OUT
        with ExitStack() as stack:
            stack.enter_context(stage_dependencies(files, private))
            paths = [rel, exterior.relative(MATERIAL), exterior.relative(TEXTURE)]
            for target in paths[1:]:
                dest = game.host / target
                assert not dest.exists() and not (LAB / target).exists(), target
                dest.parent.mkdir(exist_ok=True, parents=True)
                stack.callback(dest.unlink, missing_ok=True)
            if ready.exists():
                assert game.read(OUT / "input-hashes.json") == pins
                receipt = game.read(ready)
                for path in paths:
                    src = OUT / "native" / path
                    assert game.digest(src) == receipt[path.as_posix()]
                    shutil.copy2(src, game.host / path)
            else:
                editor("import")
                editor("reopen")
                assert game.read(OUT / "native-stock.json")[PART] == stock
                reopened = game.read(OUT / "native-reopen.json")
                assert reopened == game.read(OUT / "native-import.json")
                assert dict(reopened[PART]["materials"]) == slots
                assert game.read(OUT / "gratin-reopen.json") == game.read(OUT / "gratin-import.json")
                saved = {}
                for path in paths:
                    src = OUT / "native" / path
                    src.parent.mkdir(exist_ok=True, parents=True)
                    shutil.copy2(game.host / path, src)
                    saved[path.as_posix()] = game.digest(src)
                game.write(OUT / "input-hashes.json", pins)
                game.write(ready, saved)
            game.write(OUT / "asset.json", dict(asset=asset, cookSinglePackageNoRefs=True))
            game.bundle(OUT, Path(asset[6:]), "K01MessWarmingC-" + game.digest(ready)[:12], assets_only=True,
                        extra_assets=(MATERIAL, TEXTURE), container_name=CONTAINER)
    assert game.read(OUT / "input-hashes.json") == pins
    return packet(PREVIOUS / "mounted", OUT / "bundle", OUT / "mounted")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("stage",))
    parser.parse_args()
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    with background_scope(OUT, task="K01 isolated C mess warming surface"):
        print(stage(), flush=True)
