"""Private P22 mesh + BC/ORM + MI. No changes to existing materials or meshes."""
import hashlib,json,math,os
from collections import Counter
from pathlib import Path
import unreal as u
L=Path(os.environ['WF517_LAB']);E=Path(os.environ['WF517_OUT']);phase=os.environ['WF517_PHASE']
H=L/'Automation/Work/Release382Assets'
assert Path(u.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p22-cockpit-surfaces'
F='/Game/Wayfarer/Inspection517/C03Cockpit';OLD='/Game/Wayfarer/Inspection511/C03Cockpit/Meshes/SM_C03_Interior'
lib=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();edit=u.MaterialEditingLibrary
sub=u.get_default_object(u.StaticMeshEditorSubsystem)
old=u.load_asset(OLD);assert old
prior=old.get_material(0);assert prior.get_name()=='MI_C03_Interior_mat_0028'
normal=edit.get_material_instance_texture_parameter_value(prior,'Normal');assert normal
textures={}
for param,suffix in [('BaseColor','BC'),('ORM','ORM')]:
    name='T_C03_Cockpit517_'+suffix;path=F+'/Textures/'+name
    if phase=='create':
        assert not lib.does_asset_exist(path)
        t=u.AssetImportTask();t.filename=str(P/'textures'/('T_C03_Interior_'+suffix+'.png'))
        t.destination_path=F+'/Textures';t.destination_name=name;t.automated=True
        tools.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
        tex=u.load_asset(path);assert tex
        for k,v in dict(srgb=param=='BaseColor',compression_settings=u.TextureCompressionSettings.TC_DEFAULT if param=='BaseColor' else u.TextureCompressionSettings.TC_MASKS,
            compression_no_alpha=True,never_stream=False,virtual_texture_streaming=False,lod_bias=0).items():tex.set_editor_property(k,v)
        assert lib.save_loaded_asset(tex,False)
    tex=u.load_asset(path);assert tex
    assert tex.srgb==(param=='BaseColor') and tex.compression_no_alpha
    assert tex.compression_settings==(u.TextureCompressionSettings.TC_DEFAULT if param=='BaseColor' else u.TextureCompressionSettings.TC_MASKS)
    textures[param]=tex
mp=F+'/Materials/MI_C03_Cockpit517_mat_0028'
if phase=='create':
    assert not lib.does_asset_exist(mp)
    mi=lib.duplicate_asset(prior.get_path_name().split('.')[0],mp);assert mi
    for param,tex in textures.items():edit.set_material_instance_texture_parameter_value(mi,param,tex)
    edit.update_material_instance(mi);assert lib.save_loaded_asset(mi,False)
mi=u.load_asset(mp);assert mi and mi.parent==prior.parent
assert edit.get_material_instance_texture_parameter_value(mi,'Normal')==normal
assert all(edit.get_material_instance_texture_parameter_value(mi,p)==t for p,t in textures.items())
path=F+'/Meshes/SM_C03_Interior'
if phase=='create':
    assert not lib.does_asset_exist(path)
    opt=u.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
    for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,normal_generation_method=u.FBXNormalGenerationMethod.MIKK_T_SPACE).items():opt.static_mesh_import_data.set_editor_property(k,v)
    t=u.AssetImportTask();t.filename=str(P/'fbx/SM_C03_Interior.fbx');t.destination_path=F+'/Meshes';t.destination_name='SM_C03_Interior';t.automated=True;t.options=opt;t.factory=u.FbxFactory()
    tools.import_asset_tasks([t]);mesh=u.load_asset(path);assert mesh
    mesh.set_editor_property('allow_cpu_access',True)
    for i in range(len(old.static_materials)):mesh.set_material(i,mi if i==0 else old.get_material(i))
    assert lib.save_loaded_asset(mesh,False)
mesh=u.load_asset(path);assert mesh
slots=[str(x.material_slot_name) for x in mesh.static_materials]
assert slots==[str(x.material_slot_name) for x in old.static_materials]==['mat_0028','mat_0004','mat_0003','mat_0000']
assert all(mesh.get_material(i)==(mi if i==0 else old.get_material(i)) for i in range(4))
assert sub.get_num_uv_channels(mesh,0)==2 and mesh.get_num_lods()==1
def geometry(m):
    counts=[];triangles=Counter();normals=Counter()
    for section in range(m.get_num_sections(0)):
        vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(m,0,section)
        counts.append(len(ix)//3)
        assert all(math.isfinite(a) for n in ns for a in (n.x,n.y,n.z))
        point=lambda v:tuple(round(float(a),4) for a in (v.x,v.y,v.z))
        for j in range(0,len(ix),3):
            corners=tuple(point(vs[ix[j+k]]) for k in range(3))
            triangles[(section,corners)]+=1
            normals[(section,corners,tuple(point(ns[ix[j+k]]) for k in range(3)))]+=1
    return counts,triangles,normals
counts,triangles,normals=geometry(mesh);old_counts,old_triangles,old_normals=geometry(old)
assert counts==old_counts and sum(counts)==5430 and counts[2]==36
assert triangles==old_triangles and normals==old_normals
agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
(E/(phase+'.json')).write_bytes(json.dumps(dict(passed=True,triangles=sum(counts),sectionTriangles=counts,
    slots=slots,materials=[mesh.get_material(i).get_path_name() for i in range(4)],
    nativeGeometryAndNormalsEqual=True,uvChannels=2,noCollision=True,normalReused=True,privateInstances=1,
    installed=False,gpuVerified=False),indent=2).encode())

