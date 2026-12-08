"""Prepare one disposable mesh override for the K01 aisle viewpoint."""
from pathlib import Path
import os,sys,re,shutil,json
lab=Path(__file__).resolve().parents[2]
out=lab/'Automation/Evidence/ServiceSill'
host=lab/'Automation/Work/ServiceSillHost'
folder='/Game/Wayfarer/Meshes'
name='batch_010_part_01965'
asset=folder+'/'+name
mipath='/Game/Wayfarer/Materials/Instances/MI_'

def editor(phase):
    import unreal as u
    assert Path(u.Paths.project_dir()).resolve()==host
    lib=u.EditorAssetLibrary
    spec=json.loads((out/'design.json').read_bytes())
    if phase=='import' and not lib.does_asset_exist(asset):
        opts=u.FbxImportUI()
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
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh=lib.load_asset(asset)
    slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    assert slots[0]=='mat_0033' and set(slots)==set(spec['slotNames']),slots
    if phase=='import':
        for i,slot in enumerate(slots):
            m=lib.load_asset(mipath+slot)
            assert m,slot
            mesh.set_material(i,m)
        mesh.set_editor_property('allow_cpu_access',True)
        assert lib.save_loaded_asset(mesh,False)
    assert all(mesh.get_material(i).get_path_name().split('.')[0]==mipath+slot for i,slot in enumerate(slots))
    assert u.get_default_object(u.StaticMeshEditorSubsystem).get_simple_collision_count(mesh)==0
    points=[];triangles=0
    for i,slot in enumerate(slots):
        vs,indices,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
        vs=[tuple(v.to_tuple()) for v in vs]
        if slot=='mat_0033':
            assert len(indices)==36
            # Same centred diagonally placed marker, in the old actor's mesh-local cm.
            expected=(10.9618,8.4017,.3)
            assert all(abs(max(abs(v[j]) for v in vs)-expected[j])<.02 for j in range(3)),vs
        points.extend(vs);triangles+=len(indices)//3
    bounds=[[fn(v[j] for v in points) for j in range(3)] for fn in (min,max)]
    expected=[[-17.6,-60.4,-1.60],[17.6,82.4,.30]]
    assert max(abs(a-b) for row,ref in zip(bounds,expected) for a,b in zip(row,ref))<.03,bounds
    assert triangles==spec['triangles'],(triangles,spec)
    (out/(phase+'.json')).write_text(json.dumps(dict(asset=asset,slots=slots,bounds=bounds,triangles=triangles,simpleCollisions=0),indent=2))

def run():
    sys.path.insert(0,str(lab/'Tools/RockStation613'))
    from candidate_review import game,observe_stop_request
    from Workflow.resource_budget import reserve
    observe_stop_request()
    for rel in ('HostProject.uproject','Config/DefaultEngine.ini','Config/DefaultGame.ini'):
        p=host/rel;p.parent.mkdir(exist_ok=True,parents=True)
        shutil.copy2(game.host/rel,p)
    base=out.parent/'Circuit16/normal'
    spec=game.read(out/'design.json')
    queue=[mipath+s for s in spec['slotNames']]
    seen=set()
    while queue:
        item=queue.pop()
        if item in seen:continue
        seen.add(item)
        rel=Path('Content')/(item[6:]+'.uasset')
        src=lab/rel
        if src.with_suffix('').is_dir():continue  # Saved texture browser folder, not a package.
        if not src.is_file():src=game.host/rel
        dst=host/rel;dst.parent.mkdir(exist_ok=True,parents=True)
        shutil.copy2(src,dst)
        queue.extend(s.decode() for s in re.findall(rb'/Game/[A-Za-z0-9_/]+',src.read_bytes()))
    game.host,game.project=host,str(host/'HostProject.uproject')
    for phase in ('import','reopen'):
        if (out/(phase+'.json')).exists():continue
        with reserve('texture'):
            game.guard.idle(host)
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(Path(__file__).resolve()),*game.guard.FLAGS],host,phase,out,dict(os.environ,WF_SERVICE_SILL_PHASE=phase,WAYFARER_COMMANDLET='1'))
    assert game.read(out/'import.json')==game.read(out/'reopen.json')
    game.write(out/'asset.json',dict(asset=asset,cookSinglePackageNoRefs=True))
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(asset[6:]),'ServiceSillCook',assets_only=True,container_name='zzServiceSill_14_P')
    binary=Path(game.read(base/'static.json')['exe'])
    assert game.digest(binary)==game.read(base.parent/'desktop-installation.json')['executableSha256']
    for h in (720,1080):
        target=out/'shipping'/str(h)
        if not (target/'captures.json').exists():
            game.capture('Distribution725',base_version=727,binary=binary,bundle_dir=out/'bundle',folder=target,height=h,
                         seed=base/'shipping'/str(h)/'crew-seed.json',fixed_step=True)
        before=game.read(base/'shipping'/str(h)/'captures.json')
        after=game.read(target/'captures.json')
        assert after['samples']==before['samples'] and after['clientSha256']==before['clientSha256']
        assert game.digest(target/'aisle.png')==after['images']['aisle.png']
if os.environ.get('WF_SERVICE_SILL_PHASE'):
    editor(os.environ['WF_SERVICE_SILL_PHASE'])
elif __name__=='__main__':run()
