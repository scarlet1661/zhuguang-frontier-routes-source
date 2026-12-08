"""Apply the screwless foredeck and its private satin finish inside the disposable host."""
import json
import os
from pathlib import Path
import unreal as u

LAB=Path(os.environ["WF_EXTERIOR_LAB"])
OUT=LAB/"Automation/Evidence/NoseCowl752/satin"
assert Path(u.Paths.project_dir()).resolve()==(LAB/"Automation/Work/Release382Assets").resolve()
assert "-nullrhi" in u.SystemLibrary.get_command_line().lower()
lib=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
sub=u.get_default_object(u.StaticMeshEditorSubsystem)
tools=u.AssetToolsHelpers.get_asset_tools()
base_path="/Game/Wayfarer/Inspection514/Exterior/Meshes/SM_C03_Hull"
folder="/Game/Wayfarer/NoseCowl752"
mi_path=folder+"/MI_C03_CowlSatin"
mesh=lib.load_asset(base_path)
assert isinstance(mesh,u.StaticMesh)
phase=os.environ["WF_EXTERIOR_PHASE"]
stock=json.loads((OUT.parent/"stock.json").read_bytes())["SM_C03_Hull"]


def path(obj):
    return obj.get_path_name().split(".")[0]


def inspect():
    lods=[]
    for lod in range(mesh.get_num_lods()):
        pts,counts=[],[]
        for section in range(mesh.get_num_sections(lod)):
            vertices,indices,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,lod,section)
            pts.extend((v.x,v.y,v.z) for v in vertices)
            counts.append(len(indices)//3)
        lods.append(dict(triangles=counts,bounds=[[round(f(p[i] for p in pts),3) for i in range(3)] for f in (min,max)],
                         uv=sub.get_num_uv_channels(mesh,lod)))
    return dict(materials=[[str(s.material_slot_name),path(s.material_interface)] for s in mesh.static_materials],
                lods=lods,screens=[round(v,5) for v in sub.get_lod_screen_sizes(mesh)],
                collision=[sub.get_simple_collision_count(mesh),str(mesh.get_editor_property("body_setup").get_editor_property("collision_trace_flag"))])


if phase=="import":
    assert inspect()==stock
    parent=mesh.get_material(0)
    satin=lib.load_asset(mi_path) if lib.does_asset_exist(mi_path) else tools.create_asset(
        "MI_C03_CowlSatin",folder,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
    assert satin
    edit.set_material_instance_parent(satin,parent)
    edit.set_material_instance_scalar_parameter_value(satin,"RoughnessScale",1.60)
    edit.update_material_instance(satin)
    assert lib.save_loaded_asset(satin,False)
    slots=list(mesh.static_materials)
    ui=u.FbxImportUI()
    ui.automated_import_should_detect_type=False
    ui.import_as_skeletal=ui.import_materials=ui.import_textures=False
    ui.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    data=ui.static_mesh_import_data
    data.combine_meshes=data.convert_scene=data.convert_scene_unit=data.transform_vertex_to_absolute=True
    data.generate_lightmap_u_vs=data.auto_generate_collision=data.remove_degenerates=False
    data.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    task=u.AssetImportTask()
    task.filename=str(OUT/"fbx/SM_C03_Hull.fbx")
    task.destination_path="/Game/NoseCowl752Work"
    task.destination_name="C03_CowlSource"
    task.factory=u.FbxFactory()
    task.options=ui
    task.automated=True
    tools.import_asset_tasks([task])
    src=lib.load_asset(task.imported_object_paths[0])
    expected=[str(s.material_slot_name) for s in slots]+["C03_CowlSatin"]
    got=[str(s.get_editor_property("imported_material_slot_name")) for s in src.static_materials]
    assert len(got)==len(expected) and set(got)==set(expected),(got,expected)
    extra=src.static_materials[got.index("C03_CowlSatin")]
    extra.set_editor_property("material_interface",satin)
    slots.append(extra)
    mesh.set_editor_property("static_materials",slots)
    for i,name in enumerate(got):
        src.set_material(i,slots[expected.index(name)].material_interface)
    assert sub.set_lod_from_static_mesh(mesh,0,src,0,True)==0
    assert [str(s.material_slot_name) for s in mesh.static_materials]==expected
    mesh.set_editor_property("static_materials",slots)
    settings=sub.get_lod_build_settings(mesh,0)
    settings.recompute_normals=False
    settings.recompute_tangents=True
    settings.generate_lightmap_u_vs=settings.remove_degenerates=False
    sub.set_lod_build_settings(mesh,0,settings)
    assert sub.set_lod_screen_sizes(mesh,stock["screens"])
    assert lib.save_loaded_asset(mesh,False)

actual=inspect()
shape=json.loads((OUT/"geometry.json").read_bytes())["parts"]["SM_C03_Hull"]
assert actual["materials"]==stock["materials"]+[["C03_CowlSatin",mi_path]]
assert actual["collision"]==stock["collision"] and actual["screens"]==stock["screens"]
assert actual["lods"][1:]==stock["lods"][1:]
lod=actual["lods"][0]
assert sorted(lod["triangles"])==sorted(shape["trianglesBySlot"]) and lod["uv"]==stock["lods"][0]["uv"],lod
assert lod["bounds"]==stock["lods"][0]["bounds"]
satin=mesh.get_material(4)
assert satin.parent==mesh.get_material(0)
assert abs(edit.get_material_instance_scalar_parameter_value(satin,"RoughnessScale")-1.6)<.0001
assert all(edit.get_material_instance_texture_parameter_value(satin,p)==
           edit.get_material_instance_texture_parameter_value(satin.parent,p) for p in ("BaseColor","ORM","Normal"))
(OUT/(phase+".json")).write_text(json.dumps({"SM_C03_Hull":actual},indent=2),encoding="utf8")
