"""Cook a selected fixed-frame display study in its own Unreal project."""
import json
import os
import re
import shutil
import sys
from pathlib import Path

lab=Path(__file__).resolve().parents[2]
shoulder='--shoulder' in sys.argv or os.getenv('WF_SHOULDER732')=='1'
seated='--seat-crown' in sys.argv or os.getenv('WF_COCKPIT_SEATED733')=='1'
cockpit=seated or '--cockpit-return' in sys.argv or os.getenv('WF_COCKPIT_RETURN733')=='1'
formed_foot='--formed-foot' in sys.argv or os.getenv('WF_COCKPIT_FOOT734')=='1'
floor=formed_foot or '--cockpit-floor' in sys.argv or os.getenv('WF_COCKPIT_FLOOR734')=='1'
seated_face='--seat-face' in sys.argv or os.getenv('WF_COCKPIT_FACE735')=='1'
upper=seated_face or '--cockpit-shoulders' in sys.argv or os.getenv('WF_COCKPIT_SHOULDERS735')=='1'
track_r1='--guide-track-r1' in sys.argv or os.getenv('WF_COCKPIT_TRACK736')=='r1'
track=track_r1 or '--guide-track' in sys.argv or os.getenv('WF_COCKPIT_TRACK736')=='1'
if track:
    study='CockpitTrack736r1' if track_r1 else 'CockpitTrack736'
elif upper:
    study='CockpitShoulder735r1' if seated_face else 'CockpitShoulder735'
elif floor:
    study='CockpitSill734r1' if formed_foot else 'CockpitSill734'
elif cockpit:
    study='CockpitReturn733r1' if seated else 'CockpitReturn733'
else:
    study='ServiceShoulder732' if shoulder else 'K01Frames730'
out=lab/'Automation/Evidence'/study
service=out.parent/'ServiceEntryE2'
host=lab/'Automation/Work'/(study+'Host')
folder='/Game/Wayfarer/Meshes'
prefix='/Game/Wayfarer/Materials/Instances/MI_'
profiles=json.loads((out/'profiles.json').read_bytes())
service_name='batch_005_part_01067'
primary='batch_003_part_00739' if track else ('batch_005_part_01041' if cockpit or floor or upper else service_name)
include_old_service=not (shoulder or cockpit or floor or upper or track)

