"""Private Python commandlet run by author59 only. This never opens a game world for play."""
from pathlib import Path
import hashlib,json,math,os,shutil
import unreal as U

H=Path(U.Paths.convert_relative_path_to_full(U.Paths.project_dir())).resolve()
A=H/'Author'
L=U.EditorAssetLibrary
assert __debug__ and H.name=='ZGFirstHaul59' and H==Path(os.environ['ZG59_PRIVATE']) and (H/'.firsthaul59').is_file()
assert U.SystemLibrary.get_engine_version().startswith('5.9.') and '-nullrhi' in U.SystemLibrary.get_command_line().lower()
assert Path((H/'.firsthaul59').read_text('utf8')).name=='Starship-Unreal-Lab'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def result(file,data):
    file.write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf-8')
def execute(path):
    glob={'__name__':'__main__','__file__':str(path)}
    exec(compile(path.read_text('utf-8-sig'),str(path),'exec'),glob)
def lot(num,r):
    dst=A/'Lots'/num
    # Author code is restricted to the same project, one transaction at a time.
    for name,h in r['inputs'].items():
        f=dst/name
        assert sha(f)==h
        if f.suffix=='.py':continue
        p=H/name
        assert p.parent==H and p.resolve()==p and (not p.exists() or p.stat().st_nlink==1)
        if not p.is_file() or sha(p)!=h:shutil.copyfile(f,p)
        assert sha(p)==h
    os.environ[r['env']]=str(H)
    receipt=H/'locks-audit.json'
    if r['env']=='FIRST_HAUL_LOCKS':receipt.unlink(missing_ok=True)
    execute(dst/r['code'])
    if r['env']=='FIRST_HAUL_LOCKS':
        rows=read(receipt)
        assert len(rows)==len(read(dst/'wharf.json'))
        result(A/('locks-'+num+'.json'),rows)
def sky(reopen):
    folder='/Game/World261/R9aa674b2/Textures'
    specs=read(A/'Sky/textures.json')
    checks=[]
    for s in specs:
        src=A/'Sky'/(s['name']+'.png')
        path=folder+'/'+s['name']
        assert sha(src)==s['sha256']
        if not reopen:
            assert not L.does_asset_exist(path)
            task=U.AssetImportTask()
            task.filename=str(src);task.destination_path=folder;task.destination_name=s['name']
            task.factory=U.TextureFactory();task.automated=True;task.save=False;task.replace_existing=False
            U.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        t=L.load_asset(path)
        assert isinstance(t,U.Texture2D),path
        tc=U.TextureCompressionSettings;mg=U.TextureMipGenSettings
        config=dict(compression_settings=tc.TC_GRAYSCALE if s['scalar'] else tc.TC_DEFAULT,
            mip_gen_settings=mg.TMGS_NO_MIPMAPS if s['exact'] else mg.TMGS_FROM_TEXTURE_GROUP,
            address_x=U.TextureAddress.TA_WRAP if s['wrapU'] else U.TextureAddress.TA_CLAMP,
            address_y=U.TextureAddress.TA_CLAMP,filter=U.TextureFilter.TF_NEAREST if s['ownership']else U.TextureFilter.TF_BILINEAR,
            never_stream=s['exact'],virtual_texture_streaming=False,srgb=s['srgb'])
        if not reopen:
            for k,v in config.items():t.set_editor_property(k,v)
            assert L.save_loaded_asset(t,False)
        assert all(t.get_editor_property(k)==v for k,v in config.items()),path
        assert (t.blueprint_get_size_x(),t.blueprint_get_size_y())==(s['width'],s['height'])
        checks.append({'path':path,'source':s['sha256']})
    os.environ['WAYFARER_WORLD276_FIXED']='MAIN276'
    os.environ['WAYFARER_WORLD276_RELOAD']='1' if reopen else '0'
    execute(A/'native276.py')
    os.environ['WAYFARER_STARS_FIXED']='MAIN279'
    os.environ['WAYFARER_STARS_PHASE']='reload' if reopen else 'create'
    execute(A/'stars279.py')
    return checks

