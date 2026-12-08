from pathlib import Path
exec((Path(__file__).parents[1]/'Review496/assets.py').read_text('utf8').split('binding=read(')[0])
P=W/'candidate-equipment-material-p0';b=read(P/'data/bindings.json');rows={}
for name,row in b['pieces'].items():
    slots={r['slot']:'/Game/Industrial495/Materials/'+r['material'] for r in row['slots']}
    mesh=import_mesh(P/row['lods']['0']['fbx'],'/Game/Industrial495/Props',name,slots,lods=[P/row['lods'][str(i)]['fbx'] for i in (1,2)])
    old=load(row['replacesInIndustrialPortOnly']);checks=[]
    assert sub.get_lod_count(mesh)==sub.get_lod_count(old)==3
    assert mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag')==old.get_editor_property('body_setup').get_editor_property('collision_trace_flag')
    for i in range(3):
        g=geometry(mesh,i);o=geometry(old,i)
        assert g[0]==o[0] and g[2]==o[2],(name,i,'native geometry/normals/section changed')
        assert sub.get_num_uv_channels(mesh,i)==sub.get_num_uv_channels(old,i)==2
        materials=[sub.get_lod_material_slot(mesh,i,s) for s in range(mesh.get_num_sections(i))]
        expected=[sub.get_lod_material_slot(old,i,s) for s in range(old.get_num_sections(i))]
        assert materials==expected,(name,i,materials,expected)
        checks.append(dict(lod=i,triangles=g[0],materialSlots=materials,geometryNormalsUnchanged=True,uvChannels=2))
    rows[name]=dict(lods=checks,noCollisionChange=True)
(E/(phase+'.json')).write_bytes(json.dumps(dict(passed=True,meshes=rows,installed=False,gpuVerified=False)).encode())
