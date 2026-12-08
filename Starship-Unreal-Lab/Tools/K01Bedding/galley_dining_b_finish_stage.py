"""Reimport only the B cookware finish on top of its accepted native meshes."""
from contextlib import contextmanager, ExitStack
import os
from pathlib import Path
import shutil

from galley_dining_b_stage import OUT as BASE
from CargoDeck753.prepare import run_editor
from galley_upper_client import use_host_shell
from service_wall_b3_client import background_scope, packet
from service_wall_client import LAB, exterior, game


OUT = BASE / "finish"
CONTAINER = "z" * 52 + "K01GalleyDiningFinishB_812_P"


@contextmanager
def stage_dependencies(files, published):
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(files))
        for name, source in published.items():
            rel = exterior.relative(name)
            dest = game.host / rel
            assert rel not in files and not (LAB / rel).exists()
            if dest.exists():
                assert game.digest(dest) == game.digest(source)
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                stack.callback(dest.unlink, missing_ok=True)
                shutil.copy2(source, dest)
        yield


def stage(base=BASE, output=OUT, underlay=BASE / "bundle", cook_name="K01GalleyFinish",
          container=CONTAINER, *, published_dependencies=None):
    model = output / "model"
    spec = model / "geometry.json"
    changed = game.read(spec)["assets"]
    stock = game.read(base / "native-reopen.json")
    original = game.read(base / "native-ready.json")
    assert changed and changed.keys() <= stock.keys()
    paths = [row["asset"] for row in changed.values()]
    materials = {p for key in changed for _, p in stock[key]["materials"]}
    for row in changed.values():
        materials.update(row.get("bindings", {}).get(s, "/Game/Wayfarer/Materials/Instances/MI_" + s)
                         for s in row["slots"])
    files = exterior.dependencies(dict(enumerate([*paths, *sorted(materials)])))
    published = published_dependencies or {}
    assert all(exterior.relative(p) in files or p in published for p in paths + list(materials))
    inputs = {"geometry": game.digest(spec), "stock": {}, "models": {},
              "nativeCommandlet": game.digest(LAB / "Tools/CargoDeck753/native.py")}
    if published:
        inputs["publishedDependencies"] = {p: game.digest(src) for p, src in published.items()}
    (output / "fbx").mkdir(parents=True, exist_ok=True)
    shutil.copy2(spec, output / "geometry.json")
    for part, row in changed.items():
        rel = exterior.relative(row["asset"])
        inputs["stock"][part] = original[rel.as_posix()]
        source = base / "native" / rel
        assert game.digest(source) == inputs["stock"][part]
        files[rel] = source
        assert row["sourceTriangles"] == sum(stock[part]["lods"][0]["counts"])
        assert row["sourceSlots"] == [r[0] for r in stock[part]["materials"]]
        fbx = model / "fbx" / (rel.stem + ".fbx")
        inputs["models"][part] = game.digest(fbx)
        assert inputs["models"][part] == row["sha256"]
        shutil.copy2(fbx, output / "fbx" / fbx.name)
    final = output / "bundle/files.json"
    pin = output / "native-ready.json"
    if not final.exists():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        exterior.OUT = output
        with stage_dependencies(files, published):
            if pin.exists():
                assert game.read(output / "input-hashes.json") == inputs
                for rel, sha in game.read(pin).items():
                    source = output / "native" / rel
                    assert game.digest(source) == sha
                    shutil.copy2(source, game.host / rel)
            else:
                run_editor("import", output)
                assert game.read(output / "native-stock.json") == {k: stock[k] for k in changed}
                run_editor("reopen", output)
                reopened = game.read(output / "native-reopen.json")
                assert reopened == game.read(output / "native-import.json")
                saved = {}
                for key, row in changed.items():
                    expected = {s: row.get("bindings", {}).get(s, "/Game/Wayfarer/Materials/Instances/MI_" + s)
                                for s in row["slots"]}
                    assert dict(reopened[key]["materials"]) == expected
                    rel = exterior.relative(row["asset"])
                    target = output / "native" / rel
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(game.host / rel, target)
                    saved[rel.as_posix()] = game.digest(target)
                game.write(output / "input-hashes.json", inputs)
                game.write(pin, saved)
            game.write(output / "asset.json", {"asset": paths[0], "cookSinglePackageNoRefs": True})
            game.bundle(output, Path(paths[0][6:]), cook_name + "-" + game.digest(pin)[:12],
                        assets_only=True, extra_assets=paths[1:], container_name=container)
    assert game.read(output / "input-hashes.json") == inputs
    return packet(underlay, output / "bundle", output / "mounted")


if __name__ == "__main__":
    shell = shutil.which("pwsh.exe")
    if shell:
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    with background_scope(OUT, task="K01 original B plus isolated galley finish"):
        print(stage(), flush=True)
