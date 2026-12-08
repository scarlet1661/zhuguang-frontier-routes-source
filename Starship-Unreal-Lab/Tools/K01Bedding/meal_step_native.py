"""Assemble the selected dining tabletop and cabinet over the tested opening-appliance build."""
import os
from pathlib import Path
import shutil
import sys

from galley_dining_b_stage import OUT as BASE
from galley_upper_client import use_host_shell
from service_wall_b3_client import background_scope, packet
from service_wall_client import LAB, exterior, game


if __name__ == "__main__" and sys.argv[1:] not in ([], ["--flush"], ["--stepped"]):
    raise SystemExit("usage: meal_step_native.py [--flush|--stepped]")
FLUSH = sys.argv[1:] != ["--stepped"]
OUT = BASE / ("flush-cabinet" if FLUSH else "stepped-cabinet")
PRIOR = BASE / "open-doors/mounted"
NATIVE = Path(__file__).with_name("meal_step_native_editor.py")
CONTACTS = ["/Game/Wayfarer/Meshes/batch_017_contact_0201", "/Game/Wayfarer/Meshes/batch_017_contact_0202"]
PARTS = {"part_00180", "part_00181", "part_01362", "part_01363", "part_01364"}


def editor(phase):
    i = 1
    while (OUT / f"meal-{phase}-{i}.log").exists():
        i += 1
    name = f"meal-{phase}-{i}"
    args = [str(game.engine / "UnrealEditor-Cmd.exe"), game.project, "-run=pythonscript",
            "-script=" + str(NATIVE), *game.guard.FLAGS]
    env = dict(os.environ, WF_DECK_LAB=str(LAB), WF_DECK_PHASE=phase,
               WF_VISUAL_STUDY_DIR=str(OUT), WF_MEAL_DONE=name + ".done",
               WAYFARER_COMMANDLET="1", PYTHONDONTWRITEBYTECODE="1")
    env.pop("WF_VISUAL_STUDY_PART", None)
    with exterior.reserve("texture"):
        game.run_tool(args, game.host, name, OUT, env)
    assert (OUT / env["WF_MEAL_DONE"]).read_bytes() == b"ok", name


def stage():
    model = OUT / "model"
    changed = game.read(model / "geometry.json")["assets"]
    assert set(changed) == PARTS
    paths = [row["asset"] for row in changed.values()] + CONTACTS
    materials = {row.get("bindings", {}).get(slot, "/Game/Wayfarer/Materials/Instances/MI_" + slot)
                 for row in changed.values() for slot in row["slots"]}
    files = exterior.dependencies(dict(enumerate([*paths, *sorted(materials)])))
    rels = [exterior.relative(path) for path in paths]
    assert all(exterior.relative(path) in files for path in [*paths, *materials])
    base_hash = game.read(BASE / "native-ready.json")
    stock = game.read(BASE / "native-stock.json")
    templates = game.read(BASE / "input-hashes.json")["stock"]
    checked = {}
    inputs = dict(prior=game.digest(PRIOR / "files.json"), geometry=game.digest(model / "geometry.json"),
                  contactPlan=game.digest(model / "fixed-contact.json"), nativeScript=game.digest(NATIVE),
                  importer=game.digest(LAB / "Tools/CargoDeck753/native.py"), fbx={}, baseline={}, template={})
    (OUT / "fbx").mkdir(parents=True, exist_ok=True)
    for part, row in changed.items():
        asset = row["asset"]
        rel = exterior.relative(asset)
        first = stock[part]["materials"][0][0]
        assert first in row["slots"] and len(stock[part]["materials"]) == 1
        inputs["template"][part] = game.digest(files[rel])
        assert inputs["template"][part] == templates[asset]
        checked[part] = dict(row, sourceTriangles=sum(stock[part]["lods"][0]["counts"]), sourceSlots=[first])
        fbx = model / "fbx" / (rel.stem + ".fbx")
        inputs["fbx"][part] = game.digest(fbx)
        assert inputs["fbx"][part] == row["sha256"]
        shutil.copy2(fbx, OUT / "fbx" / fbx.name)
    for asset in paths:
        rel = exterior.relative(asset)
        archived = BASE / "native" / rel
        sha = game.digest(archived)
        assert base_hash[rel.as_posix()] == sha
        inputs["baseline"][asset] = sha
        if asset in CONTACTS:
            files[rel] = archived
    game.write(OUT / "geometry.json", {"assets": checked})
    saved = OUT / "native-ready.json"
    hashes = OUT / "input-hashes.json"
    if not (OUT / "bundle/files.json").exists():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        exterior.OUT = OUT
        with exterior.stage(files):
            if saved.exists():
                assert game.read(hashes) == inputs
                for rel, sha in game.read(saved).items():
                    archived = OUT / "native" / rel
                    assert game.digest(archived) == sha
                    shutil.copy2(archived, game.host / rel)
            else:
                editor("import")
                assert game.read(OUT / "native-stock.json") == {k: stock[k] for k in changed}
                editor("reopen")
                for prefix in ("native", "contacts"):
                    assert game.read(OUT / (prefix + "-import.json")) == game.read(OUT / (prefix + "-reopen.json"))
                reopened = game.read(OUT / "native-reopen.json")
                for part, row in changed.items():
                    expected = {s: row.get("bindings", {}).get(s, "/Game/Wayfarer/Materials/Instances/MI_" + s)
                                for s in row["slots"]}
                    assert dict(reopened[part]["materials"]) == expected
                pinned = {}
                for rel in rels:
                    target = OUT / "native" / rel
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(game.host / rel, target)
                    pinned[rel.as_posix()] = game.digest(target)
                game.write(hashes, inputs)
                game.write(saved, pinned)
            game.write(OUT / "asset.json", dict(asset=paths[0], cookSinglePackageNoRefs=True))
            prefix = "K01MealFlush" if FLUSH else "K01MealStep"
            container = "K01MealFlush_814_P" if FLUSH else "K01SteppedDining_814_P"
            game.bundle(OUT, Path(paths[0][6:]), prefix + "-" + game.digest(saved)[:12],
                        assets_only=True, extra_assets=paths[1:], container_name="z"*52 + container)
    assert game.read(hashes) == inputs
    return packet(PRIOR, OUT / "bundle", OUT / "mounted")


if __name__ == "__main__":
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    with background_scope(OUT, task="K01 dining cabinet isolated native acceptance"):
        print(stage(), flush=True)
