"""Import/reopen one corrected private hull mesh; baseline and shared materials read-only."""
import hashlib, json, os
from pathlib import Path
import unreal as u

L=Path(os.environ['WF577_LAB']);H=L/'Automation/Work/Release382Assets'
E=L/'Automation/Evidence/Surface577/large-panels';out=E/'native-r2'
phase=os.environ['WF577_PHASE'];creating=phase=='create'
assert phase in ('create','reload') and Path(u.Paths.project_dir()).resolve()==H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
review=read(E/'cpu-corrected.json');assert review['passed']
source=Path(review['candidate']['path']);assert sha(source)==review['candidate']['sha256']
path='/Game/Wayfarer/Inspection577/K01LargePanels/Meshes/part_02484'
lib=u.EditorAssetLibrary;sub=u.get_default_object(u.StaticMeshEditorSubsystem)
old=u.load_asset('/Game/Exterior417/Meshes/batch_013_part_02484');assert isinstance(old,u.StaticMesh)
if creating:
    assert not lib.does_asset_exist(path)
    opt=u.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
    for k,v in dict(combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=False,import_uniform_scale=1.0,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():opt.static_mesh_import_data.set_editor_property(k,v)
    t=u.AssetImportTask();t.filename=str(source);t.destination_path=path.rsplit('/',1)[0];t.destination_name='part_02484';t.automated=True;t.options=opt;t.factory=u.FbxFactory()
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    mesh=u.load_asset(path);assert isinstance(mesh,u.StaticMesh)
    mesh.set_editor_property('allow_cpu_access',True)
    for i in range(len(old.static_materials)):mesh.set_material(i,old.get_material(i))
    sub.remove_collisions(mesh)
    mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',old.get_editor_property('body_setup').get_editor_property('collision_trace_flag'))
    oldbuild=sub.get_lod_build_settings(old,0);build=sub.get_lod_build_settings(mesh,0)
    build.use_full_precision_u_vs=oldbuild.use_full_precision_u_vs
    sub.set_lod_build_settings(mesh,0,build)
    assert lib.save_loaded_asset(mesh,False)
mesh=u.load_asset(path)
def extract(m):
    slots=[str(s.get_editor_property('imported_material_slot_name')) for s in m.static_materials]
    sections=[]
    for i in range(m.get_num_sections(0)):
        vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(m,0,i)
        sections.append(dict(slot=i,positions=[[v.x,v.y,v.z] for v in vs],indices=list(ix),
            normals=[[v.x,v.y,v.z] for v in ns],uv0=[[v.x,v.y] for v in uv],
            tangent=[[v.tangent_x.x,v.tangent_x.y,v.tangent_x.z] for v in ts]))
    body=m.get_editor_property('body_setup');agg=body.get_editor_property('agg_geom')
    collision={k:len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems')}
    return dict(asset=m.get_path_name(),slots=slots,materials=[m.get_material(i).get_path_name() for i in range(len(slots))],
        triangles=sum(len(s['indices'])//3 for s in sections),sections=sections,uvChannels=sub.get_num_uv_channels(m,0),
        collision=collision,trace=str(body.get_editor_property('collision_trace_flag')))
a,b=extract(old),extract(mesh)
assert a['triangles']==6979 and b['triangles']==7443
assert a['slots']==b['slots']==review['slots'] and a['materials']==b['materials']
assert a['uvChannels']==b['uvChannels']==2 and a['trace']==b['trace']
assert a['collision']==b['collision'] and not any(b['collision'].values())
build=sub.get_lod_build_settings(mesh,0)
assert not build.recompute_normals and build.recompute_tangents and mesh.get_num_lods()==1
result=dict(passed=True,phase=phase,baseline=a,candidate=b,normalsImported=True,tangentsComputed=True,
    fullPrecisionUV=bool(build.use_full_precision_u_vs),installed=False,gpuVerified=False)
(out/(phase+'.json')).write_bytes((json.dumps(result,indent=2)+'\n').encode())
