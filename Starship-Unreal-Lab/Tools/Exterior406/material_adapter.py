"""MAIN406 isolated PBR adapter. No engine launch, scene edits or installation.

Reuses the channel wiring of Tools/World269-materials.py. Called only by the
isolated importer after the author's frozen delivery has been checked. Current
author k1_scene.py uses textures {bc,n,orm}, materials {role: {cyclesScale: ...}}
and per-part slotMaterials; retain those names rather than request a new package.
Native import/reopen and GPU acceptance remain pending until that delivery.
"""
from pathlib import Path
import hashlib
import json
import math
import re

LAB = Path(__file__).resolve().parents[2]
HOST = LAB / 'Automation/Work/Exterior406Assets'
PACKAGE = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-p0'
FOLDER = '/Game/Exterior406'
CHANNELS = {'bc': ('BaseColor', True, 'TC_DEFAULT', 'SAMPLERTYPE_COLOR'),
            'n': ('Normal', False, 'TC_NORMALMAP', 'SAMPLERTYPE_NORMAL'),
            'orm': ('ORM', False, 'TC_MASKS', 'SAMPLERTYPE_MASKS')}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def source_file(relative):
    require(isinstance(relative, str), 'Expected a relative package path')
    p = (PACKAGE / relative).resolve()
    require(p.is_relative_to(PACKAGE.resolve()) and p.is_file(),
            'Source must be a file inside the frozen candidate: ' + relative)
    return p


def validate_spec(spec, expected_manifest_sha):
    """Read-only preflight. Frozen identity is supplied by the engineer's receipt."""
    require(re.fullmatch(r'[0-9a-f]{64}', expected_manifest_sha or '') is not None,
            'A reviewed full SHA256SUMS identity is required')
    sums = source_file('SHA256SUMS.txt')
    require(hashlib.sha256(sums.read_bytes()).hexdigest() == expected_manifest_sha,
            'Candidate manifest identity changed')
    entries = {}
    for line in sums.read_text('utf-8-sig').splitlines():
        if not line.strip():
            continue
        require(len(line) > 66 and re.fullmatch(r'[0-9a-fA-F]{64}', line[:64]),
                'Malformed checksum entry')
        name = line[64:].strip().removeprefix('*')
        p = source_file(name)
        require(p not in entries, 'Duplicate checksum path: ' + name)
        entries[p] = line[:64].lower()
    require({'bc', 'orm'} <= set(spec['textures']) <= set(CHANNELS),
            'BaseColor/ORM required; optional DirectX normal; extra masks need explicit wiring')
    referenced = [source_file('data/candidate.json')]
    for key, relative in spec['textures'].items():
        p = source_file(relative)
        require(p.suffix.lower() == '.png', 'Expected PNG source: ' + key)
        referenced.append(p)
    require(bool(spec['materials']), 'No material roles supplied')
    for role, settings in spec['materials'].items():
        require(re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,63}', role), 'Unsafe material role')
        scales = settings.get('cyclesScale', {})
        require(set(scales) <= {'metal_scale', 'rough_scale'}, 'Unmapped material controls')
        for value in scales.values():
            require(isinstance(value, (int, float)) and not isinstance(value, bool)
                    and math.isfinite(value) and 0 <= value <= 2, 'Invalid material scale')
    index = json.loads((LAB / 'Automation/Evidence/Exterior406/source-index.json').read_text('utf-8-sig'))
    approved = {p['id']: p['slotNames'] for p in index['parts'] if p['phase'] == 'main'}
    require(bool(spec['parts']) and set(spec['parts']) <= set(approved), 'Unexpected part outside MAIN406 main scope')
    for pid, item in spec['parts'].items():
        require(set(item['slotMaterials']) == set(approved[pid]), 'Slot coverage mismatch: ' + pid)
        require(set(item['slotMaterials'].values()) <= set(spec['materials']), 'Unknown material role: ' + pid)
        referenced.append(source_file(item['fbx']))
    for p in referenced:
        require(p in entries, 'Consumed file missing from manifest: ' + str(p))
        require(hashlib.sha256(p.read_bytes()).hexdigest() == entries[p], 'Consumed file hash mismatch: ' + str(p))
    # Do not accept a caller's altered in-memory specification under a valid package SHA.
    require(spec == json.loads(source_file('data/candidate.json').read_text('utf-8-sig')),
            'Specification differs from the checked package')
    return approved


