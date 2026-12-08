"""Build the two selected dining-wall prints in the isolated K-01 import host."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shutil

LAB = Path(os.environ["WF_DECK_LAB"]) if "WF_DECK_LAB" in os.environ else Path(__file__).resolve().parents[2]
DINING = LAB / "Automation/Evidence/K01BeddingStudy/galley-dining-b"
OUT = DINING / "mess-backwall-a2/prints"
SELECTED = DINING / "review/mess-backwall-concepts/B-photo-selection/ai-refined"
PACKAGE = "/Game/Wayfarer/K01MessA2"
PRINTS = ("02", "03")


def editor():
    import unreal as ue

    assert Path(ue.Paths.project_dir()).resolve() == LAB / "Automation/Work/Release382Assets"
    assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
    phase = os.environ["WF_DECK_PHASE"]
    assert phase in ("import", "reopen")
    assets = ue.AssetToolsHelpers.get_asset_tools()
    lib, edit, prop = ue.EditorAssetLibrary, ue.MaterialEditingLibrary, ue.MaterialProperty
    paper = ((prop.MP_ROUGHNESS, .8), (prop.MP_SPECULAR, .22), (prop.MP_METALLIC, 0.))
    verified = {}
    for number in PRINTS:
        texture_name, ink_name = "T_K01_Print" + number, "M_K01_Print" + number
        tex_path, mat_path = PACKAGE + "/" + texture_name, PACKAGE + "/" + ink_name
        if phase == "import":
            assert not lib.does_asset_exist(tex_path) and not lib.does_asset_exist(mat_path)
            task = ue.AssetImportTask()
            task.filename = str(OUT / (texture_name + ".png"))
            task.destination_path, task.destination_name, task.automated = PACKAGE, texture_name, True
            assets.import_asset_tasks([task])
            assert len(task.imported_object_paths) == 1
            texture = lib.load_asset(tex_path)
            texture.set_editor_property("srgb", True)
            texture.set_editor_property("compression_no_alpha", True)
            texture.set_editor_property("address_x", ue.TextureAddress.TA_CLAMP)
            texture.set_editor_property("address_y", ue.TextureAddress.TA_CLAMP)
            assert lib.save_loaded_asset(texture, False)
            material = assets.create_asset(ink_name, PACKAGE, ue.Material, ue.MaterialFactoryNew())
            sample = edit.create_material_expression(material, ue.MaterialExpressionTextureSample)
            sample.set_editor_property("texture", texture)
            assert edit.connect_material_property(sample, "RGB", prop.MP_BASE_COLOR)
            for output, value in paper:
                constant = edit.create_material_expression(material, ue.MaterialExpressionConstant)
                constant.set_editor_property("r", value)
                assert edit.connect_material_property(constant, "", output)
            edit.recompile_material(material)
            assert lib.save_loaded_asset(material, False)
        tex, mat = lib.load_asset(tex_path), lib.load_asset(mat_path)
        assert edit.get_material_property_input_node(mat, prop.MP_BASE_COLOR).texture == tex
        assert edit.get_material_property_input_node(mat, prop.MP_EMISSIVE_COLOR) is None
        assert tex.srgb and tex.address_x == tex.address_y == ue.TextureAddress.TA_CLAMP
        assert (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == (1024, 1024)
        assert tex.mip_gen_settings != ue.TextureMipGenSettings.TMGS_NO_MIPMAPS
        for output, value in paper:
            assert abs(edit.get_material_property_input_node(mat, output).r - value) < 1e-5
        verified[number] = dict(material=mat_path, texture=tex_path, emissive=False,
                                roughness=.8, mipMode=str(tex.mip_gen_settings))
    (OUT / (phase + ".json")).write_text(json.dumps(verified, indent=2), encoding="utf-8")


def stage():
    from PIL import Image
    from galley_upper_client import use_host_shell
    from service_wall_client import exterior, game
    from service_wall_b3_client import background_scope

    OUT.mkdir(exist_ok=True, parents=True)
    inputs = {"script": game.digest(Path(__file__))}
    for number in PRINTS:
        src = SELECTED / (number + ".png")
        inputs[number] = game.digest(src)
        # UV0 spans the full 3:2 physical print. A square power-of-two storage
        # texture retains its full composition and generates a complete mip chain.
        with Image.open(src) as original:
            assert original.width * 2 == original.height * 3
            original.convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS).save(
                OUT / ("T_K01_Print" + number + ".png"))
    ready = OUT / "native-ready.json"
    if ready.is_file():
        assert game.read(OUT / "input-hashes.json") == inputs
        assert all(game.digest(OUT / "native" / r) == h for r, h in game.read(ready).items())
        return
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    with background_scope(OUT, task="K01 dining wall photographic prints"), ExitStack() as cleanup:
        game.guard.idle(game.host)
        rels = [exterior.relative(PACKAGE + "/" + kind + n)
                for n in PRINTS for kind in ("M_K01_Print", "T_K01_Print")]
        for rel in rels:
            target = game.host / rel
            assert not target.exists() and not (LAB / rel).exists(), target
            cleanup.callback(target.unlink, missing_ok=True)
        for phase in ("import", "reopen"):
            seq = 1
            while (OUT / f"{phase}-{seq}.log").exists():
                seq += 1
            args = [str(game.engine / "UnrealEditor-Cmd.exe"), game.project, "-run=pythonscript",
                    "-script=" + str(Path(__file__).resolve()), *game.guard.FLAGS]
            env = dict(os.environ, WF_DECK_LAB=str(LAB), WF_DECK_PHASE=phase, WAYFARER_COMMANDLET="1")
            with exterior.reserve("texture"):
                game.run_tool(args, game.host, f"{phase}-{seq}", OUT, env)
        assert game.read(OUT / "import.json") == game.read(OUT / "reopen.json")
        hashes = {}
        for rel in rels:
            destination = OUT / "native" / rel
            destination.parent.mkdir(exist_ok=True, parents=True)
            shutil.copy2(game.host / rel, destination)
            hashes[rel.as_posix()] = game.digest(destination)
        game.write(OUT / "input-hashes.json", inputs)
        game.write(ready, hashes)


if os.environ.get("WF_DECK_PHASE"):
    editor()
elif __name__ == "__main__":
    stage()
