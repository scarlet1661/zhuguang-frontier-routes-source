"""Import, reopen and cook the two private K-01 seat swatches and their material."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shutil

LAB = Path(os.environ["WF_DECK_LAB"]) if "WF_DECK_LAB" in os.environ else Path(__file__).resolve().parents[2]
STUDY = LAB / "Automation/Evidence/K01BeddingStudy/galley-dining-b/seat-b-fine"
OUT = STUDY / "textile"
FOLDER = "/Game/Wayfarer/K01MessSeatFine"
MAT = FOLDER + "/M_K01_SeatFine"
BC, NORMAL = (FOLDER + "/T_K01_SeatFine_" + suffix for suffix in ("BC", "N"))
ASSETS = (MAT, BC, NORMAL)


def editor():
    import unreal as ue

    assert Path(ue.Paths.project_dir()).resolve() == LAB / "Automation/Work/Release382Assets"
    assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
    phase = os.environ["WF_DECK_PHASE"]
    assert phase in ("import", "reopen")
    lib, edit, prop = ue.EditorAssetLibrary, ue.MaterialEditingLibrary, ue.MaterialProperty
    tools = ue.AssetToolsHelpers.get_asset_tools()
    inputs = ((BC, prop.MP_BASE_COLOR, ue.MaterialSamplerType.SAMPLERTYPE_COLOR),
              (NORMAL, prop.MP_NORMAL, ue.MaterialSamplerType.SAMPLERTYPE_NORMAL))
    if phase == "import":
        assert all(not lib.does_asset_exist(path) for path in ASSETS)
        material = tools.create_asset(Path(MAT).name, FOLDER, ue.Material, ue.MaterialFactoryNew())
        for path, output, sampler in inputs:
            name = Path(path).name
            task = ue.AssetImportTask()
            task.filename = str(STUDY / "textures" / (name + ".png"))
            task.destination_path, task.destination_name, task.automated = FOLDER, name, True
            tools.import_asset_tasks([task])
            assert len(task.imported_object_paths) == 1
            image = lib.load_asset(path)
            compression = ue.TextureCompressionSettings.TC_DEFAULT if path == BC else ue.TextureCompressionSettings.TC_NORMALMAP
            image.set_editor_property("compression_settings", compression)
            image.set_editor_property("srgb", path == BC)
            image.set_editor_property("compression_no_alpha", True)
            assert lib.save_loaded_asset(image, False)
            sample = edit.create_material_expression(material, ue.MaterialExpressionTextureSample)
            sample.set_editor_property("texture", image)
            sample.set_editor_property("sampler_type", sampler)
            assert edit.connect_material_property(sample, "RGB", output)
        for output, value in ((prop.MP_ROUGHNESS, .88), (prop.MP_SPECULAR, .21)):
            node = edit.create_material_expression(material, ue.MaterialExpressionConstant)
            node.set_editor_property("r", value)
            assert edit.connect_material_property(node, "", output)
        edit.recompile_material(material)
        assert lib.save_loaded_asset(material, False)
    material = lib.load_asset(MAT)
    roughness = edit.get_material_property_input_node(material, prop.MP_ROUGHNESS).get_editor_property("r")
    receipt = {"material": MAT, "textures": {}, "roughness": roughness}
    assert abs(receipt["roughness"] - .88) < .00001
    for path, output, sampler in inputs:
        node = edit.get_material_property_input_node(material, output)
        image = node.get_editor_property("texture")
        assert node.get_editor_property("sampler_type") == sampler and image == lib.load_asset(path)
        assert image.srgb == (path == BC)
        assert image.compression_settings == (ue.TextureCompressionSettings.TC_DEFAULT if path == BC else ue.TextureCompressionSettings.TC_NORMALMAP)
        assert image.address_x == image.address_y == ue.TextureAddress.TA_WRAP
        mips = image.get_editor_property("mip_gen_settings")
        assert mips == ue.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP
        assert not image.get_editor_property("flip_green_channel")
        receipt["textures"][path] = dict(sRGB=image.srgb, compression=str(image.compression_settings),
            mipGeneration=str(mips), size=[image.blueprint_get_size_x(), image.blueprint_get_size_y()])
    (OUT / (phase + ".json")).write_text(json.dumps(receipt, indent=2), encoding="utf8")


def stage():
    from galley_upper_client import use_host_shell
    from service_wall_client import exterior, game
    from service_wall_b3_client import background_scope

    OUT.mkdir(exist_ok=True, parents=True)
    pins = {Path(p).name: game.digest(STUDY/"textures"/(Path(p).name+".png")) for p in (BC, NORMAL)}
    receipt = OUT/"native-ready.json"
    if (OUT/"bundle/files.json").is_file():
        assert game.read(OUT/"input-hashes.json") == pins
        return
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    with background_scope(OUT, task="K01 seat private textile"), ExitStack() as stack:
        game.guard.idle(game.host)
        paths = [exterior.relative(p) for p in ASSETS]
        for rel in paths:
            dest = game.host / rel
            assert not dest.exists() and not (LAB/rel).exists(), dest
            dest.parent.mkdir(exist_ok=True, parents=True)
            stack.callback(dest.unlink, missing_ok=True)
        if receipt.is_file():
            assert game.read(OUT/"input-hashes.json") == pins
            for rel, sha in game.read(receipt).items():
                src = OUT/"native"/rel
                assert game.digest(src) == sha
                shutil.copy2(src, game.host/rel)
        else:
            for phase in ("import", "reopen"):
                suffix = 1
                while (OUT/f"{phase}-{suffix}.log").exists():
                    suffix += 1
                args = [str(game.engine/"UnrealEditor-Cmd.exe"), game.project, "-run=pythonscript",
                        "-script=" + str(Path(__file__).resolve()), *game.guard.FLAGS]
                env = dict(os.environ, WF_DECK_LAB=str(LAB), WF_DECK_PHASE=phase, WAYFARER_COMMANDLET="1")
                with exterior.reserve("texture"):
                    game.run_tool(args, game.host, f"{phase}-{suffix}", OUT, env)
            assert game.read(OUT/"import.json") == game.read(OUT/"reopen.json")
            hashes = {}
            for rel in paths:
                dest = OUT/"native"/rel
                dest.parent.mkdir(exist_ok=True, parents=True)
                shutil.copy2(game.host/rel, dest)
                hashes[rel.as_posix()] = game.digest(dest)
            game.write(OUT/"input-hashes.json", pins)
            game.write(receipt, hashes)
            print("Native textile verified:", receipt, flush=True)
        game.write(OUT/"asset.json", {"asset": MAT, "cookSinglePackageNoRefs": True})
        game.bundle(OUT, Path(MAT[6:]), "K01MessSeatFineTextile-"+game.digest(receipt)[:12],
                    assets_only=True, extra_assets=(BC, NORMAL), container_name="z"*56+"K01MessSeatFineTextile_817_P")


if os.environ.get("WF_DECK_PHASE"):
    editor()
elif __name__ == "__main__":
    stage()
