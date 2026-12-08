"""P19 four isolated assets: preserve materials, import authored normals, reopen."""
import hashlib,json,math,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF513_LAB']);E=Path(os.environ['WF513_OUT']);phase=os.environ['WF513_PHASE']
H=L/'Automation/Work/Release382Assets'
assert Path(u.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
receipt=json.loads((E.parent/'cpu-review.json').read_bytes());assert receipt['passed']
F='/Game/Wayfarer/Inspection513/C03Boarding/Meshes'
lib=u.EditorAssetLibrary;sub=u.get_default_object(u.StaticMeshEditorSubsystem);result=[]
for row in receipt['parts']:
    source=Path(row['candidatePath']);name=row['name']
    assert hashlib.sha256(source.read_bytes()).hexdigest()==row['candidateSHA256']
    old=u.load_asset(row['baselineAsset']);assert old
    if phase=='create':
        assert not lib.does_asset_exist(F+'/'+name)
        opt=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
        for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,normal_generation_method=u.FBXNormalGenerationMethod.MIKK_T_SPACE).items():opt.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask();t.filename=str(source);t.destination_path=F;t.destination_name=name;t.automated=True;t.options=opt;t.factory=u.FbxFactory()
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
        mesh=u.load_asset(F+'/'+name);assert mesh;mesh.set_editor_property('allow_cpu_access',True)
        mesh.set_material(0,old.get_material(0));assert lib.save_loaded_asset(mesh,False)
    mesh=u.load_asset(F+'/'+name);assert mesh
    assert [str(x.material_slot_name) for x in mesh.static_materials]==row['slots']==['mat_0003']
    assert mesh.get_material(0)==old.get_material(0) and sub.get_num_uv_channels(mesh,0)==2 and mesh.get_num_lods()==1
    vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
    assert len(ix)//3==row['triangles'] and all(math.isfinite(a) for n in ns for a in (n.x,n.y,n.z))
    points=[(v.x,v.y,v.z) for v in vs]
    bounds=[[min(p[j] for p in points) for j in range(3)],[max(p[j] for p in points) for j in range(3)]]
    assert max(abs(a-b) for aa,bb in zip(bounds,row['boundsUECm']) for a,b in zip(aa,bb))<.002
    agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
    result.append(dict(name=name,triangles=len(ix)//3,slots=row['slots'],material=mesh.get_material(0).get_path_name(),bounds=bounds,uvChannels=2,noCollision=True))
(E/(phase+'.json')).write_bytes(json.dumps(dict(passed=True,parts=result,installed=False),indent=2).encode())
