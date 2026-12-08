"""Mount the unlettered berth header in the isolated furnished Kestrel and photograph it."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import runpy
import shutil
import sys

LAB = Path(__file__).resolve().parents[2]
STUDY = LAB / "Automation/Evidence/K01BeddingStudy"
OUT = STUDY / "berth-header-plain-a"
BASE = STUDY / "berth-shelf-fold-a"
FOCUS = STUDY / "shelf-and-ceiling-a/projection-focus"
MASTER = "/Game/Wayfarer/K01BerthOptics/M_K01_BerthOptics"
SLIDE = "/Game/Wayfarer/K01BerthOptics/T_K01_BerthStarSlide"
MASK = "/Game/Wayfarer/K01GalleyUpperA/M_GalleyDoorRetired"
SIGNS = "/Game/Wayfarer/Runtime/FreightArt132/Signs/"


def retired():
    geometry = json.loads((OUT / "geometry.json").read_bytes())
    ids = set(geometry["retiredIds"])
    assert not ids.intersection(geometry["assets"])
    manifest = json.loads((LAB / "SourceData/import-manifest.json").read_bytes())
    paths = {r["id"]: "/Game/Wayfarer/Meshes/" + Path(r["fbx"]).stem + "_" + r["id"]
             for r in manifest["parts"] + manifest["labels"] if r["id"] in ids}
    assert paths.keys() == ids
    # These two labels use their own FreightArt replacement meshes in the furnished client.
    paths["text_part_01381"] = SIGNS + "SIGN_HabitatHeader"
    paths["text_part_01974"] = SIGNS + "SIGN_Access_24"
    return paths


def editor():
    import unreal as ue
    sys.path.insert(0, str(Path(__file__).parent))
    from berth_header_optics import update
    phase = os.environ["WF_DECK_PHASE"]
    assert Path(ue.Paths.project_dir()).resolve() == LAB / "Automation/Work/Release382Assets"
    assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
    update(OUT, phase)
    lib = ue.EditorAssetLibrary
    mask = lib.load_asset(MASK)
    assert mask.blend_mode == ue.BlendMode.BLEND_MASKED
    opacity = ue.MaterialEditingLibrary.get_material_property_input_node(mask, ue.MaterialProperty.MP_OPACITY_MASK)
    assert opacity.get_editor_property("r") == 0
    result = {}
    for key, name in retired().items():
        mesh = lib.load_asset(name)
        assert isinstance(mesh, ue.StaticMesh) and len(mesh.static_materials) > 0, name
        if phase == "import":
            for i in range(len(mesh.static_materials)):
                mesh.set_material(i, mask)
            assert lib.save_loaded_asset(mesh, False), name
        assert all(mesh.get_material(i) == mask for i in range(len(mesh.static_materials))), name
        result[key] = dict(asset=name, maskedSlots=len(mesh.static_materials))
    (OUT / f"retired-{phase}.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    runpy.run_path(str(LAB / "Tools/CargoDeck753/native.py"), run_name="__main__")


def stage():
    from service_wall_client import exterior, game
    assets = game.read(OUT / "geometry.json")["assets"]
    meshes = [r["asset"] for r in assets.values()]
    removed = list(retired().values())
    names = meshes + removed + [MASTER]
    shaders = [r.get("bindings", {}).get(s, "/Game/Wayfarer/Materials/Instances/MI_" + s)
               for r in assets.values() for s in r["slots"]]
    roof = game.read(STUDY / "shelf-and-ceiling-a/optics.json")["asset"]
    saved = {MASK: STUDY / "galley-upper-locker-a", MASTER: BASE, SLIDE: FOCUS}
    inputs = {p.name:game.digest(p) for p in [*sorted((OUT / "fbx").glob("*.fbx")), OUT / "geometry.json",
              LAB / "Tools/CargoDeck753/native.py", Path(__file__).with_name("berth_header_optics.py")]}
    for asset, source in saved.items():
        rel = exterior.relative(asset)
        inputs[asset] = game.digest(source / "native" / rel)
        assert inputs[asset] == game.read(source / "native-ready.json")[rel.as_posix()]
    if (OUT / "bundle/files.json").exists():
        assert game.read(OUT / "input-hashes.json") == inputs
        return
    originals = exterior.dependencies(dict(enumerate(meshes + removed + shaders + [roof])))
    assert all(exterior.relative(n) in originals for n in meshes + removed)
    exterior.OUT = OUT
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(originals))
        for asset, source in saved.items():
            rel = exterior.relative(asset)
            dest = game.host / rel
            assert not dest.exists() and not (LAB / rel).exists(), dest
            dest.parent.mkdir(exist_ok=True, parents=True)
            stack.callback(dest.unlink, missing_ok=True)
            shutil.copy2(source / "native" / rel, dest)
        ready = OUT / "native-ready.json"
        if ready.exists():
            assert game.read(OUT / "input-hashes.json") == inputs
            for rel, sha in game.read(ready).items():
                assert game.digest(OUT / "native" / rel) == sha
                shutil.copy2(OUT / "native" / rel, game.host / rel)
        else:
            for phase in ("import", "reopen"):
                n = 1
                while (OUT / f"header-{phase}-{n}.log").exists():
                    n += 1
                env = dict(os.environ, WF_DECK_LAB=str(LAB), WF_VISUAL_STUDY_DIR=str(OUT),
                           WF_DECK_PHASE=phase, WAYFARER_COMMANDLET="1", PYTHONDONTWRITEBYTECODE="1")
                args = [str(game.engine / "UnrealEditor-Cmd.exe"), game.project, "-run=pythonscript",
                        "-script=" + str(Path(__file__)), *game.guard.FLAGS]
                with exterior.reserve("texture"):
                    game.run_tool(args, game.host, f"header-{phase}-{n}", OUT, env)
            for tag in ("native", "retired", "relocated-optics"):
                assert game.read(OUT / f"{tag}-import.json") == game.read(OUT / f"{tag}-reopen.json")
            assert game.digest(OUT / "geometry.json") == inputs["geometry.json"], "Model changed during isolated import"
            assert all(game.digest(p) == inputs[p.name] for p in (OUT / "fbx").glob("*.fbx"))
            hashed = {}
            for name in names:
                rel = exterior.relative(name)
                dest = OUT / "native" / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(game.host / rel, dest)
                hashed[rel.as_posix()] = game.digest(dest)
            game.write(OUT / "input-hashes.json", inputs)
            game.write(ready, hashed)
        game.write(OUT / "asset.json", dict(asset=meshes[0], cookSinglePackageNoRefs=True))
        cook = "K01BerthPlainHeaderCook-" + inputs["geometry.json"][:8]
        game.bundle(OUT, Path(meshes[0][6:]), cook, assets_only=True,
                    extra_assets=names[1:], container_name="z"*42+"K01BerthPlainHeader_802_P")


def mount():
    from service_wall_client import game
    import berth_fold_a_client as folded
    folded.OUT = OUT
    base = BASE / "mounted-r2"
    active = game.read(base / "files.json")
    excluded = {Path(k).stem for k in game.read(OUT / "native-ready.json")}
    retained = []
    skip = set()
    for src in [BASE / "bundle", BASE / "fixture-correction/bundle"]:
        previous = game.read(src / "files.json")
        assert all(active[n] == sha for n, sha in previous.items())
        stems = {Path(v.split('"')[3]).stem for v in (src / "io.txt").read_text("utf8").splitlines()}
        if stems & excluded:
            skip.update(previous)
            if stems - excluded:
                retained.append(folded.repack(src, excluded, src.parent.name))
    folder = OUT / "mounted"
    folder.mkdir(parents=True, exist_ok=True)
    result = {}
    for src, omitted in [(base, skip), *((path, set()) for path in retained + [OUT / "bundle"])]:
        for n, sha in game.read(src / "files.json").items():
            if n in omitted:
                continue
            assert n not in result and game.digest(src / n) == sha
            if not (folder / n).exists():
                os.link(src / n, folder / n)
            assert game.digest(folder / n) == sha
            result[n] = sha
    game.write(folder / "files.json", result)
    return folder


def photo(height, upper, previous_shipping=None, expected_sample=None):
    from service_wall_client import exterior, game, SEED
    obs = STUDY / ("berth-shelf-and-overhead-concepts/reference/observer" if upper else "berth-reading-lamp-c/observer")
    suffix = Path("upper" if upper else "") / str(height)
    previous = (previous_shipping or (BASE / "shipping-r2")) / suffix
    target = OUT / "shipping" / suffix
    ref = game.read(previous / "captures.json")
    build = game.read(obs / "build.json")
    binary = obs / build["binary"]
    assert build["hostRestored"] and build["sha256"] == game.digest(binary) == ref["clientSha256"]
    assets = game.read(OUT / "geometry.json")["assets"]
    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        for row, original in zip(metrics["samples"], ref["samples"], strict=True):
            baseline = dict(original)
            baseline["partTriangles"] = {k:assets[k]["triangles"] if k in assets else v
                                          for k,v in original["partTriangles"].items()}
            if expected_sample:
                expected_sample(baseline)
            assert row == baseline, (row, baseline)
    overlay = OUT / "mounted"
    assert game.read(OUT / "input-hashes.json")["geometry.json"] == game.digest(OUT / "geometry.json")
    pins = dict(mount=game.digest(overlay / "files.json"), reference=game.digest(previous / "captures.json"),
                seed=game.digest(SEED), client=build["sha256"])
    if not (target / "captures.json").exists():
        exterior.observe_stop_request()
        game.capture("Distribution725", binary=binary, folder=target, bundle_dir=overlay, height=height, seed=SEED,
                     base_version=786, fixed_step=True, expected_images=list(ref["images"]), distribution_check=check)
        game.write(target / "header-inputs.json", pins)
    assert game.read(target / "header-inputs.json") == pins
    check(game.read(target / "phase-110.json")["presentationMetrics"])
    result = game.read(target / "captures.json")
    safe = game.read(target / "client-safety.json")
    assert safe["windows"] == safe["endpoints"] == safe["exitCode"] == 0
    for n, sha in result["images"].items():
        assert game.digest(target / n) == sha and game.digest(previous / n) == ref["images"][n]
    return dict(before=str(previous), after=str(target), images=result["images"])


def main():
    from galley_upper_client import use_host_shell
    from service_wall_client import game
    from service_wall_b3_client import background_scope
    use_host_shell()
    OUT.mkdir(exist_ok=True, parents=True)
    with background_scope(OUT, task="K01 isolated unlettered berth header"):
        stage()
        mount()
        pairs = {}
        for h, upper in ((720,False), (720,True), (1080,False)):
            key = ("upper-" if upper else "berth-") + str(h)
            pairs[key] = photo(h, upper)
            print(key, pairs[key]["images"], flush=True)
        game.write(OUT / "paired.json", dict(captures=pairs, desktopInstalled=False, rollback=str(BASE/"mounted-r2")))


if __name__ == "__main__":
    if os.environ.get("WF_DECK_PHASE"):
        editor()
    else:
        main()
