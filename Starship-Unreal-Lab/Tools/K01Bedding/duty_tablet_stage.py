"""Cook the K-01 duty tablet and mount it on the complete MAIN821 Shipping content."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import runpy
import shutil
import sys


LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/K01DutyTablet822"
FINISH = OUT / "finish"
BASE = LAB / "Automation/Evidence/VesselSwitch821/normal/static.json"
FOLDER = "/Game/Wayfarer/K01DutyTablet"
SCREEN_SCRIPT = Path(__file__).with_name("duty_tablet_screen.py")
IMPORTER = LAB / "Tools/CargoDeck753/native.py"
MESHES = {f"part_{i:05}": f"/Game/Wayfarer/Meshes/batch_{batch:03}_part_{i:05}"
          for batch, parts in ((1, (193, 194)), (6, (1365, 1366, 1367)), (7, (1368, 1369, 1370)))
          for i in parts}
FINISHES = {
    "Graphite": ((.054, .061, .065), .52, .39),
    "Grip": ((.047, .069, .048), .04, .71),
    "Edge": ((.25, .263, .255), .83, .35),
    "Amber": ((.72, .291, .055), .17, .42),
    "Brass": ((.54, .32, .098), .76, .32),
}
COATS = {k: FOLDER + "/M_K01_Tablet" + k for k in FINISHES}
SCREEN = FOLDER + "/M_K01_DutyScreen"
TEXTURE = FOLDER + "/T_K01_DutyScreen"
FINISH_ASSETS = [*COATS.values(), SCREEN, TEXTURE]
CONTAINER = "z" * 65 + "K01DutyTablet_822_P"


def editor_finishes(phase):
    import unreal as ue
    runpy.run_path(str(SCREEN_SCRIPT))["editor_screen"](phase)
    edit = ue.MaterialEditingLibrary
    lib = ue.EditorAssetLibrary
    prop = ue.MaterialProperty
    report = {}
    for role, (rgb, metallic, roughness) in FINISHES.items():
        name = COATS[role]
        scalars = ((prop.MP_METALLIC, metallic), (prop.MP_ROUGHNESS, roughness))
        if phase == "import":
            assert not lib.does_asset_exist(name), name
            mat = ue.AssetToolsHelpers.get_asset_tools().create_asset(
                name.rsplit("/", 1)[1], FOLDER, ue.Material, ue.MaterialFactoryNew())
            albedo = edit.create_material_expression(mat, ue.MaterialExpressionConstant3Vector)
            albedo.set_editor_property("constant", ue.LinearColor(*rgb, 1.))
            assert edit.connect_material_property(albedo, "", prop.MP_BASE_COLOR)
            for output, value in scalars:
                node = edit.create_material_expression(mat, ue.MaterialExpressionConstant)
                node.set_editor_property("r", value)
                assert edit.connect_material_property(node, "", output)
            edit.recompile_material(mat)
            assert lib.save_loaded_asset(mat, False)
        mat = lib.load_asset(name)
        colour = edit.get_material_property_input_node(mat, prop.MP_BASE_COLOR).constant
        assert max(abs(a-b) for a, b in zip((colour.r, colour.g, colour.b), rgb)) < 1e-5
        for output, value in scalars:
            assert abs(edit.get_material_property_input_node(mat, output).r - value) < 1e-5
        report[name] = dict(linearBaseColour=rgb, metallic=metallic, roughness=roughness)
    report[SCREEN] = dict(texture=TEXTURE, dimensions=[1024, 512])
    return report


def editor_meshes(phase, evidence=OUT):
    import unreal as ue
    runpy.run_path(str(IMPORTER), run_name="__main__")
    geometry = json.loads((evidence / "geometry.json").read_bytes())["assets"]
    sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)
    report = {}
    for key, row in geometry.items():
        mesh = ue.EditorAssetLibrary.load_asset(row["asset"])
        slots = [str(slot.material_slot_name) for slot in mesh.static_materials]
        expected = row["sectionTrianglesBySlot"]
        counts = [len(ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, i)[1]) // 3
                  for i in range(mesh.get_num_sections(0))]
        assert sorted(counts) == sorted(expected.values()), (key, counts, expected)
        def materials():
            return [slots[sub.get_lod_material_slot(mesh, 0, i)] for i in range(len(counts))]
        mapped = materials()
        if dict(zip(mapped, counts)) != expected and phase == "import":
            # BuildSettings may retain a stock section's one-slot assignment.
            # Use the just-imported FBX sections as the material authority.
            source = ue.EditorAssetLibrary.load_asset("/Game/K01CargoDeck753Work/Src_" + mesh.get_name())
            source_slots = [str(s.get_editor_property("imported_material_slot_name")) for s in source.static_materials]
            for index, count in enumerate(counts):
                src_geometry = ue.ProceduralMeshLibrary.get_section_from_static_mesh(source, 0, index)
                dest_geometry = ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, index)
                assert list(src_geometry[0]) == list(dest_geometry[0]) and list(src_geometry[1]) == list(dest_geometry[1])
                name = source_slots[sub.get_lod_material_slot(source, 0, index)]
                assert expected[name] == count
                sub.set_lod_material_slot(mesh, slots.index(name), 0, index)
            assert ue.EditorAssetLibrary.save_loaded_asset(mesh, False)
            mapped = materials()
        assert dict(zip(mapped, counts)) == expected, (key, mapped, counts, expected)
        assert dict((str(s.material_slot_name), s.material_interface.get_path_name().split(".")[0])
                    for s in mesh.static_materials) == row["bindings"]
        report[key] = dict(sections=mapped, triangles=counts, bindings=row["bindings"])
    return report


def run_phases(target, kind):
    from service_wall_client import exterior, game
    for phase in ("import", "reopen"):
        attempt = 1
        while (target / f"{kind}-{phase}-{attempt}.log").exists():
            attempt += 1
        name = f"{kind}-{phase}-{attempt}"
        done = target / (name + ".json")
        args = [str(game.engine / "UnrealEditor-Cmd.exe"), game.project, "-run=pythonscript",
                "-script=" + str(Path(__file__).resolve()), *game.guard.FLAGS]
        env = dict(os.environ, WF_TABLET_KIND=kind, WF_TABLET_DONE=str(done), WF_DECK_LAB=str(LAB),
                   WF_DECK_PHASE=phase, WF_VISUAL_STUDY_DIR=str(OUT), WAYFARER_COMMANDLET="1")
        with exterior.reserve("texture"):
            game.run_tool(args, game.host, name, target, env)
        report = game.read(done)
        game.write(target / f"{kind}-{phase}.json", report)
    assert game.read(target / (kind + "-import.json")) == game.read(target / (kind + "-reopen.json"))


def snapshot(paths, target, inputs):
    from service_wall_client import exterior, game
    files = {}
    for name in paths:
        rel = exterior.relative(name)
        native = target / "native" / rel
        native.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(game.host / rel, native)
        files[rel.as_posix()] = game.digest(native)
    game.write(target / "inputs.json", inputs)
    game.write(target / "native-ready.json", files)


def pinned(target, inputs):
    from service_wall_client import game
    if not (target / "native-ready.json").is_file():
        return False
    assert game.read(target / "inputs.json") == inputs
    assert all(game.digest(target / "native" / rel) == sha
               for rel, sha in game.read(target / "native-ready.json").items())
    return True


def finishes():
    from service_wall_client import exterior, game
    inputs = dict(materials=FINISHES, screen=game.digest(SCREEN_SCRIPT),
                  image=game.digest(FINISH / "T_K01_DutyScreen.png"))
    # JSON stores tuples as arrays.
    inputs = json.loads(json.dumps(inputs))
    if not pinned(FINISH, inputs):
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        with ExitStack() as cleanup:
            for asset in FINISH_ASSETS:
                rel = exterior.relative(asset)
                dest = game.host / rel
                assert not dest.exists() and not (LAB / rel).exists()
                dest.parent.mkdir(parents=True, exist_ok=True)
                cleanup.callback(dest.unlink, missing_ok=True)
            run_phases(FINISH, "materials")
            snapshot(FINISH_ASSETS, FINISH, inputs)
    return {p: FINISH / "native" / exterior.relative(p) for p in FINISH_ASSETS}


def stage():
    from galley_dining_b_finish_stage import stage_dependencies
    from service_wall_client import exterior, game
    public = finishes()
    model = OUT / "model"
    geometry = game.read(model / "geometry.json")["assets"]
    assert {k: row["asset"] for k, row in geometry.items()} == MESHES
    assert geometry["part_00194"]["bindings"] == {"mat_0025": SCREEN}
    assert {p for row in geometry.values() for p in row["bindings"].values()} == set(COATS.values()) | {SCREEN}
    originals = exterior.dependencies(MESHES)
    assert all(exterior.relative(path) in originals for path in MESHES.values())
    fbxs = OUT / "fbx"
    fbxs.mkdir(exist_ok=True)
    shutil.copy2(model / "geometry.json", OUT / "geometry.json")
    for row in geometry.values():
        src = model / "fbx" / (Path(row["asset"]).name + ".fbx")
        assert game.digest(src) == row["sha256"]
        shutil.copy2(src, fbxs / src.name)
    inputs = dict(base=game.digest(BASE), geometry=game.digest(model / "geometry.json"),
                  materialReceipt=game.digest(FINISH / "native-ready.json"), importer=game.digest(IMPORTER),
                  stock={k.as_posix(): game.digest(v) for k, v in originals.items()})
    native = pinned(OUT, inputs)
    manifest = OUT / "bundle/files.json"
    paths = [*MESHES.values(), *FINISH_ASSETS]
    if not manifest.exists():
        exterior.OUT = OUT
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        with stage_dependencies(originals, public):
            if native:
                for path in MESHES.values():
                    rel = exterior.relative(path)
                    shutil.copy2(OUT / "native" / rel, game.host / rel)
            else:
                run_phases(OUT, "sections")
                assert game.read(OUT / "native-import.json") == game.read(OUT / "native-reopen.json")
                snapshot(MESHES.values(), OUT, inputs)
            game.write(OUT / "asset.json", dict(asset=paths[0], cookSinglePackageNoRefs=True))
            game.bundle(OUT, Path(paths[0][6:]), "K01DutyTablet822-" + game.digest(OUT / "native-ready.json")[:12],
                        assets_only=True, extra_assets=paths[1:], container_name=CONTAINER)
    entries = game.read(manifest)
    assert set(entries) == {CONTAINER + suffix for suffix in (".pak", ".ucas", ".utoc")}
    assert all(game.digest(manifest.parent / n) == h for n, h in entries.items())
    expected = {p[6:] for p in paths}
    cooked = (manifest.parent / "io.txt").read_text("utf-8").splitlines()
    assert {line.split(' "../../../HostProject/Content/')[1].rstrip('"').rsplit(".", 1)[0]
            for line in cooked} == expected
    baseline = game.read(BASE)
    assert baseline["version"] == 821 and not any("WayfarerCandidate/Content/Paks/" + n in baseline["hashes"] for n in entries)
    game.write(OUT / "stage.json", dict(baseVersion=821, baseManifest=game.digest(BASE),
               ordinaryShipping=baseline["hashes"][game.exe.as_posix()], delta=entries,
               deltaManifest=game.digest(manifest), mountedPackages=sorted(expected),
               meshReopen=game.digest(OUT / "native-reopen.json"), finishesReopen=game.digest(FINISH / "materials-reopen.json"),
               sectionsReopen=game.digest(OUT / "sections-reopen.json"), desktopInstalled=False))
    return manifest


def playable():
    from galley_open_client import prepare_playable
    from service_wall_client import game
    manifest = stage()
    release = game.read(BASE)
    suffix = game.digest(manifest)[:8]
    prepare_playable(Path(release["exe"]), output=OUT, build_name="K01-Duty-Tablet-B-" + suffix,
                     release_manifest=BASE, overlay=manifest.parent)
    receipt = OUT / "playable.json"
    info = game.read(receipt)
    # The package-relative launcher selects the preview's own PlayerData and Engine directories.
    name = "逐光.exe"
    launcher = Path(release["root"]) / name
    expected = release["hashes"][name]
    assert game.digest(launcher) == expected
    image = launcher.read_bytes()
    assert all(value.encode("utf-16le") in image for value in
               ('-NoEpicPortal -notraceserver -UserDir="', 'PlayerData', 'Engine'))
    assert "WayfarerDesktopProfile".encode("utf-16le") not in image
    target = Path(info["workingDirectory"]) / name
    if not target.is_file():
        shutil.copy2(launcher, target)
    assert game.digest(target) == expected
    game.write(receipt, dict(info, launcher=str(target), launcherSha256=expected))
    return receipt


if __name__ == "__main__":
    if kind := os.environ.get("WF_TABLET_KIND"):
        import unreal as ue
        assert Path(ue.Paths.project_dir()).resolve() == LAB / "Automation/Work/Release382Assets"
        assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
        phase = os.environ["WF_DECK_PHASE"]
        assert phase in ("import", "reopen")
        report = {"materials": editor_finishes, "sections": editor_meshes}[kind](phase)
        Path(os.environ["WF_TABLET_DONE"]).write_text(json.dumps(report, indent=2), encoding="utf8")
    else:
        from galley_upper_client import use_host_shell
        from service_wall_b3_client import background_scope
        if shell := shutil.which("pwsh.exe"):
            os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
        use_host_shell()
        with background_scope(OUT, task="K-01 duty tablet on MAIN821"):
            print({"materials": finishes, "stage": stage, "playable": playable}[sys.argv[1]](), flush=True)
