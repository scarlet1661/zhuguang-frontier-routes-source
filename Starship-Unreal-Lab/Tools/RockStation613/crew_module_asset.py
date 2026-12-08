"""Import only the belt mine visual mesh; material identity comes from the installed mesh."""
import hashlib
import json
import os
from pathlib import Path
import unreal as ue

out = Path(os.environ['WF_CREW617_OUT'])
lab = Path(os.environ['WF_CAVERN613_LAB'])
gantry = out == lab/'Automation/Evidence/Gantry618/review'
rim = out == lab/'Automation/Evidence/Rim621'
foreground = out == lab/'Automation/Evidence/Foreground660'
beacon = out == lab/'Automation/Evidence/Beacon666'
yard = out in (lab/'Automation/Evidence/YardBoom701',lab/'Automation/Evidence/YardStacks702')
notch = out == lab/'Automation/Evidence/Environment669'
cover = out == lab/'Automation/Evidence/Cover674'
chute = out == lab/'Automation/Evidence/Bench706/candidate'
wall = out == lab/'Automation/Evidence/Mouth624'
crusher_folders = {'native-slot': 'Crusher631', 'brace-p1': 'Crusher635'}
crusher = out.parent == lab/'Automation/Evidence/Crusher631' and out.name in crusher_folders
assert chute or cover or notch or foreground or beacon or yard or crusher or wall or rim or gantry or out.is_relative_to(lab/'Automation/Evidence/CrewModule617')
host = lab/'Automation/Work/Release382Assets'
assert host == Path(ue.Paths.project_dir()).resolve() and '-nullrhi' in ue.SystemLibrary.get_command_line().lower()
record = json.loads((out/'admission.json').read_bytes())
if yard:
    assert record['asset']=='/Game/World428/Reuse701/SM_W11_BeltYard_StorageYard_Truss701'
    assert record['original']=='/Game/World428/Reuse/SM_W02_Meadow_StorageYard'
if notch:
    assert record['asset']=='/Game/Inspection669/SM_W04_Mine_RockMain_C00Notch'
    assert record['original']=='/Game/World428/Finish568/Meshes/SM_W04_Mine_RockMain'
if foreground:
    assert record['asset']=='/Game/Inspection660/SM_MineRock_Foreground'
    assert record['original']=='/Game/World428/Rim619/SM_W14_MotherRock_Rim619'
if gantry:
    assert record['asset']=='/Game/World428/Gantry619/Meshes/SM_W04_Mine_LoaderGantry'
    assert record['original']=='/Game/World428/Finish563/Meshes/SM_W04_Mine_LoaderGantry'
if rim:
    assert record['asset']=='/Game/World428/Rim619/SM_W14_MotherRock_Rim619'
    assert record['original']=='/Game/World428/RockStation613/LaunchChannel/SM_W14_MotherRock'
if wall:
    assert record['asset']=='/Game/World428/NorthWall624/SM_NorthMouthGallery'
    assert record['original']=='/Game/World428/RockStation613/LaunchChannel/SM_W14_MotherRock'
src = Path(record['fbx'])
if crusher:
    assert record['asset']==f'/Game/World428/Connections577/Meshes/{crusher_folders[out.name]}/SM_W04_Mine_Crusher'
    assert record['original']=='/Game/World428/Connections577/Meshes/SM_W04_Mine_Crusher'
assert hashlib.sha256(src.read_bytes()).hexdigest()==record['fbxSHA']
if cover or chute:
    assert record['asset']==('/Game/World428/Bench706/SM_W11_BenchChute706' if chute else '/Game/World428/Finish670/Meshes/SM_W11_BerthServiceCover')
    materials=[ue.load_asset(p) for p in record['materialPaths']]
else:
    ref = ue.load_asset(record['original'])
    materials = [ref.get_material(i) for i in range(len(record['slots']))]
if rim or wall:
    # The isolated editor also holds pre-release query meshes. Use the two
    # instances from the published cave, independent of its editor copy.
    published = json.loads((lab/'Automation/Evidence/Cavern615/assets/reopen.json').read_bytes())
    materials = [ue.load_asset(published['paths'][i]) for i in (1,4)]
    assert [m.get_name() for m in materials]==['MI_CavernNaturalPhoto','MI_CavernCut']
assert all(materials)
folder,name = record['asset'].rsplit('/',1)
lib = ue.EditorAssetLibrary
sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)
phase = os.environ['WF_CREW617_PHASE']
if phase=='import' and not lib.does_asset_exist(record['asset']):
    options = ue.FbxImportUI()
    options.automated_import_should_detect_type = False
    options.import_as_skeletal = options.import_materials = options.import_textures = False
    options.mesh_type_to_import = ue.FBXImportType.FBXIT_STATIC_MESH
    data = options.static_mesh_import_data
    data.combine_meshes = data.convert_scene = data.convert_scene_unit = data.transform_vertex_to_absolute = True
    data.auto_generate_collision = data.generate_lightmap_u_vs = data.force_front_x_axis = data.remove_degenerates = False
    data.normal_import_method = ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    task = ue.AssetImportTask()
    lib.make_directory(folder)
    task.filename,task.destination_path,task.destination_name = str(src),folder,name
    task.automated,task.options,task.factory = True,options,ue.FbxFactory()
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh = ue.load_asset(record['asset'])
    for i,m in enumerate(materials):mesh.set_material(i,m)
    mesh.set_editor_property('allow_cpu_access',True)
    if crusher:
        build=sub.get_lod_build_settings(mesh,0)
        build.use_full_precision_u_vs=sub.get_lod_build_settings(ref,0).use_full_precision_u_vs
        sub.set_lod_build_settings(mesh,0,build)
    if rim or wall or foreground or beacon or notch or yard:
        mesh.set_editor_property('distance_field_self_shadow_bias',ref.get_editor_property('distance_field_self_shadow_bias'))
        build=sub.get_lod_build_settings(mesh,0)
        build.use_full_precision_u_vs=sub.get_lod_build_settings(ref,0).use_full_precision_u_vs
        sub.set_lod_build_settings(mesh,0,build)
    if rim or wall or foreground or beacon or notch or cover or chute or yard:
        for i in range(len(materials)):
            sub.enable_section_collision(mesh,False,0,i)
    sub.remove_collisions(mesh)
    assert lib.save_loaded_asset(mesh,False)
