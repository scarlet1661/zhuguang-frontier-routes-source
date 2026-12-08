"""Retain the verified B2 mesh and change only the upholstery material in the isolation host."""
import json
import os
import shutil
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
AREA = LAB / "Automation/Evidence/K01BeddingStudy/galley-dining-b"
BASE, OUT = AREA / "seat-b-round", AREA / "seat-b-fine"
TEXTILE = OUT / "textile"
MESH = "/Game/Wayfarer/Meshes/batch_001_part_00180"
NEW = "/Game/Wayfarer/K01MessSeatFine/M_K01_SeatFine"


def editor(phase):
    import unreal as ue
    assert Path(ue.Paths.project_dir()).resolve() == LAB / "Automation/Work/Release382Assets"
    assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
    old = json.loads((BASE / "native-reopen.json").read_bytes())["part_00180"]
    mesh = ue.EditorAssetLibrary.load_asset(MESH)
    material = ue.EditorAssetLibrary.load_asset(NEW)
    assert isinstance(mesh, ue.StaticMesh) and isinstance(material, ue.Material)
    names = [str(s.material_slot_name) for s in mesh.static_materials]
    assert names == [name for name, _ in old["materials"]]
    index = names.index("mat_0023")
    def paths():
        return [mesh.get_material(i).get_path_name().split(".")[0] for i in range(len(names))]
    expected = [path for _, path in old["materials"]]
    if phase == "bind":
        assert paths() == expected
        mesh.set_material(index, material)
        assert ue.EditorAssetLibrary.save_loaded_asset(mesh, False)
    expected[index] = NEW
    assert paths() == expected
    sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)
    counts = [len(ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, i)[1]) // 3
              for i in range(mesh.get_num_sections(0))]
    assert counts == old["lods"][0]["counts"]
    assert mesh.get_num_lods() == len(old["lods"])
    assert sub.get_num_uv_channels(mesh, 0) == old["lods"][0]["uv"]
    record = dict(materials=list(zip(names, expected)), sectionTriangles=counts, mesh=MESH)
    (OUT / f"native-{phase}.json").write_text(json.dumps(record, indent=2), encoding="utf8")


def stage():
    from berth_fascia_client import MAT, BC, NORMAL, OUT as FASCIA, WEAVE
    from galley_dining_b_finish_stage import stage_dependencies
    from service_wall_b3_client import packet
    from service_wall_client import exterior, game
    rel = exterior.relative(MESH)
    baseline = BASE / "native" / rel
    pinned = game.read(BASE / "native-ready.json")[rel.as_posix()]
    assert game.digest(baseline) == pinned
    mesh_materials = game.read(BASE / "native-reopen.json")["part_00180"]["materials"]
    files = exterior.dependencies(dict(mesh_materials) | {"mesh": MESH})
    files[rel] = baseline
    private = {}
    for path, owner in ((MAT,FASCIA),(BC,FASCIA),(NORMAL,WEAVE)):
        dest = exterior.relative(path)
        private[path] = owner / "native" / dest
        assert game.digest(private[path]) == game.read(owner / "native-ready.json")[dest.as_posix()]
    for asset, sha in game.read(TEXTILE / "native-ready.json").items():
        path = "/Game/" + Path(asset).relative_to("Content").with_suffix("").as_posix()
        private[path] = TEXTILE / "native" / asset
        assert game.digest(private[path]) == sha
    assert NEW in private
    inputs = dict(mesh=pinned, textile=game.digest(TEXTILE / "native-ready.json"),
                  commandlet=game.digest(Path(__file__)))
    pin = OUT / "native-ready.json"
    if not (OUT / "bundle/files.json").exists():
        exterior.OUT = OUT
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        with stage_dependencies(files, private):
            if not pin.exists():
                for phase in ("bind", "reopen"):
                    env = dict(os.environ, WF_SEAT_FINE_PHASE=phase, WAYFARER_COMMANDLET="1",
                               PYTHONDONTWRITEBYTECODE="1")
                    args = [str(game.engine / "UnrealEditor-Cmd.exe"), game.project, "-run=pythonscript",
                            "-script="+str(Path(__file__)), *game.guard.FLAGS]
                    attempt = 1
                    while (OUT / f"seat-{phase}-{attempt}.log").exists():
                        attempt += 1
                    with exterior.reserve("texture"):
                        game.run_tool(args, game.host, f"seat-{phase}-{attempt}", OUT, env)
                assert game.read(OUT / "native-bind.json") == game.read(OUT / "native-reopen.json")
                native = OUT / "native" / rel
                native.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(game.host / rel, native)
                game.write(OUT / "input-hashes.json", inputs)
                game.write(pin, {rel.as_posix(): game.digest(native)})
            else:
                assert game.read(OUT / "input-hashes.json") == inputs
                native = OUT / "native" / rel
                assert game.digest(native) == game.read(pin)[rel.as_posix()]
                shutil.copy2(native, game.host / rel)
            game.write(OUT / "asset.json", dict(asset=MESH, cookSinglePackageNoRefs=True))
            game.bundle(OUT, Path(MESH[6:]), "K01SeatFine-"+game.digest(pin)[:12], assets_only=True,
                        container_name="z"*56+"K01MessSeatFine_817_P")
    assert game.read(OUT / "input-hashes.json") == inputs
    held = packet(AREA / "handle-curve/mounted", TEXTILE / "bundle", OUT / "textile-underlay")
    return packet(held, OUT / "bundle", OUT / "mounted")


def main():
    from galley_open_client import prepare_playable
    from galley_upper_client import use_host_shell
    from meal_handle_b_client import capture, shipping_binary
    from service_wall_b3_client import background_scope
    from service_wall_client import game
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    action, = sys.argv[1:]
    with background_scope(OUT, task="K01 B2 fine upholstery"):
        if action == "stage":
            print(stage(), flush=True)
        elif action == "aisle":
            capture(720, previous=BASE, output=OUT)
        elif action == "playable":
            suffix = game.digest(OUT / "mounted/files.json")[:8]
            prepare_playable(shipping_binary(), output=OUT, build_name="K01-Mess-Seat-Fine-" + suffix)
        else:
            raise ValueError(action)


if __name__ == "__main__":
    if "WF_SEAT_FINE_PHASE" in os.environ:
        editor(os.environ["WF_SEAT_FINE_PHASE"])
    else:
        main()
