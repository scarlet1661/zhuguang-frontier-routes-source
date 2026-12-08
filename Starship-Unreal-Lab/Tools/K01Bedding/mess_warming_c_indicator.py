"""Repair the indicator section of the cooked C candidate without reimporting any geometry."""
import json
import os
from pathlib import Path
import shutil

LAB = Path(__file__).resolve().parents[2]
BASE = LAB / "Automation/Evidence/K01BeddingStudy/galley-dining-b/mess-warming-c"
OUT = BASE / "indicator-r1"
MESH = "/Game/Wayfarer/Meshes/batch_001_part_00197"


def editor(phase):
    import unreal as ue
    assert Path(ue.Paths.project_dir()).resolve() == LAB / "Automation/Work/Release382Assets"
    assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
    stock = json.loads((BASE / "native-reopen.json").read_bytes())["part_00197"]
    lib = ue.EditorAssetLibrary
    sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)
    mesh = lib.load_asset(MESH)
    slots = [(str(s.material_slot_name), s.material_interface.get_path_name().split(".")[0]) for s in mesh.static_materials]
    assert [list(pair) for pair in slots] == stock["materials"]
    count = mesh.get_num_sections(0)
    lens = [v[0] for v in slots].index("K01_WarmerIndicator")
    off = [v[0] for v in slots].index("mat_0000")
    counts = [len(ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, i)[1])//3 for i in range(count)]
    assert counts == stock["lods"][0]["counts"] and counts.count(140) == 1
    section = counts.index(140)
    def mapping():
        return [sub.get_lod_material_slot(mesh, 0, i) for i in range(count)]
    if phase == "fix":
        before = mapping()
        assert before[section] == off and off != lens, (before,section,lens,off)
        (OUT/"mapping-before.json").write_text(json.dumps(before), encoding="utf8")
        sub.set_lod_material_slot(mesh, lens, 0, section)
        assert lib.save_loaded_asset(mesh, False)
    old = json.loads((OUT/"mapping-before.json").read_bytes())
    expected = list(old)
    expected[section] = lens
    after = mapping()
    assert after == expected, (after,expected)
    (OUT/f"native-{phase}.json").write_text(json.dumps(dict(before=old, after=after, section=section,
        slot=lens, triangleCounts=counts, materials=slots), indent=2), encoding="utf8")


def stage():
    from galley_dining_b_finish_stage import stage_dependencies
    from mess_wall_a2_client import PRINTS
    from service_wall_client import exterior, game
    from service_wall_b3_client import packet
    stock = game.read(BASE/"native-reopen.json")["part_00197"]
    private = {}
    for area in (PRINTS, BASE):
        for rel, sha in game.read(area/"native-ready.json").items():
            name = "/Game/" + Path(rel).relative_to("Content").with_suffix("").as_posix()
            if name == MESH:
                continue
            source = area/"native"/rel
            assert game.digest(source) == sha
            private[name] = source
    paths = [name for _,name in stock["materials"] if name not in private]
    files = exterior.dependencies(dict(enumerate([MESH, *paths])))
    rel = exterior.relative(MESH)
    base = BASE/"native"/rel
    assert game.digest(base) == game.read(BASE/"native-ready.json")[rel.as_posix()]
    files[rel] = base
    pins = dict(mesh=game.digest(base), command=game.digest(Path(__file__)))
    OUT.mkdir(parents=True, exist_ok=True)
    pin = OUT/"native-ready.json"
    if not (OUT/"bundle/files.json").is_file():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        exterior.OUT = OUT
        with stage_dependencies(files, private):
            dest = OUT/"native"/rel
            if pin.exists():
                assert game.read(OUT/"inputs.json") == pins and game.digest(dest) == game.read(pin)[rel.as_posix()]
                shutil.copy2(dest, game.host/rel)
            else:
                for phase in ("fix", "reopen"):
                    attempt = 1
                    while (OUT/f"{phase}-{attempt}.log").exists():
                        attempt += 1
                    args = [str(game.engine/"UnrealEditor-Cmd.exe"), game.project, "-run=pythonscript",
                            "-script="+str(Path(__file__).resolve()), *game.guard.FLAGS]
                    env = dict(os.environ, WF_WARM_FIX=phase, WAYFARER_COMMANDLET="1", PYTHONDONTWRITEBYTECODE="1")
                    with exterior.reserve("texture"):
                        game.run_tool(args, game.host, f"{phase}-{attempt}", OUT, env)
                    assert (OUT/f"native-{phase}.json").is_file()
                assert game.read(OUT/"native-fix.json") == game.read(OUT/"native-reopen.json")
                dest.parent.mkdir(exist_ok=True, parents=True)
                shutil.copy2(game.host/rel,dest)
                game.write(OUT/"inputs.json", pins)
                game.write(pin, {rel.as_posix():game.digest(dest)})
            game.write(OUT/"asset.json", dict(asset=MESH, cookSinglePackageNoRefs=True))
            game.bundle(OUT,Path(MESH[6:]),"K01MessLens-"+game.digest(pin)[:12],assets_only=True,
                        container_name="z"*59+"K01MessWarmingLensR1_819_P")
    assert game.read(OUT/"inputs.json") == pins
    return packet(BASE/"mounted", OUT/"bundle", OUT/"mounted")


if __name__ == "__main__":
    if phase := os.environ.get("WF_WARM_FIX"):
        editor(phase)
    else:
        from galley_upper_client import use_host_shell
        from service_wall_b3_client import background_scope
        if shell := shutil.which("pwsh.exe"):
            os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
        use_host_shell()
        with background_scope(OUT, task="K01 warming indicator rendering assignment"):
            print(stage(), flush=True)
