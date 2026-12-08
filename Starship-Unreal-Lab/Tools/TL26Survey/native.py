import os
from pathlib import Path
import sys
import unreal as u
sys.path.insert(0,os.environ["WF_TL26_SCRIPT"])
from common import OUT,WORK,PACKAGE,ROOT,data,write,sha

assert Path(u.Paths.project_dir()).resolve()==WORK.resolve()
assert "-nullrhi" in u.SystemLibrary.get_command_line().lower()
phase=os.environ["WF_TL26_PHASE"]
lib=u.EditorAssetLibrary
sub=u.get_default_object(u.StaticMeshEditorSubsystem)
tools=u.AssetToolsHelpers.get_asset_tools()
edit=u.MaterialEditingLibrary
a=data("assembly")
b=data("bindings")

def load(p):
    obj=lib.load_asset(p)
    assert obj,p
    return obj
def save(obj):assert lib.save_loaded_asset(obj,False),obj
def path(obj):return obj.get_path_name().split(".")[0]
def imported(name,folder,file,opts=None):
    p=ROOT+"/"+folder+"/"+name
    if phase=="import" and not lib.does_asset_exist(p):
        task=u.AssetImportTask()
        task.filename=str(PACKAGE/file)
        task.destination_path=ROOT+"/"+folder
        task.destination_name=name
        task.automated=True
        if opts:
            task.options=opts
            task.factory=u.FbxFactory()
        tools.import_asset_tasks([task])
        assert len(task.imported_object_paths)==1,(name,task.imported_object_paths)
    return load(p)

textures={}
for name,t in b["textures"].items():
    obj=imported(name,"Textures",t["file"])
    c={"TC_Normalmap":u.TextureCompressionSettings.TC_NORMALMAP,"TC_Default":u.TextureCompressionSettings.TC_DEFAULT,"TC_Masks":u.TextureCompressionSettings.TC_MASKS}[t["compression"]]
    mip=u.TextureMipGenSettings.TMGS_NO_MIPMAPS
    if phase=="import":
        for k,v in dict(srgb=t["sRGB"],compression_settings=c,mip_gen_settings=mip,flip_green_channel=False).items():obj.set_editor_property(k,v)
        save(obj)
    assert obj.srgb==t["sRGB"] and obj.compression_settings==c and obj.get_editor_property("mip_gen_settings")==mip and not obj.flip_green_channel
    textures[name]=obj

spec=b["instances"]["MI_TL26_Surface"]
parent=load(spec["parentSuggested"])
glass=load(b["instances"]["M_Glass_TwoSided"]["nativePath"])
mi_path=ROOT+"/Materials/MI_TL26_Surface"
if phase=="import":
    mi=load(mi_path) if lib.does_asset_exist(mi_path) else tools.create_asset("MI_TL26_Surface",ROOT+"/Materials",u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(mi,parent)
    for k,n in spec["textures"].items():edit.set_material_instance_texture_parameter_value(mi,k,textures[n])
    edit.set_material_instance_vector_parameter_value(mi,"Tint",u.LinearColor(1,1,1,1))
    for k in ("RoughnessScale","MetallicScale","NormalStrength"):edit.set_material_instance_scalar_parameter_value(mi,k,1.)
    edit.update_material_instance(mi)
    save(mi)
mi=load(mi_path)
assert mi.parent==parent
assert all(edit.get_material_instance_texture_parameter_value(mi,k)==textures[n] for k,n in spec["textures"].items())
assert all(abs(edit.get_material_instance_scalar_parameter_value(mi,k)-1)<1e-5 for k in ("RoughnessScale","MetallicScale","NormalStrength"))
rgb=edit.get_material_instance_vector_parameter_value(mi,"Tint")
assert (rgb.r,rgb.g,rgb.b,rgb.a)==(1,1,1,1)

rows={}
triangles={}
for name,part in a["parts"].items():
    ui=u.FbxImportUI()
    ui.automated_import_should_detect_type=False
    ui.import_as_skeletal=ui.import_materials=ui.import_textures=False
    ui.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    d=ui.static_mesh_import_data
    d.combine_meshes=d.convert_scene=d.convert_scene_unit=d.transform_vertex_to_absolute=True
    d.force_front_x_axis=d.generate_lightmap_u_vs=d.auto_generate_collision=False
    d.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS
    mesh=imported(name,"Meshes",part["fbx"],ui)
    assert [str(s.material_slot_name) for s in mesh.static_materials]==[part["slot"]],name
    mat=glass if name=="SM_TL26_Glass" else mi
    if phase=="import":
        mesh.set_material(0,mat)
        mesh.set_editor_property("allow_cpu_access",True)
        save(mesh)
    assert mesh.get_material(0)==mat and sub.get_simple_collision_count(mesh)==0
    assert mesh.get_num_lods()==1 and sub.get_num_uv_channels(mesh,0)==2
    verts,idx,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
    pts=[[v.x,v.y,v.z] for v in verts]
    assert len(idx)//3==part["triangles"],(name,len(idx)//3,part["triangles"])
    triangles[name]=dict(points=pts,indices=list(idx))
    rows[name]=dict(asset=path(mesh),material=path(mat),triangles=len(idx)//3,
        bounds=[[round(f(v[j] for v in pts),4) for j in range(3)] for f in (min,max)],uvChannels=2,simpleShapes=0)
assert sum(r["triangles"] for r in rows.values())==a["totalTriangles"]
if phase=="reopen":write(OUT/"native-geometry.json",triangles)
write(OUT/(phase+".json"),dict(parts=rows,textures={k:path(v) for k,v in textures.items()},privateMI=mi_path,parent=path(parent)))
