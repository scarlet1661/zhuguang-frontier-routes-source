"""Import/reopen only the reviewed north-station private assets, without GPU."""
import hashlib,json,math,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF559_LAB']);H=L/'Automation/Work/Release382Assets';E=L/'Automation/Evidence/Station559'
phase=os.environ['WF559_PHASE'];creating=phase=='create';F='/Game/Station434/Finish559';signs=os.environ.get('WF559_SIGNS')=='1'
assert phase in ('create','reload') and Path(u.Paths.project_dir()).resolve()==H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
read=lambda p:json.loads(p.read_bytes());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=read(E/('signs-review.json' if signs else 'main-review.json'));expected=read(E/('signs-native-expected.json' if signs else 'native-expected.json'));assert r['passed']
lib=u.EditorAssetLibrary;edit=u.MaterialEditingLibrary;tools=u.AssetToolsHelpers.get_asset_tools();sub=u.get_default_object(u.StaticMeshEditorSubsystem)
def save(a):assert lib.save_loaded_asset(a,False)
def load(p):
    a=u.load_asset(p);assert a,p;return a
settings={'BaseColor':u.TextureCompressionSettings.TC_DEFAULT,'Normal':u.TextureCompressionSettings.TC_NORMALMAP,'ORM':u.TextureCompressionSettings.TC_MASKS}
textures={}
for item in r['textures']:
    src=Path(item['path']);assert sha(src)==item['sha256'];path=F+'/Textures/'+item['name'];param=item['param']
    if creating and not lib.does_asset_exist(path):
        t=u.AssetImportTask();t.filename=str(src);t.destination_path=F+'/Textures';t.destination_name=item['name'];t.automated=True
        tools.import_asset_tasks([t]);a=load(path)
        for k,v in dict(srgb=param=='BaseColor',compression_no_alpha=True,compression_settings=settings[param],flip_green_channel=False).items():a.set_editor_property(k,v)
        save(a)
    a=load(path);assert a.srgb==(param=='BaseColor') and a.compression_settings==settings[param] and not a.flip_green_channel
    textures[item['name']]=a
materials={}
for name,item in r['materialInstances'].items():
    path=item['path'];parent=load(item['parent']);params={k:(load(v) if v.startswith('/Engine/') else textures[Path(v).stem]) for k,v in item['textures'].items()}
    if creating and not lib.does_asset_exist(path):
        mi=tools.create_asset(name,F,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew());edit.set_material_instance_parent(mi,parent)
        for k,v in params.items():edit.set_material_instance_texture_parameter_value(mi,k,v)
        edit.set_material_instance_vector_parameter_value(mi,'Tint',u.LinearColor(1,1,1,1))
        for k in ('RoughnessScale','MetallicScale'):edit.set_material_instance_scalar_parameter_value(mi,k,item['scalars'][k])
        edit.update_material_instance(mi);save(mi)
    mi=load(path);assert mi.parent==parent
    for k,v in params.items():assert edit.get_material_instance_texture_parameter_value(mi,k)==v
    materials[path]=mi
for path in r.get('sharedDependencies',[]):materials[path]=load(path)
rows=[]
for item in r['parts']:
    source=Path(item['source']);assert sha(source)==item['sourceSHA'];path=item['candidate']
    if creating and not lib.does_asset_exist(path):
        opt=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
        for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,import_uniform_scale=1.0,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():opt.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask();t.filename=str(source);t.destination_path=F+'/Meshes';t.destination_name=item['name'];t.automated=True;t.options=opt;t.factory=u.FbxFactory()
        tools.import_asset_tasks([t]);mesh=load(path);mesh.set_editor_property('allow_cpu_access',True)
        for i,m in enumerate(item['materials']):mesh.set_material(i,materials[m])
        sub.remove_collisions(mesh);save(mesh)
    mesh=load(path);slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    assert slots==item['slots'] and all(mesh.get_material(i)==materials[m] for i,m in enumerate(item['materials']))
    assert mesh.get_num_lods()==1 and mesh.get_num_sections(0)==len(slots) and sub.get_num_uv_channels(mesh,0)==1
    ex=expected[item['name']];by_slot={i:[] for i in range(len(slots))}
    for ti,si in enumerate(ex['slots']):by_slot[si].append(ti)
    total=0;max_position=0;max_uv=0;min_normal=1
    for section in range(len(slots)):
        vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,section)
        assert len(ix)//3==len(by_slot[section]);total+=len(ix)//3
        # Match triangle position keys; native may reorder corners or split seams.
        def key(tri):return tuple(sorted(tuple(round(x,3) for x in v) for v in tri))
        table={}
        for ti in by_slot[section]:table.setdefault(key(ex['triangles'][ti]),[]).append(ti)
        for start in range(0,len(ix),3):
            ids=ix[start:start+3];tri=[[vs[i].x,vs[i].y,vs[i].z] for i in ids];kk=key(tri)
            assert kk in table and table[kk],(item['name'],'native geometry changed',tri)
            ti=table[kk].pop();corners=list(range(3))
            for vi,p in zip(ids,tri):
                ci=min(corners,key=lambda j:sum((p[a]-ex['triangles'][ti][j][a])**2 for a in range(3)));corners.remove(ci)
                pe=max(abs(p[a]-ex['triangles'][ti][ci][a]) for a in range(3));max_position=max(max_position,pe)
                q=[uv[vi].x,uv[vi].y];ue=max(abs(q[a]-ex['uv'][ti][ci][a]) for a in range(2));max_uv=max(max_uv,ue)
                n=ns[vi];dot=sum(a*b for a,b in zip((n.x,n.y,n.z),ex['normals'][ti][ci]));min_normal=min(min_normal,dot)
                assert pe<.002 and ue<.004 and dot>.999,(item['name'],'corner mismatch',pe,ue,dot)
        assert all(not v for v in table.values())
    assert total==item['triangles']
    bb=mesh.get_bounding_box();bounds=[bb.min.x,bb.min.y,bb.min.z,bb.max.x,bb.max.y,bb.max.z]
    err=max(abs(x-y) for x,y in zip(bounds,item['nativeMin']+item['nativeMax']));assert err<.002
    agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
    build=sub.get_lod_build_settings(mesh,0);assert not build.recompute_normals and build.recompute_tangents
    assert not mesh.get_editor_property('nanite_settings').enabled
    rows.append(dict(asset=path,triangles=total,slots=slots,uvChannels=1,noSimpleCollision=True,normalsImported=True,tangentsComputed=True,
                     nativePositionErrorCm=max_position,uvError=max_uv,normalMinimumDot=min_normal,boundsErrorCm=err))
(E/('native-signs' if signs else 'native-main')/(phase+'.json')).write_bytes((json.dumps(dict(passed=True,phase=phase,parts=rows,installed=False,gpuVerified=False),indent=2)+'\n').encode())
