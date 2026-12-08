"""Unreal commandlet. Change visual LOD0 in stock mesh copies in the isolation host."""
import json
import os
from pathlib import Path
import unreal as u

lab=Path(os.environ["WF_DECK_LAB"])
deck_set=os.environ.get("WF_DECK_SET","sample")
assert deck_set in ("sample","ribs-r2")
out=lab/"Automation/Evidence/K01CargoDeckStudy"/deck_set
if "WF_VISUAL_STUDY_DIR" in os.environ:
    out=Path(os.environ["WF_VISUAL_STUDY_DIR"]).resolve()
    assert out.is_relative_to((lab/"Automation/Evidence").resolve())
assert Path(u.Paths.project_dir()).resolve()==(lab/"Automation/Work/Release382Assets").resolve()
assert "-nullrhi" in u.SystemLibrary.get_command_line().lower()
spec=json.loads((out/"geometry.json").read_bytes())["assets"]
part_to_import=os.environ.get("WF_VISUAL_STUDY_PART")
if part_to_import:
    spec={part_to_import:spec[part_to_import]}
lib=u.EditorAssetLibrary
sub=u.get_default_object(u.StaticMeshEditorSubsystem)
tools=u.AssetToolsHelpers.get_asset_tools()
phase=os.environ["WF_DECK_PHASE"]

def info(mesh):
    lods=[]
    for lod in range(mesh.get_num_lods()):
        counts=[]
        xyz=[]
        for section in range(mesh.get_num_sections(lod)):
            verts,indices,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,lod,section)
            xyz.extend((p.x,p.y,p.z) for p in verts)
            counts.append(len(indices)//3)
        lods.append(dict(counts=counts,uv=sub.get_num_uv_channels(mesh,lod),
                         bounds=[[round(f(p[k] for p in xyz),4) for k in range(3)] for f in (min,max)]))
    return dict(lods=lods,screens=[round(x,5) for x in sub.get_lod_screen_sizes(mesh)],
                collision=[sub.get_simple_collision_count(mesh),str(mesh.get_editor_property("body_setup").get_editor_property("collision_trace_flag"))],
                materials=[[str(s.material_slot_name),s.material_interface.get_path_name().split(".")[0]] for s in mesh.static_materials])

def import_fbx(mesh,geo):
    ui=u.FbxImportUI()
    ui.automated_import_should_detect_type=False
    ui.import_as_skeletal=ui.import_materials=ui.import_textures=False
    ui.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    data=ui.static_mesh_import_data
    data.combine_meshes=data.convert_scene=data.convert_scene_unit=data.transform_vertex_to_absolute=True
    data.generate_lightmap_u_vs=data.auto_generate_collision=data.remove_degenerates=False
    data.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    task=u.AssetImportTask()
    task.filename=str(out/"fbx"/(Path(geo["asset"]).name+".fbx"))
    task.destination_path="/Game/K01CargoDeck753Work"
    task.destination_name="Src_"+mesh.get_name()
    task.replace_existing=True
    task.options=ui
    task.factory=u.FbxFactory()
    task.automated=True
    tools.import_asset_tasks([task])
    assert len(task.imported_object_paths)==1,task.filename
    src=lib.load_asset(task.imported_object_paths[0])
    got=[str(s.get_editor_property("imported_material_slot_name")) for s in src.static_materials]
    assert set(got)==set(geo["slots"]),(got,geo["slots"])
    old=list(mesh.static_materials)
    old_names=[str(slot.material_slot_name) for slot in old]
    if "sourceSlots" in geo:
        assert old_names==geo["sourceSlots"] and set(old_names).issubset(got),(mesh.get_name(),old_names,got)
    else:
        assert len(old)==1 and old_names[0] in got,(mesh.get_name(),old_names,got)
    slots=old[:]
    for i,name in enumerate(got):
        bindings=geo.get("bindings",{})
        material=lib.load_asset(bindings.get(name,"/Game/Wayfarer/Materials/Instances/MI_"+name))
        assert material,name
        if name not in old_names:
            slot=src.static_materials[i]
            slot.set_editor_property("material_interface",material)
            slots.append(slot)
        elif name in bindings:
            slots[old_names.index(name)].set_editor_property("material_interface",material)
        else:
            assert old[old_names.index(name)].material_interface==material
        src.set_material(i,material)
    mesh.set_editor_property("static_materials",slots)
    assert sub.set_lod_from_static_mesh(mesh,0,src,0,True)==0
    assert [str(s.material_slot_name) for s in mesh.static_materials]==[str(s.material_slot_name) for s in slots]
    mesh.set_editor_property("static_materials",slots)
    settings=sub.get_lod_build_settings(mesh,0)
    settings.recompute_normals=False
    settings.recompute_tangents=True
    settings.generate_lightmap_u_vs=settings.remove_degenerates=False
    sub.set_lod_build_settings(mesh,0,settings)

def write(name,rows):
    (out/(name+".json")).write_text(json.dumps(rows,indent=2),encoding="utf8")

stock={} if phase=="import" else json.loads((out/"native-stock.json").read_bytes())
actual={}
for part,geo in spec.items():
    mesh=lib.load_asset(geo["asset"])
    assert isinstance(mesh,u.StaticMesh),geo["asset"]
    if phase=="import":
        stock[part]=info(mesh)
        assert sum(stock[part]["lods"][0]["counts"])==geo["sourceTriangles"],part
        import_fbx(mesh,geo)
        assert sub.set_lod_screen_sizes(mesh,stock[part]["screens"])
        assert lib.save_loaded_asset(mesh,False)
    data=info(mesh)
    lod=data["lods"][0]
    if "uvChannels" in geo:
        assert lod["uv"]==geo["uvChannels"],(part,lod["uv"],geo["uvChannels"])
    assert sum(lod["counts"])==geo["triangles"],(part,lod["counts"],geo["triangles"])
    assert {p[0] for p in data["materials"]}==set(geo["slots"])
    name,original=stock[part]["materials"][0]
    assert data["materials"][0]==[name,geo.get("bindings",{}).get(name,original)],part
    assert data["collision"]==stock[part]["collision"] and data["screens"]==stock[part]["screens"],part
    assert data["lods"][1:]==stock[part]["lods"][1:],part
    assert max(abs(a-b) for x,y in zip(lod["bounds"],geo["bounds"]) for a,b in zip(x,y))<.025,(part,lod["bounds"],geo["bounds"])
    actual[part]=data
if phase=="import":write("native-stock",stock)
write("native-"+phase,actual)