def relocate(reopen):
    # 5.8 had a post-cook map edit for the bedside spot. Recreate its exact
    # photometry and transform here *before* the new cook. Preserve lookup tags.
    cfg=read(A/'lamp.json');c=cfg['target'];d=c['photometry']
    actors=U.get_editor_subsystem(U.EditorActorSubsystem)
    world=U.get_editor_subsystem(U.LevelEditorSubsystem)
    level='/Game/Wayfarer/Maps/WayfarerPlay'
    assert world.load_level(level)
    def tagged(key):
        found=[a for a in actors.get_all_level_actors() if key in [str(t) for t in a.tags]]
        assert len(found)==1,(key,len(found))
        return found[0]
    def xyz(a):
        v=a.get_actor_location()
        return [v.x,v.y,v.z]
    subject=tagged(c['actor'])
    if not reopen:
        assert type(subject)==U.PointLight and math.dist(xyz(subject),cfg['old'])<.01,(subject.get_name(),xyz(subject))
        donor=tagged(d['archetype'])
        assert isinstance(donor,U.SpotLight)
        before=len(actors.get_all_level_actors())
        label=subject.get_actor_label();tags=list(subject.tags)
        assert subject.get_attach_parent_actor() is None and not subject.get_attached_actors()
        inst=actors.duplicate_actor(donor)
        assert inst and actors.destroy_actor(subject)
        inst.tags=tags;inst.set_actor_label(label)
        p,y,r=d['pitchYawRoll']
        inst.set_actor_location_and_rotation(U.Vector(*c['locationUEcm']),U.Rotator(roll=r,pitch=p,yaw=y),False,True)
        s=inst.get_component_by_class(U.SpotLightComponent)
        s.set_editor_property('outer_cone_angle',d['outerHalfAngle'])
        s.set_editor_property('inner_cone_angle',d['innerHalfAngle'])
        s.set_editor_property('intensity',d['importedIntensity'])
        s.set_editor_property('attenuation_radius',d['radiusCm'])
        s.set_editor_property('light_color',U.Color(*d['srgbColor'],255))
        s.set_editor_property('cast_shadows',d['castShadows'])
        assert len(actors.get_all_level_actors())==before
        assert world.save_current_level()
    a=tagged(c['actor'])
    assert isinstance(a,U.SpotLight) and math.dist(xyz(a),c['locationUEcm'])<.01
    v=a.get_actor_forward_vector()
    assert math.dist([v.x,v.y,v.z],d['shipAxis'])<1e-5
    s=a.get_component_by_class(U.SpotLightComponent)
    assert s.get_editor_property('intensity_units')==U.LightUnits.UNITLESS and not s.get_editor_property('use_inverse_squared_falloff')
    for key,prop in [('innerHalfAngle','inner_cone_angle'),('outerHalfAngle','outer_cone_angle'),
                     ('radiusCm','attenuation_radius'),('importedIntensity','intensity'),('castShadows','cast_shadows')]:
        assert abs(s.get_editor_property(prop)-d[key])<.001,prop
    color=s.get_editor_property('light_color')
    assert [color.r,color.g,color.b]==d['srgbColor']
    return dict(native=sha(H/'Content/Wayfarer/Maps/WayfarerPlay.umap'),location=xyz(a),tags=[str(x)for x in a.tags],actors=len(actors.get_all_level_actors()),label=a.get_actor_label())

