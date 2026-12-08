"""Bake the eight food swatches and bind them as one lit material on the right-hand breakfast."""
import hashlib
from pathlib import Path


LAB = Path(__file__).resolve().parents[2]
FINISH = LAB / "Automation/Evidence/K01Breakfast823/finish"
SOURCE = FINISH / "source/Breakfast-Surface-Source.png"
PACKAGE = "/Game/Wayfarer/K01Breakfast823"
MATERIAL = PACKAGE + "/M_K01_Breakfast"
BASE_COLOR = PACKAGE + "/T_K01_Breakfast_BC"
ROUGHNESS = PACKAGE + "/T_K01_Breakfast_R"
ASSETS = [MATERIAL, BASE_COLOR, ROUGHNESS]

# Coordinates in image order (top left first). Values describe each ingredient
# under the same light. Their differences in gloss are also visible in shadow.
TILES = [
    ("white", (237, 232, 214), .57, .57),
    ("lace", (208, 147, 78), .90, .68),
    ("yolk", (238, 154, 39), .85, .33),
    ("rice_bed", (222, 218, 200), .81, .56),
    ("rice_grain", (230, 226, 209), .66, .48),
    ("stem", (119, 151, 78), .83, .49),
    ("leaf", (73, 99, 51), .85, .46),
    ("seared", (154, 92, 53), .88, .57),
]


def bake():
    import numpy as np
    from PIL import Image, ImageOps

    with Image.open(SOURCE) as original:
        original = original.convert("RGB")
        width, height = original.size
        cell = 256
        size = (4 * cell, 2 * cell)
        albedo, rough = Image.new("RGB", size), Image.new("L", size)
        for i, (name, centre, contrast, roughness) in enumerate(TILES):
            col, row = i % 4, i // 4
            box = (round(col * width / 4) + 3, round(row * height / 2) + 3,
                   round((col + 1) * width / 4) - 3, round((row + 1) * height / 2) - 3)
            tile = original.crop(box)
            if name == "rice_bed":
                # The bed spans many more grains than the separate sculpted kernels.
                mini = tile.resize((cell//2, cell//2), Image.Resampling.LANCZOS)
                tile = Image.new("RGB", (cell, cell))
                tile.paste(mini, (0, 0))
                tile.paste(ImageOps.mirror(mini), (cell//2, 0))
                tile.paste(ImageOps.flip(mini), (0, cell//2))
                tile.paste(mini.rotate(180), (cell//2, cell//2))
            else:
                tile = tile.resize((cell, cell), Image.Resampling.LANCZOS)
            raw = np.asarray(tile, dtype=float)
            deviation = raw - np.mean(raw, axis=(0, 1))
            rgb = np.asarray(centre)[None, None, :] + deviation * contrast
            if name == "seared":
                # Each piece can expose either its fibrous cut or its browned exterior.
                u = np.clip((np.arange(cell) / (cell-1) - .45) / .07, 0, 1)
                t = (u * u * (3. - 2. * u))[None, :, None]
                core = (169, 125, 84) + .55 * deviation
                crust = (138, 79, 39) + .92 * deviation
                rgb = core * (1. - t) + crust * t
            brightness = deviation @ np.array([.213, .715, .072])
            # Baked bright flecks are toned down. Shape and view-dependent
            # highlights come from geometry and the roughness map in the scene.
            gloss = np.clip(roughness - brightness / 900., .30, .78)
            pos = (col * cell, row * cell)
            albedo.paste(Image.fromarray(np.rint(np.clip(rgb, 0, 255)).astype("uint8")), pos)
            rough.paste(Image.fromarray(np.rint(gloss * 255).astype("uint8")), pos)
        albedo.save(FINISH / "T_K01_Breakfast_BC.png")
        rough.convert("RGB").save(FINISH / "T_K01_Breakfast_R.png")


def png(asset):
    return FINISH / (asset.rsplit("/", 1)[-1] + ".png")


def inputs():
    return {"images": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in (SOURCE, png(BASE_COLOR), png(ROUGHNESS))},
            "materialScript": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "specular": .33, "metallic": 0.}


def editor_finishes(phase):
    import unreal as ue

    assert phase in ("import", "reopen")
    assert Path(ue.Paths.project_dir()).resolve() == LAB / "Automation/Work/Release382Assets"
    assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
    lib, edit, prop = ue.EditorAssetLibrary, ue.MaterialEditingLibrary, ue.MaterialProperty
    maps = [(BASE_COLOR, True, ue.TextureCompressionSettings.TC_DEFAULT,
             ue.MaterialSamplerType.SAMPLERTYPE_COLOR, prop.MP_BASE_COLOR, "RGB"),
            (ROUGHNESS, False, ue.TextureCompressionSettings.TC_MASKS,
             ue.MaterialSamplerType.SAMPLERTYPE_MASKS, prop.MP_ROUGHNESS, "R")]
    if phase == "import":
        assert not any(lib.does_asset_exist(p) for p in ASSETS)
        tools = ue.AssetToolsHelpers.get_asset_tools()
        mat = tools.create_asset(MATERIAL.rsplit("/", 1)[-1], PACKAGE, ue.Material, ue.MaterialFactoryNew())
        for path, srgb, compression, sampler_type, output, channel in maps:
            task = ue.AssetImportTask()
            task.filename, task.destination_path, task.automated = str(png(path)), PACKAGE, True
            tools.import_asset_tasks([task])
            assert len(task.imported_object_paths) == 1
            tex = lib.load_asset(path)
            tex.set_editor_property("compression_settings", compression)
            tex.set_editor_property("srgb", srgb)
            tex.set_editor_property("compression_no_alpha", True)
            tex.set_editor_property("address_x", ue.TextureAddress.TA_CLAMP)
            tex.set_editor_property("address_y", ue.TextureAddress.TA_CLAMP)
            tex.set_editor_property("mip_gen_settings", ue.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
            assert lib.save_loaded_asset(tex, False)
            sample = edit.create_material_expression(mat, ue.MaterialExpressionTextureSample)
            sample.set_editor_property("texture", tex)
            sample.set_editor_property("sampler_type", sampler_type)
            assert edit.connect_material_property(sample, channel, output)
        spec = edit.create_material_expression(mat, ue.MaterialExpressionConstant)
        spec.set_editor_property("r", .33)
        assert edit.connect_material_property(spec, "", prop.MP_SPECULAR)
        edit.recompile_material(mat)
        assert lib.save_loaded_asset(mat, False)
    material = lib.load_asset(MATERIAL)
    for path, srgb, compression, sampler_type, output, _ in maps:
        texture = lib.load_asset(path)
        source = edit.get_material_property_input_node(material, output)
        assert source.texture == texture and source.get_editor_property("sampler_type") == sampler_type
        assert texture.srgb == srgb and texture.compression_settings == compression
        assert texture.mip_gen_settings == ue.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP
        assert (texture.blueprint_get_size_x(), texture.blueprint_get_size_y()) == (1024, 512)
    assert abs(edit.get_material_property_input_node(material, prop.MP_SPECULAR).r - .33) < 1e-5
    assert edit.get_material_property_input_node(material, prop.MP_EMISSIVE_COLOR) is None
    return {"material": MATERIAL, "baseColor": BASE_COLOR, "roughness": ROUGHNESS,
            "dimensions": [1024, 512], "specular": .33, "emissive": False}


if __name__ == "__main__":
    bake()
