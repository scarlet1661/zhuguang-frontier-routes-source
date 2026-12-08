"""Mount seven typography-only packages over the existing MAIN725 executable in a private game copy."""
import json, os, re, shutil, sys
from pathlib import Path
lab=Path(__file__).resolve().parents[2]
out=lab/'Automation/Evidence/CabinetType726'
host=lab/'Automation/Work/CabinetType726Host'
cabinet='/Game/Wayfarer/Distribution725/SM_K01_Distribution'
stem='/Game/Wayfarer/Runtime/FreightArt132/Signs/SIGN_PWR_'
ink='/Game/Wayfarer/Runtime/FreightArt132/Materials/MI_Sign_InkGraphite'
rows={cabinet:'SM_K01_Distribution',**{stem+side+n:'PWR_'+n for side in 'LR' for n in ('8','12','16')}}
def editor(phase):
    import unreal as u
    assert Path(u.Paths.project_dir()).resolve()==host
    assets=u.EditorAssetLibrary
    sub=u.get_default_object(u.StaticMeshEditorSubsystem)
    report={}
    for path,file in rows.items():
        if phase=='import' and not assets.does_asset_exist(path):
            opts=u.FbxImportUI()
            opts.automated_import_should_detect_type=False
            opts.import_materials=opts.import_textures=opts.import_as_skeletal=False
            opts.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
            data=opts.static_mesh_import_data
            data.combine_meshes=data.convert_scene=data.convert_scene_unit=data.transform_vertex_to_absolute=True
            data.remove_degenerates=data.generate_lightmap_u_vs=data.auto_generate_collision=False
            data.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
            task=u.AssetImportTask()
            task.filename,task.destination_path,task.destination_name=str(out/(file+'.fbx')),*path.rsplit('/',1)
            task.automated,task.options,task.factory=True,opts,u.FbxFactory()
            u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        mesh=u.load_asset(path)
        slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
        materials=['/Game/Wayfarer/Distribution725/MI_'+s for s in slots] if path==cabinet else [ink]
        assert slots==(['Surface%02d'%i for i in range(1,11)] if path==cabinet else ['Surface09'])
        if phase=='import':
            for i,mat in enumerate(materials):
                m=u.load_asset(mat)
                assert m,mat
                mesh.set_material(i,m)
            mesh.set_editor_property('allow_cpu_access',True)
            assert assets.save_loaded_asset(mesh,False)
        assert sub.get_simple_collision_count(mesh)==0
        assert [mesh.get_material(i).get_path_name().split('.')[0] for i in range(len(slots))]==materials
        triangles=sum(len(u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)[1])//3 for i in range(len(slots)))
        assert triangles>0
        report[path]=dict(triangles=triangles,slots=slots,materials=materials)
    (out/(phase+'.json')).write_text(json.dumps(report,indent=2),'utf8')
def run():
    sys.path.insert(0,str(lab/'Tools/RockStation613'))
    from candidate_review import game, observe_stop_request
    from Workflow.resource_budget import reserve
    observe_stop_request()
    host.mkdir(exist_ok=True)
    for rel in ('HostProject.uproject','Config/DefaultEngine.ini','Config/DefaultGame.ini'):
        dst=host/rel
        dst.parent.mkdir(exist_ok=True,parents=True)
        shutil.copy2(game.host/rel,dst)
    todo=[ink]+['/Game/Wayfarer/Distribution725/MI_Surface%02d'%i for i in range(1,11)]
    seen=set()
    while todo:
        item=todo.pop()
        if item in seen:continue
        seen.add(item)
        rel=Path('Content')/(item[6:]+'.uasset')
        src=lab/rel
        if not src.exists():src=game.host/rel
        dst=host/rel
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(src,dst)
        for dep in re.findall(rb'/Game/[a-zA-Z0-9_/]+',src.read_bytes()):
            todo.append(dep.decode('ascii'))
    game.host,game.project=host,str(host/'HostProject.uproject')
    for phase in ('import','reopen'):
        if (out/(phase+'.json')).exists():continue
        with reserve('texture'):
            game.guard.idle(host)
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(Path(__file__).resolve()),*game.guard.FLAGS],
                          host,phase,out,dict(os.environ,WF_TYPE726=phase,WAYFARER_COMMANDLET='1'))
    assert game.read(out/'import.json')==game.read(out/'reopen.json')
    game.write(out/'asset.json',dict(asset=cabinet,cookSinglePackageNoRefs=True))
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(cabinet[6:]),'CabinetType726Cook',extra_assets=list(rows)[1:],assets_only=True,container_name='zzCabinetType726_12_P')
    prev=lab/'Automation/Evidence/Distribution725/normal-r2'
    static=game.read(prev/'static.json')
    binary=Path(static['exe'])
    assert game.digest(binary)==game.read(lab/'Automation/Evidence/Distribution725/desktop-installation.json')['executableSha256']
    for h in (720,1080):
        target=out/'shipping'/str(h)
        if not (target/'captures.json').exists():
            game.capture('Distribution725',base_version=725,binary=binary,bundle_dir=out/'bundle',folder=target,height=h,
                         seed=prev/'shipping'/str(h)/'crew-seed.json',fixed_step=True)
        new=game.read(target/'captures.json')
        old=game.read(prev/'shipping'/str(h)/'captures.json')
        assert new['samples']==old['samples'] and new['clientSha256']==old['clientSha256']
        assert all(game.digest(target/n)==v and v!=old['images'][n] for n,v in new['images'].items())
if os.environ.get('WF_TYPE726'):
    editor(os.environ['WF_TYPE726'])
elif __name__=='__main__':run()
