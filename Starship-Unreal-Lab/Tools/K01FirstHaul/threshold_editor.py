"""Bake the legends once into an opaque enamel, never into the view."""
import os
from pathlib import Path
import unreal as U
root=Path(U.Paths.project_dir()).resolve()
assert root==Path(os.environ["FIRST_HAUL_GATE"]) and "-nullrhi" in U.SystemLibrary.get_command_line().lower()
assert (root/"IsolatedGate").read_text()=="995"
folder="/Game/FirstHaulGate"
lib=U.EditorAssetLibrary
tools=U.AssetToolsHelpers.get_asset_tools()
task=U.AssetImportTask()
task.filename=str(root/'T_GateSigns.png')
task.destination_path=folder
task.automated=True
tools.import_asset_tasks([task])
assert len(task.imported_object_paths)==1
tex=lib.load_asset(folder+'/T_GateSigns')
assert isinstance(tex,U.Texture2D)
for k,v in dict(srgb=True,compression_no_alpha=True,never_stream=True,
                compression_settings=U.TextureCompressionSettings.TC_DEFAULT,
                mip_gen_settings=U.TextureMipGenSettings.TMGS_SHARPEN1,
                address_x=U.TextureAddress.TA_CLAMP,address_y=U.TextureAddress.TA_CLAMP).items():
    tex.set_editor_property(k,v)
assert lib.save_loaded_asset(tex,False)
me=U.MaterialEditingLibrary
mat=tools.create_asset('M_GateEnamel',folder,U.Material,U.MaterialFactoryNew())
assert mat
mat.set_editor_property('shading_model',U.MaterialShadingModel.MSM_DEFAULT_LIT)
mat.set_editor_property('two_sided',False)
def node(kind,x,y,**opts):
    v=me.create_material_expression(mat,kind,x,y)
    for key,value in opts.items():v.set_editor_property(key,value)
    return v
sample=node(U.MaterialExpressionTextureSample,-670,-120,texture=tex,sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR)
assert me.connect_material_property(sample,'RGB',U.MaterialProperty.MP_BASE_COLOR)
for plug,c,y in ((U.MaterialProperty.MP_METALLIC,0.09,220),(U.MaterialProperty.MP_ROUGHNESS,0.57,320)):
    value=node(U.MaterialExpressionConstant,-300,y,r=c)
    assert me.connect_material_property(value,'',plug)
# Photoluminescent ink on a dark base. Preserve local shading and the lights-off silhouette.
lume=node(U.MaterialExpressionMultiply,-300,50,const_b=0.093)
assert me.connect_material_expressions(sample,'RGB',lume,'A')
assert me.connect_material_property(lume,'',U.MaterialProperty.MP_EMISSIVE_COLOR)
me.recompile_material(mat)
assert me.get_num_material_expressions(mat)==4 and lib.save_loaded_asset(mat,False)
(root/'gate.ok').write_text(str(mat.get_name()))
