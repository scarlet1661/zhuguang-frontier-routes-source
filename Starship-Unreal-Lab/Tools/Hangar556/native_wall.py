"""Native candidate inspection; no map load, no GPU, no gameplay data."""
import hashlib,json,math,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF556_LAB']);H=L/'Automation/Work/Release382Assets';E=L/'Automation/Evidence/Hangar556'
phase=os.environ['WF556_PHASE'];creating=phase=='create';floor=os.environ.get('WF556_FLOOR')=='1'
r=json.loads((E/('floor-review.json' if floor else 'wall-review.json')).read_bytes())
baseline={p['id']:p for p in json.loads((E/'native-baseline-r2/baseline.json').read_bytes())['parts']}
assert phase in ('create','reload') and Path(u.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
lib=u.EditorAssetLibrary;edit=u.MaterialEditingLibrary;tools=u.AssetToolsHelpers.get_asset_tools();sub=u.get_default_object(u.StaticMeshEditorSubsystem)
F='/Game/Wayfarer/Hangar556';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(a):assert lib.save_loaded_asset(a,False)
def load(p):
    a=u.load_asset(p);assert a,p;return a
textures={};settings={'BaseColor':u.TextureCompressionSettings.TC_DEFAULT,'Normal':u.TextureCompressionSettings.TC_NORMALMAP,'ORM':u.TextureCompressionSettings.TC_MASKS}
for item in r['textures']:
    p=Path(item['path']);assert sha(p)==item['sha256'];path=F+'/Textures/'+item['name'];param=item['param']
    if creating and not lib.does_asset_exist(path):
        t=u.AssetImportTask();t.filename=str(p);t.destination_path=F+'/Textures';t.destination_name=item['name'];t.automated=True
        tools.import_asset_tasks([t]);a=load(path)
        for k,v in dict(srgb=param=='BaseColor',compression_no_alpha=True,compression_settings=settings[param],flip_green_channel=False).items():a.set_editor_property(k,v)
        save(a)
    a=load(path);assert a.srgb==(param=='BaseColor') and a.compression_settings==settings[param] and not a.flip_green_channel
    textures[param]=a
if floor:textures['Normal']=load('/Engine/EngineMaterials/FlatNormal')
parent=load(r['parent']);mpath=F+'/Materials/'+r['material']
if creating and not lib.does_asset_exist(mpath):
    mi=tools.create_asset(r['material'],F+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew());edit.set_material_instance_parent(mi,parent)
    for param,tex in textures.items():edit.set_material_instance_texture_parameter_value(mi,param,tex)
    edit.set_material_instance_vector_parameter_value(mi,'Tint',u.LinearColor(1,1,1,1))
    for param in ('RoughnessScale','MetallicScale'):edit.set_material_instance_scalar_parameter_value(mi,param,1)
    edit.update_material_instance(mi);save(mi)
mi=load(mpath);assert mi.parent==parent
for param,tex in textures.items():assert edit.get_material_instance_texture_parameter_value(mi,param)==tex
rows=[]
for item in r['parts']:
    path=item['candidate'];source=Path(item['source']);assert sha(source)==item['sourceSHA'];old=baseline[item['id']]
    if creating and not lib.does_asset_exist(path):
        opt=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
        for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():opt.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask();t.filename=str(source);t.destination_path=F+'/Meshes';t.destination_name=path.rsplit('/',1)[1];t.automated=True;t.options=opt;t.factory=u.FbxFactory()
        tools.import_asset_tasks([t]);mesh=load(path);mesh.set_editor_property('allow_cpu_access',True);mesh.set_material(0,mi);save(mesh)
    mesh=load(path);slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    assert slots==old['slots']==item['slots'] and mesh.get_material(0)==mi
    assert mesh.get_num_sections(0)==1 and mesh.get_num_lods()==1 and sub.get_num_uv_channels(mesh,0)==2
    vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
    assert len(ix)//3==item['triangles']
    positions=[[v.x,v.y,v.z] for v in vs];lo=old['boundsLocalCm']['min'];hi=old['boundsLocalCm']['max']
    assert all(math.isfinite(x) and lo[a]-0.001<=x<=hi[a]+0.001 for v in positions for a,x in enumerate(v)),(item['id'],'native bounds')
    bounds=mesh.get_bounding_box();bmin=[bounds.min.x,bounds.min.y,bounds.min.z];bmax=[bounds.max.x,bounds.max.y,bounds.max.z]
    err=max(abs(a-b) for a,b in zip(lo+hi,bmin+bmax));assert err<=0.001,(item['id'],'native silhouette bounds',err)
    assert all(math.isfinite(x) for v in ns for x in (v.x,v.y,v.z)) and all(math.isfinite(x) for v in uv for x in (v.x,v.y))
    assert all(.99<=math.sqrt(v.x*v.x+v.y*v.y+v.z*v.z)<=1.01 for v in ns),(item['id'],'non-unit normals')
    agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
    build=sub.get_lod_build_settings(mesh,0);assert not build.recompute_normals and not build.recompute_tangents
    rows.append(dict(id=item['id'],asset=path,triangles=len(ix)//3,slots=slots,material=mi.get_path_name(),boundsErrorCm=err,uvChannels=2,noSimpleCollision=True,normalsImported=True))
(E/('native-floor' if floor else 'native-wall-r2')/(phase+'.json')).write_bytes((json.dumps(dict(passed=True,phase=phase,parts=rows,installed=False,gpuVerified=False),indent=2)+'\n').encode())
