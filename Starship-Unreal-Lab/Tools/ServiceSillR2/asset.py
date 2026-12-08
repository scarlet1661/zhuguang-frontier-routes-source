"""Import, reopen and cook the six private component overrides on an isolated host."""
import os,sys,json,shutil,re
from pathlib import Path
lab=Path(__file__).resolve().parents[2]
edge_revision='--edge-r3' in sys.argv or os.getenv('WF_SILL_EDGE')=='3'
study='ServiceSillR3' if edge_revision else 'ServiceSillR2'
out=lab/'Automation/Evidence'/study
host=lab/'Automation/Work'/(study+'Host')
parent='/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior'
folder='/Game/Wayfarer/TestServiceSillR2'
mat=folder+'/MI_ServiceSill'
meshdir='/Game/Wayfarer/Meshes'
spec=json.loads((out/'design.json').read_bytes())
texnames=['T_ServiceSill_'+k for k in ('BC','N','ORM')]
def editor(phase):
    import unreal as u
    assert Path(u.Paths.project_dir()).resolve()==host
    lib=u.EditorAssetLibrary;edit=u.MaterialEditingLibrary;tools=u.AssetToolsHelpers.get_asset_tools()
    def task(name,dest,ext):
        t=u.AssetImportTask()
        t.filename,t.destination_path,t.destination_name=str(out/(name+ext)),dest,name
        t.automated=True
        return t
    if phase=='import' and not edge_revision:
        for n in texnames:
            path=folder+'/'+n
            if not lib.does_asset_exist(path):tools.import_asset_tasks([task(n,folder,'.png')])
            t=lib.load_asset(path)
            assert t,path
            cmp=u.TextureCompressionSettings
            t.set_editor_property('compression_settings',cmp.TC_NORMALMAP if n.endswith('_N') else cmp.TC_MASKS if n.endswith('ORM') else cmp.TC_DEFAULT)
            t.set_editor_property('srgb',n.endswith('BC'))
            assert lib.save_loaded_asset(t,False)
        mi=lib.load_asset(mat) if lib.does_asset_exist(mat) else tools.create_asset('MI_ServiceSill',folder,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        m=lib.load_asset(parent)
        assert m
        edit.set_material_instance_parent(mi,m)
        for param,n in zip(('BaseColor','Normal','ORM'),texnames):
            edit.set_material_instance_texture_parameter_value(mi,param,lib.load_asset(folder+'/'+n))
        edit.set_material_instance_vector_parameter_value(mi,'Tint',u.LinearColor(1,1,1,1))
        for p in ['RoughnessScale','MetallicScale']:edit.set_material_instance_scalar_parameter_value(mi,p,1.)
        edit.update_material_instance(mi)
        assert lib.save_loaded_asset(mi,False)
    mi=lib.load_asset(mat)
    for param,n in zip(('BaseColor','Normal','ORM'),texnames):
        assert edit.get_material_instance_texture_parameter_value(mi,param).get_name()==n
    report={}
    for name,design in spec.items():
        path=meshdir+'/'+name
        if phase=='import' and not lib.does_asset_exist(path):
            opts=u.FbxImportUI();opts.automated_import_should_detect_type=False
            opts.import_materials=opts.import_textures=opts.import_as_skeletal=False
            opts.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
            d=opts.static_mesh_import_data
            d.combine_meshes=d.convert_scene=d.convert_scene_unit=d.transform_vertex_to_absolute=True
            d.remove_degenerates=d.generate_lightmap_u_vs=d.auto_generate_collision=False
            d.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
            t=task(name,meshdir,'.fbx');t.options=opts;t.factory=u.FbxFactory()
            tools.import_asset_tasks([t])
        mesh=lib.load_asset(path);assert len(mesh.static_materials)==1,name
        if phase=='import':
            mesh.set_material(0,mi);mesh.set_editor_property('allow_cpu_access',True)
            assert lib.save_loaded_asset(mesh,False)
        assert mesh.get_material(0)==mi
        assert u.get_default_object(u.StaticMeshEditorSubsystem).get_simple_collision_count(mesh)==0
        pts,ind,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
        assert len(ind)//3==design['triangles'],(name,len(ind)//3,design)
        top=max(v.z for v in pts)+3.2
        assert abs(top-3.27)<.005,(name,top)
        report[name]=dict(triangles=len(ind)//3,simpleCollision=0,topCm=top)
    (out/(phase+'.json')).write_text(json.dumps(report,indent=2))
def run():
    sys.path.insert(0,str(lab/'Tools/RockStation613'))
    from candidate_review import game,observe_stop_request
    from Workflow.resource_budget import reserve
    observe_stop_request()
    for rel in ('HostProject.uproject','Config/DefaultEngine.ini','Config/DefaultGame.ini'):
        p=host/rel;p.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(game.host/rel,p)
    queue=[parent];seen=set()
    while queue:
        a=queue.pop()
        if a in seen:continue
        seen.add(a);rel=Path('Content')/(a[6:]+'.uasset')
        src=lab/rel
        if src.with_suffix('').is_dir():continue
        if not src.is_file():src=game.host/rel
        dst=host/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
        queue.extend(b.decode() for b in re.findall(rb'/Game/[A-Za-z0-9_/]+',src.read_bytes()))
    if edge_revision:
        shared=Path('Content')/folder[6:]
        (host/shared).mkdir(exist_ok=True,parents=True)
        for n in ['MI_ServiceSill',*texnames]:
            src=lab/'Automation/Work/ServiceSillR2Host'/shared/(n+'.uasset')
            shutil.copy2(src,host/shared/src.name)
            assert game.digest(src)==game.digest(host/shared/src.name)
    game.host=host;game.project=str(host/'HostProject.uproject')
    for phase in ['import','reopen']:
        if not (out/(phase+'.json')).exists():
            with reserve('texture'):
                game.guard.idle(host)
                game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(Path(__file__).resolve()),*game.guard.FLAGS],host,phase,out,dict(os.environ,WAYFARER_COMMANDLET='1',WF_SILL_R2=phase,WF_SILL_EDGE='3' if edge_revision else '2'))
            assert (out/(phase+'.json')).is_file()
    assert game.read(out/'import.json')==game.read(out/'reopen.json')
    models=[meshdir+'/'+n for n in spec]
    game.write(out/'asset.json',dict(asset=models[0],cookSinglePackageNoRefs=True))
    if not (out/'bundle/files.json').is_file():
        game.bundle(out,Path(models[0][6:]),study+'Cook',assets_only=True,extra_assets=models[1:]+[mat]+[folder+'/'+n for n in texnames],container_name='zz'+study+'_15_P')
if os.getenv('WF_SILL_R2'):editor(os.environ['WF_SILL_R2'])
elif __name__=='__main__':run()
