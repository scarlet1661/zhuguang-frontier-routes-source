"""MAIN495 isolated native import/reopen. NullRHI, no production asset mutation."""
import json, os, math
from pathlib import Path
import unreal as u
L=Path(os.environ['WF496_LAB']);E=Path(os.environ['WF496_OUT']);phase=os.environ['WF496_PHASE']
H=L/'Automation/Work/Release382Assets';A=L.parent/'Starship-Interior/artifacts/gameplay-art';W=A/'ART-WORLD-06-industrial-port-v1'
assert Path(u.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
def read(p):return json.loads(p.read_bytes())
lib=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();edit=u.MaterialEditingLibrary;sub=u.get_default_object(u.StaticMeshEditorSubsystem)
def save(o):assert lib.save_loaded_asset(o,False)
def load(p):
    o=u.load_asset(p);assert o,p;return o
def import_mesh(f,folder,name,slots,complex_collision=False,lods=None):
    path=folder+'/'+name
    if phase=='create' and not lib.does_asset_exist(path):
        options=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():options.set_editor_property(k,v)
        for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,import_uniform_scale=1.,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():options.static_mesh_import_data.set_editor_property(k,v)
        task=u.AssetImportTask();task.filename=str(f);task.destination_path=folder;task.destination_name=name;task.options=options;task.factory=u.FbxFactory();task.automated=True
        tools.import_asset_tasks([task]);mesh=load(path)
        actual=[str(x.material_slot_name) for x in mesh.static_materials]
        assert actual==list(slots),(name,actual,list(slots))
        for i,(slot,material) in enumerate(slots.items()):mesh.set_material(i,load(material))
        mesh.set_editor_property('allow_cpu_access',True);sub.remove_collisions(mesh)
        mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE if complex_collision else u.CollisionTraceFlag.CTF_USE_DEFAULT)
        if lods:
            for index,src in enumerate(lods,1):assert sub.import_lod(mesh,index,str(src))==index
        save(mesh)
    mesh=load(path)
    assert [str(x.material_slot_name) for x in mesh.static_materials]==list(slots)
    assert [mesh.get_material(i).get_path_name().split('.')[0] for i in range(len(slots))]==list(slots.values())
    agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
    if complex_collision:assert mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    return mesh
def geometry(mesh,lod=0):
    points=[];corners=[];count=0
    for section in range(mesh.get_num_sections(lod)):
        vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,lod,section)
        count+=len(ix)//3;points.extend((v.x,v.y,v.z) for v in vs)
        assert all(math.isfinite(x) for v in ns for x in (v.x,v.y,v.z))
        corners.extend(tuple(round(x,3) for x in (vs[i].x,vs[i].y,vs[i].z,ns[i].x,ns[i].y,ns[i].z))+(section,) for i in ix)
    return count,points,sorted(corners)
binding=read(W/'candidate-exterior-p0/data/bindings.json');F='/Game/Industrial495';rows={}
for name,row in binding['textures'].items():
    path=F+'/Textures/'+name
    compression=u.TextureCompressionSettings.TC_NORMALMAP if name.endswith('_N') else u.TextureCompressionSettings.TC_MASKS if name.endswith('_ORM') else u.TextureCompressionSettings.TC_DEFAULT
    if phase=='create' and not lib.does_asset_exist(path):
        task=u.AssetImportTask();task.filename=str(W/'candidate-exterior-p0'/row['file']);task.destination_path=F+'/Textures';task.destination_name=name;task.automated=True
        tools.import_asset_tasks([task]);tex=load(path)
        for k,v in dict(srgb=row['sRGB'],compression_settings=compression,compression_no_alpha=True,never_stream=False,flip_green_channel=False).items():tex.set_editor_property(k,v)
        save(tex)
    tex=load(path);assert tex.srgb==row['sRGB'] and tex.compression_settings==compression and not tex.flip_green_channel
for name,row in binding['instances'].items():
    path=F+'/Materials/'+name;parent=load(row['parent'])
    if phase=='create' and not lib.does_asset_exist(path):
        mi=tools.create_asset(name,F+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew());edit.set_material_instance_parent(mi,parent)
        # UE5.8 MaterialEditingLibrary.cpp setters return false unconditionally.
        # Verify actual values immediately and after process restart instead.
        for param,texture in row['textures'].items():edit.set_material_instance_texture_parameter_value(mi,param,load(F+'/Textures/'+texture))
        edit.set_material_instance_vector_parameter_value(mi,'Tint',u.LinearColor(1,1,1,1))
        for param in ('RoughnessScale','MetallicScale','NormalStrength'):edit.set_material_instance_scalar_parameter_value(mi,param,float(row[param]))
        save(mi)
    mi=load(path);assert mi.parent==parent
    for param,texture in row['textures'].items():assert edit.get_material_instance_texture_parameter_value(mi,param)==load(F+'/Textures/'+texture),(name,param)
    for param in ('RoughnessScale','MetallicScale','NormalStrength'):assert abs(edit.get_material_instance_scalar_parameter_value(mi,param)-float(row[param]))<1e-6,(name,param)
    tint=edit.get_material_instance_vector_parameter_value(mi,'Tint');assert (tint.r,tint.g,tint.b,tint.a)==(1,1,1,1)
