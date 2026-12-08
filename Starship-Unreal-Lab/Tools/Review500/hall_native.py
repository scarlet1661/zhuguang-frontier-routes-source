from pathlib import Path
exec((Path(__file__).parents[1]/'Review496/assets.py').read_text('utf8').split('binding=read(')[0])
P=W/'candidate-hall-material-p0';b=read(P/'data/bindings.json');F='/Game/Industrial495'
for name,row in b['textures'].items():
    path=F+'/Textures/'+name;compression=u.TextureCompressionSettings.TC_MASKS if name.endswith('_ORM') else u.TextureCompressionSettings.TC_DEFAULT
    if phase=='create' and not lib.does_asset_exist(path):
        task=u.AssetImportTask();task.filename=str(P/row['file']);task.destination_path=F+'/Textures';task.destination_name=name;task.automated=True
        tools.import_asset_tasks([task]);tex=load(path)
        for k,v in dict(srgb=row['sRGB'],compression_settings=compression,compression_no_alpha=True,never_stream=False).items():tex.set_editor_property(k,v)
        save(tex)
    tex=load(path);assert tex.srgb==row['sRGB'] and tex.compression_settings==compression
for name,row in b['instances'].items():
    if not row['new']:continue
    path=F+'/Materials/'+name;parent=load(row['parent'])
    tx={k:(v if v.startswith('/') else F+'/Textures/'+v) for k,v in row['textures'].items()}
    if phase=='create' and not lib.does_asset_exist(path):
        mi=tools.create_asset(name,F+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew());edit.set_material_instance_parent(mi,parent)
        for k,v in tx.items():edit.set_material_instance_texture_parameter_value(mi,k,load(v))
        edit.set_material_instance_vector_parameter_value(mi,'Tint',u.LinearColor(*row['Tint'],1))
        for k in ('RoughnessScale','MetallicScale','NormalStrength'):edit.set_material_instance_scalar_parameter_value(mi,k,float(row[k]))
        save(mi)
    mi=load(path);assert mi.parent==parent
    for k,v in tx.items():assert edit.get_material_instance_texture_parameter_value(mi,k)==load(v)
    tint=edit.get_material_instance_vector_parameter_value(mi,'Tint');assert max(abs(a-c) for a,c in zip((tint.r,tint.g,tint.b),row['Tint']))<1e-6
    for k in ('RoughnessScale','MetallicScale','NormalStrength'):assert abs(edit.get_material_instance_scalar_parameter_value(mi,k)-row[k])<1e-6
rows={}
for name,row in b['pieces'].items():
    slots={r['slot']:F+'/Materials/'+r['material'] for r in row['slots']}
    mesh=import_mesh(P/row['fbx'],F+'/Interior',name,slots);old=load(row['replacesInIndustrialPortOnly']);g=geometry(mesh);o=geometry(old)
    assert g[0]==o[0] and g[2]==o[2],(name,'geometry/normals/slots')
    assert sub.get_num_uv_channels(mesh,0)==sub.get_num_uv_channels(old,0)
    flag=old.get_editor_property('body_setup').get_editor_property('collision_trace_flag')
    if phase=='create':mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',flag);save(mesh)
    assert mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag')==flag
    rows[name]=dict(triangles=g[0],geometryNormalsSlotsUnchanged=True,collisionSourceUnchanged=True)
(E/(phase+'.json')).write_bytes(json.dumps(dict(passed=True,meshes=rows,privateTextures=2,privateInstances=2,installed=False,gpuVerified=False)).encode())