else:
    assert phase in ('import','reopen')
mesh = ue.load_asset(record['asset'])
assert Path(mesh.get_editor_property('asset_import_data').get_first_filename()).resolve()==src.resolve()
slots = [str(m.get_editor_property('imported_material_slot_name')) for m in mesh.static_materials]
assert slots==record['slots'] and mesh.get_num_lods()==1 and sub.get_simple_collision_count(mesh)==0
assert all(mesh.get_material(i)==m for i,m in enumerate(materials))
if notch:
    assert materials[0].get_path_name().split('.')[0]=='/Game/World428/Finish568/MI_W13_RockMass'
    assert not sub.is_section_collision_enabled(mesh,0,0)
if crusher:
    build=sub.get_lod_build_settings(mesh,0)
    assert not build.recompute_normals and build.recompute_tangents
    assert build.use_full_precision_u_vs==sub.get_lod_build_settings(ref,0).use_full_precision_u_vs
    assert sub.get_num_uv_channels(mesh,0)==sub.get_num_uv_channels(ref,0)==1
if rim or wall or foreground:
    assert sub.get_num_uv_channels(mesh,0)==sub.get_num_uv_channels(ref,0)==1
    assert sub.get_lod_build_settings(mesh,0).use_full_precision_u_vs
    assert not any(sub.is_section_collision_enabled(mesh,0,i) for i in range(len(materials)))
counts = [len(ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)[1])//3 for i in range(len(slots))]
assert counts==record['counts'],counts
if cover or chute:
    bounds=mesh.get_bounding_box()
    if chute:
        location=record['locationUeCm']
        actual=[[location[0]-bounds.max.y,location[1]+bounds.min.x,location[2]+bounds.min.z],
                [location[0]-bounds.min.y,location[1]+bounds.max.x,location[2]+bounds.max.z]]
        assert all(abs(v-w)<.03 for a,b in zip(actual,record['siteBoundsCm']) for v,w in zip(a,b)),actual
    extents=sorted(getattr(bounds.max,k)-getattr(bounds.min,k) for k in 'xyz')
    assert all(abs(a-b)<.03 for a,b in zip(extents,record['extentCm'])),extents
    assert not any(sub.is_section_collision_enabled(mesh,0,i) for i in range(len(materials)))
elif wall:
    positions=[]
    for i in range(len(slots)):
        vertices=ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)[0]
        positions.extend([[-v.y,v.x,v.z] for v in vertices])
    bounds=[[op(v[j] for v in positions) for j in range(3)] for op in (min,max)]
    assert all(abs(x-y)<.03 for a,b in zip(bounds,record['siteBoundsCm']) for x,y in zip(a,b)),bounds
elif beacon or notch or yard:
    if beacon or yard: assert [m.get_name() for m in materials] == record['slots']
    assert not any(sub.is_section_collision_enabled(mesh,0,i) for i in range(len(materials)))
    near_bounds, far_bounds = mesh.get_bounding_box(), ref.get_bounding_box()
    # The new rim fits inside the author envelope; the compound structure fixes the pivot.
    tolerance = .03 if notch else 1
    if yard:
        tolerance = .03
        assert ref.get_num_lods()==3
        assert all(abs(getattr(v,k)-getattr(w,k))<7 for v,w in ((near_bounds.min,far_bounds.min),(near_bounds.max,far_bounds.max)) for k in 'xyz')
    for axis in 'xyz':
        assert getattr(near_bounds.min,axis) >= getattr(far_bounds.min,axis)-tolerance,(axis,near_bounds,far_bounds)
        assert getattr(near_bounds.max,axis) <= getattr(far_bounds.max,axis)+tolerance,(axis,near_bounds,far_bounds)
else:
    a,b = mesh.get_bounding_box(),ref.get_bounding_box()
    assert all(abs(getattr(v,i)-getattr(w,i))<=.03 for v,w in [(a.min,b.min),(a.max,b.max)] for i in 'xyz')
(out/(phase+'.json')).write_text(json.dumps(dict(asset=record['asset'],fbxSHA=record['fbxSHA'],slots=slots,counts=counts,
    materials=[m.get_path_name() for m in materials],simpleColliders=0,**(
    dict(extentCm=extents,collisionSectionsEnabled=False) if cover or chute else
    dict(siteBoundsCm=bounds,collisionSectionsEnabled=False) if wall else
    dict(withinSharedBounds=True,collisionSectionsEnabled=False) if beacon or notch or yard else dict(sharedQueryBoxMatches=True))),indent=2),'utf-8')
if phase=='import':
    saved = host/'Content'/(record['asset'][6:]+'.uasset')
    (out/'import-asset.json').write_text(json.dumps(dict(sha256=hashlib.sha256(saved.read_bytes()).hexdigest())),'utf-8')
