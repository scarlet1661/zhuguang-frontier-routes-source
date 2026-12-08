from pathlib import Path
import os, sys, json
lab = Path(__file__).resolve().parents[2]
out = lab / 'Automation/Evidence/Distribution725'
folder = '/Game/Wayfarer/Distribution725'
name = 'SM_K01_Distribution'
asset = folder+'/'+name
spec = json.loads((out/'export.json').read_bytes())
materials = [folder+'/MI_'+key for key in sorted(spec['palette'])]

def editor(phase):
    import unreal as u
    assert Path(u.Paths.project_dir()).resolve() == lab/'Automation/Work/Release382Assets'
    lib, edit = u.EditorAssetLibrary, u.MaterialEditingLibrary
    sub = u.get_default_object(u.StaticMeshEditorSubsystem)
    if phase == 'import':
        pbr = u.load_asset('/Game/Wayfarer/Materials/M_PBR')
        assert pbr
        tools = u.AssetToolsHelpers.get_asset_tools()
        for key, props in spec['palette'].items():
            mi = lib.load_asset(folder+'/MI_'+key) if lib.does_asset_exist(folder+'/MI_'+key) else tools.create_asset('MI_'+key,folder,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
            edit.set_material_instance_parent(mi,pbr)
            edit.set_material_instance_vector_parameter_value(mi,'Tint',u.LinearColor(*props['rgb'],1))
            edit.set_material_instance_vector_parameter_value(mi,'Emission',u.LinearColor(0,0,0,1))
            for param,k in [('Roughness','rough'),('Metallic','metal')]:
                edit.set_material_instance_scalar_parameter_value(mi,param,props[k])
            edit.update_material_instance(mi)
            assert lib.save_loaded_asset(mi,False)
        if not lib.does_asset_exist(asset):
            opts = u.FbxImportUI()
            opts.automated_import_should_detect_type=False
            opts.import_materials=opts.import_textures=opts.import_as_skeletal=False
            opts.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
            data=opts.static_mesh_import_data
            data.combine_meshes=data.convert_scene=data.convert_scene_unit=data.transform_vertex_to_absolute=True
            data.remove_degenerates=data.generate_lightmap_u_vs=data.auto_generate_collision=False
            data.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
            task=u.AssetImportTask()
            task.filename,task.destination_path,task.destination_name=str(out/(name+'.fbx')),folder,name
            task.automated,task.options,task.factory=True,opts,u.FbxFactory()
            tools.import_asset_tasks([task])
    mesh=u.load_asset(asset)
    slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    assert sorted(slots)==sorted(spec['palette']),slots
    if phase=='import':
        mesh.set_editor_property('allow_cpu_access',True)
        for i,key in enumerate(slots): mesh.set_material(i,lib.load_asset(folder+'/MI_'+key))
        assert lib.save_loaded_asset(mesh,False)
    assert all(mesh.get_material(i).get_name()=='MI_'+key for i,key in enumerate(slots))
    assert sub.get_simple_collision_count(mesh)==0
    pts, count=[],0
    for i in range(len(slots)):
        vs,ind,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
        pts.extend(v.to_tuple() for v in vs)
        count+=len(ind)//3
    bounds=[[fn(p[i] for p in pts) for i in range(3)] for fn in (min,max)]
    assert all(abs(a-b)<.08 for ea,eb in zip(bounds,spec['bounds']) for a,b in zip(ea,eb)),bounds
    assert count>spec['triangles']*.98 and count<=spec['triangles'],count
    (out/(phase+'.json')).write_text(json.dumps(dict(asset=asset,slots=slots,triangles=count,bounds=bounds),indent=2),'utf8')

if os.getenv('WF_CABINET725_PHASE'):
    editor(os.environ['WF_CABINET725_PHASE'])
elif __name__=='__main__':
    sys.path.insert(0,str(lab/'Tools/RockStation613'))
    from candidate_review import game, observe_stop_request
    from Workflow.resource_budget import reserve
    observe_stop_request()
    for phase in ('import','reopen'):
        if (out/(phase+'.json')).exists(): continue
        with reserve('texture'):
            game.guard.idle(game.host)
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                           '-script='+str(Path(__file__).resolve()),*game.guard.FLAGS],game.host,phase,out,
                          dict(os.environ,WF_CABINET725_PHASE=phase,WAYFARER_COMMANDLET='1'))
        assert (out/(phase+'.json')).exists(),out/(phase+'.log')
    assert game.read(out/'import.json')==game.read(out/'reopen.json')
    game.write(out/'asset.json',dict(asset=asset,cookSinglePackageNoRefs=True))
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(asset[6:]),'Distribution725Cook',assets_only=True,extra_assets=materials,container_name='Distribution725_7_P')
