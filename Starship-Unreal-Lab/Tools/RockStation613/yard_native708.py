"""Verify the two private crane meshes in the isolated editor, including native parked alignment."""
import json
import os
from pathlib import Path

lab=Path(__file__).resolve().parents[2]
out=lab/'Automation/Evidence/YardBoom701/isolated708'
package=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1/candidate-crane-slew-heel-p0'
root='/Game/Inspection708'
stock='/Game/World428/Reuse701/SM_W11_BeltYard_StorageYard_Truss701'
parts=['SM_W11_BeltYard_StorageYard_Fixed708','SM_W11_BeltYard_CraneSlew708']


def read(path):
    return json.loads(path.read_bytes())


def editor(phase):
    import unreal as ue
    assert Path(ue.Paths.project_dir()).resolve()==lab/'Automation/Work/Release382Assets'
    assert '-nullrhi' in ue.SystemLibrary.get_command_line().lower()
    source=ue.load_asset(stock)
    assert source
    library=ue.EditorAssetLibrary
    subsystem=ue.get_default_object(ue.StaticMeshEditorSubsystem)
    bindings=read(package/'data/binding.json')['meshes']
    assets=[source]
    details={}
    for key,name in zip(('fixed','slewing'),parts):
        path=root+'/'+name
        src=package/bindings[key]['fbx']
        if phase=='import' and not library.does_asset_exist(path):
            options=ue.FbxImportUI()
            options.automated_import_should_detect_type=False
            options.import_as_skeletal=options.import_materials=options.import_textures=False
            options.mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH
            settings=options.static_mesh_import_data
            settings.combine_meshes=settings.convert_scene=settings.convert_scene_unit=settings.transform_vertex_to_absolute=True
            settings.auto_generate_collision=settings.generate_lightmap_u_vs=settings.force_front_x_axis=settings.remove_degenerates=False
            settings.normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
            task=ue.AssetImportTask()
            task.filename,task.destination_path,task.destination_name=str(src),root,name
            task.factory,task.options,task.automated=ue.FbxFactory(),options,True
            ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
            mesh=ue.load_asset(path)
            for i,slot in enumerate(mesh.static_materials):
                material=str(slot.get_editor_property('imported_material_slot_name'))
                original=[source.get_material(n) for n in range(len(source.static_materials)) if source.get_material(n).get_name()==material]
                assert len(original)==1,material
                mesh.set_material(i,original[0])
                subsystem.enable_section_collision(mesh,False,0,i)
            mesh.set_editor_property('allow_cpu_access',True)
            subsystem.remove_collisions(mesh)
            assert library.save_loaded_asset(mesh,False)
        mesh=ue.load_asset(path)
        assets.append(mesh)
        assert Path(mesh.get_editor_property('asset_import_data').get_first_filename()).resolve()==src.resolve()
        assert mesh.get_num_lods()==1 and subsystem.get_simple_collision_count(mesh)==0
        slots=[str(m.get_editor_property('imported_material_slot_name')) for m in mesh.static_materials]
        assert all(mesh.get_material(i).get_name()==s and not subsystem.is_section_collision_enabled(mesh,0,i) for i,s in enumerate(slots))
        details[name]=dict(path=path,slots=slots,faces=bindings[key]['faces'])
    proof={}
    for mesh,position in zip(assets,[(-6000,-10300,-215),(-6000,-10300,-215),(-3200,-7100,3715)]):
        # Same +90 degree import-axis correction as WayfarerOuterArt.cpp.
        pose=ue.Transform(location=ue.Vector(*position),rotation=ue.Rotator(yaw=90))
        tris=[]
        for i,m in enumerate(mesh.static_materials):
            vertices,indices,*_=ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
            corners=[tuple(pose.transform_location(v).to_tuple()) for v in vertices]
            for j in range(0,len(indices),3):
                tri=[corners[indices[j+k]] for k in range(3)]
                tris.append([mesh.get_material(i).get_name(),min(tri[n:]+tri[:n] for n in range(3))])
        proof[mesh.get_name()]=tris
    import math
    from collections import Counter
    def faces(name):
        return Counter(json.dumps(t) for t in proof[name])
    fixed,moving=map(faces,parts)
    old=faces(source.get_name())
    kept=fixed+moving
    exact=(old&kept).total()
    # Different FBX local origins can round a native float vertex to either side
    # of a decimal bin. Match the actual distance at all three oriented corners.
    remaining=[json.loads(v) for v in (kept-old).elements()]
    errors=[]
    for value in (old-kept).elements():
        material,tri=json.loads(value)
        best=(float('inf'),-1)
        for i,(other,corners) in enumerate(remaining):
            if other!=material or min(math.dist(tri[0],p) for p in corners)>.01:continue
            for start in range(3):
                best=min(best,(max(math.dist(p,corners[(start+k)%3]) for k,p in enumerate(tri)),i))
        if best[0]<=.01:
            errors.append(best[0])
            remaining.pop(best[1])
    matches=exact+len(errors)
    result=dict(meshes=details,fixedTriangles=fixed.total(),slewTriangles=moving.total(),
                oldTriangles=old.total(),matchingOrientedMaterialTriangles=matches,
                maxMatchedVertexErrorCm=max(errors,default=0),oldOnly=old.total()-matches,newOnly=len(remaining))
    (out/(phase+'.json')).write_text(json.dumps(result,indent=2),'utf8')
    assert [result[k] for k in ('fixedTriangles','slewTriangles','oldTriangles','matchingOrientedMaterialTriangles','oldOnly','newOnly')]==[840,180,972,960,12,60],result


def verify():
    from candidate_review import game,observe_stop_request,reserve
    observe_stop_request()
    out.mkdir(exist_ok=True,parents=True)
    sums=package/'SHA256SUMS.txt'
    assert game.digest(sums)==read(out.parent/'heel708-engineering.json')['manifest']
    hashes={name.strip().lstrip('*'):sha for sha,name in (line.split(maxsplit=1) for line in sums.read_text('utf-8-sig').splitlines())}
    for name in parts:
        f='fbx/'+name+'.fbx'
        assert game.digest(package/f)==hashes[f]
    for phase in ('import','reopen'):
        safety=out/(phase+'-safety.json')
        if not safety.exists() or read(safety)['exitCode']!=0 or not (out/(phase+'.json')).exists():
            with reserve('texture'):
                game.guard.idle(game.host)
                game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                               '-script='+str(Path(__file__).resolve()),*game.guard.FLAGS],game.host,phase,out,
                              dict(os.environ,WF_YARD708_PHASE=phase,WAYFARER_COMMANDLET='1'))
        assert read(out/(phase+'-safety.json'))['exitCode']==0
    assert read(out/'import.json')==read(out/'reopen.json')
    print(read(out/'reopen.json'))


if os.environ.get('WF_YARD708_PHASE'):
    editor(os.environ['WF_YARD708_PHASE'])
elif __name__=='__main__':
    verify()
