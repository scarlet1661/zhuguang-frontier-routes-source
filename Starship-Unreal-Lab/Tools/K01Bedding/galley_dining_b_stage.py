"""Import the B galley and dining area together and cook one isolated MAIN809 overlay."""
import os
from pathlib import Path
import shutil
import sys

from service_wall_client import LAB, STUDY, exterior, game
from service_wall_b3_client import background_scope
from galley_upper_client import use_host_shell
from CargoDeck753.prepare import run_editor


OUT = STUDY / "galley-dining-b"
NATIVE = Path(__file__).with_name("galley_dining_b_native.py")
CONTAINER = "z" * 52 + "K01GalleyDiningB_811_P"


def collect():
    assets = {}
    inputs = {}
    fbx = OUT / "fbx"
    fbx.mkdir(parents=True, exist_ok=True)
    for area in ("galley", "meal"):
        model = OUT / area / "model"
        spec = model / "geometry.json"
        inputs[area] = game.digest(spec)
        for key, row in game.read(spec)["assets"].items():
            assert key not in assets and row["asset"].startswith("/Game/Wayfarer/Meshes/")
            mesh = model / "fbx" / (Path(row["asset"]).name + ".fbx")
            sha = game.digest(mesh)
            assert row.get("sha256", sha) == sha, mesh
            inputs[key] = sha
            shutil.copy2(mesh, fbx / mesh.name)
            assets[key] = row
    game.write(OUT / "geometry.json", {"assets": assets})
    return assets, inputs


def editor(phase):
    count = 1
    while (OUT / f"contact-{phase}-{count}.log").exists():
        count += 1
    args = [str(game.engine / "UnrealEditor-Cmd.exe"), game.project, "-run=pythonscript",
            "-script=" + str(NATIVE), *game.guard.FLAGS]
    done = OUT / f"contact-{phase}-{count}.done"
    env = dict(os.environ, WF_DECK_LAB=str(LAB), WF_VISUAL_STUDY_DIR=str(OUT), WF_GALLEY_STAGE_DONE=done.name,
               WF_DECK_PHASE=phase, WAYFARER_COMMANDLET="1", PYTHONDONTWRITEBYTECODE="1")
    env.pop("WF_VISUAL_STUDY_PART", None)
    with exterior.reserve("texture"):
        game.run_tool(args, game.host, f"contact-{phase}-{count}", OUT, env)
    assert done.is_file() and done.read_bytes() == b"ok", (phase, "Editor command did not finish")


def stage_contacts():
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    source = OUT / "contacts.json"
    contacts = game.read(source)
    files = exterior.dependencies({r["id"]: r["asset"] for r in contacts})
    inputs = {"commandlet": game.digest(NATIVE), "spec": game.digest(source),
              "stock": {r["id"]: game.digest(files[exterior.relative(r["asset"])]) for r in contacts}}
    pin = OUT / "contacts-pinned.json"
    if pin.exists():
        record = game.read(pin)
        assert record["inputs"] == inputs
        assert all(game.digest(OUT / "native" / f) == sha for f, sha in record["files"].items())
        return record["files"]
    exterior.OUT = OUT
    with exterior.stage(files):
        editor("import")
        editor("reopen")
        assert game.read(OUT / "contacts-import.json") == game.read(OUT / "contacts-reopen.json")
        saved = {}
        for row in contacts:
            rel = exterior.relative(row["asset"])
            target = OUT / "native" / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(game.host / rel, target)
            saved[rel.as_posix()] = game.digest(target)
    game.write(pin, {"inputs": inputs, "files": saved})
    return saved


def stage():
    contact_files = stage_contacts()
    assets, inputs = collect()
    paths = [row["asset"] for row in assets.values()] + [row["asset"] for row in game.read(OUT / "contacts.json")]
    inputs.update(contacts=game.digest(OUT / "contacts-pinned.json"),
                  visualImport=game.digest(LAB / "Tools/CargoDeck753/native.py"))
    assert len(set(paths)) == len(paths)
    materials = {row.get("bindings", {}).get(slot, "/Game/Wayfarer/Materials/Instances/MI_" + slot)
                 for row in assets.values() for slot in row["slots"]}
    files = exterior.dependencies(dict(enumerate([*paths, *sorted(materials)])))
    assert all(exterior.relative(asset) in files for asset in paths + list(materials))
    # MAIN760 replaced the stock door and handle at these paths. The B FBXs replace
    # both whole objects and were exported against the original one-slot meshes.
    history = LAB / "Automation/Evidence/YardBoom701/normal"
    recorded = {Path(row["backup"]): row["sha256"] for row in
                game.read(history / "host-restore-journal.json")["files"] if row.get("backup")}
    for part in ("part_00171", "part_01335"):
        rel = exterior.relative(assets[part]["asset"])
        original = history / "host-before" / rel
        assert game.digest(original) == recorded[original]
        files[rel] = original
    inputs["stock"] = {asset: game.digest(files[exterior.relative(asset)]) for asset in paths}
    for rel in contact_files:
        files[Path(rel)] = OUT / "native" / rel
    snapshot = OUT / "native-ready.json"
    pinned = OUT / "input-hashes.json"
    manifest = OUT / "bundle/files.json"
    if manifest.is_file():
        assert game.read(pinned) == inputs
        existing = game.read(manifest)
        assert set(existing) == {CONTAINER + suffix for suffix in (".utoc", ".ucas", ".pak")}
        assert all(game.digest(manifest.parent / f) == sha for f, sha in existing.items())
        return manifest
    exterior.OUT = OUT
    with exterior.stage(files):
        if snapshot.exists():
            assert game.read(pinned) == inputs
            for relative, expected in game.read(snapshot).items():
                source = OUT / "native" / relative
                assert game.digest(source) == expected
                shutil.copy2(source, game.host / relative)
        else:
            run_editor("import", OUT)
            run_editor("reopen", OUT)
            reopened = game.read(OUT / "native-reopen.json")
            assert game.read(OUT / "native-import.json") == reopened
            native = dict(contact_files)
            for key, row in assets.items():
                expected = {s: row.get("bindings", {}).get(s, "/Game/Wayfarer/Materials/Instances/MI_" + s)
                            for s in row["slots"]}
                assert dict(reopened[key]["materials"]) == expected, key
                asset = row["asset"]
                rel = exterior.relative(asset)
                target = OUT / "native" / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(game.host / rel, target)
                native[rel.as_posix()] = game.digest(target)
            game.write(pinned, inputs)
            game.write(snapshot, native)
        game.write(OUT / "asset.json", {"asset": paths[0], "cookSinglePackageNoRefs": True})
        game.bundle(OUT, Path(paths[0][6:]), "K01GalleyDining-" + game.digest(pinned)[:12],
                    assets_only=True, extra_assets=paths[1:], container_name=CONTAINER)
    return manifest


if __name__ == "__main__":
    shell = shutil.which("pwsh.exe")
    if shell:
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    with background_scope(OUT, task="K01 galley appliances and dining table isolated build"):
        print(stage_contacts() if sys.argv[1:] == ["--contacts"] else stage(), flush=True)
