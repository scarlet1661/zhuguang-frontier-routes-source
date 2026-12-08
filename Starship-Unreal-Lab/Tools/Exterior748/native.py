"""Read the installed source models and replace only the geometry of LOD0 in a disposable host."""
import json
import os
import sys
from pathlib import Path
import unreal as ue

lab = Path(os.environ["WF_EXTERIOR_LAB"])
sys.path.insert(0, str(lab/"Tools/Exterior748"))
from assets import OUT, NAMES

if os.environ.get("WF_K01_OUTLET_827") == "1":
    OUT = lab/"Automation/Evidence/K01HullOutlet827"
    NAMES = {f"part_{i:05d}":f"/Game/Wayfarer/Meshes/batch_013_part_{i:05d}" for i in (2475,2476)}

phase = os.environ["WF_EXTERIOR_PHASE"]
assert Path(ue.Paths.project_dir()).resolve() == (lab/"Automation/Work/Release382Assets").resolve()
assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)
lib = ue.EditorAssetLibrary
tools = ue.AssetToolsHelpers.get_asset_tools()

def inspect(mesh):
    materials = [(str(s.material_slot_name), s.material_interface.get_path_name().split(".")[0]) for s in mesh.static_materials]
    lods = []
    for lod in range(mesh.get_num_lods()):
        pts, tris = [], []
        for section in range(mesh.get_num_sections(lod)):
            verts, ix, *_ = ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,lod,section)
            pts.extend((v.x,v.y,v.z) for v in verts)
            tris.append(len(ix)//3)
        assert pts and sum(tris)
        lods.append(dict(triangles=tris, bounds=[[round(fn(p[i] for p in pts),3) for i in range(3)] for fn in (min,max)],
                         uv=sub.get_num_uv_channels(mesh,lod)))
    return dict(materials=materials,lods=lods,collision=[sub.get_simple_collision_count(mesh),
                str(mesh.get_editor_property("body_setup").get_editor_property("collision_trace_flag"))],
                screens=[round(v,5) for v in sub.get_lod_screen_sizes(mesh)])

def install(key,mesh):
    screen_sizes=list(sub.get_lod_screen_sizes(mesh))
    ui = ue.FbxImportUI()
    ui.automated_import_should_detect_type=False
    ui.import_as_skeletal=ui.import_materials=ui.import_textures=False
    ui.mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH
    data=ui.static_mesh_import_data
    data.combine_meshes=data.convert_scene=data.convert_scene_unit=data.transform_vertex_to_absolute=True
    data.generate_lightmap_u_vs=data.auto_generate_collision=data.remove_degenerates=False
    data.normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    task=ue.AssetImportTask()
    task.filename=str(OUT/"fbx"/(key+".fbx"))
    task.destination_path="/Game/Exterior748Work"
    task.destination_name=key
    task.factory=ue.FbxFactory()
    task.options=ui
    task.automated=True
    tools.import_asset_tasks([task])
    src=lib.load_asset(task.destination_path+"/"+key)
    assert isinstance(src,ue.StaticMesh),key
    original=list(mesh.static_materials)
    actual=[str(s.get_editor_property("imported_material_slot_name")) for s in src.static_materials]
    expected=[str(s.material_slot_name) for s in original]
    assert set(actual)==set(expected),(key,actual,expected)
    # Use the installed interfaces/slot names when UE matches sections across meshes.
    for i,n in enumerate(actual):
        src.set_material(i,original[expected.index(n)].material_interface)
    assert sub.set_lod_from_static_mesh(mesh,0,src,0,True)==0,key
    assert [str(s.material_slot_name) for s in mesh.static_materials]==expected,(key,mesh.static_materials)
    mesh.set_editor_property("static_materials",original)
    build=sub.get_lod_build_settings(mesh,0)
    build.recompute_normals=False
    build.recompute_tangents=True
    build.generate_lightmap_u_vs=False
    build.remove_degenerates=False
    sub.set_lod_build_settings(mesh,0,build)
    assert sub.set_lod_screen_sizes(mesh,screen_sizes)
    assert lib.save_loaded_asset(mesh,False)

rows={}
for key,path in NAMES.items():
    mesh=lib.load_asset(path)
    assert isinstance(mesh,ue.StaticMesh),path
    if phase=="import":
        install(key,mesh)
    rows[key]=inspect(mesh)
if phase!="stock":
    old=json.loads((OUT/"stock.json").read_bytes())
    geo=json.loads((OUT/"geometry.json").read_bytes())["parts"]
    for key,row in rows.items():
        original=old[key]
        assert [list(v) for v in row["materials"]]==original["materials"] and row["collision"]==original["collision"],key
        assert row["lods"][1:]==original["lods"][1:] and row["screens"]==original["screens"],(key,row["lods"][1:],original["lods"][1:],row["screens"],original["screens"])
        assert sum(row["lods"][0]["triangles"])==geo[key]["triangles"],(key,row,geo[key])
        assert row["lods"][0]["uv"]==original["lods"][0]["uv"],key
        assert max(abs(x-y) for a,b in zip(row["lods"][0]["bounds"],geo[key]["boundsLocalCm"]) for x,y in zip(a,b))<.06,(key,row,geo[key])
(OUT/(phase+".json")).write_text(json.dumps(rows,indent=2),encoding="utf8")
