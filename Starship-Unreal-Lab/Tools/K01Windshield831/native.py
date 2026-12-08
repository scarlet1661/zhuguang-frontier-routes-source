"""Isolated Editor commandlet for the K-01 windshield surround."""
import json
import os
from pathlib import Path
import unreal as ue

out = Path(os.environ['WF_WINDSHIELD831'])
lab = Path(os.environ['WF_EXTERIOR_LAB'])
assert out.resolve().is_relative_to((lab / 'Automation/Evidence/K01Windshield831/assets').resolve())
assert Path(ue.Paths.project_dir()).resolve() == (lab / 'Automation/Work/Release382Assets').resolve()
assert '-nullrhi' in ue.SystemLibrary.get_command_line().lower()
r = json.loads((out / 'recipe.json').read_bytes())
phase = os.environ['WF_EXTERIOR_PHASE']
assert phase in ('import', 'reopen')
tools = ue.AssetToolsHelpers.get_asset_tools()
lib = ue.EditorAssetLibrary
edit = ue.MaterialEditingLibrary
sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)
parent = lib.load_asset(r['parent'])
assert parent
for path, values in r['palette'].items():
    folder, name = path.rsplit('/', 1)
    parameters = {'Roughness': values['roughness'], 'Metallic': values['metallic'],
                  'Variation': .025, 'Stain': .003, 'Broad': .008, 'Patterned': 0.}
    if phase == 'import':
        mi = tools.create_asset(name, folder, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
        assert mi, path
        edit.set_material_instance_parent(mi, parent)
        edit.set_material_instance_vector_parameter_value(mi, 'Tint', ue.LinearColor(*values['tint'], 1))
        for param, v in parameters.items():
            edit.set_material_instance_scalar_parameter_value(mi, param, v)
        edit.update_material_instance(mi)
        assert lib.save_loaded_asset(mi, False)
    mi = lib.load_asset(path)
    assert mi and mi.parent == parent
    tint = edit.get_material_instance_vector_parameter_value(mi, 'Tint')
    assert max(abs(a-b) for a,b in zip([tint.r, tint.g, tint.b], values['tint'])) < 1.e-5
    for param,v in parameters.items():
        assert abs(edit.get_material_instance_scalar_parameter_value(mi, param)-v) < 1.e-5, param

asset = r['asset']
row = r['model']
if phase == 'import':
    folder, name = asset.rsplit('/', 1)
    options = ue.FbxImportUI()
    options.automated_import_should_detect_type = False
    options.import_as_skeletal = options.import_materials = options.import_textures = False
    options.mesh_type_to_import = ue.FBXImportType.FBXIT_STATIC_MESH
    opts = options.static_mesh_import_data
    opts.combine_meshes = opts.convert_scene = opts.convert_scene_unit = opts.transform_vertex_to_absolute = True
    opts.generate_lightmap_u_vs = opts.auto_generate_collision = opts.remove_degenerates = False
    opts.normal_import_method = ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    task = ue.AssetImportTask()
    task.filename = r['fbx']
    task.destination_path = folder
    task.destination_name = name
    task.automated = True
    task.options = options
    task.factory = ue.FbxFactory()
    tools.import_asset_tasks([task])
    assert len(task.imported_object_paths) == 1, task.imported_object_paths
mesh = lib.load_asset(asset)
assert mesh and mesh.get_num_lods() == 1
slots = [str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
assert len(slots) == len(row['slotAssets']) and set(slots) == set(row['slotAssets'])
if phase == 'import':
    for i,slot in enumerate(slots):
        mat = lib.load_asset(row['slotAssets'][slot])
        assert mat, slot
        mesh.set_material(i, mat)
    mesh.set_editor_property('allow_cpu_access', True)
    assert lib.save_loaded_asset(mesh, False)
bindings = {slot:mesh.get_material(i).get_path_name().split('.')[0] for i,slot in enumerate(slots)}
assert bindings == row['slotAssets']
tris = sum(len(ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)[1])//3
           for i in range(mesh.get_num_sections(0)))
assert tris == row['triangles'] and sub.get_simple_collision_count(mesh) == 0, (tris, row['triangles'])
assert sub.get_num_uv_channels(mesh, 0) == 2
b = mesh.get_bounds()
center = (b.origin.x, b.origin.y, b.origin.z)
extent = (b.box_extent.x, b.box_extent.y, b.box_extent.z)
limits = [[a+sign*d for a,d in zip(center, extent)] for sign in (-1,1)]
assert max(abs(a-b) for lhs,rhs in zip(limits,row['boundsLocalCm']) for a,b in zip(lhs,rhs)) < .2, limits
result = {mesh.get_name(): dict(triangles=tris, slots=slots, bindings=bindings, boundsLocalCm=limits,
                               uvChannels=2, simpleCollision=0)}
(out / (phase+'.json')).write_text(json.dumps(result, indent=2), encoding='utf8')
