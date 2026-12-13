"""Bake the legends once into an opaque enamel, never into the view."""
import os
from pathlib import Path
import unreal as U
root=Path(U.Paths.project_dir()).resolve()
assert root==Path(os.environ["FIRST_HAUL_SILL"]) and "-nullrhi" in U.SystemLibrary.get_command_line().lower()
assert (root/"IsolatedSill").read_text()=="989"
folder="/Game/FirstHaulSill"
lib=U.EditorAssetLibrary
tools=U.AssetToolsHelpers.get_asset_tools()
task=U.AssetImportTask()
task.filename=str(root/'T_Sill.png')
task.destination_path=folder
task.automated=True
tools.import_asset_tasks([task])
assert len(task.imported_object_paths)==1
tex=lib.load_asset(folder+'/T_Sill')
assert isinstance(tex,U.Texture2D)
for k,v in dict(srgb=True,compression_no_alpha=True,never_stream=True,
                compression_settings=U.TextureCompressionSettings.TC_DEFAULT,
                mip_gen_settings=U.TextureMipGenSettings.TMGS_SHARPEN1,
                address_x=U.TextureAddress.TA_CLAMP,address_y=U.TextureAddress.TA_CLAMP).items():
    tex.set_editor_property(k,v)
assert lib.save_loaded_asset(tex,False)
me=U.MaterialEditingLibrary
mat=tools.create_asset('M_Sill',folder,U.Material,U.MaterialFactoryNew())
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

opts=U.FbxImportUI()
for k,v in dict(automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,
                import_materials=False,import_textures=False,import_animations=False,
                mesh_type_to_import=U.FBXImportType.FBXIT_STATIC_MESH).items(): opts.set_editor_property(k,v)
data=opts.static_mesh_import_data
for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,
                convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=False,
                normal_import_method=U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():
    data.set_editor_property(k,v)
t=U.AssetImportTask()
t.filename=str(root/'SM_SillOuter.fbx')
t.destination_path=folder
t.destination_name='SM_SillOuter'
t.automated=True
t.options=opts
t.factory=U.FbxFactory()
tools.import_asset_tasks([t])
mesh=lib.load_asset(folder+'/SM_SillOuter')
assert isinstance(mesh,U.StaticMesh) and len(mesh.get_editor_property('static_materials'))==1
mesh.set_material(0,mat)
b=mesh.get_bounds()
lo=b.origin-b.box_extent
hi=b.origin+b.box_extent
actual=[lo.x,lo.y,lo.z,hi.x,hi.y,hi.z]
assert max(abs(a-c) for a,c in zip(actual,[-46.,0.,-5.8,46.,.42,5.8]))<.005,actual
assert mesh.get_material(0)==mat and lib.save_loaded_asset(mesh,False)
import json
(root/'sill.ok').write_text(json.dumps(dict(bounds=actual,asset=mesh.get_path_name())))
