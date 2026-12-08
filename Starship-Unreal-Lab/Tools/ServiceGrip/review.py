"""Import into a private project, then mount only in a disposable copy of MAIN729."""
import json
import os
import re
import shutil
import sys
from pathlib import Path

lab=Path(__file__).resolve().parents[2]
continuous='--continuous' in sys.argv or os.getenv('WF_SERVICE_CONTINUOUS')=='1'
frame=continuous or '--frame' in sys.argv or os.getenv('WF_SERVICE_FRAME')=='1'
four=frame or '--four-panels' in sys.argv or os.getenv('WF_SERVICE_FOUR')=='1'
full_width=four or '--full-width' in sys.argv or os.getenv('WF_SERVICE_FULL_WIDTH')=='1'
low=full_width or '--low-panel' in sys.argv or os.getenv('WF_SERVICE_LOW_PANEL')=='1'
panel=low or '--guard-panel' in sys.argv or os.getenv('WF_SERVICE_GUARD_PANEL')=='1'
study='ServiceEntryFrame' if frame else 'ServiceGuardPanelFour' if four else 'ServiceGuardPanelFull' if full_width else 'ServiceGuardPanelLow' if low else 'ServiceGuardPanel' if panel else 'ServiceGrip'
out=lab/'Automation/Evidence'/study
if continuous:
    finish=os.environ.get('WF_SERVICE_FINISH','')
    assert finish in ('','A','B','E2','E2-level')
    study={'E2':'ServiceEntryE2', 'E2-level':'ServiceHeader731'}.get(finish) or ('ServiceEntryFinish'+finish if finish else 'ServiceEntryContinuousR1')
    out=lab/'Automation/Evidence'/study
host=lab/'Automation/Work'/(study+'Host')
name='batch_005_part_01067'
folder='/Game/Wayfarer/Meshes'
asset=folder+'/'+name
prefix='/Game/Wayfarer/Materials/Instances/MI_'

def inspect(phase):
    import unreal as u
    assert Path(u.Paths.project_dir()).resolve()==host
    lib=u.EditorAssetLibrary
    design=json.loads((out/'design.json').read_bytes())
    if phase=='import':
        assert not lib.does_asset_exist(asset)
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
    mesh=lib.load_asset(asset)
    slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    assert slots[0]=='mat_0032' and set(slots)==set(design['slots']),slots
    if phase=='import':
        for i,slot in enumerate(slots):
            m=lib.load_asset(prefix+slot)
            assert m,slot
            mesh.set_material(i,m)
        mesh.set_editor_property('allow_cpu_access',True)
        assert lib.save_loaded_asset(mesh,False)
    tris=0
    points=[]
    for i,slot in enumerate(slots):
        assert mesh.get_material(i).get_path_name().split('.')[0]==prefix+slot
        vs,idx,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
        tris+=len(idx)//3
        points.extend(v.to_tuple() for v in vs)
    bounds=[[fn(p[j] for p in points) for j in range(3)] for fn in (min,max)]
    # Original jamb at local Y [-6,6]; the new grip is entirely on the wall side.
    min_y=-design['panelY'][1]-design['originCm'][1] if four else -6
    assert abs(bounds[0][1]-min_y)<.04 and bounds[1][1]>29 and bounds[1][0]>16,bounds
    if four and design.get('prototype')!='E2':
        ox,oy,oz=design['originCm']
        for span in design['panelSpans']:
            normal=1 if span['face']=='cargo' else -1
            for y in span['yCm']:
                # Upper cut-corner vertices sit 2 cm below the top at both ends.
                target=(span['wallX']+normal*.65-ox,y-oy,46-oz)
                assert any(max(abs(a-b) for a,b in zip(p,target))<.04 for p in points),span
    if panel:
        assert abs(bounds[1][1]-(design['panelY'][1]-design['originCm'][1]))<.04,bounds
    if frame:
        for target in design['cornerInspectPoints']:
            assert any(all(abs(v+origin-wanted)<.04 for v,origin,wanted in zip(p,design['originCm'],target)) for p in points),target
    assert tris==design['triangles'] and u.get_default_object(u.StaticMeshEditorSubsystem).get_simple_collision_count(mesh)==0
    (out/(phase+'.json')).write_text(json.dumps(dict(mesh=asset,triangles=tris,slots=slots,bounds=bounds,simpleCollisions=0),indent=2))