for name,row in binding['meshes'].items():
    slots={x['slot']:x['material'] if x['material'].startswith('/Game/') else F+'/Materials/'+x['material'] for x in row['slots']}
    mesh=import_mesh(W/'candidate-exterior-p0'/row['fbx'],F+'/Placed',name,slots,True)
    original=load(row['replacesInIndustrialPortOnly'])
    g=geometry(mesh);old=geometry(original)
    assert g[0]==old[0] and g[2]==old[2],(name,'native geometry/normal or section changed')
    assert sub.get_num_uv_channels(mesh,0)==sub.get_num_uv_channels(original,0)
    rows[name]=dict(triangles=g[0],geometryNormalsSlotsUnchanged=True,complexAsSimple=True,uvChannels=sub.get_num_uv_channels(mesh,0))
props=read(W/'props-p0/data/props.json')
for name,row in props['props'].items():
    slots={x['slot']:x['material'] for x in props['slots']}
    mesh=import_mesh(W/'props-p0'/row['lods']['0']['file'],F+'/Props',name,slots,lods=[W/'props-p0'/row['lods'][str(i)]['file'] for i in (1,2)])
    checks=[]
    for i in range(3):
        tri,points,_=geometry(mesh,i);assert tri==row['lods'][str(i)]['triangles'] and sub.get_num_uv_channels(mesh,i)==2
        # WORLD assets are rotated +90 degrees at placement: native (-Y, X, Z) -> author UE.
        placed=[(-p[1],p[0],p[2]) for p in points]
        bounds=[[min(p[j] for p in placed) for j in range(3)],[max(p[j] for p in placed) for j in range(3)]]
        assert max(abs(bounds[a][j]-row['lods'][str(i)]['boundsUeCm'][a][j]) for a in range(2) for j in range(3))<.03,(name,i,bounds)
        if i==0:
            for w in row['witness']:assert min(sum((p[j]-w['ue'][j])**2 for j in range(3))**.5 for p in placed)<.03,(name,w)
        checks.append(dict(lod=i,triangles=tri,placedBoundsCm=bounds))
    rows[name]=dict(lods=checks,witnessesPassed=True,noSimpleCollision=True)
cpu=read(E.parent/'cpu-deliveries.json')
proposal=read(W/'interior-proposal-p0/data/proposal.json')
for f in sorted((W/'interior-proposal-p0/fbx').glob('*.fbx')):
    # FBX drops unreferenced slots. Bind by the source's actually used names.
    used=sorted({part['slot'] for part in proposal['newPieces'][f.stem]['parts']})
    slots={proposal['slots'][i]:'/Game/Station434/Materials/'+proposal['slots'][i] for i in used}
    mesh=import_mesh(f,F+'/Interior',f.stem,slots);tri,_,_=geometry(mesh)
    assert tri==next(x['triangles'] for x in cpu['meshes'] if Path(x['file'])==f)
    rows[f.stem]=dict(triangles=tri,noSimpleCollision=True,notPlaced=True)
slots={s:'/Game/Wayfarer/Materials/Instances/MI_'+s for s in ('mat_0028','mat_0000','mat_0003')}
mesh=import_mesh(A/'ART-MODULE-02-jump-core-v1/candidate-preview-p0/fbx/SM_JumpCore.fbx','/Game/Wayfarer/Runtime/Manufacturing','SM_JumpCore',slots)
tri,points,_=geometry(mesh);assert tri==1932 and sub.get_num_uv_channels(mesh,0)==2
bounds=[[min(p[j] for p in points) for j in range(3)],[max(p[j] for p in points) for j in range(3)]]
assert max(abs(bounds[a][j]-[[-79.25,-49,-47],[79.25,49,47]][a][j]) for a in range(2) for j in range(3))<.01
rows['SM_JumpCore']=dict(triangles=tri,boundsCm=bounds,slots=list(slots),noSimpleCollision=True)
(E/(phase+'.json')).write_bytes(json.dumps(dict(passed=True,phase=phase,meshes=rows,textures=3,privateInstances=2,installed=False,gpuVerified=False),indent=2).encode())
