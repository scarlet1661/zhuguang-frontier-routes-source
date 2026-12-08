"""Isolated MAIN738 Shipping A/B, using the same mesh path as the installed lower motor."""
import os
import json
from pathlib import Path
import shutil
import sys

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/PumpMount739r1'
ROOT='/Game/Wayfarer/Inspection592/Pump'
MESH=ROOT+'/Meshes/part_01693'
BASE=OUT.parent/'PumpCore738r3/normal/shipping'


def native(phase, *, out=OUT, mesh_path=MESH, lod_files=None, material_path=None):
    import unreal as u
    host=LAB/'Automation/Work/Release382Assets'
    assert Path(u.Paths.project_dir()).resolve()==host.resolve()
    assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
    if lod_files is None:
        rows=json.loads((out/'geometry.json').read_bytes())['lods']
        lod_files=[(out/'fbx'/row['file'],row['triangles']) for row in rows]
    sub=u.get_default_object(u.StaticMeshEditorSubsystem)
    library=u.EditorAssetLibrary
    mi=u.load_asset(material_path or ROOT+'/Materials/MI_K0102_Pump')
    assert isinstance(mi,u.MaterialInstanceConstant)
    if phase=='import':
        assert not library.does_asset_exist(mesh_path)
        opt=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,
                        import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():
            opt.set_editor_property(k,v)
        for k,v in dict(combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=False,
                        import_uniform_scale=1.,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,
                        transform_vertex_to_absolute=True,remove_degenerates=False,
                        normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():
            opt.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask()
        t.filename=str(lod_files[0][0])
        t.destination_path,t.destination_name=mesh_path.rsplit('/',1)
        t.automated=True
        t.options=opt
        t.factory=u.FbxFactory()
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
        mesh=u.load_asset(mesh_path)
        mesh.set_editor_property('allow_cpu_access',True)
        for i in (1,2):
            assert sub.import_lod(mesh,i,str(lod_files[i][0]))==i
        mesh.set_material(0,mi)
        sub.remove_collisions(mesh)
        for i in range(3):
            bs=sub.get_lod_build_settings(mesh,i)
            bs.recompute_normals=False
            bs.recompute_tangents=True
            bs.remove_degenerates=False
            bs.use_full_precision_u_vs=True
            sub.set_lod_build_settings(mesh,i,bs)
        assert sub.set_lod_screen_sizes(mesh,[1.,.15,.05])
        assert library.save_loaded_asset(mesh,False)
    mesh=u.load_asset(mesh_path)
    assert len(mesh.static_materials)==1 and mesh.get_material(0)==mi and mesh.get_num_lods()==3
    slot=str(mesh.static_materials[0].get_editor_property('imported_material_slot_name'))
    assert slot=='MI_K0102_Pump',slot
    ag=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    assert not any(ag.get_editor_property(k) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
    counts=[]
    bounds=[]
    for i,(_,triangles) in enumerate(lod_files):
        assert sub.get_num_uv_channels(mesh,i)==2 and mesh.get_num_sections(i)==1
        v,ix,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,i,0)
        counts.append(len(ix)//3)
        assert counts[-1]==triangles,(i,counts[-1],triangles)
        bounds.append([[round(fn(getattr(p,k) for p in v),3) for k in ('x','y','z')] for fn in (min,max)])
    report=dict(mesh=mesh_path,material=mi.get_path_name(),slot=slot,lodTriangles=counts,localBoundsCm=bounds,
                renderUVChannels=2,simpleCollisionShapes=0,screenSizes=list(sub.get_lod_screen_sizes(mesh)))
    (out/(phase+'.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')


def prepare(game, *, out=OUT, mesh_path=MESH, editor_script=Path(__file__), phase_key='WF739_MOUNT_PHASE',
            container_name='zzzPumpMount739_26_P'):
    from Workflow.resource_budget import reserve
    rel=Path('Content')/(mesh_path[6:]+'.uasset')
    host=game.host/rel
    official=LAB/rel
    expected=game.read(out.parent/'Pump592/selected-assets.json')['assets'][rel.as_posix()]
    original=out/'rollback-editor'/rel
    private=out/'native'/rel
    assert game.digest(official)==game.digest(host)==expected
    game.guard.idle(game.host)
    if (out/'bundle/files.json').exists():
        assert game.read(out/'reopen.json')==game.read(out/'import.json') and private.is_file()
        return
    original.parent.mkdir(exist_ok=True,parents=True)
    if not original.exists():
        shutil.copy2(host,original)
    assert game.digest(original)==expected
    # Detach the verified host file. A hard-linked baseline, if present, remains
    # untouched in the release. Restore the host even after a failed editor or cook.
    hold=out/'host-original.uasset'
    assert not hold.exists()
    os.replace(host,hold)
    try:
        if (out/'import.json').exists():
            shutil.copy2(private,host)
        for phase in ('import','reopen'):
            if (out/(phase+'.json')).exists():
                continue
            with reserve('texture'):
                game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                    '-script='+str(editor_script.resolve()),*game.guard.FLAGS],game.host,phase,out,
                    dict(os.environ,**{phase_key:phase},WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1'))
            assert (out/(phase+'.json')).exists() and host.is_file()
            if phase=='import':
                private.parent.mkdir(exist_ok=True,parents=True)
                shutil.copy2(host,private)
        assert game.read(out/'import.json')==game.read(out/'reopen.json')
        assert game.digest(private)==game.digest(host)
        game.write(out/'asset.json',dict(asset=mesh_path,cookSinglePackageNoRefs=True))
        game.bundle(out,Path(mesh_path[6:]),out.name+'Cook',assets_only=True,container_name=container_name)
    finally:
        os.replace(hold,host)
        assert game.digest(host)==game.digest(official)==expected
        game.write(out/'host-restored.json',dict(relative=rel.as_posix(),sha256=expected))


def photo(game,height,*,out=OUT,bundle_dir=None):
    dest=out/str(height)
    if (dest/'captures.json').exists():
        return
    bundle_dir=bundle_dir or out/'bundle'
    assert (bundle_dir/'files.json').exists()
    seed=BASE/str(height)/'crew-seed.json'
    release=game.read(BASE.parent/'static.json')
    binary=Path(release['root'])/game.exe
    assert game.digest(binary)==release['hashes'][game.exe.as_posix()]
    game.capture('PumpCore737',folder=dest,bundle_dir=bundle_dir,height=height,seed=seed,
                 binary=binary,base_version=738,fixed_step=True)


if os.environ.get('WF739_MOUNT_PHASE'):
    native(os.environ['WF739_MOUNT_PHASE'])
elif __name__=='__main__':
    sys.path[:0]=[str(LAB/'Tools/RockStation613'),str(LAB/'Tools')]
    from candidate_review import game,observe_stop_request
    observe_stop_request()
    if sys.argv[1]=='prepare':
        prepare(game)
    else:
        photo(game,int(sys.argv[1]))
