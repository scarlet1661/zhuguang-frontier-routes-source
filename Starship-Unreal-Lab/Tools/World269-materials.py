"""MAIN269 fixed material/texture/assembly adapter; no frozen or live writes."""
from pathlib import Path
import json,os,traceback
import unreal as U
ROOT=Path(U.Paths.project_dir()).resolve();assert os.environ.get('WAYFARER_WORLD269_FIXED')=='MAIN269'
assert json.loads((ROOT/'world269-marker.json').read_text())['task']=='MAIN269'
P=json.loads((ROOT/'Input/plan.json').read_text('utf-8'));REC=json.loads((ROOT/'Input/materials.json').read_text('utf-8'))['materials']
PH='reload' if (ROOT/'materials-create-result.json').exists() else 'create';NEW=PH=='create';BASE='/Game/World269Ready'
EA=U.EditorAssetLibrary;AT=U.AssetToolsHelpers.get_asset_tools();ME=U.MaterialEditingLibrary;SM=U.get_default_object(U.StaticMeshEditorSubsystem)
R=dict(task='MAIN269',phase=PH,checks=[],completed=False,gpu=False,installed=False,emission='preview gains not accepted; candidate emission gain 1 pending GPU')
def ck(n,b,d=None):R['checks'].append(dict(name=n,passed=bool(b),detail=d))
def save(o):assert EA.save_loaded_asset(o,False)
def expr(m,cls,**props):
    e=ME.create_material_expression(m,cls)
    for k,v in props.items():e.set_editor_property(k,v)
    return e
