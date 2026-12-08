"""MAIN408 port-section adapter; frozen delivery only, isolated assets only.

Reuses MAIN406's tested texture/node wiring without changing that tool or its
receipts. No launch or install entry point. Work drafts are never import inputs.
"""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
HOST = LAB / 'Automation/Work/Exterior408Assets'
PACKAGE = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-port-section-p0'
FOLDER = '/Game/Exterior408'
SLOTS = {
    'part_02484': ['mat_0237', 'mat_0239', 'mat_0241', 'mat_k01port'],
    'part_02487': ['mat_0237', 'mat_0239'],
    'part_02478': ['mat_0239', 'mat_0237'],
}
SOURCE_MATERIALS = {s: '/Game/Wayfarer/Materials/Instances/MI_' + s for s in SLOTS['part_02484'][:3]}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_layout(spec):
    require(set(spec['parts']) == set(SLOTS), 'Deliver all three approved parts, no additional parts')
    require({'bc', 'orm'} <= set(spec['textures']) <= {'bc', 'n', 'orm'}, 'BC/ORM required; normal optional')
    require(bool(spec['materials']) and 'SRC' not in spec['materials'], 'SRC is reserved for existing materials')
    for role, settings in spec['materials'].items():
        require(re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,63}', role) is not None, 'Unsafe material role')
        require(set(settings) <= {'cyclesScale'}, 'Unmapped material settings')
        scales = settings.get('cyclesScale', {})
        require(set(scales) <= {'metal_scale', 'rough_scale'}, 'Unmapped material scales')
        for value in scales.values():
            require(isinstance(value, (int, float)) and not isinstance(value, bool)
                    and math.isfinite(value) and 0 <= value <= 2, 'Invalid material scale')
    for pid, item in spec['parts'].items():
        mapping = item['slotMaterials']
        require(set(mapping) == set(SLOTS[pid]), 'Incorrect material slot set: ' + pid)
        for slot, role in mapping.items():
            preserve = pid == 'part_02484' and slot in SOURCE_MATERIALS
            require(role == 'SRC' if preserve else role in spec['materials'],
                    'Original hull slots must stay SRC; other slots require a private role: ' + pid + '/' + slot)
    return {pid: list(slots) for pid, slots in SLOTS.items()}


def package_file(root, name):
    require(isinstance(name, str) and not Path(name).is_absolute(), 'Relative package path required')
    p = (root / name).resolve()
    require(p.is_relative_to(root.resolve()) and p.is_file(), 'Missing/escaping package file: ' + name)
    return p


def validate_package(root, spec, expected_manifest_sha):
    """Also exposed to CPU tests with a disposable package; no writes."""
    approved = validate_layout(spec)
    require(re.fullmatch(r'[0-9a-f]{64}', expected_manifest_sha or '') is not None, 'Full manifest SHA required')
    sums = package_file(root, 'SHA256SUMS.txt')
    require(sha(sums) == expected_manifest_sha, 'Manifest identity changed')
    entries = {}
    for line in sums.read_text('utf-8-sig').splitlines():
        if not line.strip():
            continue
        require(re.fullmatch(r'[0-9a-fA-F]{64}', line[:64]) is not None and len(line) > 66, 'Malformed checksum')
        p = package_file(root, line[64:].strip().removeprefix('*'))
        require(p not in entries, 'Duplicate checksum path')
        entries[p] = line[:64].lower()
    consumed = [package_file(root, 'data/candidate.json')]
    for channel, name in spec['textures'].items():
        p = package_file(root, name)
        require(p.suffix.lower() == '.png', 'PNG required: ' + channel)
        consumed.append(p)
    for item in spec['parts'].values():
        p = package_file(root, item['fbx'])
        require(p.suffix.lower() == '.fbx', 'FBX required')
        consumed.append(p)
    for p in consumed:
        require(p in entries and sha(p) == entries[p], 'Consumed input identity mismatch: ' + p.name)
    require(spec == json.loads(consumed[0].read_bytes()), 'In-memory specification differs from package')
    return approved


def validate_spec(spec, expected_manifest_sha):
    return validate_package(PACKAGE, spec, expected_manifest_sha)


def create_materials(expected_manifest_sha):
    # This private module instance has no shared global state with the old runner.
    loader = importlib.util.spec_from_file_location('_port408_pbr', LAB / 'Tools/Exterior406/material_adapter.py')
    adapter = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(adapter)
    adapter.HOST, adapter.PACKAGE, adapter.FOLDER = HOST, PACKAGE, FOLDER
    adapter.validate_spec = validate_spec
    return adapter.create_materials(expected_manifest_sha)


def binding_paths(pid, spec, actual_slots, private_paths):
    """Resolve the entire assignment before editing a mesh; order is native FBX order."""
    validate_layout(spec)
    require(pid in SLOTS and actual_slots == SLOTS[pid], 'Native slot names/order changed: ' + pid)
    paths = []
    for slot in actual_slots:
        role = spec['parts'][pid]['slotMaterials'][slot]
        if role == 'SRC':
            paths.append(SOURCE_MATERIALS[slot])
        else:
            p = private_paths.get(role, '')
            require(p.startswith(FOLDER + '/Materials/MI_') and '..' not in p, 'Private material outside isolation')
            paths.append(p)
    return paths


def bind_imported_mesh(mesh, pid, spec, approved, roles):
    import unreal as u
    require(Path(u.Paths.project_dir()).resolve() == HOST.resolve(), 'Isolated Exterior408Assets host required')
    require('-nullrhi' in u.SystemLibrary.get_command_line().lower(), 'CPU-only asset commandlet required')
    require(mesh.get_path_name().startswith(FOLDER + '/Meshes/'), 'Unexpected mesh namespace')
    require(approved == SLOTS, 'Unexpected approved layout')
    slots = [str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    paths = binding_paths(pid, spec, slots, {k: v.get_path_name().split('.')[0] for k, v in roles.items()})
    materials = [u.load_asset(p) for p in paths]
    require(all(isinstance(m, u.MaterialInterface) for m in materials), 'Missing isolated source/private material dependency')
    for i, material in enumerate(materials):
        mesh.set_material(i, material)
    require(u.EditorAssetLibrary.save_loaded_asset(mesh, False), 'Could not save isolated binding')
