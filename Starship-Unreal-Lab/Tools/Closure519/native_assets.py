"""Import/reopen one closure in the isolated host. Reuse the installed P22 MI."""
import json,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF519_LAB']);E=Path(os.environ['WF519_OUT']);phase=os.environ['WF519_PHASE']
H=L/'Automation/Work/Release382Assets'
assert Path(u.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p23-cockpit-closure'
F='/Game/Wayfarer/Inspection519/C03Closure';path=F+'/Meshes/SM_C03_CockpitClosure'
lib=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();sub=u.get_default_object(u.StaticMeshEditorSubsystem)
interior=u.load_asset('/Game/Wayfarer/Inspection517/C03Cockpit/Meshes/SM_C03_Interior');assert interior
mi=interior.get_material(0);assert mi.get_name()=='MI_C03_Cockpit517_mat_0028'
if phase=='create':
    assert not lib.does_asset_exist(path)
    opt=u.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
    for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,normal_generation_method=u.FBXNormalGenerationMethod.MIKK_T_SPACE).items():opt.static_mesh_import_data.set_editor_property(k,v)
    t=u.AssetImportTask();t.filename=str(P/'fbx/SM_C03_CockpitClosure.fbx');t.destination_path=F+'/Meshes';t.destination_name='SM_C03_CockpitClosure';t.automated=True;t.options=opt;t.factory=u.FbxFactory()
    tools.import_asset_tasks([t]);m=u.load_asset(path);assert m
    m.set_editor_property('allow_cpu_access',True);m.set_material(0,mi);assert lib.save_loaded_asset(m,False)
m=u.load_asset(path);assert m
assert [str(x.material_slot_name) for x in m.static_materials]==['mat_0028'] and m.get_material(0)==mi
assert m.get_num_lods()==1 and m.get_num_sections(0)==1 and sub.get_num_uv_channels(m,0)==2
vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(m,0,0)
assert len(ix)//3==92 and all(n.x<-.999 for n in ns)
assert all(abs(v.x-933.5)<.01 for v in vs) and abs(min(v.z for v in vs)-100)<.01 and abs(max(v.z for v in vs)-205)<.01
assert abs(min(v.y for v in vs)+280.71258)<.01 and abs(max(v.y for v in vs)-280.71258)<.01
agg=m.get_editor_property('body_setup').get_editor_property('agg_geom')
assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
(E/(phase+'.json')).write_bytes(json.dumps(dict(passed=True,triangles=len(ix)//3,vertices=len(vs),uvChannels=2,slot='mat_0028',material=mi.get_path_name(),
    normalsFaceAft=True,boundsMatch=True,noCollision=True,newTextures=0,newMaterials=0,installed=False,gpuVerified=False),indent=2).encode())