def prop(e,m,p,pin=''):assert ME.connect_material_property(e,pin,p)
try:
    textures={}
    for key,cs,srgb in [('BaseColor',U.TextureCompressionSettings.TC_DEFAULT,True),('Normal',U.TextureCompressionSettings.TC_NORMALMAP,False),('ORM',U.TextureCompressionSettings.TC_MASKS,False)]:
        name='T_W02_HullPanel_'+key;path=BASE+'/Textures/'+name
        if NEW:
            t=U.AssetImportTask();t.filename=str(ROOT/'Input'/(name+'.png'));t.destination_path=BASE+'/Textures';t.destination_name=name;t.automated=True;t.save=False;t.replace_existing=False;AT.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
        t=U.load_asset(path);assert isinstance(t,U.Texture2D)
        if NEW:
            t.set_editor_property('srgb',srgb);t.set_editor_property('compression_settings',cs)
            if key=='Normal':t.set_editor_property('flip_green_channel',False)
            save(t)
        ck(name+' 2K colour/compression',t.blueprint_get_size_x()==2048 and t.blueprint_get_size_y()==2048 and t.srgb==srgb and t.compression_settings==cs)
        if key=='Normal':ck('DirectX green unchanged',not t.get_editor_property('flip_green_channel'))
        textures[key]=t
    parents={}
    for kind in ('Opaque','Hull','Glass'):
        name='M_W02_'+kind;path=BASE+'/Materials/'+name
        m=AT.create_asset(name,BASE+'/Materials',U.Material,U.MaterialFactoryNew()) if NEW else U.load_asset(path)
        if NEW:
            m.set_editor_property('two_sided',False);m.set_editor_property('disable_depth_test',False)
            if kind=='Glass':m.set_editor_property('blend_mode',U.BlendMode.BLEND_TRANSLUCENT)
            tint=expr(m,U.MaterialExpressionVectorParameter,parameter_name='Tint',default_value=U.LinearColor(.5,.5,.5,1))
            rough=expr(m,U.MaterialExpressionScalarParameter,parameter_name='Roughness',default_value=.55)
            metal=expr(m,U.MaterialExpressionScalarParameter,parameter_name='Metallic',default_value=0.)
            emission=expr(m,U.MaterialExpressionVectorParameter,parameter_name='Emission',default_value=U.LinearColor(0,0,0,1))
            prop(emission,m,U.MaterialProperty.MP_EMISSIVE_COLOR)
            if kind=='Hull':
                nodes={}
                for k,t in textures.items():
                    nodes[k]=expr(m,U.MaterialExpressionTextureSampleParameter2D,parameter_name=k,texture=t,sampler_type={'BaseColor':U.MaterialSamplerType.SAMPLERTYPE_COLOR,'Normal':U.MaterialSamplerType.SAMPLERTYPE_NORMAL,'ORM':U.MaterialSamplerType.SAMPLERTYPE_MASKS}[k])
                prop(nodes['BaseColor'],m,U.MaterialProperty.MP_BASE_COLOR,'RGB');prop(nodes['Normal'],m,U.MaterialProperty.MP_NORMAL,'RGB')
                for pin,target in [('R',U.MaterialProperty.MP_AMBIENT_OCCLUSION),('G',U.MaterialProperty.MP_ROUGHNESS),('B',U.MaterialProperty.MP_METALLIC)]:prop(nodes['ORM'],m,target,pin)
            else:
                prop(tint,m,U.MaterialProperty.MP_BASE_COLOR);prop(rough,m,U.MaterialProperty.MP_ROUGHNESS);prop(metal,m,U.MaterialProperty.MP_METALLIC)
            if kind=='Glass':
                opacity=expr(m,U.MaterialExpressionScalarParameter,parameter_name='Opacity',default_value=.25);prop(opacity,m,U.MaterialProperty.MP_OPACITY)
            ME.recompile_material(m);save(m)
        ck(kind+' single sided depth tested',not m.get_editor_property('two_sided') and not m.get_editor_property('disable_depth_test'))
        ck(kind+' blend policy',m.get_editor_property('blend_mode')==(U.BlendMode.BLEND_TRANSLUCENT if kind=='Glass' else U.BlendMode.BLEND_OPAQUE));parents[kind]=m
    mats={}
    for name,s in REC.items():
        kind='Hull' if name=='MI_AGP006_HullPanel' else 'Glass' if 'Glass' in name else 'Opaque'
        mi=AT.create_asset(name,BASE+'/Materials',U.MaterialInstanceConstant,U.MaterialInstanceConstantFactoryNew()) if NEW else U.load_asset(BASE+'/Materials/'+name)
        if NEW:
            ME.set_material_instance_parent(mi,parents[kind]);ME.set_material_instance_vector_parameter_value(mi,'Tint',U.LinearColor(*s['base'],1))
            ME.set_material_instance_scalar_parameter_value(mi,'Roughness',s['rough']);ME.set_material_instance_scalar_parameter_value(mi,'Metallic',s['metal'])
            ME.set_material_instance_vector_parameter_value(mi,'Emission',U.LinearColor(*s.get('emit',[0,0,0]),1));save(mi)
        ck(name+' semantic parent',mi.get_editor_property('parent')==parents[kind]);mats[name]=mi
    world=U.EditorLoadingAndSavingUtils.new_blank_map(False) if NEW else U.EditorLoadingAndSavingUtils.load_map(BASE+'/Assembly');assert world
    for row in P['units']:
        name=row['unit'];m=EA.duplicate_asset('/Game/World269/Meshes/'+name,BASE+'/Meshes/'+name) if NEW else U.load_asset(BASE+'/Meshes/'+name);assert m
        slots=[str(s.get_editor_property('imported_material_slot_name')) for s in m.static_materials]
        if NEW:
            for i,n in enumerate(slots):assert n in mats;m.set_material(i,mats[n])
            # Native LOD assembly reused identical temporary default material
            # objects and collapsed section indices. Restore semantic names
            # from each independently imported FBX, not from material identity.
            for spec in row['lods']:
                source=U.load_asset('/Game/World269/Imports/'+Path(spec['fbx']).stem)
                source_slots=[str(s.get_editor_property('imported_material_slot_name')) for s in source.static_materials]
                lod=spec['lod'];assert source.get_num_sections(0)==m.get_num_sections(lod)
                for section in range(m.get_num_sections(lod)):
                    semantic=source_slots[SM.get_lod_material_slot(source,0,section)]
                    assert semantic in slots
                    SM.set_lod_material_slot(m,slots.index(semantic),lod,section)
            save(m)
            offset=U.Vector(0,0,0) if row['station']=='meadow' else U.Vector(0,200000,0)
            actor=U.EditorLevelLibrary.spawn_actor_from_class(U.StaticMeshActor,U.Vector(*row['pivotUeCm'])+offset,U.Rotator(pitch=0,yaw=90,roll=0));actor.set_actor_label(name)
            c=actor.static_mesh_component;c.set_static_mesh(m);c.set_collision_profile_name('NoCollision');c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
        ck(name+' all LOD named material binding',SM.get_lod_count(m)==3 and all(m.get_material(i)==mats[n] for i,n in enumerate(slots)),dict(slots=slots))
        for lod in range(3):
            ck(name+'/'+str(lod)+' section slot range',all(SM.get_lod_material_slot(m,lod,i)<len(slots) for i in range(m.get_num_sections(lod))))
            vs=[];ts=[];ns=[];sections=[]
            for section in range(m.get_num_sections(lod)):
                v,t,n,uv,tan=U.ProceduralMeshLibrary.get_section_from_static_mesh(m,lod,section);offset=len(vs)
                vs.extend([q.x,q.y,q.z] for q in v);ts.extend(int(q)+offset for q in t);ns.extend([q.x,q.y,q.z] for q in n)
                sections.append(dict(section=section,slot=SM.get_lod_material_slot(m,lod,section),triangles=len(t)//3))
            (ROOT/(PH+'-'+name+'_ReadyLOD'+str(lod)+'-render.json')).write_text(json.dumps(dict(verticesCm=vs,triangles=ts,normals=ns,sections=sections)),'utf-8')
    if NEW:ck('isolated assembly save',U.EditorLoadingAndSavingUtils.save_map(world,BASE+'/Assembly'))
    actors={a.get_actor_label():a for a in U.EditorLevelLibrary.get_all_level_actors() if a.get_actor_label().startswith('SM_W02_')}
    ck('38 assembled units',len(actors)==38)
    for row in P['units']:
        a=actors[row['unit']];c=a.static_mesh_component;pos=a.get_actor_location();off=200000 if row['station']=='relay' else 0
        ck(row['unit']+' native local yaw and direct pivot',abs(a.get_actor_rotation().yaw-90)<.001 and max(abs(pos.x-row['pivotUeCm'][0]),abs(pos.y-off-row['pivotUeCm'][1]),abs(pos.z-row['pivotUeCm'][2]))<.01 and c.get_collision_enabled()==U.CollisionEnabled.NO_COLLISION,dict(yaw=a.get_actor_rotation().yaw,position=[pos.x,pos.y,pos.z],collision=str(c.get_collision_enabled()),profile=str(c.get_collision_profile_name())))
    R['completed']=True
except BaseException as ex:R.update(error=str(ex),traceback=traceback.format_exc())
finally:
    R['passed']=R['completed'] and all(x['passed'] for x in R['checks']);(ROOT/('materials-'+PH+'-result.json')).write_text(json.dumps(R,ensure_ascii=False,indent=2),'utf-8')
if not R['completed']:raise RuntimeError(R.get('error'))
