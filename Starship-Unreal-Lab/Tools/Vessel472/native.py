"""Build private P8 assets in the established isolated NullRHI asset host."""
import json, os, math
from pathlib import Path
from collections import Counter
import unreal as u
L=Path(os.environ['WF472_LAB']); E=Path(os.environ['WF472_OUT']); phase=os.environ['WF472_PHASE']
H=L/'Automation/Work/Release382Assets'
assert Path(u.Paths.project_dir()).resolve()==H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p8-interior-material'
B=json.loads((P/'data/bindings.json').read_text('utf-8-sig'))
F='/Game/Wayfarer/Inspection472/C03Interior'
lib=u.EditorAssetLibrary; edit=u.MaterialEditingLibrary; tools=u.AssetToolsHelpers.get_asset_tools()
editor=u.get_default_object(u.StaticMeshEditorSubsystem)
def save(x): assert lib.save_loaded_asset(x,False),x
def expr(mat,cls,**props):
    x=edit.create_material_expression(mat,cls)
    for k,v in props.items():x.set_editor_property(k,v)
    return x
def wire(a,p,b,q): assert edit.connect_material_expressions(a,p,b,q)
def output(a,p,q): assert edit.connect_material_property(a,p,q)
def scalar(mat,n):return expr(mat,u.MaterialExpressionScalarParameter,parameter_name=n,default_value=1.)
if phase=='create':
    for name,spec in B['textures'].items():
        # A graph-pin failure previously saved only these three textures. Reuse
        # their exact settings; never reimport or overwrite them on continuation.
        if lib.does_asset_exist(F+'/Textures/'+name):continue
        t=u.AssetImportTask();t.filename=str(P/spec['file']);t.destination_path=F+'/Textures';t.destination_name=name;t.automated=True
        tools.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
        x=u.load_asset(F+'/Textures/'+name)
        comp='TC_NORMALMAP' if name.endswith('_N') else 'TC_MASKS' if name.endswith('_ORM') else 'TC_DEFAULT'
        for k,v in dict(srgb=spec['sRGB'],compression_settings=getattr(u.TextureCompressionSettings,comp),compression_no_alpha=True,
                        flip_green_channel=False,never_stream=False,virtual_texture_streaming=False,lod_bias=0).items():x.set_editor_property(k,v)
        x.set_editor_property('lod_group',u.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP if name.endswith('_N') else u.TextureGroup.TEXTUREGROUP_WORLD)
        save(x)
    assert not lib.does_asset_exist(F+'/Materials/M_C03_Interior')
    mat=tools.create_asset('M_C03_Interior',F+'/Materials',u.Material,u.MaterialFactoryNew())
    mat.set_editor_property('two_sided',False)
    uv=expr(mat,u.MaterialExpressionTextureCoordinate,coordinate_index=0)
    tex={}
    for p,suffix,sampler in [('BaseColor','BC','SAMPLERTYPE_COLOR'),('Normal','N','SAMPLERTYPE_NORMAL'),('ORM','ORM','SAMPLERTYPE_MASKS')]:
        tex[p]=expr(mat,u.MaterialExpressionTextureSampleParameter2D,parameter_name=p,
                    texture=u.load_asset(F+'/Textures/T_C03_Interior_'+suffix),sampler_type=getattr(u.MaterialSamplerType,sampler))
        wire(uv,'',tex[p],'UVs')
    tint=expr(mat,u.MaterialExpressionVectorParameter,parameter_name='Tint',default_value=u.LinearColor(1,1,1,1))
    mul=expr(mat,u.MaterialExpressionMultiply);wire(tex['BaseColor'],'RGB',mul,'A');wire(tint,'RGB',mul,'B');output(mul,'',u.MaterialProperty.MP_BASE_COLOR)
    for channel,param,prop in [('G','RoughnessScale',u.MaterialProperty.MP_ROUGHNESS),('B','MetallicScale',u.MaterialProperty.MP_METALLIC)]:
        m=expr(mat,u.MaterialExpressionMultiply);wire(tex['ORM'],channel,m,'A');wire(scalar(mat,param),'',m,'B');output(m,'',prop)
    output(tex['ORM'],'R',u.MaterialProperty.MP_AMBIENT_OCCLUSION)
    # Preserve decoded Z; scale XY, then normalize. Neutral strength reproduces DX normal.
    xy=expr(mat,u.MaterialExpressionComponentMask,r=True,g=True);wire(tex['Normal'],'RGB',xy,'')
    m=expr(mat,u.MaterialExpressionMultiply);wire(xy,'',m,'A');wire(scalar(mat,'NormalStrength'),'',m,'B')
    ap=expr(mat,u.MaterialExpressionAppendVector);wire(m,'',ap,'A');wire(tex['Normal'],'B',ap,'B')
    norm=expr(mat,u.MaterialExpressionNormalize);wire(ap,'',norm,'');output(norm,'',u.MaterialProperty.MP_NORMAL)
    edit.recompile_material(mat);save(mat)
    for name,spec in B['instances'].items():
        mi=tools.create_asset(name,F+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        edit.set_material_instance_parent(mi,mat)
        edit.set_material_instance_vector_parameter_value(mi,'Tint',u.LinearColor(1,1,1,1))
        for p in ('RoughnessScale','MetallicScale','NormalStrength'):edit.set_material_instance_scalar_parameter_value(mi,p,1.)
        for p,n in spec['textures'].items():edit.set_material_instance_texture_parameter_value(mi,p,u.load_asset(F+'/Textures/'+n))
        edit.update_material_instance(mi);save(mi)
    for name,spec in B['meshes'].items():
        options=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():options.set_editor_property(k,v)
        for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,
                        force_front_x_axis=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,
                        normal_generation_method=u.FBXNormalGenerationMethod.MIKK_T_SPACE).items():options.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask();t.filename=str(P/spec['fbx']);t.destination_path=F+'/Meshes';t.destination_name=name;t.automated=True;t.options=options;t.factory=u.FbxFactory()
        tools.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
        mesh=u.load_asset(F+'/Meshes/'+name);mesh.set_editor_property('allow_cpu_access',True)
        for s in spec['slots']:mesh.set_material(s['index'],u.load_asset((s['instance'] if s['instance'].startswith('/Game/') else F+'/Materials/'+s['instance'])))
        save(mesh)

