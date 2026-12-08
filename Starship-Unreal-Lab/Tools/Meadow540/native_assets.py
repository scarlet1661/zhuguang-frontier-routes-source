"""Import five isolated meshes and shared texture pair; reopen actual assets."""
import hashlib,json,math,os
from collections import Counter
from pathlib import Path
import unreal as u
L=Path(os.environ['WF540_LAB']);E=L/'Automation/Evidence/Meadow540';H=L/'Automation/Work/Release382Assets'
phase=os.environ['WF540_PHASE'];creating=phase=='create';r=json.loads((E/'inputs.json').read_bytes())
assert phase in ('create','reload') and Path(u.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
lib=u.EditorAssetLibrary;edit=u.MaterialEditingLibrary;tools=u.AssetToolsHelpers.get_asset_tools();sub=u.get_default_object(u.StaticMeshEditorSubsystem)
F='/Game/Wayfarer/Meadow540';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(a):assert lib.save_loaded_asset(a,False)
def load(p):
    a=u.load_asset(p);assert a,p;return a
def buffer(m):
    out=[];counts=[]
    for s in range(m.get_num_sections(0)):
        vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(m,0,s);counts.append(len(ix)//3)
        for i in ix:out.append(dict(slot=s,p=[float(v) for v in (vs[i].x,vs[i].y,vs[i].z)],n=[float(v) for v in (ns[i].x,ns[i].y,ns[i].z)],uv=[float(uv[i].x),float(uv[i].y)]))
    return out,counts
textures={}
for item in r['textures']:
    p=Path(item['path']);assert sha(p)==item['sha256'];path=F+'/Textures/'+item['name'];param=item['param']
    if creating:
        assert not lib.does_asset_exist(path)
        t=u.AssetImportTask();t.filename=str(p);t.destination_path=F+'/Textures';t.destination_name=item['name'];t.automated=True
        tools.import_asset_tasks([t]);a=load(path)
        for k,v in dict(srgb=param=='BaseColor',compression_no_alpha=True,compression_settings=u.TextureCompressionSettings.TC_DEFAULT if param=='BaseColor' else u.TextureCompressionSettings.TC_MASKS).items():a.set_editor_property(k,v)
        save(a)
    a=load(path);assert a.srgb==(param=='BaseColor') and a.compression_no_alpha
    assert a.compression_settings==(u.TextureCompressionSettings.TC_DEFAULT if param=='BaseColor' else u.TextureCompressionSettings.TC_MASKS)
    textures[param]=a
materials={};parent=load(r['parent']);normal=load('/Engine/EngineMaterials/FlatNormal')
for name in sorted(set(x['material'] for x in r['parts'])):
    path=F+'/Materials/'+name
    if creating:
        assert not lib.does_asset_exist(path)
        mi=tools.create_asset(name,F+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew());edit.set_material_instance_parent(mi,parent)
        for param,tex in dict(textures,Normal=normal).items():edit.set_material_instance_texture_parameter_value(mi,param,tex)
        edit.set_material_instance_vector_parameter_value(mi,'Tint',u.LinearColor(1,1,1,1))
        for param in ('RoughnessScale','MetallicScale'):edit.set_material_instance_scalar_parameter_value(mi,param,1)
        edit.update_material_instance(mi);save(mi)
    mi=load(path);assert mi.parent==parent
    for param,tex in dict(textures,Normal=normal).items():assert edit.get_material_instance_texture_parameter_value(mi,param)==tex
    materials[name]=mi
rows=[]
for item in r['parts']:
    path=item['candidate'];source=Path(item['extracted']);assert sha(source)==item['extractedSHA'];old=load(item['baseline'])
    if creating:
        assert not lib.does_asset_exist(path)
        opt=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
        for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():opt.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask();t.filename=str(source);t.destination_path=F+'/Meshes';t.destination_name=path.rsplit('/',1)[1];t.automated=True;t.options=opt;t.factory=u.FbxFactory()
        tools.import_asset_tasks([t]);mesh=load(path);mesh.set_editor_property('allow_cpu_access',True);mesh.set_material(0,materials[item['material']]);save(mesh)
    mesh=load(path);a,ac=buffer(mesh);b,bc=buffer(old)
    assert ac==bc==[item['triangles']],(item['id'],ac,bc)
    pos=lambda x:(x['slot'],*(round(v,2) for v in x['p']))
    assert Counter(map(pos,a))==Counter(map(pos,b)),('native position/winding corner mismatch',item['id'])
    assert [str(s.material_slot_name) for s in mesh.static_materials]==[str(s.material_slot_name) for s in old.static_materials]
    assert len(mesh.static_materials)==1 and mesh.get_material(0)==materials[item['material']]
    assert sub.get_num_uv_channels(mesh,0)==2 and mesh.get_num_lods()==old.get_num_lods()==1
    assert all(math.isfinite(v) for x in a for k in ('p','n','uv') for v in x[k])
    normals=lambda x:(pos(x),*(round(v,2) for v in x['n']))
    assert Counter(map(normals,a))==Counter(map(normals,b)),('normals changed',item['id'])
    assert Counter((pos(x),*(round(v,4) for v in x['uv'])) for x in a)!=Counter((pos(x),*(round(v,4) for v in x['uv'])) for x in b),'New UV0 did not reach native mesh'
    agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
    settings=sub.get_lod_build_settings(mesh,0);assert not settings.recompute_normals and not settings.recompute_tangents
    rows.append(dict(id=item['id'],asset=path,triangles=ac[0],slots=[str(s.material_slot_name) for s in mesh.static_materials],material=mesh.get_material(0).get_path_name(),nativePositionsAndNormalsMatch=True,uvChannels=2,uv0Updated=True,noSimpleCollision=True))
(E/'native'/(phase+'.json')).write_bytes((json.dumps(dict(passed=True,phase=phase,parts=rows,privateMaterials=2,newTextures=2,installed=False,gpuVerified=False),indent=2)+'\n').encode())
