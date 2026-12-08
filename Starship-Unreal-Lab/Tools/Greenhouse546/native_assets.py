import json,os,math
from pathlib import Path
import unreal as u
L=Path(os.environ['WF546_LAB']);E=L/'Automation/Evidence/Greenhouse546';H=L/'Automation/Work/Release382Assets'
phase=os.environ['WF546_PHASE'];create=phase=='create';data=json.loads((E/'inputs.json').read_bytes())
assert phase in ('create','reload') and Path(u.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
lib=u.EditorAssetLibrary;sub=u.get_default_object(u.StaticMeshEditorSubsystem);tools=u.AssetToolsHelpers.get_asset_tools()
mat=u.load_asset(data['material']['slot0']);assert mat
reference=u.load_asset('/Game/Wayfarer/Runtime/World/Meshes/batch_021_text_wpart_02322');assert reference
rv,ri,rn,ru,rt=u.ProceduralMeshLibrary.get_section_from_static_mesh(reference,0,0)
def winding_dots(v,ix,normals):
    result=[]
    for j in range(0,len(ix),3):
        ia,ib,ic=ix[j:j+3];cross=(v[ib]-v[ia]).cross(v[ic]-v[ia])
        length=cross.length()
        if length>1e-9:result.append(float(cross.dot(normals[ia]))/length)
    return result
reference_dots=winding_dots(rv,ri,rn)
assert reference_dots and max(reference_dots)<-.99,('known installed clockwise front',min(reference_dots),max(reference_dots))
rows=[]
for part in data['parts']:
    path=part['asset']
    if create and not lib.does_asset_exist(path):
        ui=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():ui.set_editor_property(k,v)
        for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():ui.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask();t.filename=part['source'];t.destination_path=path.rsplit('/',1)[0];t.destination_name=part['name'];t.automated=True;t.options=ui;t.factory=u.FbxFactory();tools.import_asset_tasks([t])
        mesh=u.load_asset(path);assert mesh;mesh.set_editor_property('allow_cpu_access',True);mesh.set_material(0,mat);assert lib.save_loaded_asset(mesh,False)
    mesh=u.load_asset(path);assert mesh and mesh.get_num_sections(0)==1
    vertices,indices,normals,uv,tangents=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
    assert len(indices)==part['triangles']*3 and mesh.get_material(0)==mat
    assert [str(x.material_slot_name) for x in mesh.static_materials]==['label_wpart_02322']
    positions=[[float(v.x),float(v.y),float(v.z)] for v in vertices]
    lo=[min(v[a] for v in positions) for a in range(3)];hi=[max(v[a] for v in positions) for a in range(3)]
    origin=data['mapping']['assembly']['commonOriginWorldCm'];expected=[[b[a]-origin[a] for a in range(3)] for b in part['expectedWorldBoundsCm']]
    error=max(abs(v-e) for row,ref in zip((lo,hi),expected) for v,e in zip(row,ref));assert error<.02,(part['name'],lo,hi,expected)
    min_dot=min(-float(n.y) for n in normals);assert min_dot>.999
    winding=winding_dots(vertices,indices,normals)
    assert len(winding)==len(indices)//3 and max(winding)<-.999,(part['name'],min(winding),max(winding))
    agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
    settings=sub.get_lod_build_settings(mesh,0);assert not settings.recompute_normals and not settings.recompute_tangents
    rows.append(dict(state=part['state'],asset=path,triangles=len(indices)//3,slots=['label_wpart_02322'],material=mat.get_path_name(),boundsMinCm=lo,boundsMaxCm=hi,boundsErrorCm=error,normalDotFront=min_dot,windingDotNormalRange=[min(winding),max(winding)],uvChannels=sub.get_num_uv_channels(mesh,0),noSimpleCollision=True))
(E/'native'/f'{phase}.json').write_bytes((json.dumps(dict(passed=True,phase=phase,parts=rows,referenceWindingDotNormalRange=[min(reference_dots),max(reference_dots)],installed=False,gpuVerified=False),indent=2)+'\n').encode())
