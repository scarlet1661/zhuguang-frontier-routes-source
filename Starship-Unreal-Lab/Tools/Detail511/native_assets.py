"""Import/reopen the one P17 mesh in the existing isolated host, NullRHI only."""
import json,os,math
from pathlib import Path
import unreal as u
L=Path(os.environ['WF511_LAB']);E=Path(os.environ['WF511_OUT']);phase=os.environ['WF511_PHASE']
H=L/'Automation/Work/Release382Assets'
assert Path(u.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p17-cockpit-detail'
F='/Game/Wayfarer/Inspection511/C03Cockpit/Meshes';name='SM_C03_Interior'
old=u.load_asset('/Game/Wayfarer/Inspection509/C03ColdChain/Meshes/'+name);assert old
lib=u.EditorAssetLibrary;sub=u.get_default_object(u.StaticMeshEditorSubsystem)
if phase=='create':
    assert not lib.does_asset_exist(F+'/'+name)
    opt=u.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
    for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,normal_generation_method=u.FBXNormalGenerationMethod.MIKK_T_SPACE).items():opt.static_mesh_import_data.set_editor_property(k,v)
    t=u.AssetImportTask();t.filename=str(P/'fbx'/f'{name}.fbx');t.destination_path=F;t.destination_name=name;t.automated=True;t.options=opt;t.factory=u.FbxFactory()
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    mesh=u.load_asset(F+'/'+name);assert mesh;mesh.set_editor_property('allow_cpu_access',True)
    for i in range(len(old.static_materials)):mesh.set_material(i,old.get_material(i))
    assert lib.save_loaded_asset(mesh,False)
mesh=u.load_asset(F+'/'+name);assert mesh
slots=[str(x.material_slot_name) for x in mesh.static_materials]
assert slots==['mat_0028','mat_0004','mat_0003','mat_0000']
assert all(mesh.get_material(i)==old.get_material(i) for i in range(4))
assert sub.get_num_uv_channels(mesh,0)==2 and mesh.get_num_lods()==1
counts=[];points=[]
for section in range(mesh.get_num_sections(0)):
    vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,section)
    counts.append(len(ix)//3);points.extend((v.x,v.y,v.z) for v in vs)
    assert all(math.isfinite(a) for n in ns for a in (n.x,n.y,n.z))
assert sum(counts)==5430
screen=next(i for i,x in enumerate(slots) if x=='mat_0003');assert counts[screen]==36
agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
bounds=[[min(p[j] for p in points) for j in range(3)],[max(p[j] for p in points) for j in range(3)]]
(E/(phase+'.json')).write_bytes(json.dumps(dict(passed=True,triangles=sum(counts),sectionTriangles=counts,
    sharedScreenTriangles=36,slots=slots,materials=[mesh.get_material(i).get_path_name() for i in range(4)],
    bounds=bounds,uvChannels=2,noCollision=True,installed=False),indent=2).encode())
