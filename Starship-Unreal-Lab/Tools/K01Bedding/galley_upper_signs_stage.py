"""Isolate the approved K-01 upper geometry and the removable, render-only door fittings."""
from contextlib import ExitStack
import os
from pathlib import Path
import shutil

from service_wall_client import LAB, exterior, game


BASE = "/Game/Wayfarer/Meshes/"
RETIRED = {
    "galleyPlaque": "/Game/Wayfarer/Runtime/FreightArt132/Signs/SIGN_Galley",
    "terminalTitle": BASE + "batch_015_text_part_02558",
    **{f"terminal_{i}": BASE + f"batch_013_part_{i}" for i in ("02554","02555","02556","02563","02564")},
}
PRIVATE_MASK = "/Game/Wayfarer/K01GalleyUpperA/M_GalleyDoorRetired"
SCRIPT = Path(__file__).with_name("galley_upper_signs_native.py")


def editor(phase, output):
    attempt = 1
    while (output / f"upper-{phase}-{attempt}.log").exists() or (output / f"upper-{phase}-{attempt}-safety.json").exists():
        attempt += 1
    args = [str(game.engine / "UnrealEditor-Cmd.exe"), game.project, "-run=pythonscript",
            "-script=" + str(SCRIPT), *game.guard.FLAGS]
    env = dict(os.environ, WF_DECK_LAB=str(LAB), WF_VISUAL_STUDY_DIR=str(output),
               WF_DECK_PHASE=phase, WAYFARER_COMMANDLET="1", PYTHONDONTWRITEBYTECODE="1")
    with exterior.reserve("texture"):
        game.run_tool(args, game.host, f"upper-{phase}-{attempt}", output, env)
    assert (output / f"removal-{phase}.json").is_file()


def stage(output, cook_name, container):
    output = Path(output).resolve()
    assert output.is_relative_to((LAB / "Automation/Evidence").resolve())
    exterior.OUT = output
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    geo = game.read(output / "geometry.json")["assets"]
    geometry = {part: row["asset"] for part, row in geo.items()}
    assert not set(geometry.values()).intersection(RETIRED.values())
    material_paths = {s: "/Game/Wayfarer/Materials/Instances/MI_" + s
                      for row in geo.values() for s in row["slots"]}
    # The caller can supply private material bindings already present in the lab.
    for row in geo.values():
        material_paths.update({p: p for p in row.get("bindings", {}).values()})
    spec = {"privateMaterial": PRIVATE_MASK, "retiredMeshes": RETIRED}
    game.write(output / "retired-galley-signs.json", spec)
    stock_paths = list(geometry.values()) + list(RETIRED.values())
    paths = stock_paths + [PRIVATE_MASK]
    dependencies = exterior.dependencies(geometry | RETIRED | material_paths)
    assert all(exterior.relative(p) in dependencies for p in stock_paths)
    inputs = {p.name: game.digest(p) for p in [output / "geometry.json", output / "retired-galley-signs.json",
              SCRIPT, LAB / "Tools/CargoDeck753/native.py", *(output / "fbx").glob("*.fbx")]}
    inputs["retiredStock"] = {p: game.digest(LAB / exterior.relative(p)) for p in RETIRED.values()}
    checkpoint = output / "upper-native-pinned.json"
    if (output / "bundle/files.json").exists():
        assert game.read(checkpoint)["inputs"] == inputs
        return
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(dependencies))
        private = game.host / exterior.relative(PRIVATE_MASK)
        assert private.resolve().is_relative_to((game.host / "Content").resolve())
        assert not private.exists() and not (LAB / exterior.relative(PRIVATE_MASK)).exists()
        private.parent.mkdir(parents=True, exist_ok=True)
        stack.callback(private.unlink, missing_ok=True)
        if checkpoint.exists():
            saved = game.read(checkpoint)
            assert saved["inputs"] == inputs
            for rel, sha in saved["native"].items():
                source = output / "native" / rel
                assert game.digest(source) == sha
                shutil.copy2(source, game.host / rel)
        else:
            editor("import", output)
            editor("reopen", output)
            for prefix in ("native", "removal"):
                assert game.read(output / f"{prefix}-import.json") == game.read(output / f"{prefix}-reopen.json")
            native = {}
            for asset in paths:
                rel = exterior.relative(asset)
                dest = output / "native" / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(game.host / rel, dest)
                native[rel.as_posix()] = game.digest(dest)
            game.write(checkpoint, {"inputs": inputs, "native": native})
            game.write(output / "native-ready.json", native)
        game.write(output / "asset.json", {"asset": paths[0], "cookSinglePackageNoRefs": True})
        game.bundle(output, Path(paths[0][6:]), cook_name, assets_only=True, extra_assets=paths[1:],
                    container_name=container)