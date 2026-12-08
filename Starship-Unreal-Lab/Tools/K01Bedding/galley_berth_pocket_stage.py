"""Cook the approved C joinery as a single isolated overlay on the MAIN809 galley."""
import os
from pathlib import Path
import shutil
import argparse

from service_wall_client import LAB, STUDY, exterior, game
from CargoDeck753.prepare import run_editor
from galley_upper_client import use_host_shell
from service_wall_b3_client import background_scope

OUT = STUDY / "galley-berth-pocket-c"
ORIGINAL = STUDY / "living-service-wall-b/a1-flush-panels"
PART = "part_00199"
ASSET = "/Game/Wayfarer/Meshes/batch_001_part_00199"
CONTAINER = "z" * 48 + "K01GalleyBerthPocketC_810_P"


def stage(output=OUT):
    model = output / "model"
    name = Path(ASSET).name
    source = model / "fbx" / (name + ".fbx")
    geometry = game.read(model / "geometry.json")
    assert set(geometry["assets"]) == {PART}
    row = geometry["assets"][PART]
    assert row["asset"] == ASSET and row["sha256"] == game.digest(source)
    old = game.read(ORIGINAL / "native-reopen.json")[PART]
    assert row["sourceTriangles"] == sum(old["lods"][0]["counts"]) == 496
    assert row["sourceSlots"] == [slot[0] for slot in old["materials"]]
    rel = exterior.relative(ASSET)
    baseline = ORIGINAL / "native" / rel
    assert game.digest(baseline) == game.read(ORIGINAL / "native-ready.json")[rel.as_posix()]
    materials = [row.get("bindings", {}).get(slot, "/Game/Wayfarer/Materials/Instances/MI_" + slot)
                 for slot in row["slots"]]
    deps = exterior.dependencies(dict(enumerate([ASSET, *materials])))
    assert all(exterior.relative(mat) in deps for mat in materials)
    deps[rel] = baseline
    hashes = dict(model=row["sha256"], geometry=game.digest(model / "geometry.json"),
                  baseline=game.digest(baseline), commandlet=game.digest(LAB / "Tools/CargoDeck753/native.py"))
    imported = output / "native-ready.json"
    isolated = output / "native" / rel
    package = output / "bundle/files.json"
    if package.exists():
        assert game.read(output / "input-hashes.json") == hashes
        assert game.digest(isolated) == game.read(imported)[rel.as_posix()]
        assert all(game.digest(package.parent / n) == h for n,h in game.read(package).items())
        return package.parent

    exterior.OUT = output
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    (output / "fbx").mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, output / "fbx" / source.name)
    game.write(output / "geometry.json", geometry)
    with exterior.stage(deps):
        if imported.exists():
            assert game.read(output / "input-hashes.json") == hashes
            assert game.digest(isolated) == game.read(imported)[rel.as_posix()]
            shutil.copy2(isolated, game.host / rel)
        else:
            for phase in ("import", "reopen"):
                run_editor(phase, output)
            assert game.read(output / "native-stock.json")[PART] == old
            actual = game.read(output / "native-reopen.json")
            assert actual == game.read(output / "native-import.json")
            assert dict(actual[PART]["materials"]) == dict(zip(row["slots"], materials, strict=True))
            isolated.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(game.host / rel, isolated)
            game.write(output / "input-hashes.json", hashes)
            game.write(imported, {rel.as_posix():game.digest(isolated)})
        game.write(output / "asset.json", dict(asset=ASSET, cookSinglePackageNoRefs=True))
        game.bundle(output, Path(ASSET[6:]), "K01GalleyBerthPocket-" + hashes["model"][:12],
                    assets_only=True, container_name=CONTAINER)
    return package.parent


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--fitted", dest="variant", action="store_const", const="fitted",
                           help="stage the revised fitting as a separate overlay")
    selection.add_argument("--board-rack", dest="variant", action="store_const", const="board-rack-b",
                           help="stage the fitted joinery with the two cutting boards")
    args = parser.parse_args()
    output = OUT / args.variant if args.variant else OUT
    shell = shutil.which("pwsh.exe")
    if shell:
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    with background_scope(output, task="K01 galley and berth pocket C isolated asset"):
        print(stage(output), flush=True)