def buffer(mesh, candidate=False):
    rows=[];counts=[];verts=[];zero=[]
    for i in range(mesh.get_num_sections(0)):
        vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
        counts.append(len(ix)//3);verts.append(len(vs))
        for j in ix:rows.append((i,*[round(float(z),3) for z in (vs[j].x,vs[j].y,vs[j].z)],*[round(float(z),4) for z in (ns[j].x,ns[j].y,ns[j].z)]))
        assert all(math.isfinite(float(z)) for t in ts for z in (t.tangent_x.x,t.tangent_x.y,t.tangent_x.z))
        weak=sum(t.tangent_x.length_squared()<=.5 for t in ts);zero.append(weak)
        # Original placeholder UVs need not have usable tangents. Only the new
        # normal-mapped private slots require them; unchanged screen slots are reported.
        if candidate and mesh.get_material(i).get_path_name().startswith(F+'/Materials/'):
            assert weak==0,(mesh.get_name(),i,'invalid tangent on new normal-mapped surface')
    return rows,counts,verts,zero
rows={}
rollback=json.loads((L/'Automation/Evidence/Vessel472/rollback-normalized.json').read_bytes())['targetedReplacement']
for item in rollback:
    name=item['mesh'];mesh=u.load_asset(F+'/Meshes/'+name)
    base=u.load_asset('/Game/'+item['nativeTarget'].removeprefix('Content/').removesuffix('.uasset'))
    old,oc,ov,oz=buffer(base);new,nc,nv,nz=buffer(mesh,True)
    assert Counter(old)==Counter(new),(name,'positions/normals/corner counts differ')
    assert oc==nc and editor.get_num_uv_channels(mesh,0)==2
    slots=[str(s.material_slot_name) for s in mesh.static_materials]
    assert slots==item['expectAfterImport']['slots']
    for s in B['meshes'][name]['slots']:assert mesh.get_material(s['index']).get_path_name().split('.')[0]==(s['instance'] if s['instance'].startswith('/Game/') else F+'/Materials/'+s['instance'])
    build=editor.get_lod_build_settings(mesh,0)
    assert not build.recompute_normals and build.recompute_tangents and build.use_mikk_t_space
    agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    collision={k:len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems')};assert not any(collision.values())
    rows[name]=dict(triangles=sum(nc),sectionTriangles=nc,oldRenderVertices=ov,newRenderVertices=nv,slots=slots,uvChannels=2,
                    importedNormals=True,recomputedMikkTangents=True,collision=collision,baselineWeakTangents=oz,newWeakTangents=nz)
textures={}
for name,spec in B['textures'].items():
    t=u.load_asset(F+'/Textures/'+name)
    assert t.srgb==spec['sRGB'] and not t.flip_green_channel
    textures[name]=dict(srgb=t.srgb,compression=str(t.compression_settings),flipGreen=t.flip_green_channel)
for name in B['instances']:
    mi=u.load_asset(F+'/Materials/'+name);assert mi.parent.get_path_name().split('.')[0]==F+'/Materials/M_C03_Interior'
    for p in ('RoughnessScale','MetallicScale','NormalStrength'):assert edit.get_material_instance_scalar_parameter_value(mi,p)==1
    for p,n in B['instances'][name]['textures'].items():assert edit.get_material_instance_texture_parameter_value(mi,p).get_name()==n
(E/(phase+'.json')).write_text(json.dumps(dict(passed=True,phase=phase,meshes=rows,textures=textures,installed=False,gpuVerified=False),indent=2),'utf8')
