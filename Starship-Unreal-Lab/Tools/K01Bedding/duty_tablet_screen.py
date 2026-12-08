"""Build the K-01 mess tablet's journal cover and its isolated screen material."""
from pathlib import Path


LAB = Path(__file__).resolve().parents[2]
FINISH = LAB / "Automation/Evidence/K01DutyTablet822/finish"
FOLDER = "/Game/Wayfarer/K01DutyTablet"
TEXTURE_NAME = "T_K01_DutyScreen"
MATERIAL_NAME = "M_K01_DutyScreen"


def draw_screen():
    from PIL import Image, ImageDraw, ImageFont

    fonts = LAB / "SourceData/FreightArt132/fonts/HarmonyOS_Sans_SC"
    title = ImageFont.truetype(str(fonts / "HarmonyOS_Sans_SC_Medium.ttf"), 89)
    text = ImageFont.truetype(str(fonts / "HarmonyOS_Sans_SC_Regular.ttf"), 55)
    image = Image.new("RGB", (1024, 576), (37, 52, 59))
    draw = ImageDraw.Draw(image)

    # Only existing journal categories are printed on the standby face.
    # Any live voyage information stays in the regular journal interaction.
    draw.text((67, 60), "值班日志", font=title, fill=(224, 229, 223), anchor="lt")
    draw.line((68, 198, 952, 198), fill=(79, 99, 104), width=3)
    draw.polygon([(72, 268), (105, 268), (105, 316), (89, 306), (72, 316)],
                 fill=(206, 155, 82))
    draw.text((145, 259), "本次通知", font=text, fill=(208, 219, 217), anchor="lt")
    draw.text((145, 386), "最近结算", font=text, fill=(166, 185, 184), anchor="lt")

    # The physical glass has 16:9 proportions. Independent power-of-two axes
    # let Unreal build the full mip chain for a grazing view from the aisle.
    FINISH.mkdir(parents=True, exist_ok=True)
    image.resize((1024, 512), Image.Resampling.LANCZOS).save(FINISH / (TEXTURE_NAME + ".png"))


def editor_screen(phase):
    import unreal as ue

    assert phase in ("import", "reopen")
    assert Path(ue.Paths.project_dir()).resolve() == LAB / "Automation/Work/Release382Assets"
    assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
    lib = ue.EditorAssetLibrary
    edit = ue.MaterialEditingLibrary
    prop = ue.MaterialProperty
    material_path = FOLDER + "/" + MATERIAL_NAME
    texture_path = FOLDER + "/" + TEXTURE_NAME
    if phase == "import":
        assert not lib.does_asset_exist(texture_path) and not lib.does_asset_exist(material_path)
        importer = ue.AssetImportTask()
        importer.filename = str(FINISH / (TEXTURE_NAME + ".png"))
        importer.destination_path = FOLDER
        importer.automated = True
        tools = ue.AssetToolsHelpers.get_asset_tools()
        tools.import_asset_tasks([importer])
        assert len(importer.imported_object_paths) == 1
        texture = lib.load_asset(texture_path)
        texture.set_editor_property("srgb", True)
        texture.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_DEFAULT)
        texture.set_editor_property("compression_no_alpha", True)
        texture.set_editor_property("address_x", ue.TextureAddress.TA_CLAMP)
        texture.set_editor_property("address_y", ue.TextureAddress.TA_CLAMP)
        texture.set_editor_property("mip_gen_settings", ue.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
        assert lib.save_loaded_asset(texture, False)
        mat = tools.create_asset(MATERIAL_NAME, FOLDER, ue.Material, ue.MaterialFactoryNew())
        sample = edit.create_material_expression(mat, ue.MaterialExpressionTextureSample)
        sample.set_editor_property("texture", texture)
        glass = edit.create_material_expression(mat, ue.MaterialExpressionConstant3Vector)
        glass.set_editor_property("constant", ue.LinearColor(.009, .014, .016, 1.))
        assert edit.connect_material_property(glass, "", prop.MP_BASE_COLOR)
        output = edit.create_material_expression(mat, ue.MaterialExpressionMultiply)
        output.set_editor_property("const_b", .65)
        assert edit.connect_material_expressions(sample, "RGB", output, "A")
        assert edit.connect_material_property(output, "", prop.MP_EMISSIVE_COLOR)
        for material_input, value in ((prop.MP_ROUGHNESS, .39), (prop.MP_SPECULAR, .22)):
            node = edit.create_material_expression(mat, ue.MaterialExpressionConstant)
            node.set_editor_property("r", value)
            assert edit.connect_material_property(node, "", material_input)
        edit.recompile_material(mat)
        assert lib.save_loaded_asset(mat, False)
    material = lib.load_asset(material_path)
    tex = lib.load_asset(texture_path)
    assert material and tex and (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == (1024, 512)
    assert tex.srgb and tex.get_editor_property("mip_gen_settings") == ue.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP
    output = edit.get_material_property_input_node(material, prop.MP_EMISSIVE_COLOR)
    inputs = list(edit.get_inputs_for_material_expression(material, output))
    assert inputs and isinstance(inputs[0], ue.MaterialExpressionTextureSample), inputs
    assert inputs[0].get_editor_property("texture") == tex and all(node is None for node in inputs[1:])
    assert abs(output.get_editor_property("const_b") - .65) < 1.e-5


if __name__ == "__main__":
    draw_screen()
