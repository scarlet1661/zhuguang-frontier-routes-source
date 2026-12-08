"""P16 three meshes, isolated asset host only. Existing materials remain read-only."""
import json,os,math
from pathlib import Path
import unreal as u
L=Path(os.environ['WF509_LAB']);E=Path(os.environ['WF509_OUT']);phase=os.environ['WF509_PHASE']
H=L/'Automation/Work/Release382Assets'
assert Path(u.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p16-coldchain-detail'
F='/Game/Wayfarer/Inspection509/C03ColdChain/Meshes';B='/Game/Wayfarer/Inspection472/C03Interior'
tools=u.AssetToolsHelpers.get_asset_tools();lib=u.EditorAssetLibrary;sub=u.get_default_object(u.StaticMeshEditorSubsystem)
spec=json.loads((P/'data/bindings.json').read_text('utf-8'))
rows={}
for name,entry in spec['meshes'].items():
    old=u.load_asset(B+'/Meshes/'+name);assert old
    if phase=='create':
        assert not lib.does_asset_exist(F+'/'+name)
        opt=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
        for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,normal_generation_method=u.FBXNormalGenerationMethod.MIKK_T_SPACE).items():opt.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask();t.filename=str(P/entry['fbx']);t.destination_path=F;t.destination_name=name;t.automated=True;t.options=opt;t.factory=u.FbxFactory();tools.import_asset_tasks([t])
        mesh=u.load_asset(F+'/'+name);assert mesh;mesh.set_editor_property('allow_cpu_access',True)
        for i in range(len(old.static_materials)):mesh.set_material(i,old.get_material(i))
        if name.startswith('SM_C03_Cooling'):
            assert sub.set_lod_from_static_mesh(mesh,1,old,0,True)==1
            assert sub.set_lod_screen_sizes(mesh,[1.,.12])
        assert lib.save_loaded_asset(mesh,False)
    mesh=u.load_asset(F+'/'+name);assert mesh
    slots=[str(s.material_slot_name) for s in mesh.static_materials]
    assert slots==[x['slot'] for x in entry['slots']]
    assert all(mesh.get_material(i)==old.get_material(i) for i in range(len(slots)))
    assert sub.get_num_uv_channels(mesh,0)==2
    counts=[];bounds=[]
    for lod in range(mesh.get_num_lods()):
        tri=0;points=[]
        for section in range(mesh.get_num_sections(lod)):
            vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,lod,section)
            tri+=len(ix)//3;points.extend((v.x,v.y,v.z) for v in vs)
            assert all(math.isfinite(x) for v in ns for x in (v.x,v.y,v.z))
        counts.append(tri);bounds.append([[min(p[j] for p in points) for j in range(3)],[max(p[j] for p in points) for j in range(3)]])
    assert counts==([572,24] if name.startswith('SM_C03_Cooling') else [5178]),(name,counts)
    agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
    rows[name]=dict(lodTriangles=counts,slots=slots,materials=[mesh.get_material(i).get_path_name() for i in range(len(slots))],bounds=bounds,uvChannels=2,noCollision=True)
(E/(phase+'.json')).write_bytes(json.dumps(dict(passed=True,meshes=rows,installed=False),indent=2).encode())
