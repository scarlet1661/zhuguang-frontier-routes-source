"""Build the warm dish's lit albedo material before importing its mesh in the isolated editor."""
import json
import os
from pathlib import Path
import runpy


PACKAGE = "/Game/Wayfarer/K01MessWarming"
TEXTURE = PACKAGE + "/T_K01_Gratin"
MATERIAL = PACKAGE + "/M_K01_Gratin"


def editor():
    import unreal as ue

    lab = Path(os.environ["WF_DECK_LAB"])
    out = Path(os.environ["WF_VISUAL_STUDY_DIR"])
    assert out == lab / "Automation/Evidence/K01BeddingStudy/galley-dining-b/mess-warming-c"
    assert Path(ue.Paths.project_dir()).resolve() == lab / "Automation/Work/Release382Assets"
    assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
    phase = os.environ["WF_DECK_PHASE"]
    assert phase in ("import", "reopen")
    lib, edit, prop = ue.EditorAssetLibrary, ue.MaterialEditingLibrary, ue.MaterialProperty
    constants = ((prop.MP_ROUGHNESS, .48), (prop.MP_METALLIC, 0.), (prop.MP_SPECULAR, .32))
    if phase == "import":
        assert not lib.does_asset_exist(TEXTURE) and not lib.does_asset_exist(MATERIAL)
        tools = ue.AssetToolsHelpers.get_asset_tools()
        task = ue.AssetImportTask()
        task.filename = str(out / "finish/T_K01_Gratin.png")
        task.destination_path, task.destination_name, task.automated = PACKAGE, "T_K01_Gratin", True
        tools.import_asset_tasks([task])
        assert len(task.imported_object_paths) == 1
        tex = lib.load_asset(TEXTURE)
        tex.set_editor_property("srgb", True)
        tex.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property("compression_no_alpha", True)
        tex.set_editor_property("address_x", ue.TextureAddress.TA_CLAMP)
        tex.set_editor_property("address_y", ue.TextureAddress.TA_CLAMP)
        tex.set_editor_property("mip_gen_settings", ue.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
        assert lib.save_loaded_asset(tex, False)
        mat = tools.create_asset("M_K01_Gratin", PACKAGE, ue.Material, ue.MaterialFactoryNew())
        sample = edit.create_material_expression(mat, ue.MaterialExpressionTextureSample)
        sample.set_editor_property("texture", tex)
        assert edit.connect_material_property(sample, "RGB", prop.MP_BASE_COLOR)
        for target, value in constants:
            c = edit.create_material_expression(mat, ue.MaterialExpressionConstant)
            c.set_editor_property("r", value)
            assert edit.connect_material_property(c, "", target)
        edit.recompile_material(mat)
        assert lib.save_loaded_asset(mat, False)
    mat, tex = lib.load_asset(MATERIAL), lib.load_asset(TEXTURE)
    assert edit.get_material_property_input_node(mat, prop.MP_BASE_COLOR).texture == tex
    assert edit.get_material_property_input_node(mat, prop.MP_EMISSIVE_COLOR) is None
    for target, value in constants:
        assert abs(edit.get_material_property_input_node(mat, target).r - value) < 1e-5
    assert tex.srgb and tex.address_x == tex.address_y == ue.TextureAddress.TA_CLAMP
    assert tex.compression_settings == ue.TextureCompressionSettings.TC_DEFAULT
    assert tex.mip_gen_settings == ue.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP
    width, height = tex.blueprint_get_size_x(), tex.blueprint_get_size_y()
    assert width == height and width in (512, 1024)
    report = dict(material=MATERIAL, albedo=TEXTURE, sRGB=True, mipMode=str(tex.mip_gen_settings),
                  size=[width,height], roughness=.48, metallic=0., specular=.32, emissive=False)
    (out / f"gratin-{phase}.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    runpy.run_path(str(lab / "Tools/CargoDeck753/native.py"), run_name="__main__")


if __name__ == "__main__":
    editor()
