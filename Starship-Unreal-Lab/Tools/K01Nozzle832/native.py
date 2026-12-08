"""Fixed NullRHI native import and fresh-process verification for the MAIN832 visuals."""
import json
import os
from pathlib import Path
import unreal as ue

dest = Path(os.environ['WF_K01_NOZZLE832']).resolve()
lab = Path(os.environ['WF_EXTERIOR_LAB']).resolve()
phase = os.environ['WF_EXTERIOR_PHASE']
assert dest.parent == lab / 'Automation/Evidence/K01Nozzle832/assets'
assert Path(ue.Paths.project_dir()).resolve() == lab / 'Automation/Work/Release382Assets'
assert '-nullrhi' in ue.SystemLibrary.get_command_line().lower() and phase in ('import', 'reopen')
recipe = json.loads((dest / 'recipe.json').read_bytes())
lib, edit = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)
tools = ue.AssetToolsHelpers.get_asset_tools()


def package(obj):
    return obj.get_path_name().split('.')[0]


def verify_palette():
    parent = lib.load_asset(recipe['parent'])
    assert parent
    for path, values in recipe['palette'].items():
        folder, name = path.rsplit('/', 1)
        scalars = dict(Roughness=values['roughness'], Metallic=values['metallic'],
                       Variation=.025, Stain=.003, Broad=.008, Patterned=0.)
        if phase == 'import' and path not in recipe.get('reusedNative', {}):
            mi = tools.create_asset(name, folder, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
            assert mi, path
            edit.set_material_instance_parent(mi, parent)
            edit.set_material_instance_vector_parameter_value(mi, 'Tint', ue.LinearColor(*values['tint'], 1))
            for key, val in scalars.items():
                edit.set_material_instance_scalar_parameter_value(mi, key, val)
            edit.update_material_instance(mi)
            assert lib.save_loaded_asset(mi, False)
        mi = lib.load_asset(path)
        assert mi and mi.parent == parent
        rgb = edit.get_material_instance_vector_parameter_value(mi, 'Tint')
        assert max(abs(a-b) for a,b in zip((rgb.r, rgb.g, rgb.b), values['tint'])) < 1.e-5
        for key, val in scalars.items():
            assert abs(edit.get_material_instance_scalar_parameter_value(mi, key)-val) < 1.e-5
    for path, ref in recipe['atlases'].items():
        mi = lib.load_asset(path)
        assert package(mi.parent) == ref['parent'], path
        for parameter, expected in [('BaseColor', ref['baseColor']), ('ORM', ref['orm'])]:
            assert package(edit.get_material_instance_texture_parameter_value(mi, parameter)) == expected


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
    new_asset = phase == 'import' and row['asset'] not in recipe.get('reusedNative', {})
    if new_asset:
        import_mesh(row)
    mesh = lib.load_asset(row['asset'])
    assert mesh and mesh.get_num_lods() == 1
    slots = [str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    assert len(slots) == len(row['slotAssets']) and set(slots) == set(row['slotAssets']), (name,slots)
    if new_asset:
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
    if 'K01_HeatLip' in bindings:
        donor = mesh.get_material(slots.index('K01_HeatLip'))
        assert package(donor.parent) == '/Game/Wayfarer/Materials/M_PBRTextured'
        textures = {}
        for param, tex, srgb in [('_BaseMap', 'tex_009', True), ('_MetallicGlossMap', 'tex_010', False)]:
            value = edit.get_material_instance_texture_parameter_value(donor, param)
            textures[param] = package(value)
            assert textures[param] == '/Game/Wayfarer/Textures/' + tex and value.srgb == srgb
        result['heatLipTextures'] = textures
    return result


verify_palette()
result = {name:check_mesh(name,row) for name,row in recipe['rows'].items()}
(dest / (phase + '.json')).write_text(json.dumps(result,indent=2), encoding='utf8')
