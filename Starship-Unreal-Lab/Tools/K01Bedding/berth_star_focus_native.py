"""Update only the two private native assets used by the isolated star projector."""
import gc
import json
import os
from pathlib import Path
import unreal as u

out=Path(os.environ["WF_OPTIC_FOCUS"])
lab=Path(os.environ["WF_DECK_LAB"])
phase=os.environ["WF_DECK_PHASE"]
assert Path(u.Paths.project_dir()).resolve()==(lab/"Automation/Work/Release382Assets").resolve()
assert "-nullrhi" in u.SystemLibrary.get_command_line().lower()
info=json.loads((out/"plate.json").read_bytes())
folder="/Game/Wayfarer/K01BerthOptics"
edit=u.MaterialEditingLibrary
lib=u.EditorAssetLibrary


def expressions(mat):
    todo=[edit.get_material_property_input_node(mat,u.MaterialProperty.MP_EMISSIVE_COLOR)]
    found={}
    while todo:
        expr=todo.pop()
        if expr is None or expr.get_path_name() in found:
            continue
        found[expr.get_path_name()]=expr
        todo.extend(edit.get_inputs_for_material_expression(mat,expr))
    return list(found.values())


def update():
    name="T_K01_BerthStarSlide"
    if phase=="import":
        task=u.AssetImportTask()
        task.filename=str(out/(name+".png"))
        task.destination_path=folder
        task.destination_name=name
        task.replace_existing=task.replace_existing_settings=task.automated=True
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        assert len(task.imported_object_paths)==1
    tex=lib.load_asset(folder+"/"+name)
    mat=lib.load_asset(folder+"/M_K01_BerthOptics")
    assert tex and mat
    nodes=expressions(mat)
    coord_nodes=[n for n in nodes if isinstance(n,u.MaterialExpressionCustom)
                 and n.get_editor_property("description")=="Fixed bedside lens to painted ceiling"]
    texture_nodes=[n for n in nodes if isinstance(n,u.MaterialExpressionTextureSample)
                   and n.get_editor_property("texture")==tex]
    assert len(coord_nodes)==len(texture_nodes)==1,[(n.get_class().get_name(),n.get_name()) for n in nodes]
    coords,sample=coord_nodes[0],texture_nodes[0]
    if phase=="import":
        for key,value in dict(srgb=False,never_stream=True,compression_settings=u.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP,
                              address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP).items():
            tex.set_editor_property(key,value)
        assert lib.save_loaded_asset(tex,False)
        code=coords.get_editor_property("code")
        for old,new in zip(info["previous"],info["span"]):
            a=f"/{old:.6f}"
            assert code.count(a)==1,a
            code=code.replace(a,f"/{new:.6f}")
        coords.set_editor_property("code",code)
        sample.set_editor_property("sampler_type",u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        edit.recompile_material(mat)
        assert lib.save_loaded_asset(mat,False)
    code=coords.get_editor_property("code")
    assert all(f"/{x:.6f}" in code for x in info["span"])
    assert sample.get_editor_property("sampler_type")==u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
    assert tex.get_editor_property("never_stream") and not tex.srgb and tex.compression_settings==u.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP
    return dict(slide=tex.get_path_name(),resident=tex.get_editor_property("never_stream"),linear=True,
                dimensions=[tex.blueprint_get_size_x(),tex.blueprint_get_size_y()],span=info["span"],
                material=mat.get_path_name(),code=code,slideSourceSha256=info["sha256"])


record=update()
gc.collect()
(out/(phase+".json")).write_text(json.dumps(record,indent=2),encoding="utf8")
