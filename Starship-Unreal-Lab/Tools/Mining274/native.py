"""Fixed frozen W03 sample -> isolated native assets, no GPU or production writes."""
from pathlib import Path
import os,json,traceback,hashlib
import unreal as U
ROOT=Path(U.Paths.project_dir()).resolve()
assert os.environ.get('WAYFARER_MINING274_FIXED')=='MAIN274'
assert json.loads((ROOT/'mining274-marker.json').read_text())['task']=='MAIN274'
P=json.loads((ROOT/'Input/params.json').read_text('utf-8'))
PLAN=json.loads((ROOT/'Input/plan.json').read_text('utf-8'))
PH='reload' if (ROOT/'create-result.json').exists() else 'create';NEW=PH=='create'
BASE='/Game/Mining274';EA=U.EditorAssetLibrary;AT=U.AssetToolsHelpers.get_asset_tools()
ME=U.MaterialEditingLibrary;SM=U.get_default_object(U.StaticMeshEditorSubsystem)
R=dict(task='MAIN274',phase=PH,checks=[],textures=[],meshes=[],instances=[],completed=False,gpu=False,installed=False)
def ck(n,b,d=None):R['checks'].append(dict(name=n,passed=bool(b),detail=d))
def save(o):assert EA.save_loaded_asset(o,False)
def expr(m,cls,**props):
    e=ME.create_material_expression(m,cls)
    for k,v in props.items():e.set_editor_property(k,v)
    return e
def a(v):return [v.x,v.y,v.z]
def struct(cls,**props):
    value=cls()
    for k,v in props.items():value.set_editor_property(k,v)
    return value
