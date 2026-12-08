"""MAIN250 fixed isolated native import, true FBX sockets, LOD assembly and reload."""
from pathlib import Path
import os,json,hashlib,traceback
import unreal as U
ROOT=Path(U.Paths.project_dir()).resolve();assert os.environ.get('WAYFARER_TURRET250_FIXED')=='MAIN250'
assert json.loads((ROOT/'turret250-marker.json').read_text())['task']=='MAIN250'
P=json.loads((ROOT/'Input/plan.json').read_text('utf-8'));PH='reload' if (ROOT/'create-result.json').exists() else 'create';NEW=PH=='create'
BASE='/Game/Turret250';EA=U.EditorAssetLibrary;AT=U.AssetToolsHelpers.get_asset_tools();ME=U.MaterialEditingLibrary;SM=U.get_default_object(U.StaticMeshEditorSubsystem);GS=U.GeometryScript_Collision
R=dict(task='MAIN250',phase=PH,checks=[],sockets=[],poses=[],meshes=[],completed=False,gpu=False,installed=False)
def ck(n,b,d=None):R['checks'].append(dict(name=n,passed=bool(b),detail=d))
def v(a):return U.Vector(*a)
def a(v):return [v.x,v.y,v.z]
def err(a,b):return max(abs(x-y) for x,y in zip(a,b))
def save(o):assert EA.save_loaded_asset(o,False)
def dump_mesh(mesh,lod,name):
    verts=[];tris=[];norms=[];sections=[]
    for i in range(mesh.get_num_sections(lod)):
        vs,ts,ns,uv,tan=U.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,lod,i);off=len(verts);verts.extend(a(x) for x in vs);tris.extend(int(x)+off for x in ts);norms.extend(a(x) for x in ns)
        mi=SM.get_lod_material_slot(mesh,lod,i);sections.append(dict(section=i,slot=mi,material=mesh.get_material(mi).get_path_name(),triangles=len(ts)//3))
    (ROOT/(PH+'-'+name+'-render.json')).write_text(json.dumps(dict(verticesCm=verts,triangles=tris,normals=norms,sections=sections)),'utf-8')
    return sections
try:
    mats={s['slot']:U.load_asset(s['asset']) for s in P['bindings']['slots']};assert all(mats.values())
    for role,m in mats.items():ck(role+' original MI resolved',isinstance(m,U.MaterialInstanceConstant) and m.get_base_material().get_name()=='M_Industrial',m.get_path_name())
    imported={}
    for s in P['meshes']:
        name=s['name'];src=ROOT/'Input'/s['file'];assert hashlib.sha256(src.read_bytes()).hexdigest()==s['sha256'];path=BASE+'/Imports/'+name
        if NEW and not EA.does_asset_exist(path):
            opt=U.FbxImportUI()
            for k,val in dict(automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False,import_animations=False,mesh_type_to_import=U.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,val)
            for k,val in dict(combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=True,normal_import_method=U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,import_uniform_scale=1.).items():opt.static_mesh_import_data.set_editor_property(k,val)
            t=U.AssetImportTask();t.filename=str(src);t.destination_path=BASE+'/Imports';t.destination_name=name;t.automated=True;t.save=False;t.replace_existing=False;t.options=opt;t.factory=U.FbxFactory();AT.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
        m=U.load_asset(path);assert isinstance(m,U.StaticMesh);imported[(s['id'],s['lod'])]=m
        slots=[str(x.get_editor_property('imported_material_slot_name')) for x in m.static_materials]
        if NEW:
            for i,n in enumerate(slots):m.set_material(i,mats[n])
            m.set_editor_property('allow_cpu_access',True);save(m)
        b=m.get_bounds();bounds=[a(b.origin-b.box_extent),a(b.origin+b.box_extent)]
        ck(name+' native bounds and triangles',max(err(x,y) for x,y in zip(bounds,s['bounds']))<.01 and m.get_num_triangles(0)==s['triangles'],dict(bounds=bounds,triangles=m.get_num_triangles(0)))
        ck(name+' semantic material slots',set(slots)==set(s['usedMaterials']) and len(slots)<=4 and all(m.get_material(i)==mats[n] for i,n in enumerate(slots)),slots)
        ck(name+' no generated collision',SM.get_simple_collision_count(m)==0)
    meshes={}
    for mid in sorted(set(s['id'] for s in P['meshes'])):
        name='SM_K01Def_'+mid;path=BASE+'/Meshes/'+name
        old=U.load_asset('/Game/Turret249/Meshes/'+name);assert old
        if NEW and not EA.does_asset_exist(path):
            m=EA.duplicate_asset(imported[(mid,0)].get_path_name(),path);assert m
            for lod in (1,2):assert SM.set_lod_from_static_mesh(m,lod,imported[(mid,lod)],0,True)==lod
            # Fixed diagnostic thresholds, not a final in-game LOD policy.
            SM.set_lod_screen_sizes(m,[1.,.35,.1]);GS.set_simple_collision_of_static_mesh(GS.get_simple_collision_from_static_mesh(old),m,U.GeometryScriptSetSimpleCollisionOptions(),U.GeometryScriptSetStaticMeshCollisionOptions());save(m)
        m=U.load_asset(path);meshes[mid]=m;ck(mid+' three LOD one asset',SM.get_lod_count(m)==3)
        oldsc=GS.get_simple_collision_from_static_mesh(old);sc=GS.get_simple_collision_from_static_mesh(m)
        ck(mid+' MAIN249 collision unchanged',sc.export_text()==oldsc.export_text(),dict(shapes=GS.get_simple_collision_shape_count(sc)))
        for lod in range(3):
            spec=next(x for x in P['meshes'] if x['id']==mid and x['lod']==lod);sec=dump_mesh(m,lod,name+'_LOD'+str(lod))
            ck(mid+'/'+str(lod)+' built LOD triangles',m.get_num_triangles(lod)==spec['triangles'])
            ck(mid+'/'+str(lod)+' section material remapping',all(x['material'] in [mm.get_path_name() for mm in mats.values()] for x in sec))
        R['meshes'].append(dict(id=mid,asset=m.get_path_name(),slots=[str(x.material_slot_name) for x in m.static_materials]))
    for n,s in P['interfaces']['G2']['muzzleSockets'].items():
        so=meshes['barrels'].find_socket(n)
        ck(n+' FBX auto-imported without prefix',so is not None and meshes['barrels'].find_socket(s['socket']) is None)
        if so:
            pos=a(so.relative_location);direction=a(U.MathLibrary.get_forward_vector(so.relative_rotation));ck(n+' native local position/direction',err(pos,s['ue'])<.001 and err(direction,[1,0,0])<.00001,dict(position=pos,direction=direction))
            R['sockets'].append(dict(fbxName=s['socket'],unrealName=n,positionCm=pos,direction=direction))
    # Procedural DeferredDecal adaptation; derive K-01 colors, no emissive or new opaque slot.
    dpath=BASE+'/Materials/M_Hazard250';create_decal=NEW and not EA.does_asset_exist(dpath);decal=AT.create_asset('M_Hazard250',BASE+'/Materials',U.Material,U.MaterialFactoryNew()) if create_decal else U.load_asset(dpath)
    if create_decal:
        decal.set_editor_property('material_domain',U.MaterialDomain.MD_DEFERRED_DECAL);decal.set_editor_property('blend_mode',U.BlendMode.BLEND_TRANSLUCENT)
        def node(cls,**props):
            x=ME.create_material_expression(decal,cls)
            for k,val in props.items():x.set_editor_property(k,val)
            return x
        def wire(x,pin,y,inp):
            inp={'AGreaterThanB':'A > B','AEqualsB':'A == B','ALessThanB':'A < B'}.get(inp,inp)
            names=list(ME.get_material_expression_input_names(y))
            if inp=='Input' and inp not in names and len(names)==1:inp=names[0]
            assert ME.connect_material_expressions(x,pin,y,inp),(y.get_class().get_name(),inp,names)
        uv=node(U.MaterialExpressionTextureCoordinate);u=node(U.MaterialExpressionComponentMask,r=True,g=False,b=False,a=False);vv=node(U.MaterialExpressionComponentMask,r=False,g=True,b=False,a=False);wire(uv,'',u,'Input');wire(uv,'',vv,'Input')
        width=node(U.MaterialExpressionScalarParameter,parameter_name='WidthCm',default_value=14.);height=node(U.MaterialExpressionScalarParameter,parameter_name='HeightCm',default_value=6.)
        ux=node(U.MaterialExpressionMultiply);vy=node(U.MaterialExpressionMultiply);summ=node(U.MaterialExpressionAdd);div=node(U.MaterialExpressionDivide,const_b=10.);frac=node(U.MaterialExpressionFrac);stripe=node(U.MaterialExpressionIf,const_b=.5)
        one=node(U.MaterialExpressionConstant,r=1.);zero=node(U.MaterialExpressionConstant,r=0.)
        for x,pin,y,inp in [(u,'',ux,'A'),(height,'',ux,'B'),(vv,'',vy,'A'),(width,'',vy,'B'),(ux,'',summ,'A'),(vy,'',summ,'B'),(summ,'',div,'A'),(div,'',frac,'Input'),(frac,'',stripe,'A'),(one,'',stripe,'AGreaterThanB'),(one,'',stripe,'AEqualsB'),(zero,'',stripe,'ALessThanB')]:wire(x,pin,y,inp)
        orange=ME.get_material_instance_vector_parameter_value(U.load_asset(P['decals']['asset']),'Tint');graphite=ME.get_material_instance_vector_parameter_value(mats['structure'],'Tint')
        oc=node(U.MaterialExpressionConstant3Vector,constant=orange);gc=node(U.MaterialExpressionConstant3Vector,constant=graphite);lerp=node(U.MaterialExpressionLinearInterpolate)
        wire(gc,'',lerp,'A');wire(oc,'',lerp,'B');wire(stripe,'',lerp,'Alpha');assert ME.connect_material_property(lerp,'',U.MaterialProperty.MP_BASE_COLOR);assert ME.connect_material_property(one,'',U.MaterialProperty.MP_OPACITY)
        rough=node(U.MaterialExpressionConstant,r=.55);assert ME.connect_material_property(rough,'',U.MaterialProperty.MP_ROUGHNESS);ME.recompile_material(decal);save(decal)
        R['decalColors']=dict(orange=[orange.r,orange.g,orange.b],graphite=[graphite.r,graphite.g,graphite.b])
    ck('hazard DeferredDecal no extra mesh slot',decal.material_domain==U.MaterialDomain.MD_DEFERRED_DECAL)
    world=U.EditorLoadingAndSavingUtils.new_blank_map(False) if NEW else U.EditorLoadingAndSavingUtils.load_map(BASE+'/Assembly');assert world
    actors={}
    if NEW:
        for site in ('T1','T2'):
            for part in P['assembly']['parts']:
                pid=part['partId'];mid=pid+'_'+site if pid=='base' else pid;actor=U.EditorLevelLibrary.spawn_actor_from_class(U.StaticMeshActor,v([0,0,0]));actor.set_actor_label('T250_'+site+'_'+pid);c=actor.static_mesh_component;c.set_static_mesh(meshes[mid]);c.set_mobility(U.ComponentMobility.MOVABLE);c.set_collision_profile_name('Custom',False);c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY);c.set_collision_response_to_all_channels(U.CollisionResponseType.ECR_IGNORE);c.set_collision_response_to_channel(U.CollisionChannel.ECC_VISIBILITY,U.CollisionResponseType.ECR_BLOCK);c.set_editor_property('generate_overlap_events',False);actors[site+'_'+pid]=actor
                if part['parent']:actor.attach_to_actor(actors[site+'_'+part['parent']],'',U.AttachmentRule.KEEP_RELATIVE,U.AttachmentRule.KEEP_RELATIVE,U.AttachmentRule.KEEP_RELATIVE,False)
                actor.set_actor_relative_location(v(part['translationCm']),False,True)
                if pid=='base':actor.set_actor_location(v(P['sites'][site]['originUeCm']),False,True)
            for d in P['decals']['decals']:
                ip=BASE+'/Materials/MI_'+d['id'];mi=U.load_asset(ip)
                if not mi:mi=AT.create_asset('MI_'+d['id'],BASE+'/Materials',U.MaterialInstanceConstant,U.MaterialInstanceConstantFactoryNew());ME.set_material_instance_parent(mi,decal);ME.set_material_instance_scalar_parameter_value(mi,'WidthCm',d['sizeCm'][0]);ME.set_material_instance_scalar_parameter_value(mi,'HeightCm',d['sizeCm'][1]);save(mi)
                actor=U.EditorLevelLibrary.spawn_actor_from_class(U.DecalActor,v([0,0,0]));actor.set_actor_label('D250_'+site+'_'+d['id']);actor.attach_to_actor(actors[site+'_yaw'],'',U.AttachmentRule.KEEP_RELATIVE,U.AttachmentRule.KEEP_RELATIVE,U.AttachmentRule.KEEP_RELATIVE,False);actor.set_actor_relative_location(v(d['centreYawUe']),False,True);actor.set_actor_relative_rotation(U.MathLibrary.make_rot_from_x(v([-x for x in d['normalYawUe']])),False,True);dc=actor.get_component_by_class(U.DecalComponent);dc.set_decal_material(mi);dc.set_editor_property('decal_size',v([d['projectionDepthCm']/2,d['sizeCm'][0]/2,d['sizeCm'][1]/2]))
        ck('save isolated assembly',U.EditorLoadingAndSavingUtils.save_map(world,BASE+'/Assembly'))
    else:actors={x.get_actor_label()[5:]:x for x in U.EditorLevelLibrary.get_all_level_actors() if x.get_actor_label().startswith('T250_')}
    ck('two five-part native assemblies',len(actors)==10)
    decals={x.get_actor_label():x for x in U.EditorLevelLibrary.get_all_level_actors() if x.get_actor_label().startswith('D250_')};ck('six decals across two comparison assemblies',len(decals)==6)
    for site in ('T1','T2'):
        for d in P['decals']['decals']:
            actor=decals['D250_'+site+'_'+d['id']];dc=actor.get_component_by_class(U.DecalComponent);location=a(dc.get_editor_property('relative_location'));forward=a(U.MathLibrary.get_forward_vector(dc.get_editor_property('relative_rotation')))
            ck(site+'/'+d['id']+' native placement and projection',err(location,d['centreYawUe'])<.001 and err(forward,[-x for x in d['normalYawUe']])<.00001 and err(a(dc.decal_size),[d['projectionDepthCm']/2,d['sizeCm'][0]/2,d['sizeCm'][1]/2])<.001 and actor.get_attach_parent_actor()==actors[site+'_yaw'],dict(locationCm=location,inwardProjection=forward))
    for index,case in enumerate(P['interfaces']['oracle']['cases']):
        site=case['site'];j=case['joints']
        for pid in ('yaw','arm','carrier'):actors[site+'_'+pid].set_actor_relative_rotation(U.Rotator(yaw=j['yawDeg'],pitch=0,roll=0) if pid=='yaw' else U.Rotator(pitch=j['armDeg'] if pid=='arm' else j['carrierPitchDeg'],yaw=0,roll=0),False,True)
        comp=actors[site+'_barrels'].static_mesh_component
        for n,expected in case['muzzles'].items():
            pos=a(comp.get_socket_location(n));direction=a(U.MathLibrary.get_forward_vector(comp.get_socket_rotation(n)));error=max(err(pos,expected['positionCm']),err(direction,expected['directionUE']));ck(str(index)+'/'+n+' true socket full hierarchy oracle',error<.001,error);R['poses'].append(dict(case=index,socket=n,positionCm=pos,direction=direction,error=error))
    # Save initial pose only; oracle probes never persist changes.
    R['completed']=True
except BaseException as ex:R.update(error=str(ex),traceback=traceback.format_exc())
finally:
    R['passed']=R['completed'] and all(x['passed'] for x in R['checks']);(ROOT/(PH+'-result.json')).write_text(json.dumps(R,ensure_ascii=False,indent=2),'utf-8')
print('MAIN250 '+PH+' '+str(R['passed']))
if not R['completed']:raise RuntimeError(R.get('error'))
