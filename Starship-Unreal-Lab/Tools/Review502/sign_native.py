from pathlib import Path
exec((Path(__file__).parents[1]/'Review496/assets.py').read_text('utf8').split('binding=read(')[0])
P=W/'candidate-guidance-p0';b=read(P/'data/bindings.json');F='/Game/Industrial495'
for name,row in b['texture'].items():
    path=F+'/Textures/'+name
    if phase=='create' and not lib.does_asset_exist(path):
        task=u.AssetImportTask();task.filename=str(P/row['file']);task.destination_path=F+'/Textures';task.destination_name=name;task.automated=True
        tools.import_asset_tasks([task]);tex=load(path)
        for k,v in dict(srgb=True,compression_settings=u.TextureCompressionSettings.TC_DEFAULT,compression_no_alpha=True,never_stream=False).items():tex.set_editor_property(k,v)
        save(tex)
    tex=load(path);assert tex.srgb and tex.compression_settings==u.TextureCompressionSettings.TC_DEFAULT
row=b['instances']['MI_W06I_Sign'];path=F+'/Materials/MI_W06I_Sign';parent=load(row['parent'])
tx={k:(v if v.startswith('/') else F+'/Textures/'+v) for k,v in row['textures'].items()}
white=load(tx['ORM']);white_info=dict(path=white.get_path_name(),srgb=white.srgb,compression=str(white.compression_settings))
if phase=='create' and not lib.does_asset_exist(path):
    mi=tools.create_asset('MI_W06I_Sign',F+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew());edit.set_material_instance_parent(mi,parent)
    for k,v in tx.items():edit.set_material_instance_texture_parameter_value(mi,k,load(v))
    edit.set_material_instance_vector_parameter_value(mi,'Tint',u.LinearColor(1,1,1,1))
    for k in ('RoughnessScale','MetallicScale','NormalStrength'):edit.set_material_instance_scalar_parameter_value(mi,k,float(row[k]))
    edit.update_material_instance(mi);save(mi)
mi=load(path);assert mi.parent==parent
for k,v in tx.items():assert edit.get_material_instance_texture_parameter_value(mi,k)==load(v)
for k in ('RoughnessScale','MetallicScale','NormalStrength'):assert abs(edit.get_material_instance_scalar_parameter_value(mi,k)-row[k])<1e-6
rows={}
for name,row in b['pieces'].items():
    slots={r['slot']:F+'/Materials/'+r['material'] for r in row['slots']}
    mesh=import_mesh(P/row['fbx'],F+'/Interior',name,slots);old=load(row['replacesInIndustrialPortOnly']);g=geometry(mesh);o=geometry(old)
    assert g[0]==o[0]==24 and g[2]==o[2]
    assert sub.get_num_uv_channels(mesh,0)==sub.get_num_uv_channels(old,0)
    rows[name]=dict(triangles=g[0],geometryNormalsSlotsUnchanged=True,noCollision=True)
(E/(phase+'.json')).write_bytes(json.dumps(dict(passed=True,meshes=rows,whiteTexture=white_info,installed=False,gpuVerified=False)).encode())