def bed_liner(req,reopen):
    path=H/'Content/Wayfarer/Meshes/batch_010_part_01838.uasset'
    assert path.resolve()==path and path.stat().st_nlink==1
    if not reopen:assert sha(path)=='522b9d7db87c6ffe3c41083fda90b8af29346e2640012bf809091e4866639468'
    m=L.load_asset('/Game/Wayfarer/Meshes/batch_010_part_01838')
    assert isinstance(m,U.StaticMesh)
    old,new=zip(*req['moves'])
    n=U.FirstHaulFrame.bed_liner(m,[U.Vector(*v) for v in old],[U.Vector(*v) for v in new],[U.Vector(*v) for row in req['trim']for v in row],not reopen)
    assert n==req['triangles'],('liner corners changed',n)
    if not reopen:assert L.save_loaded_asset(m,False)
    assert m.get_num_triangles(0)==2547 and m.get_num_tex_coords(0)==2 and m.get_num_sections(0)==1
    slots=m.get_editor_property('static_materials')
    assert len(slots)==1 and str(slots[0].get_editor_property('material_slot_name'))=='mat_0202'
    mat=slots[0].get_editor_property('material_interface').get_path_name()
    assert mat=='/Game/Wayfarer/Materials/Instances/MI_mat_0202.MI_mat_0202'
    assert U.get_default_object(U.StaticMeshEditorSubsystem).get_simple_collision_count(m)==0
    return dict(faces=n,moved=len(old),uv=2,binding=mat,native=sha(path))

def cut_frame(reopen):
    req=read(A/'frame-cut.json')
    path=H/'Content/Wayfarer/Meshes/batch_013_part_02460.uasset'
    assert path.resolve()==path and path.stat().st_nlink==1
    name='/Game/Wayfarer/Meshes/batch_013_part_02460'
    if not reopen:
        assert sha(path)=='196fee48a96bed621f6654af94ccac9deae9a9c48f64f2fbc2a544c84ca1d26a'
    m=L.load_asset(name)
    assert isinstance(m,U.StaticMesh)
    corners=[U.Vector(*v) for v in req['corners']]
    n=U.FirstHaulFrame.recess(m,corners,req['removed'],not reopen)
    assert n==1931-req['removed'],('invalid cut or source at frame',n)
    if not reopen:assert L.save_loaded_asset(m,False)
    assert m.get_num_triangles(0)==n and m.get_num_tex_coords(0)==2 and m.get_num_sections(0)==2
    meshes=m.get_editor_property('static_materials')
    names=[str(s.get_editor_property('material_slot_name')) for s in meshes]
    mats=[s.get_editor_property('material_interface').get_path_name() for s in meshes]
    assert names==['mat_0239','mat_0237'] and mats==['/Game/Wayfarer/Materials/Instances/MI_'+k+'.MI_'+k for k in names]
    assert U.get_default_object(U.StaticMeshEditorSubsystem).get_simple_collision_count(m)==0
    return dict(kept=n,removed=req['removed'],uv=2,bindings=mats,native=sha(path),liner=bed_liner(req['liner'],reopen))

def work(job):
    key=job['task'];extra={}
    if key=='zones':
        os.environ['K01_NATIVE_OUT']=str(A/'Zones')
        execute(Path(job['script']))
    elif key.startswith('frame'):extra['frame']=cut_frame(key.endswith('open'))
    elif key.startswith('sky'):extra['maps']=sky(key.endswith('open'))
    elif key.startswith('lamp'):extra['light']=relocate(key.endswith('open'))
    elif key.startswith('w269'):
        os.environ['WAYFARER_WORLD269_FIXED']='MAIN269'
        os.environ['WAYFARER_COMMANDLET']='1'
        execute(A/'Lots/991'/job['script'])
    elif key.isdecimal():lot(key,job)
    else:raise KeyError(key)
    for f in job['assets']:
        if f.endswith('.umap'):continue
        name='/Game/'+f.rsplit('.',1)[0]
        if not L.does_asset_exist(name):raise RuntimeError('missing editor asset '+name)
    result(A/(key+'-pass.json'),dict(key=key,signature=job['signature'],engine=U.SystemLibrary.get_engine_version(),**extra))

for job in read(A/'batch.json'):work(job)
