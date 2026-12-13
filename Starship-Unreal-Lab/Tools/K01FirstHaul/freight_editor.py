"""Calibrate the metre FBX to local UE centimetres. Preserve imported normals."""
import os
from pathlib import Path
import unreal as U
root=Path(U.Paths.project_dir()).resolve()
assert root==Path(os.environ["FIRST_HAUL_PRESS"]) and "-nullrhi" in U.SystemLibrary.get_command_line().lower()
assert (root/"IsolatedPressure").read_text()=="983"
folder="/Game/FirstHaulPress"
lib=U.EditorAssetLibrary
tools=U.AssetToolsHelpers.get_asset_tools()
def sheet(name,response=False):
    task=U.AssetImportTask()
    task.filename=str(root/(name+'.png'))
    task.destination_path=folder
    task.automated=True
    tools.import_asset_tasks([task])
    assert len(task.imported_object_paths)==1
    tex=lib.load_asset(folder+'/'+name)
    assert isinstance(tex,U.Texture2D)
    for k,v in dict(srgb=not response,compression_no_alpha=True,never_stream=True,
            compression_settings=U.TextureCompressionSettings.TC_MASKS if response else U.TextureCompressionSettings.TC_DEFAULT,
            mip_gen_settings=U.TextureMipGenSettings.TMGS_SHARPEN1,
            address_x=U.TextureAddress.TA_CLAMP,address_y=U.TextureAddress.TA_CLAMP).items():
        tex.set_editor_property(k,v)
    assert lib.save_loaded_asset(tex,False)
    return tex
me=U.MaterialEditingLibrary
mat=tools.create_asset('M_Freight',folder,U.Material,U.MaterialFactoryNew())
assert mat
mat.set_editor_property('shading_model',U.MaterialShadingModel.MSM_DEFAULT_LIT)
mat.set_editor_property('two_sided',False)
def node(kind,x,y,**opts):
    v=me.create_material_expression(mat,kind,x,y)
    for key,value in opts.items():v.set_editor_property(key,value)
    return v
color=node(U.MaterialExpressionTextureSample,-480,-220,texture=sheet('T_Insulated'),sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR)
surface=node(U.MaterialExpressionTextureSample,-480,110,texture=sheet('T_CrateResponse',True),sampler_type=U.MaterialSamplerType.SAMPLERTYPE_MASKS)
assert me.connect_material_property(color,'RGB',U.MaterialProperty.MP_BASE_COLOR)
for pin,attr in [('R',U.MaterialProperty.MP_AMBIENT_OCCLUSION),('G',U.MaterialProperty.MP_ROUGHNESS),('B',U.MaterialProperty.MP_METALLIC)]:
    assert me.connect_material_property(surface,pin,attr)
me.recompile_material(mat)
assert me.get_num_material_expressions(mat)==2 and lib.save_loaded_asset(mat,False)

for suffix,half,top in (('1',27.,50.),('4',55.75,103.5)):
    name='SM_Insulated'+suffix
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
    t.filename=str(root/(name+'.fbx'))
    t.destination_path=folder
    t.destination_name=name
    t.automated=True
    t.options=opts
    tools.import_asset_tasks([t])
    assert len(t.imported_object_paths)==1
    mesh=lib.load_asset(folder+'/'+name)
    assert isinstance(mesh,U.StaticMesh) and len(mesh.get_editor_property('static_materials'))==1
    mesh.set_material(0,mat)
    b=mesh.get_bounds()
    lo=b.origin-b.box_extent
    hi=b.origin+b.box_extent
    actual=[lo.x,lo.y,lo.z,hi.x,hi.y,hi.z]
    assert max(abs(a-c) for a,c in zip(actual,[-25.,-half,0.,25.,half,top]))<.005,actual
    assert mesh.get_material(0)==mat and lib.save_loaded_asset(mesh,False)
