"""Import the complete K-01 cockpit into an isolated UE inspection project."""
import hashlib,json,os,sys
from pathlib import Path
import unreal as U
sys.path.insert(0,str(Path(__file__).resolve().parent))
from specular_transfer import native_specular

detail=os.environ.get('K01_DETAIL_IMPORT')
out=Path(detail or os.environ['K01_NATIVE_OUT']); source=Path(os.environ['K01_NATIVE_SOURCE'])
root='/Game/K01HelmNative'
plan=json.loads((out/'material-plan.json').read_text(encoding='utf8'))
swatches=json.loads((out/'isolated-surfaces.json').read_text(encoding='utf8'))
fabric=json.loads((out/'seat-fabric-materials.json').read_text(encoding='utf8')) if (out/'seat-fabric-materials.json').exists() else {}
runtime=json.loads((out/'runtime.json').read_text(encoding='utf8'))
E=U.EditorAssetLibrary;M=U.MaterialEditingLibrary;A=U.AssetToolsHelpers.get_asset_tools()
P=U.MaterialProperty; S=U.MaterialSamplerType
cache={}

def load_texture(filename,mode):
    path=Path(filename)
    if not path.is_absolute():path=out/'textures'/path
    key=(str(path),mode)
    if key in cache:return cache[key]
    name=path.stem
    if mode=='normalGL':name+='_GL'
    dest=f'{root}/Textures/{name}';tex=E.load_asset(dest) if E.does_asset_exist(dest) else None
    with path.open('rb') as handle:fingerprint=hashlib.file_digest(handle,'sha256').hexdigest()
    if detail and tex:
        if E.get_metadata_tag(tex,'K01SourceSHA256')!=fingerprint:raise RuntimeError(f'Detail texture would replace {dest}')
        cache[key]=tex;return tex
    if not tex or E.get_metadata_tag(tex,'K01SourceSHA256')!=fingerprint:
        task=U.AssetImportTask();task.filename=str(path);task.destination_path=f'{root}/Textures';task.destination_name=name
        task.automated=True;task.replace_existing=True;task.save=False;A.import_asset_tasks([task]);tex=E.load_asset(dest)
    if not tex:raise RuntimeError(str(path))
    tex.set_editor_property('srgb',mode=='color')
    if mode=='mask':tex.set_editor_property('compression_settings',U.TextureCompressionSettings.TC_MASKS)
    if mode.startswith('normal'):
        tex.set_editor_property('compression_settings',U.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property('flip_green_channel',mode=='normalGL')
    E.set_metadata_tag(tex,'K01SourceSHA256',fingerprint)
    tex.modify();E.save_loaded_asset(tex,False);cache[key]=tex;return tex

def asset(name,kind,factory):
    dest=f'{root}/Materials/{name}'
    return E.load_asset(dest) if E.does_asset_exist(dest) else A.create_asset(name,root+'/Materials',kind,factory)
def expr(mat,kind):return M.create_material_expression(mat,kind)
def wire(a,p,b,q):
    if not M.connect_material_expressions(a,p,b,q):raise RuntimeError(f'Cannot wire {a} {p} to {b} {q}')
def output(a,p,prop):
    if not M.connect_material_property(a,p,prop):raise RuntimeError(f'Cannot wire {a} {p} to {prop}')
def const(mat,v):
    n=expr(mat,U.MaterialExpressionConstant);n.set_editor_property('r',v);return n
def scalar(mat,k,v):
    n=expr(mat,U.MaterialExpressionScalarParameter);n.set_editor_property('parameter_name',k);n.set_editor_property('default_value',v);return n
def vec(mat,k,v):
    n=expr(mat,U.MaterialExpressionVectorParameter);n.set_editor_property('parameter_name',k);n.set_editor_property('default_value',U.LinearColor(*v));return n
def sampler(mat,name,tex,kind,uv=None):
    n=expr(mat,U.MaterialExpressionTextureSampleParameter2D);n.set_editor_property('parameter_name',name)
    n.set_editor_property('texture',tex);n.set_editor_property('sampler_type',kind)
    if uv:wire(uv,'',n,'UVs')
    return n
def scale(mat,a,port,b):
    k=expr(mat,U.MaterialExpressionMultiply);wire(a,port,k,'A');wire(b,'',k,'B');return k

parents={}
def parent(kind):
    if kind in parents:return parents[kind]
    path=f'{root}/Materials/M_Cabin_'+kind
    if detail and E.does_asset_exist(path):
        parents[kind]=E.load_asset(path);return parents[kind]
    default_swatch=next(iter(swatches.values()))
    base_tex=load_texture(default_swatch['Color'],'color');orm_tex=load_texture(default_swatch['ORM'],'mask');nor_tex=load_texture(default_swatch['Normal'],'normal')
    m=asset('M_Cabin_'+kind,U.Material,U.MaterialFactoryNew())
    M.delete_all_material_expressions(m)
    m.set_editor_property('two_sided',kind in ('Glass','Display'))
    if kind=='Glass':
        m.set_editor_property('blend_mode',U.BlendMode.BLEND_TRANSLUCENT)
        m.set_editor_property('translucency_lighting_mode',U.TranslucencyLightingMode.TLM_SURFACE)
        output(const(m,0.008),'',P.MP_OPACITY);output(const(m,.12),'',P.MP_ROUGHNESS);output(const(m,.15),'',P.MP_SPECULAR)
    elif kind=='Display':
        m.set_editor_property('shading_model',U.MaterialShadingModel.MSM_UNLIT)
        tex=sampler(m,'ScreenTexture',base_tex,S.SAMPLERTYPE_COLOR)
        gain=scalar(m,'ScreenActive',1);output(scale(m,tex,'RGB',gain),'',P.MP_EMISSIVE_COLOR)
    elif kind=='Fabric':
        m.set_editor_property('shading_model',U.MaterialShadingModel.MSM_DEFAULT_LIT)
        color=sampler(m,'BaseColor',base_tex,S.SAMPLERTYPE_COLOR)
        masks=sampler(m,'ORM',orm_tex,S.SAMPLERTYPE_MASKS)
        normal=sampler(m,'Normal',nor_tex,S.SAMPLERTYPE_NORMAL)
        uv=expr(m,U.MaterialExpressionTextureCoordinate);uv.set_editor_property('coordinate_index',2)
        p_mask=expr(m,U.MaterialExpressionComponentMask);p_mask.set_editor_property('r',True);p_mask.set_editor_property('g',False);wire(uv,'',p_mask,'')
        c_mask=expr(m,U.MaterialExpressionComponentMask);c_mask.set_editor_property('r',False);c_mask.set_editor_property('g',True);wire(uv,'',c_mask,'')
        adjusted=color;port='RGB'
        for field,param,shade in [(p_mask,'CompressedNapTint',(.81,.87,.90,1)),(c_mask,'CheekReturnTint',(.70,.73,.77,1))]:
            blend=expr(m,U.MaterialExpressionLinearInterpolate)
            wire(const(m,1),'',blend,'A');wire(vec(m,param,shade),'',blend,'B');wire(field,'',blend,'Alpha')
            adjusted=scale(m,adjusted,port,blend);port=''
        rough=expr(m,U.MaterialExpressionSubtract);wire(masks,'G',rough,'A')
        wire(scale(m,p_mask,'',const(m,.115)),'',rough,'B')
        output(adjusted,'',P.MP_BASE_COLOR);output(rough,'',P.MP_ROUGHNESS);output(normal,'RGB',P.MP_NORMAL)
        # Retain the subtle grazing fibre response of the source Principled
        # cloth in addition to its authored normal and pressure response.
        grazing=expr(m,U.MaterialExpressionFresnel);grazing.set_editor_property('exponent',5.0)
        grazing.set_editor_property('base_reflect_fraction',0.0)
        spec=expr(m,U.MaterialExpressionAdd);wire(scalar(m,'Specular',.27),'',spec,'A')
        wire(scale(m,grazing,'',const(m,.18)),'',spec,'B');output(spec,'',P.MP_SPECULAR)
    else:
        uv=expr(m,U.MaterialExpressionTextureCoordinate);uv.set_editor_property('coordinate_index',1)
        coords=scale(m,uv,'',const(m,.5))
        bc=sampler(m,'BaseColor',base_tex,S.SAMPLERTYPE_COLOR,None if 'B' in kind else coords)
        orm=sampler(m,'ORM',orm_tex,S.SAMPLERTYPE_MASKS,None if 'O' in kind else coords)
        normal=sampler(m,'Normal',nor_tex,S.SAMPLERTYPE_NORMAL,None if 'N' in kind else coords)
        output(bc,'RGB',P.MP_BASE_COLOR);output(orm,'G',P.MP_ROUGHNESS);output(orm,'B',P.MP_METALLIC);output(normal,'RGB',P.MP_NORMAL)
        output(scalar(m,'Specular',.35),'',P.MP_SPECULAR)
        output(vec(m,'SurfaceEmission',(0,0,0,0)),'',P.MP_EMISSIVE_COLOR)
    M.recompile_material(m);E.save_loaded_asset(m,False);parents[kind]=m;return m

domain=json.loads((source/'engine/textures/footwell-surfaces.json').read_text(encoding='utf8'))
published={m['material']:m['maps'] for m in domain['materials']}
materials={}
surface_bindings={}
if detail:
    for record in json.loads((out/'materials-source.json').read_text(encoding='utf8')).values():
        key=record['code'];path=f'{root}/Materials/MI_'+key[2:]
        if key not in plan:
            mat=E.load_asset(path)
            if not isinstance(mat,U.MaterialInstanceConstant):raise RuntimeError(f'Missing original finish {path}')
            materials[key]=mat
for code,rec in plan.items():
    name=rec['source'];maps=published.get(name,{})
    if set(maps):
        for key,mk in [('baseMap','BaseColor'),('ormMap','ORM'),('normalDX','NormalDX')]:
            rec[key]=str(source/'engine/textures'/maps[mk]['file'])
    if name in fabric:kind='Fabric'
    elif rec.get('glass'):kind='Glass'
    elif rec.get('emitMap'):kind='Display'
    else:kind='Coat'+('B' if rec.get('baseMap') else '')+('O' if rec.get('ormMap') else '')+('N' if rec.get('normalDX') or rec.get('normalMapGL') else '')
    mi=asset('MI_'+code[2:],U.MaterialInstanceConstant,U.MaterialInstanceConstantFactoryNew());M.set_material_instance_parent(mi,parent(kind))
    if kind=='Display':
        M.set_material_instance_texture_parameter_value(mi,'ScreenTexture',load_texture(rec['emitMap'],'color'))
    elif kind=='Fabric':
        for param,mode in [('BaseColor','color'),('ORM','mask'),('Normal','normal')]:
            M.set_material_instance_texture_parameter_value(mi,param,load_texture(fabric[name][param],mode))
        # Only the central upholstery's original shader consumes the cheek
        # mask. Other segments of the same head pad carry the point attribute
        # on the mesh, but their real textile graphs leave it disconnected.
        if name!='K01 upholstery | headrest central panel and cheeks':
            M.set_material_instance_vector_parameter_value(mi,'CheekReturnTint',U.LinearColor(1,1,1,1))
    elif kind!='Glass':
        native=swatches[code]
        for key,param,channel,mode in [('baseMap','BaseColor','Color','color'),('ormMap','ORM','ORM','mask'),('normalDX','Normal','Normal','normal')]:
            if key not in rec and not (channel=='Normal' and 'normalMapGL' in rec):
                M.set_material_instance_texture_parameter_value(mi,param,load_texture(native[channel],mode))
        M.set_material_instance_scalar_parameter_value(mi,'Specular',native_specular(rec))
        M.set_material_instance_vector_parameter_value(mi,'SurfaceEmission',U.LinearColor(*(v*rec['emissionStrength'] for v in rec['emit']),0))
        for key,param,mode in [('baseMap','BaseColor','color'),('ormMap','ORM','mask'),('normalMapGL','Normal','normalGL'),('normalDX','Normal','normal')]:
            if key in rec:M.set_material_instance_texture_parameter_value(mi,param,load_texture(rec[key],mode))
    M.update_material_instance(mi);E.save_loaded_asset(mi,False);materials[code]=mi
    if kind not in ('Glass','Display'):
        bound={param:M.get_material_instance_texture_parameter_value(mi,param).get_name() for param in ('BaseColor','ORM','Normal')}
        if kind=='Fabric':expected={key:Path(filename).stem for key,filename in fabric[name].items()}
        else:expected={'BaseColor':Path(rec.get('baseMap',native['Color'])).stem,'ORM':Path(rec.get('ormMap',native['ORM'])).stem,
                       'Normal':(Path(rec['normalMapGL']).stem+'_GL' if 'normalMapGL' in rec and 'normalDX' not in rec else Path(rec.get('normalDX',native['Normal'])).stem)}
        if bound!=expected:raise RuntimeError(f'{rec["source"]}: native material texture mismatches {bound} {expected}')
        surface_bindings[rec['source']]=bound

manager=U.InterchangeManager.get_interchange_manager_scripted()
pipe=U.new_object(U.InterchangeGenericAssetsPipeline)
if detail:
    pipe.set_editor_property('use_source_name_for_asset',False)
common=pipe.get_editor_property('common_meshes_properties')
common.set_editor_property('recompute_normals',False);common.set_editor_property('recompute_tangents',True)
pipe.get_editor_property('mesh_pipeline').set_editor_property('build_nanite',False)
pipe.get_editor_property('mesh_pipeline').set_editor_property('collision',False)
pipe.get_editor_property('material_pipeline').set_editor_property('import_materials',False)
params=U.ImportAssetParameters();params.is_automated=True;params.replace_existing=True;params.override_pipelines=[U.SoftObjectPath(pipe.get_path_name())]
mesh_dir=f'{root}/Meshes'
if detail:
    reserved=set(json.loads((out/'baseline-modules.json').read_text(encoding='utf8')))
    if any(row['asset'] in reserved for row in runtime['modules']):
        raise RuntimeError('Refusing to overwrite original cockpit modules with incremental geometry')
ok=manager.import_asset(mesh_dir,U.InterchangeManager.create_source_data(str(out/'K01-helm.glb')),params)
if not ok:raise RuntimeError('Complete cockpit import failed')
audit=[];errors=[]
# Interchange strips degenerate source triangles. Derive the permitted count
# from each module's own vertices instead of a percentage of unrelated geometry.
source_degenerate=json.loads((out/'degenerate-source.json').read_text(encoding='utf8'))
for row in runtime['modules']:
    sm=E.load_asset(row['asset'])
    if not isinstance(sm,U.StaticMesh):raise RuntimeError(row['asset'])
    slots=sm.get_editor_property('static_materials')
    editor=U.get_default_object(U.StaticMeshEditorSubsystem)
    active_slots={editor.get_lod_material_slot(sm,0,s) for s in range(sm.get_num_sections(0))}
    inactive_retained=[]
    for i,slot in enumerate(slots):
        key=str(slot.get_editor_property('material_slot_name'))
        if key not in materials:key=str(slot.get_editor_property('imported_material_slot_name'))
        if key not in materials and detail and i not in active_slots:
            # Interchange preserves the prior slot order when all faces formerly using a finish move to another slot.
            # Resolve an unused historical slot only against its already installed private instance.
            catalog=json.loads((Path(os.environ['K01_NATIVE_OUT'])/'materials-source.json').read_bytes())
            if key in {v['code'] for v in catalog.values()}:
                retained=E.load_asset(f'{root}/Materials/MI_'+key[2:])
                if isinstance(retained,U.MaterialInstanceConstant):
                    sm.set_material(i,retained)
                    inactive_retained.append(key)
                    continue
        if key not in materials:raise RuntimeError(f'{row["name"]}: unresolved material slot {key}')
        sm.set_material(i,materials[key])
    E.save_loaded_asset(sm,False)
    if inactive_retained:
        for i in active_slots:
            slot=slots[i]
            names=[str(slot.get_editor_property(k)) for k in ('material_slot_name','imported_material_slot_name')]
            allowed=next((materials[n] for n in names if n in materials),None)
            if allowed is None or sm.get_material(i)!=allowed:
                raise RuntimeError(f'{row["name"]}: unresolved active draw section at slot {i}')
    # Unreal removes zero-area source triangles; these have no visible area.
    count=sm.get_num_triangles(0);uvs=sm.get_num_tex_coords(0)
    b=sm.get_bounding_box()
    fabric_slot=bool(fabric) and any('K01_upholstery_' in sm.get_material(i).get_name() for i in range(len(slots)))
    if not row['triangles']-source_degenerate[sm.get_name()]<=count<=row['triangles'] or uvs<(3 if fabric_slot else 2):
        errors.append([row['name'],count,row['triangles'],source_degenerate[sm.get_name()],uvs])
    audit.append({'name':row['name'],'triangles':count,'uvChannels':uvs,'slots':len(slots),'boundsUE':[[v.x,v.y,v.z] for v in [b.min,b.max]],'materials':[sm.get_material(i).get_name() for i in range(len(slots))]})
    if inactive_retained:
        audit[-1].update(inactiveRetainedSlots=inactive_retained,activeSectionSlots=sorted(active_slots))
(out/'native-import.json').write_text(json.dumps({'passed':not errors,'errors':errors,'meshes':audit,'materials':len(materials),'sources':len(plan),'ue':U.SystemLibrary.get_engine_version()},indent=1),encoding='utf8')
(out/'native-surface-bindings.json').write_text(json.dumps(surface_bindings,indent=1),encoding='utf8')
if errors:raise RuntimeError(f'Mesh import validation: {errors}')
print('COMPLETE_COCKPIT_IMPORT',len(audit),len(materials))
