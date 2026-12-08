"""Import/reopen P24 only; reuse the installed P22 material and verify converted geometry."""
import json,os,math,itertools
from pathlib import Path
import unreal as u
L=Path(os.environ['WF522_LAB']);E=Path(os.environ['WF522_OUT']);phase=os.environ['WF522_PHASE']
H=L/'Automation/Work/Release382Assets'
assert Path(u.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p24-cockpit-joints'
F='/Game/Wayfarer/Inspection522/C03Joints';path=F+'/Meshes/SM_C03_CockpitClosure'
lib=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();sub=u.get_default_object(u.StaticMeshEditorSubsystem)
old=u.load_asset('/Game/Wayfarer/Inspection519/C03Closure/Meshes/SM_C03_CockpitClosure');assert old
mi=old.get_material(0);assert mi.get_name()=='MI_C03_Cockpit517_mat_0028'
if phase=='create':
    assert not lib.does_asset_exist(path)
    opt=u.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
    for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,normal_generation_method=u.FBXNormalGenerationMethod.MIKK_T_SPACE).items():opt.static_mesh_import_data.set_editor_property(k,v)
    t=u.AssetImportTask();t.filename=str(P/'fbx/SM_C03_CockpitClosure.fbx');t.destination_path=F+'/Meshes';t.destination_name='SM_C03_CockpitClosure';t.automated=True;t.options=opt;t.factory=u.FbxFactory()
    tools.import_asset_tasks([t]);m=u.load_asset(path);assert m
    m.set_editor_property('allow_cpu_access',True);m.set_material(0,mi);assert lib.save_loaded_asset(m,False)
m=u.load_asset(path);assert m
assert [str(x.material_slot_name) for x in m.static_materials]==['mat_0028'] and m.get_material(0)==mi
assert m.get_num_lods()==1 and m.get_num_sections(0)==1 and sub.get_num_uv_channels(m,0)==2
vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(m,0,0)
expected=json.loads((E.parent/'expected-native.json').read_bytes());assert len(ix)//3==233
def point(v):return (v.x,v.y,v.z)
actual=[[point(vs[ix[i+j]]) for j in range(3)] for i in range(0,len(ix),3)]
(E/(phase+'-geometry.json')).write_bytes(json.dumps(dict(vertices=[point(v) for v in vs],indices=list(ix),normals=[point(v) for v in ns]),indent=1).encode())
# Original rounded tuple equality failed at decimal boundaries. The recorded
# diagnostic found 233 unique matches, max error 0.0001064 cm. Check real
# corner distances at 0.001 cm (stricter than the former 0.01 cm buckets).
unmatched=set(range(233));max_error=0.0;max_normal_error=0.0
for ti,a in enumerate(actual):
    best=(float('inf'),None)
    for j in unmatched:
        b=expected['triangles'][j]
        if math.dist(a[0],b[0])>1000:continue
        err,perm=min((max(math.dist(a[k],b[pm[k]]) for k in range(3)),pm) for pm in itertools.permutations(range(3)))
        if err<best[0]:best=(err,j,perm)
    assert best[0]<.001,('Converted triangle mismatch',best)
    unmatched.remove(best[1]);max_error=max(max_error,best[0])
    for k in range(3):
        delta=max(abs(point(ns[ix[ti*3+k]])[axis]-expected['triangleNormalsUE'][best[1]][best[2][k]][axis]) for axis in range(3))
        # UE PackedNormal.h rounds each signed component to int8 / 127.
        assert delta<=.5/127+1e-5,('Source normal not preserved',ti,k,delta)
        max_normal_error=max(max_normal_error,delta)
assert not unmatched
assert all(math.isfinite(x) for v in ns for x in point(v))
agg=m.get_editor_property('body_setup').get_editor_property('agg_geom')
assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
(E/(phase+'.json')).write_bytes(json.dumps(dict(passed=True,triangles=len(ix)//3,vertices=len(vs),uvChannels=2,slot='mat_0028',material=mi.get_path_name(),
    allConvertedTrianglesMatch=True,maxCornerErrorCm=max_error,maxNormalComponentError=max_normal_error,sourceNormalsPreservedWithinPackedQuantization=True,noCollision=True,newTextures=0,newMaterials=0,installed=False,gpuVerified=False),indent=2).encode())