try:
    textures={}
    for setname in ('Regolith','Rock'):
        for key,cs,srgb in [('BC',U.TextureCompressionSettings.TC_DEFAULT,True),('N',U.TextureCompressionSettings.TC_NORMALMAP,False),('ORM',U.TextureCompressionSettings.TC_MASKS,False)]:
            name='T_W03_'+setname+'_'+key;path=BASE+'/Textures/'+name
            if NEW:
                task=U.AssetImportTask();task.filename=str(ROOT/'Input'/(name+'.png'));task.destination_path=BASE+'/Textures';task.destination_name=name;task.automated=True;task.save=False;AT.import_asset_tasks([task]);assert len(task.imported_object_paths)==1
            t=U.load_asset(path);assert isinstance(t,U.Texture2D)
            if NEW:
                for k,v in dict(srgb=srgb,compression_settings=cs,compression_no_alpha=True,mip_gen_settings=U.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,lod_bias=0,virtual_texture_streaming=False,address_x=U.TextureAddress.TA_WRAP,address_y=U.TextureAddress.TA_WRAP).items():t.set_editor_property(k,v)
                if key=='N':t.set_editor_property('flip_green_channel',False)
                save(t)
            ck(name+' 2K/source settings',t.blueprint_get_size_x()==2048 and t.blueprint_get_size_y()==2048 and t.srgb==srgb and t.compression_settings==cs)
            ck(name+' box mips/wrap/opaque compression',t.mip_gen_settings==U.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE and t.compression_no_alpha and t.lod_bias==0 and not t.virtual_texture_streaming and t.address_x==U.TextureAddress.TA_WRAP and t.address_y==U.TextureAddress.TA_WRAP)
            if key=='N':ck(name+' DirectX green unchanged',not t.flip_green_channel)
            textures[('Reg' if setname=='Regolith' else 'Rock')+key]=t
            R['textures'].append(dict(asset=t.get_path_name(),srgb=bool(t.srgb),compression=str(t.compression_settings),expectedWindowsFormat='BC5' if key=='N' else 'BC1',formatMeasured=False))
    # Scalars remain editable on each MI; all colour constants are linear.
    defaults=dict(Mode=0,UseMasks=0,TileNear=4,TileFar=16,FarStart=80,FarLength=120,MacroTile=64,MacroMean=.1875,MacroStrength=.5,RockTile=4,NormalNear=1,NormalFar=.35,NormalStart=300,NormalEnd=900,TintStart=1500,TintEnd=6000,RoughnessOffset=0)
    vectors=dict(Tint=[1,1,1],TintFar=[.538,.640,.884])
    name='M_W03_Surface';path=BASE+'/Materials/'+name
    m=AT.create_asset(name,BASE+'/Materials',U.Material,U.MaterialFactoryNew()) if NEW else U.load_asset(path)
    if NEW:
        m.set_editor_property('two_sided',False);m.set_editor_property('blend_mode',U.BlendMode.BLEND_OPAQUE);m.set_editor_property('tangent_space_normal',False)
        nodes={k:expr(m,U.MaterialExpressionTextureObjectParameter,parameter_name=k,texture=t,sampler_type=U.MaterialSamplerType.SAMPLERTYPE_NORMAL if k.endswith('N') else U.MaterialSamplerType.SAMPLERTYPE_MASKS if k.endswith('ORM') else U.MaterialSamplerType.SAMPLERTYPE_COLOR) for k,t in textures.items()}
        nodes.update({k:expr(m,U.MaterialExpressionScalarParameter,parameter_name=k,default_value=float(v)) for k,v in defaults.items()})
        nodes.update({k:expr(m,U.MaterialExpressionVectorParameter,parameter_name=k,default_value=U.LinearColor(*v,1)) for k,v in vectors.items()})
        nodes.update(Position=expr(m,U.MaterialExpressionWorldPosition),Camera=expr(m,U.MaterialExpressionCameraPositionWS),GeometryNormal=expr(m,U.MaterialExpressionVertexNormalWS),Masks=expr(m,U.MaterialExpressionVertexColor))
        custom=expr(m,U.MaterialExpressionCustom,code=(ROOT/'Surface.hlsl').read_text(),output_type=U.CustomMaterialOutputType.CMOT_FLOAT3,description='MAIN274 authored W03 parameter adapter',inputs=[struct(U.CustomInput,input_name=k) for k in nodes],additional_outputs=[struct(U.CustomOutput,output_name=n,output_type=U.CustomMaterialOutputType.CMOT_FLOAT3 if n=='WorldNormal' else U.CustomMaterialOutputType.CMOT_FLOAT1) for n in ('WorldNormal','Roughness','AO','Metallic')])
        for k,e in nodes.items():assert ME.connect_material_expressions(e,'RGB' if k in vectors else '',custom,k),k
        for pin,target in [('',U.MaterialProperty.MP_BASE_COLOR),('WorldNormal',U.MaterialProperty.MP_NORMAL),('Roughness',U.MaterialProperty.MP_ROUGHNESS),('AO',U.MaterialProperty.MP_AMBIENT_OCCLUSION),('Metallic',U.MaterialProperty.MP_METALLIC)]:assert ME.connect_material_property(custom,pin,target),pin
        ME.recompile_material(m);save(m)
    ck('opaque single-sided world normal parent',m.get_editor_property('blend_mode')==U.BlendMode.BLEND_OPAQUE and not m.get_editor_property('two_sided') and not m.get_editor_property('tangent_space_normal'))
    mats={}
    for mode,(name,s) in enumerate((k,v) for k,v in P['materials'].items() if k!='reuse'):
        vals=dict(defaults);cols=dict(vectors);ns=s['normalStrength']
        vals.update(Mode=mode,TileNear=s['tileNearM'],TileFar=s.get('tileFarM',s['tileNearM']),FarStart=s.get('farBlendStartM',80),FarLength=s.get('farBlendLengthM',120),MacroStrength=s.get('macroVariation',{}).get('strength',0),RockTile=s['tileNearM'] if mode in (1,2) else 4,NormalNear=ns['near'],NormalFar=ns['far'],NormalStart=ns['fadeStartM'],NormalEnd=ns['fadeEndM'],TintStart=s.get('tintBlendStartM',1500),TintEnd=s.get('tintBlendEndM',6000),RoughnessOffset=s.get('roughnessOffset',0))
        cols.update(Tint=s.get('tintNear',s.get('tint',[1,1,1])),TintFar=s.get('tintFar',s.get('tint',[1,1,1])))
        mi=AT.create_asset(name,BASE+'/Materials',U.MaterialInstanceConstant,U.MaterialInstanceConstantFactoryNew()) if NEW else U.load_asset(BASE+'/Materials/'+name)
        if NEW:
            ME.set_material_instance_parent(mi,m)
            # UE 5.8's setter initializes bResult=false and never updates it.
            # Validate persisted values below instead of trusting that return.
            for k,v in vals.items():ME.set_material_instance_scalar_parameter_value(mi,k,float(v))
            for k,v in cols.items():ME.set_material_instance_vector_parameter_value(mi,k,U.LinearColor(*v,1))
            save(mi)
        ck(name+' parent',mi.get_editor_property('parent')==m)
        ck(name+' scalar contract',all(abs(ME.get_material_instance_scalar_parameter_value(mi,k)-v)<.0001 for k,v in vals.items()),vals)
        ck(name+' linear tint contract',all(max(abs(x-y) for x,y in zip([ME.get_material_instance_vector_parameter_value(mi,k).r,ME.get_material_instance_vector_parameter_value(mi,k).g,ME.get_material_instance_vector_parameter_value(mi,k).b],v))<.00001 for k,v in cols.items()),cols)
        R['instances'].append(dict(asset=mi.get_path_name(),scalars=vals,vectors=cols));mats[name]=mi
    # Existing P0 is only an isolated material carrier, not final terrain approval.
    for row in PLAN['pieces']:
        name=Path(row['fbx']).stem;path=BASE+'/Terrain/'+name
        if NEW:
            opt=U.FbxImportUI()
            for k,v in dict(automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False,import_animations=False,mesh_type_to_import=U.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
            for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=True,normal_import_method=U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,import_uniform_scale=1.).items():opt.static_mesh_import_data.set_editor_property(k,v)
            task=U.AssetImportTask();task.filename=str(ROOT/'Input'/Path(row['fbx']).name);task.destination_path=BASE+'/Terrain';task.destination_name=name;task.automated=True;task.save=False;task.options=opt;task.factory=U.FbxFactory();AT.import_asset_tasks([task]);assert len(task.imported_object_paths)==1
        mesh=U.load_asset(path);assert isinstance(mesh,U.StaticMesh)
        slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
        bound={n:n if n in mats else 'MI_W03_HaulRoad' for n in slots if n in mats or n=='MI_AGP005B_VHaulRoad'}
        if NEW:
            mesh.set_editor_property('allow_cpu_access',True)
            for i,n in enumerate(slots):
                if n in bound:mesh.set_material(i,mats[bound[n]])
            save(mesh)
        bounds=mesh.get_bounds();actual=[a(bounds.origin-bounds.box_extent),a(bounds.origin+bounds.box_extent)]
        expected=[[q[1]*100,q[0]*100,q[2]*100] for q in row['boundsB']]
        err=max(abs(x-y) for aa,bb in zip(actual,expected) for x,y in zip(aa,bb))
        ck(name+' native cm bounds',err<.1,dict(maxErrorCm=err,actual=actual,expected=expected))
        ck(name+' native triangle preservation',mesh.get_num_triangles(0)==row['triangles'],dict(actual=mesh.get_num_triangles(0),expected=row['triangles']))
        ck(name+' no generated collision',SM.get_simple_collision_count(mesh)==0)
        ck(name+' sample slot mapping',all(mesh.get_material(i)==mats[bound[n]] for i,n in enumerate(slots) if n in bound),bound)
        vertices=[]
        for section in range(mesh.get_num_sections(0)):
            vv,tt,nn,uv,ta=U.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,section)
            vertices.extend(a(q) for q in vv)
        witness=[]
        for w in row['axisWitnesses']:
            q=w['UEcm'];witness.append(min(sum((a-b)**2 for a,b in zip(v,q))**.5 for v in vertices))
        ck(name+' native axis witness points',max(witness,default=0)<.1,witness)
        R['meshes'].append(dict(asset=path,slots=slots,bounds=actual,triangles=mesh.get_num_triangles(0),sampleBindings=bound,unsampledOriginalSlots=[n for n in slots if n not in bound]))
    R['completed']=True
except BaseException as ex:R.update(error=str(ex),traceback=traceback.format_exc())
finally:
    R['passed']=R['completed'] and all(x['passed'] for x in R['checks'])
    (ROOT/(PH+'-result.json')).write_text(json.dumps(R,ensure_ascii=False,indent=2),'utf-8')
if not R['completed']:raise RuntimeError(R.get('error'))