def run():
    sys.path.insert(0,str(lab/'Tools/RockStation613'))
    from candidate_review import game,observe_stop_request
    from Workflow.resource_budget import reserve
    observe_stop_request()
    for rel in ('HostProject.uproject','Config/DefaultEngine.ini','Config/DefaultGame.ini'):
        dst=host/rel
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(game.host/rel,dst)
    queue=[prefix+s for s in game.read(out/'design.json')['slots']]
    seen=set()
    while queue:
        ref=queue.pop()
        if ref in seen:continue
        seen.add(ref)
        rel=Path('Content')/(ref[6:]+'.uasset')
        src=lab/rel
        if src.with_suffix('').is_dir():continue
        if not src.is_file():src=game.host/rel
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
                    dict(os.environ,WAYFARER_COMMANDLET='1',WF_SERVICE_GRIP=phase,WF_SERVICE_LOW_PANEL=str(int(low)),WF_SERVICE_GUARD_PANEL=str(int(panel)),WF_SERVICE_FULL_WIDTH=str(int(full_width)),WF_SERVICE_FOUR=str(int(four)),WF_SERVICE_FRAME=str(int(frame)),WF_SERVICE_CONTINUOUS=str(int(continuous))))
        assert (out/(phase+'.json')).is_file(),phase
    assert game.read(out/'import.json')==game.read(out/'reopen.json')
    game.write(out/'asset.json',dict(asset=asset,cookSinglePackageNoRefs=True))
    if not (out/'bundle/files.json').exists():
        priority=17 if study=='ServiceHeader731' else 16
        game.bundle(out,Path(asset[6:]),study+'Cook',assets_only=True,container_name=f'zz{study}_{priority}_P')
    if '--asset-only' in sys.argv:
        return
    seed=out.parent/'Circuit16/normal/shipping/720/crew-seed.json'
    before=out.parent/'ServiceGuardPanelFour/after' if frame else out.parent/'ServiceGuardPanelFull/after' if four else out.parent/'ServiceGuardPanelLow/after' if full_width else out.parent/'ServiceGuardPanel/after' if low else out.parent/'ServiceGrip/after' if panel else out/'before'
    if continuous:
        before=out.parent/('ServiceEntryContinuousR1/after' if finish else 'ServiceEntryFrame/after')
    for side,dest in [('before',before),('after',out/'after')]:
        if not (dest/'captures.json').exists():
            assert not (panel and side=='before'),'Capture the handrail baseline first'
            game.capture('Distribution725',folder=dest,seed=seed,height=720,base_version=729,fixed_step=True,
                         base_content_only=side=='before',bundle_dir=out/'bundle' if side=='after' else None)
    for dest in (before,out/'after'):
        phase=game.read(dest/'phase-110.json')
        samples=phase['presentationMetrics']['samples']
        assert phase['passed'] and phase['actualPackagedClient'] and not phase['personalSaveAccessed']
        assert [s['file'] for s in samples]==['aisle.png','service.png']
        capture=game.read(dest/'captures.json')
        if not capture['samples']:
            capture.update(samples=samples,images={s['file']:game.digest(dest/s['file']) for s in samples})
            game.write(dest/'captures.json',capture)
    a,b=[game.read(dest/'captures.json') for dest in (before,out/'after')]
    assert a['samples']==b['samples'] and a['clientSha256']==b['clientSha256']==game.read(out.parent/'RobotDispatch729/desktop-installation.json')['executableSha256']
    if panel:
        from PIL import Image
        import numpy as np
        paths=[dest/'aisle.png' for dest in (before,out/'after')]
        assert [game.digest(p) for p in paths]==[r['images']['aisle.png'] for r in (a,b)]
        assert game.digest(before/'crew-seed.json')==game.digest(out/'after/crew-seed.json')
        arr=[np.asarray(Image.open(p).convert('RGB'),dtype=np.int16) for p in paths]
        difference=np.abs(arr[0]-arr[1]).max(axis=2)
        game.write(out/'comparison.json',dict(before=str(paths[0]),after=str(paths[1]),source='MAIN729 Shipping',
            camera=a['samples'][0],beforeSHA=a['images']['aisle.png'],afterSHA=b['images']['aisle.png'],
            pixelsAbove24=int((difference>24).sum()),rightWallAbove24=int((difference[195:540,799:936]>24).sum()),
            rightWallMaxDelta=int(difference[195:540,799:936].max()),installed=False))
    print('Isolated Shipping pair ready:',out,flush=True)

if os.getenv('WF_SERVICE_GRIP'):
    inspect(os.environ['WF_SERVICE_GRIP'])
elif __name__=='__main__':
    run()
