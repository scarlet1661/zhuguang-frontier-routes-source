"""Unreal Python commandlet for the private C03 Cooling A service-face review."""
import json
import os
from pathlib import Path

import unreal as u


folder = Path(os.environ['WF_COOLING_A_REVIEW'])
phase = os.environ['WF_COOLING_A_PHASE']
spec = json.loads((folder/'source.json').read_bytes())
lab = Path(__file__).resolve().parents[2]
assert Path(u.Paths.project_dir()).resolve() == (lab/'Automation/Work/Release382Assets').resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower() and phase in ('import', 'reopen')
root = '/Game/Wayfarer/CoolingService/R'+spec['manifestSHA256'][:16]
lib = u.EditorAssetLibrary
sub = u.get_default_object(u.StaticMeshEditorSubsystem)
edit = u.MaterialEditingLibrary
stock = u.load_asset('/Game/Wayfarer/Inspection509/C03ColdChain/Meshes/SM_C03_Cooling_A')
assert stock and stock.get_num_lods() == 2


def imported(source, target, options=None):
    if phase == 'import' and not lib.does_asset_exist(target):
        task = u.AssetImportTask()
        task.filename = str(source)
        task.destination_path, task.destination_name = target.rsplit('/', 1)
        task.automated = True
        if options is not None:
            task.options, task.factory = options, u.FbxFactory()
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    result = u.load_asset(target)
    assert result, target
    return result


def main():
    textures = {}
    compression = dict(BaseColor=u.TextureCompressionSettings.TC_DEFAULT,
                       Normal=u.TextureCompressionSettings.TC_NORMALMAP,
                       ORM=u.TextureCompressionSettings.TC_MASKS)
    for param, path in spec['textures'].items():
        tex = imported(path, root+'/Textures/'+Path(path).stem)
        if phase == 'import':
            tex.set_editor_property('compression_settings', compression[param])
            tex.set_editor_property('srgb', param == 'BaseColor')
            tex.set_editor_property('compression_no_alpha', True)
            if param == 'Normal':
                tex.set_editor_property('flip_green_channel', False)
            assert lib.save_loaded_asset(tex, False)
        assert tex.srgb == (param == 'BaseColor') and tex.compression_settings == compression[param]
        if param == 'Normal':
            assert not tex.flip_green_channel
        textures[param] = tex

    materials = []
    for index, name in enumerate(spec['materialNames']):
        original = stock.get_material(index)
        path = root+'/Materials/'+name
        if phase == 'import' and not lib.does_asset_exist(path):
            assert lib.duplicate_asset(original.get_path_name().split('.')[0], path)
        mi = u.load_asset(path)
        assert mi and mi.parent == original.parent
        if phase == 'import':
            for param, texture in textures.items():
                edit.set_material_instance_texture_parameter_value(mi, param, texture)
            edit.update_material_instance(mi)
            assert lib.save_loaded_asset(mi, False)
        assert all(edit.get_material_instance_texture_parameter_value(mi, p) == t for p, t in textures.items())
        materials.append(mi)

    options = u.FbxImportUI()
    options.automated_import_should_detect_type = False
    options.import_as_skeletal = options.import_materials = options.import_textures = False
    options.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
    data = options.static_mesh_import_data
    data.combine_meshes = data.convert_scene = data.convert_scene_unit = True
    data.auto_generate_collision = data.generate_lightmap_u_vs = False
    data.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    mesh = imported(spec['fbx'], root+'/Meshes/SM_C03_Cooling_A', options)
    if phase == 'import':
        for i, mat in enumerate(materials):
            mesh.set_material(i, mat)
        mesh.set_editor_property('allow_cpu_access', True)
        # P28 repoints LOD1 UV0 to the same private atlas as the close-up.
        if mesh.get_num_lods() == 1:
            assert sub.import_lod(mesh, 1, spec['lod1']) == 1
        assert sub.set_lod_screen_sizes(mesh, sub.get_lod_screen_sizes(stock))
        assert lib.save_loaded_asset(mesh, False)

    assert mesh.get_num_lods() == 2 and sub.get_num_uv_channels(mesh, 0) == 2
    assert list(sub.get_lod_screen_sizes(mesh)) == list(sub.get_lod_screen_sizes(stock))
    rows = []
    for lod in (0, 1):
        sections = []
        for section in range(mesh.get_num_sections(lod)):
            _, indices, _, _, _ = u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, lod, section)
            mat = mesh.get_material(sub.get_lod_material_slot(mesh, lod, section))
            sections.append(dict(triangles=len(indices)//3, material=mat.get_path_name()))
            assert mat == materials[section]
        rows.append(sections)
    counts = [sum(s['triangles'] for s in lod) for lod in rows]
    assert counts == [spec['triangles'], 24], counts
    agg = mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    assert not any(agg.get_editor_property(k) for k in ('box_elems', 'sphere_elems', 'sphyl_elems', 'convex_elems'))
    record = dict(asset=mesh.get_path_name().split('.')[0], sections=rows, lodScreenSizes=list(sub.get_lod_screen_sizes(mesh)),
                  textures={k:v.get_path_name() for k,v in textures.items()}, manifestSHA256=spec['manifestSHA256'])
    (folder/(phase+'.json')).write_text(json.dumps(record, indent=2), encoding='utf8')


main()
