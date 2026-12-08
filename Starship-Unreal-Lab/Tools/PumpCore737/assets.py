"""Import into the existing isolated art host, reopen and cook only these three meshes."""
import json
import os
from pathlib import Path
import sys

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/PumpCore737'
HOST=LAB/'Automation/Work/Release382Assets'
FOLDER='/Game/Wayfarer/PumpCore737'


def editor(phase,retained=()):
    import unreal as u
    assert Path(u.Paths.project_dir()).resolve()==HOST
    meshes=json.loads((OUT/'geometry.json').read_bytes())
    lib=u.EditorAssetLibrary
    sub=u.get_default_object(u.StaticMeshEditorSubsystem)
    result={}
    for name,spec in meshes.items():
        path=FOLDER+'/'+name
        write_mesh=phase=='import' and name not in retained
        if write_mesh:
            settings=u.FbxImportUI()
            settings.automated_import_should_detect_type=False
            settings.import_materials=settings.import_textures=settings.import_as_skeletal=False
            settings.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
            data=settings.static_mesh_import_data
            data.combine_meshes=data.convert_scene=data.convert_scene_unit=data.transform_vertex_to_absolute=True
            data.auto_generate_collision=data.generate_lightmap_u_vs=False
            data.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
            task=u.AssetImportTask()
            task.filename=str(OUT/(name+'.fbx'))
            task.destination_path,task.destination_name=FOLDER,name
            task.automated=task.replace_existing=True
            task.options=settings
            u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        mesh=lib.load_asset(path)
        assert mesh,path
        slots=[str(v.get_editor_property('imported_material_slot_name')) for v in mesh.static_materials]
        assert set(slots)==set(spec['slots']),slots
        if write_mesh:
            mesh.set_editor_property('allow_cpu_access',True)
            for i,key in enumerate(slots):
                mat=lib.load_asset('/Game/Wayfarer/Materials/Instances/MI_'+key)
                assert mat,key
                mesh.set_material(i,mat)
            assert lib.save_loaded_asset(mesh,False)
        points=[]
        count=0
        for i,key in enumerate(slots):
            assert mesh.get_material(i).get_name()=='MI_'+key
            vertices,triangles,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
            points.extend(v.to_tuple() for v in vertices)
            count+=len(triangles)//3
        box=[[f(p[i] for p in points) for i in range(3)] for f in (min,max)]
        assert all(abs(a-b)<.07 for row,expected in zip(box,spec['bounds']) for a,b in zip(row,expected)),(path,box,spec['bounds'])
        assert count==spec['triangles'] and sub.get_simple_collision_count(mesh)==0,(path,count,spec)
        result[name]=dict(path=path,triangles=count,slots=slots,bounds=box)
    (OUT/(phase+'.json')).write_text(json.dumps(result,indent=2),'utf8')


def run():
    sys.path.insert(0,str(LAB/'Tools/RockStation613'))
    from candidate_review import game,observe_stop_request
    from Workflow.resource_budget import reserve
    observe_stop_request()
    inputs={p.name:game.digest(p) for p in OUT.glob('SM_K01_C02_*.fbx')}
    assert len(inputs)==3
    index=OUT/'fbx-inputs.json'
    if (OUT/'import.json').exists() and (not index.exists() or game.read(index)!=inputs):
        from datetime import datetime
        archive=OUT/('prior-import-'+datetime.now().strftime('%Y%m%d-%H%M%S'))
        archive.mkdir()
        for item in ('fbx-inputs.json','import.json','reopen.json','asset.json','bundle','import.log','reopen.log','import-safety.json','reopen-safety.json'):
            old=OUT/item
            if old.exists():old.rename(archive/item)
    game.write(index,inputs)
    for phase in ('import','reopen'):
        if (OUT/(phase+'.json')).exists():
            continue
        with reserve('texture'):
            game.guard.idle(HOST)
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                           '-script='+str(Path(__file__).resolve()),*game.guard.FLAGS],HOST,phase,OUT,
                          dict(os.environ,WF_PUMP_CORE737=phase,WAYFARER_COMMANDLET='1'))
        assert (OUT/(phase+'.json')).exists()
    assert game.read(OUT/'import.json')==game.read(OUT/'reopen.json')
    asset_list=list(game.read(OUT/'import.json').values())
    if not (OUT/'bundle/files.json').exists():
        game.write(OUT/'asset.json',dict(asset=asset_list[0]['path'],cookSinglePackageNoRefs=True))
        game.bundle(OUT,Path(asset_list[0]['path'][6:]),'PumpCore737Cook',assets_only=True,
                    extra_assets=[p['path'] for p in asset_list[1:]],container_name='PumpCore737_24_P')


if os.environ.get('WF_PUMP_CORE737'):
    editor(os.environ['WF_PUMP_CORE737'])
elif __name__=='__main__':
    run()