def native(phase):
    import unreal as u
    assert Path(u.Paths.project_dir()).resolve()==host
    lib=u.EditorAssetLibrary
    sm=u.get_default_object(u.StaticMeshEditorSubsystem)
    report={}
    for row in profiles:
        name=row['name']
        path=folder+'/'+name
        if phase=='import':
            assert not lib.does_asset_exist(path)
            opts=u.FbxImportUI()
            opts.automated_import_should_detect_type=False
            opts.import_materials=opts.import_textures=opts.import_as_skeletal=False
            opts.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
            d=opts.static_mesh_import_data
            d.combine_meshes=d.convert_scene=d.convert_scene_unit=d.transform_vertex_to_absolute=True
            d.remove_degenerates=d.generate_lightmap_u_vs=d.auto_generate_collision=False
            d.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
            task=u.AssetImportTask()
            task.filename,task.destination_path,task.destination_name=str(out/(name+'.fbx')),folder,name
            task.automated,task.options,task.factory=True,opts,u.FbxFactory()
            u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        mesh=lib.load_asset(path)
        slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
        assert slots[0]==row['slots'][0] and set(slots)==set(row['slots']),slots
        if floor or upper or track:
            assert slots==row['slots'],(name,slots)
        if phase=='import':
            for i,slot in enumerate(slots):
                mat=lib.load_asset(prefix+slot)
                assert mat,slot
                mesh.set_material(i,mat)
            mesh.set_editor_property('allow_cpu_access',True)
            assert lib.save_loaded_asset(mesh,False)
        tris=[]
        points=[]
        for i,slot in enumerate(slots):
            assert mesh.get_material(i).get_path_name().split('.')[0]==prefix+slot
            vertices,idx,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
            tris.append(len(idx)//3)
            if not include_old_service and (name==primary or row.get('inspectPoints')):
                points.extend(v.to_tuple() for v in vertices)
        assert sm.get_simple_collision_count(mesh)==0 and sum(tris)==row['triangles'],(path,tris)
        if not include_old_service and name==primary and not track:
            design=json.loads((out/'design.json').read_bytes())
            for goal in design['cornerInspectPoints']:
                assert any(max(abs(v+offset-want) for v,offset,want in zip(point,design['originCm'],goal))<.04 for point in points),goal
        for goal in row.get('inspectPoints',[]):
            assert any(max(abs(v+offset-want) for v,offset,want in zip(point,row['originCm'],goal))<.04 for point in points),(name,goal)
        report[name]=dict(path=path,slots=slots,triangles=sum(tris),simpleCollision=0)
    assert lib.load_asset(folder+'/'+primary)
    (out/(phase+'.json')).write_text(json.dumps(report,indent=2),encoding='utf8')

def prepare():
    sys.path.insert(0,str(lab/'Tools/RockStation613'))
    from candidate_review import game,observe_stop_request
    from Workflow.resource_budget import reserve
    observe_stop_request()
    old_host=game.host
    for rel in ('HostProject.uproject','Config/DefaultEngine.ini','Config/DefaultGame.ini'):
        dst=host/rel
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(old_host/rel,dst)
    rel=Path('Content/Wayfarer/Meshes')/(service_name+'.uasset')
    src=lab/'Automation/Work/ServiceEntryE2Host'/rel
    if include_old_service:
        (host/rel).parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(src,host/rel)
    queue=[prefix+s for r in profiles for s in r['slots']]
    if include_old_service:
        queue.extend(prefix+s for s in game.read(service/'reopen.json')['slots'])
    seen=set()
    while queue:
        ref=queue.pop()
        if ref in seen:continue
        seen.add(ref)
        rel=Path('Content')/(ref[6:]+'.uasset')
        src=lab/rel
        if src.with_suffix('').is_dir():continue
        if not src.is_file():src=old_host/rel
        dst=host/rel
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(src,dst)
        queue.extend(s.decode() for s in re.findall(rb'/Game/[A-Za-z0-9_/]+',src.read_bytes()))
    game.host,game.project=host,str(host/'HostProject.uproject')
    for phase in ('import','reopen'):
        if not (out/(phase+'.json')).exists():
            with reserve('texture'):
                game.guard.idle(host)
                game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                    '-script='+str(Path(__file__).resolve()),*game.guard.FLAGS],host,phase,out,
                    dict(os.environ,WAYFARER_COMMANDLET='1',WF_FRAMES730=phase,WF_SHOULDER732=str(int(shoulder)),
                         WF_COCKPIT_RETURN733=str(int(cockpit)),WF_COCKPIT_SEATED733=str(int(seated)),
                         WF_COCKPIT_FLOOR734=str(int(floor)),WF_COCKPIT_FOOT734=str(int(formed_foot)),
                         WF_COCKPIT_SHOULDERS735=str(int(upper)),WF_COCKPIT_FACE735=str(int(seated_face)),
                         WF_COCKPIT_TRACK736='r1' if track_r1 else str(int(track))))
        assert (out/(phase+'.json')).is_file(),phase
    assert game.read(out/'import.json')==game.read(out/'reopen.json')
    game.write(out/'asset.json',dict(asset=folder+'/'+primary,cookSinglePackageNoRefs=True))
    if not (out/'bundle/files.json').exists():
        priority=23 if track else (22 if seated_face else (21 if upper else (20 if floor else (19 if cockpit else (18 if shoulder else 16)))))
        tag='zzzz' if track else ('zzz' if upper else 'zz')
        game.bundle(out,Path(folder[6:])/primary,study+'Cook',assets_only=True,
                    extra_assets=[folder+'/'+r['name'] for r in profiles if r['name']!=primary],
                    container_name=f'{tag}{study}_{priority}_P')

if os.getenv('WF_FRAMES730'):
    native(os.environ['WF_FRAMES730'])
elif __name__=='__main__':
    prepare()
