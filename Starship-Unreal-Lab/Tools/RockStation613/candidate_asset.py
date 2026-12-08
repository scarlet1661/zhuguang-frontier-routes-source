"""Import the frozen cavern into the private editor host and verify its cooked-space basis."""
import hashlib
import json
import math
import os
from pathlib import Path
import unreal as ue

lab = Path(os.environ['WF_CAVERN613_LAB'])
out = lab/'Automation/Evidence/RockStation613/author-p0'
assert Path(ue.Paths.project_dir()).resolve() == lab/'Automation/Work/Release382Assets'
assert '-nullrhi' in ue.SystemLibrary.get_command_line().lower()
receipt = json.loads((out/'admission.json').read_bytes())
src = Path(receipt['fbx'])
assert hashlib.sha256(src.read_bytes()).hexdigest() == receipt['fbxSHA']
folder = '/Game/World428/RockStation613'
path = folder+'/SM_W14_MotherRock'
lib, edit = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)
baseline = ue.load_asset('/Game/World428/RockMaterial578/Meshes/SM_W14_MotherRock')
calibrated = ue.load_asset('/Game/World428/Cavern613Metric/MI_CavernMetric')
assert baseline and calibrated
phase = os.environ['WF_CAVERN_PHASE']
launch = phase.startswith('launch-')
if launch:
    out = out/'launch-channel'
    proof = json.loads((out/'change.json').read_bytes())
    assert proof['originalSHA']==receipt['fbxSHA']
    src = out/src.name
    assert hashlib.sha256(src.read_bytes()).hexdigest()==proof['localFBX']
    path = folder+'/LaunchChannel/'+src.stem
names = ['MI_CavernNatural','MI_CavernCut']
bindings = [folder+'/'+name for name in names]
forecourt = phase.startswith('forecourt-')
if forecourt:
    out = lab/'Automation/Evidence/RockStation614/forecourt'
    proof = json.loads((out/'admission.json').read_bytes())
    src = Path(proof['fbx'])
    assert hashlib.sha256(src.read_bytes()).hexdigest()==proof['fbxSHA']
    path = '/Game/World428/RockStation614/Forecourt/'+src.stem
    bindings[0] = '/Game/World428/RockStation614/MI_CavernNaturalPhoto'
    if phase=='forecourt-mount':
        stable = folder+'/LaunchChannel/'+src.stem
        assert not lib.does_asset_exist(stable)
        staged = lib.duplicate_asset(path,stable)
        assert staged and lib.save_loaded_asset(staged,False)
        path = stable
if phase in ('create','launch-create','forecourt-create'):
    lib.make_directory(folder)
    for name, period in zip(names,(1260,16)):
        matpath = folder+'/'+name
        if not lib.does_asset_exist(matpath):
            mat = lib.duplicate_asset(calibrated.get_path_name(),matpath)
            for param,repeat in [('DetailTiling',3.),('SecondTiling',7.5)]:
                edit.set_material_instance_scalar_parameter_value(mat,param,period/repeat)
            edit.update_material_instance(mat)
            assert lib.save_loaded_asset(mat,False)
    assert not lib.does_asset_exist(path)
    options = ue.FbxImportUI()
    options.automated_import_should_detect_type = False
    options.import_as_skeletal = options.import_materials = options.import_textures = False
    options.mesh_type_to_import = ue.FBXImportType.FBXIT_STATIC_MESH
    data = options.static_mesh_import_data
    data.combine_meshes = data.convert_scene = data.convert_scene_unit = data.transform_vertex_to_absolute = True
    data.auto_generate_collision = data.generate_lightmap_u_vs = data.force_front_x_axis = data.remove_degenerates = False
    data.import_uniform_scale = 1.
    data.normal_import_method = ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    task = ue.AssetImportTask()
    dest=path.rsplit('/',1)[0]
    lib.make_directory(dest)
    task.filename,task.destination_path,task.destination_name = str(src),dest,src.stem
    task.automated,task.options,task.factory = True,options,ue.FbxFactory()
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    asset = ue.load_asset(path)
    for i,material_path in enumerate(bindings):
        material = ue.load_asset(material_path)
        assert material, material_path
        asset.set_material(i,material)
    sub.remove_collisions(asset)
    asset.set_editor_property('allow_cpu_access',True)
    asset.set_editor_property('distance_field_self_shadow_bias',baseline.get_editor_property('distance_field_self_shadow_bias'))
    build = sub.get_lod_build_settings(asset,0)
    build.use_full_precision_u_vs = True
    sub.set_lod_build_settings(asset,0,build)
    asset.get_editor_property('body_setup').set_editor_property('collision_trace_flag',ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert lib.save_loaded_asset(asset,False)
asset = ue.load_asset(path)
slots = [str(m.get_editor_property('imported_material_slot_name')) for m in asset.static_materials]
assert slots == ['MI_W13_RockMass','MI_W11_CutFace'], slots
assert asset.get_num_lods()==1 and sub.get_num_uv_channels(asset,0)==1
assert sub.get_simple_collision_count(asset)==0
assert asset.get_editor_property('body_setup').get_editor_property('collision_trace_flag')==ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
counts,samples = [],[]
for i,period in enumerate((1260,16)):
    mat = asset.get_material(i)
    assert mat.get_path_name().split('.')[0]==bindings[i]
    for param,value in [('DetailTiling',period/3.),('SecondTiling',period/7.5),('ToneAmount',.85 if forecourt and i==0 else 0.),('CrackDarken',0.),('MacroNormal',0.)]:
        assert math.isclose(edit.get_material_instance_scalar_parameter_value(mat,param),value,rel_tol=1e-6)
    vs,indices,_,_,_ = ue.ProceduralMeshLibrary.get_section_from_static_mesh(asset,0,i)
    counts.append(len(indices)//3)
    # The installed placement convention applies +90 yaw once.
    samples.extend([[-v.y,v.x,v.z] for v in vs])
assert counts==(proof['slotTriangles'] if forecourt else [12892,1380]),counts
bounds=[[op(v[d] for v in samples) for d in range(3)] for op in (min,max)]
for found,want in zip(bounds,receipt['siteBoundsCm']):
    assert all(abs(a-b)<1.1 for a,b in zip(found,want)),(bounds,receipt['siteBoundsCm'])
record=dict(phase=phase,asset=path,renderTriangles=counts,siteBoundsCm=bounds,slots=slots,
            materialNames=[p.split('/')[-1] for p in bindings],complexQuery=True,privateDependencies=[p[6:] for p in bindings],
            fbxSHA=proof['fbxSHA'] if forecourt else proof['localFBX'] if launch else receipt['fbxSHA'],installed=False)
(out/(phase+'.json')).write_text(json.dumps(record,indent=2),'utf8')
