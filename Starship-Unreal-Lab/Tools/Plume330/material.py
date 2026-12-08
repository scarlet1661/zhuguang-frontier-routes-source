"""Build the additive K-01 exhaust adapter in the isolated NullRHI asset host."""
import json
import os
from pathlib import Path
import unreal as U

root = Path(U.Paths.project_dir()).resolve()
assert root == Path(os.environ["WF_PLUME330_HOST"]).resolve()
assert "-nullrhi" in U.SystemLibrary.get_command_line().lower()
source = Path(os.environ["WF_PLUME330_GP008"])
folder = "/Game/Plume330"
lib = U.EditorAssetLibrary
edit = U.MaterialEditingLibrary
tools = U.AssetToolsHelpers.get_asset_tools()

def imported(path, options=None):
    task = U.AssetImportTask()
    task.filename = str(source / path)
    task.destination_path = folder
    task.automated = True
    task.save = False
    if options:
        task.options = options
        task.factory = U.FbxFactory()
    tools.import_asset_tasks([task])
    assert len(task.imported_object_paths) == 1, str(task.imported_object_paths)
    return U.load_asset(task.imported_object_paths[0])

def node(mat, cls, **props):
    n = edit.create_material_expression(mat, cls)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n

if os.environ["WF_PLUME330_PHASE"] == "create" and not lib.does_asset_exist(folder+"/SM_GP008_ThrustCone"):
    tex = imported("textures/standard/T_GP008_thrust.png")
    tex.set_editor_property("srgb", True)
    tex.set_editor_property("compression_no_alpha", False)
    assert lib.save_loaded_asset(tex, False)
    opt = U.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False, import_as_skeletal=False, import_materials=False, import_textures=False, mesh_type_to_import=U.FBXImportType.FBXIT_STATIC_MESH).items():
        opt.set_editor_property(k,v)
    for k,v in dict(auto_generate_collision=False, combine_meshes=True, convert_scene=True, convert_scene_unit=True, force_front_x_axis=False, generate_lightmap_u_vs=False).items():
        opt.static_mesh_import_data.set_editor_property(k,v)
    cone = imported("fbx/SM_GP008_ThrustCone.fbx",opt)
    assert lib.save_loaded_asset(cone, False)
if os.environ["WF_PLUME330_PHASE"] == "create":
    tex=U.load_asset(folder+"/T_GP008_thrust")
    mat = (U.load_asset(folder+"/M_K01_Exhaust") if lib.does_asset_exist(folder+"/M_K01_Exhaust") else
           tools.create_asset("M_K01_Exhaust",folder,U.Material,U.MaterialFactoryNew()))
    edit.delete_all_material_expressions(mat)
    mat.set_editor_property("two_sided",True)
    mat.set_editor_property("blend_mode",U.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property("shading_model",U.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("disable_depth_test",False)
    local_vertex=node(mat,U.MaterialExpressionPreSkinnedPosition)
    local_pixel=node(mat,U.MaterialExpressionVertexInterpolator)
    assert edit.connect_material_expressions(local_vertex,"",local_pixel,"")
    inputs=dict(Atlas=node(mat,U.MaterialExpressionTextureObject,texture=tex),
                UV=node(mat,U.MaterialExpressionTextureCoordinate),
                Local=local_pixel)
    for name in ("Frame","Intensity","Card"):
        inputs[name]=node(mat,U.MaterialExpressionScalarParameter,parameter_name=name,default_value=0.)
    pins=[]
    for name in inputs:
        p=U.CustomInput()
        p.set_editor_property("input_name",name)
        pins.append(p)
    code="""float2 uv = Card > 0.5 ? float2(Local.x,Local.y)*0.01+0.5 : UV;
float frame = fmod(floor(Frame),16.);
float2 atlasUV = (saturate(uv)+float2(fmod(frame,4.),floor(frame/4.)))*0.25;
float4 sprite = Texture2DSample(Atlas,AtlasSampler,atlasUV);
return sprite.rgb*sprite.a*float3(0.72,0.86,1.0)*Intensity;"""
    shader=node(mat,U.MaterialExpressionCustom,inputs=pins,code=code,output_type=U.CustomMaterialOutputType.CMOT_FLOAT3)
    for name,expr in inputs.items():
        assert edit.connect_material_expressions(expr,"",shader,name)
    assert edit.connect_material_property(shader,"",U.MaterialProperty.MP_EMISSIVE_COLOR)
    one=node(mat,U.MaterialExpressionConstant,r=1.)
    assert edit.connect_material_property(one,"",U.MaterialProperty.MP_OPACITY)
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat,False)

mesh=U.load_asset(folder+"/SM_GP008_ThrustCone")
mat=U.load_asset(folder+"/M_K01_Exhaust")
tex=U.load_asset(folder+"/T_GP008_thrust")
box=mesh.get_bounds()
low=box.origin-box.box_extent
high=box.origin+box.box_extent
assert abs(low.x)<.02 and abs(high.x-240.)<.02,(low,high)
assert tex.srgb and not tex.compression_no_alpha and mat.get_editor_property("two_sided") and not mat.get_editor_property("disable_depth_test")
assert mat.get_editor_property("blend_mode")==U.BlendMode.BLEND_ADDITIVE
report=dict(passed=True,coneCm=[low.x,high.x],atlasWidth=tex.blueprint_get_size_x(),material=mat.get_path_name())
Path(os.environ["WF_PLUME330_REPORT"]).write_text(json.dumps(report,indent=2),encoding="utf-8")

