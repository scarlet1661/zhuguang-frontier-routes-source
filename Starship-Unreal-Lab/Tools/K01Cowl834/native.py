"""Fixed NullRHI native import and fresh-process verification for the MAIN834 cowl meshes."""
import json
import os
from pathlib import Path
import unreal as ue

dest = Path(os.environ['WF_K01_COWL834']).resolve()
lab = Path(os.environ['WF_EXTERIOR_LAB']).resolve()
phase = os.environ['WF_EXTERIOR_PHASE']
assert dest.parent == lab / 'Automation/Evidence/K01Cowl834/assets'
assert Path(ue.Paths.project_dir()).resolve() == lab / 'Automation/Work/Release382Assets'
assert '-nullrhi' in ue.SystemLibrary.get_command_line().lower() and phase in ('import', 'reopen')
recipe = json.loads((dest / 'recipe.json').read_bytes())
lib, edit = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)
tools = ue.AssetToolsHelpers.get_asset_tools()


def package(obj):
    return obj.get_path_name().split('.')[0]


def import_mesh(row):
    opts = ue.FbxImportUI()
    opts.automated_import_should_detect_type = False
    opts.import_as_skeletal = opts.import_materials = opts.import_textures = False
    opts.mesh_type_to_import = ue.FBXImportType.FBXIT_STATIC_MESH
    data = opts.static_mesh_import_data
    data.combine_meshes = data.convert_scene = data.convert_scene_unit = data.transform_vertex_to_absolute = True
    data.generate_lightmap_u_vs = data.auto_generate_collision = data.remove_degenerates = False
    data.normal_import_method = ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    folder, name = row['asset'].rsplit('/', 1)
    task = ue.AssetImportTask()
    task.filename = row['fbx']
    task.destination_path = folder
    task.destination_name = name
    task.automated = True
    task.options = opts
    task.factory = ue.FbxFactory()
    tools.import_asset_tasks([task])
    assert list(task.imported_object_paths) == [row['asset'] + '.' + name], task.imported_object_paths


def check_mesh(name, row):
    if phase == 'import':
        import_mesh(row)
    mesh = lib.load_asset(row['asset'])
    assert mesh and mesh.get_num_lods() == 1
    slots = [str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    assert len(slots) == len(row['slotAssets']) and set(slots) == set(row['slotAssets']), (name,slots)
    if phase == 'import':
        for i, slot in enumerate(slots):
            mat = lib.load_asset(row['slotAssets'][slot])
            assert mat, (name,slot)
            mesh.set_material(i, mat)
        mesh.set_editor_property('allow_cpu_access', True)
        assert lib.save_loaded_asset(mesh, False)
    bindings = {slot:package(mesh.get_material(i)) for i,slot in enumerate(slots)}
    assert bindings == row['slotAssets'] and mesh.get_editor_property('allow_cpu_access')
    sections = {}
    witnesses = row['orientationWitnessesLocalCm']
    errors = [float('inf')] * len(witnesses)
    for i in range(mesh.get_num_sections(0)):
        slot = slots[sub.get_lod_material_slot(mesh, 0, i)]
        positions, indices, *_ = ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
        sections[slot] = sections.get(slot,0) + len(indices)//3
        coords = [(v.x,v.y,v.z) for v in positions]
        for j, p in enumerate(witnesses):
            error = min(max(abs(x-p[0]), abs(y-p[1]), abs(z-p[2])) for x,y,z in coords)
            errors[j] = min(errors[j], error)
    assert max(errors) < .05, (name, errors, witnesses)
    assert sections == row['sectionTriangles'] and sum(sections.values()) == row['triangles'], (name,sections)
    assert sub.get_simple_collision_count(mesh) == 0 and sub.get_num_uv_channels(mesh, 0) == row['uvChannels'] == 2
    bounds = mesh.get_bounds()
    cen, ext = bounds.origin, bounds.box_extent
    limits = [[cen.x+s*ext.x, cen.y+s*ext.y, cen.z+s*ext.z] for s in (-1,1)]
    assert max(abs(a-b) for end,ref in zip(limits,row['boundsLocalCm']) for a,b in zip(end,ref)) < .2, (name,limits)
    result = dict(asset=package(mesh), slots=slots, bindings=bindings, triangles=sum(sections.values()),
                  sections=sections, uvChannels=2, simpleCollision=0, boundsLocalCm=limits,
                  sourcePivotCm=row['sourcePivotCm'], witnessErrorsCm=errors)
    return result


for path, refs in recipe['atlases'].items():
    mi = lib.load_asset(path)
    assert package(mi.parent) == refs['parent']
    for parameter, expected in [('BaseColor', refs['baseColor']), ('ORM', refs['orm'])]:
        assert package(edit.get_material_instance_texture_parameter_value(mi, parameter)) == expected

rows = recipe['rows']
if recipe.get('inheritedFrom'):
    rows = {'part_02484':rows['part_02484']}
result = {name:check_mesh(name, row) for name, row in rows.items()}
(dest / (phase + '.json')).write_text(json.dumps(result, indent=2), encoding='utf8')