def create_materials(expected_manifest_sha):
    import unreal as u
    require(Path(u.Paths.project_dir()).resolve() == HOST.resolve(), 'Isolated Exterior406Assets host required')
    require('-nullrhi' in u.SystemLibrary.get_command_line().lower(), 'CPU-only asset commandlet required')
    spec = json.loads(source_file('data/candidate.json').read_text('utf-8-sig'))
    approved = validate_spec(spec, expected_manifest_sha)
    lib = u.EditorAssetLibrary
    edit = u.MaterialEditingLibrary
    tools = u.AssetToolsHelpers.get_asset_tools()
    names = [FOLDER + '/Textures/T_' + CHANNELS[k][0] for k in spec['textures']]
    names += [FOLDER + '/Materials/M_K01_Surface']
    names += [FOLDER + '/Materials/MI_' + role for role in spec['materials']]
    require(not any(lib.does_asset_exist(n) for n in names),
            'Candidate assets already exist; inspect/reopen them instead of overwriting a partial run')

    def save(asset):
        require(lib.save_loaded_asset(asset, False), 'Could not save isolated asset')

    textures = {}
    for key in spec['textures']:
        name, srgb, compression, sampler = CHANNELS[key]
        task = u.AssetImportTask()
        task.filename = str(source_file(spec['textures'][key]))
        task.destination_path = FOLDER + '/Textures'
        task.destination_name = 'T_' + name
        task.automated = True
        task.save = False
        task.replace_existing = False
        tools.import_asset_tasks([task])
        expected = task.destination_path + '/' + task.destination_name
        require(len(task.imported_object_paths) == 1 and task.imported_object_paths[0].split('.')[0] == expected,
                'Unexpected texture import destination')
        tex = u.load_asset(expected)
        require(isinstance(tex, u.Texture2D), 'Texture import failed: ' + key)
        require(0 < tex.blueprint_get_size_x() <= 2048 and 0 < tex.blueprint_get_size_y() <= 2048,
                'Texture exceeds MAIN406 budget')
        tex.set_editor_property('srgb', srgb)
        tex.set_editor_property('compression_settings', getattr(u.TextureCompressionSettings, compression))
        tex.set_editor_property('never_stream', False)
        if key == 'n':
            tex.set_editor_property('flip_green_channel', False)
        save(tex)
        textures[key] = tex
    material = tools.create_asset('M_K01_Surface', FOLDER + '/Materials', u.Material, u.MaterialFactoryNew())
    require(material is not None, 'Could not create private master')
    material.set_editor_property('blend_mode', u.BlendMode.BLEND_OPAQUE)
    material.set_editor_property('two_sided', False)
    material.set_editor_property('disable_depth_test', False)
    material.set_editor_property('tangent_space_normal', True)

    def node(cls, **settings):
        result = edit.create_material_expression(material, cls)
        for key, value in settings.items():
            result.set_editor_property(key, value)
        return result

    def output(n, pin, prop):
        require(edit.connect_material_property(n, pin, prop), 'Material output wiring failed')

    samples = {}
    for key in spec['textures']:
        name, _, _, sampler = CHANNELS[key]
        samples[key] = node(u.MaterialExpressionTextureSampleParameter2D, parameter_name=name,
                            texture=textures[key], sampler_type=getattr(u.MaterialSamplerType, sampler))
    output(samples['bc'], 'RGB', u.MaterialProperty.MP_BASE_COLOR)
    # With no map, the material's default tangent-space normal preserves the FBX normals.
    if 'n' in samples:
        output(samples['n'], 'RGB', u.MaterialProperty.MP_NORMAL)
    output(samples['orm'], 'R', u.MaterialProperty.MP_AMBIENT_OCCLUSION)
    for pin, parameter, prop in [('G', 'RoughnessScale', u.MaterialProperty.MP_ROUGHNESS),
                                 ('B', 'MetallicScale', u.MaterialProperty.MP_METALLIC)]:
        multiplier = node(u.MaterialExpressionMultiply)
        scale = node(u.MaterialExpressionScalarParameter, parameter_name=parameter, default_value=1.)
        require(edit.connect_material_expressions(samples['orm'], pin, multiplier, 'A'), 'ORM input wiring failed')
        require(edit.connect_material_expressions(scale, '', multiplier, 'B'), 'Scale input wiring failed')
        output(multiplier, '', prop)
    edit.recompile_material(material)
    save(material)
    roles = {}
    for role, settings in spec['materials'].items():
        mi = tools.create_asset('MI_' + role, FOLDER + '/Materials', u.MaterialInstanceConstant,
                                u.MaterialInstanceConstantFactoryNew())
        require(mi is not None, 'Could not create private material instance')
        edit.set_material_instance_parent(mi, material)
        scales = settings.get('cyclesScale', {})
        for key, param in [('metal_scale', 'MetallicScale'), ('rough_scale', 'RoughnessScale')]:
            edit.set_material_instance_scalar_parameter_value(mi, param, float(scales.get(key, 1.)))
        edit.update_material_instance(mi)
        save(mi)
        roles[role] = mi
    return spec, approved, roles


def bind_imported_mesh(mesh, pid, spec, approved, roles):
    """Only affects the isolated newly imported mesh, never its original asset."""
    import unreal as u
    require(Path(u.Paths.project_dir()).resolve() == HOST.resolve(), 'Isolated host required')
    require(mesh.get_path_name().startswith(FOLDER + '/Meshes/'), 'Unexpected mesh namespace')
    require(pid in spec['parts'] and pid in approved, 'Unexpected part')
    slots = [str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    require(slots == approved[pid], 'Original FBX slot names/order changed: ' + pid)
    for i, slot in enumerate(slots):
        mi = roles[spec['parts'][pid]['slotMaterials'][slot]]
        require(mi.get_path_name().startswith(FOLDER + '/Materials/'), 'Unexpected material namespace')
        mesh.set_material(i, mi)
    require(u.EditorAssetLibrary.save_loaded_asset(mesh, False), 'Could not save isolated binding')
