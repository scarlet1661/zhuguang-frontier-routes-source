"""Import unmodified P0 as isolated inspection assets, no world or collision."""
import json,os
from pathlib import Path
import unreal as u
assert 'Release382Assets' in u.Paths.project_dir()
lab=Path(os.environ['WF457C_LAB']);out=Path(os.environ['WF457C_OUT']);phase=os.environ['WF457C_PHASE']
package=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p2-lift-support-r1'
manifest=json.loads((package/'manifest.json').read_text('utf-8-sig'))
folder='/Game/Wayfarer/Inspection457/C03Carriage';lib=u.EditorAssetLibrary
mats={s:('/Game/Wayfarer/Materials/M_Glass_TwoSided' if s=='M_Glass_TwoSided' else '/Game/Wayfarer/Materials/Instances/MI_'+s) for s in sorted({s for item in manifest['fbx'].values() for s in item['slots']})}
rows={}
for name,item in manifest['fbx'].items():
    path=folder+'/'+name
    if phase=='create':
        assert not lib.does_asset_exist(path),path
        ui=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():ui.set_editor_property(k,v)
        for k,v in dict(auto_generate_collision=False,combine_meshes=True,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,
                        generate_lightmap_u_vs=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():ui.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask();t.filename=str(package/item['fbx']);t.destination_path=folder;t.destination_name=name;t.automated=True;t.options=ui;t.factory=u.FbxFactory()
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]);assert len(t.imported_object_paths)==1
        mesh=u.load_asset(path);assert mesh
        slots=[str(s.material_slot_name) for s in mesh.get_editor_property('static_materials')]
        assert slots==item['slots'],(name,slots,item['slots'])
        for i,s in enumerate(slots):
            mat=u.load_asset(mats[s]);assert mat,mats[s];mesh.set_material(i,mat)
        mesh.set_editor_property('allow_cpu_access',True)
        assert lib.save_loaded_asset(mesh,False)
    mesh=u.load_asset(path);assert mesh
    slots=[str(s.material_slot_name) for s in mesh.get_editor_property('static_materials')]
    assert slots==item['slots']
    positions=[];triangles=0;sections=[]
    for i,s in enumerate(slots):
        assert mesh.get_material(i).get_path_name()==mats[s]+'.'+mats[s].rsplit('/',1)[-1]
        vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
        positions.extend([[v.x,v.y,v.z] for v in vs]);triangles+=len(ix)//3
        sections.append(dict(slot=s,triangles=len(ix)//3))
    assert triangles==item['triangles'],(name,triangles,item['triangles'])
    bounds=[[min(v[i] for v in positions) for i in range(3)],[max(v[i] for v in positions) for i in range(3)]]
    error=max(abs(bounds[j][i]-item['boundsUECm'][k][i]) for j,k in enumerate(('min','max')) for i in range(3))
    assert error<.02,(name,bounds,item['boundsUECm'])
    agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    collision={k:len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems')}
    assert not any(collision.values())
    if phase=='reload':
        task=u.AssetExportTask();task.object=mesh;task.filename=str(out/'roundtrip'/f'{name}.fbx');task.automated=True;task.prompt=False;task.replace_identical=False
        task.exporter=u.StaticMeshExporterFBX();task.options=u.FbxExportOption();assert u.Exporter.run_asset_export_task(task)
    rows[name]=dict(path=path,boundsCm=bounds,boundsErrorCm=error,triangles=triangles,sections=sections,collision=collision)
(out/(phase+'.json')).write_text(json.dumps(dict(passed=True,phase=phase,meshes=rows,installed=False,gpuVerified=False,
    actualCollisionOrWalkabilityVerified=False),indent=2),'utf8')
