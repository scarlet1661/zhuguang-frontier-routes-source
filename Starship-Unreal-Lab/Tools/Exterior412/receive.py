"""Read-only MAIN412 delivery gate and isolated import plan; never launches Unreal.

Keep the author's existing candidate.json shape. One new shoulder material,
the already installed port material for the cowl. Output is engineering data,
not an import/reopen or visual acceptance receipt.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path, PureWindowsPath
import re

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
PACKAGE = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-starboard-section-p0'
CONTRACT = LAB / 'Docs/ArtContracts/ART-K01-01-starboard-section-main412.json'
INTEGRATION = LAB / 'Docs/ArtContracts/ART-K01-01-starboard-integration-main412.json'
OUT = LAB / 'Automation/Evidence/Exterior412/receive'
SLOTS = {'part_02488': ['mat_0237', 'mat_0239'], 'part_02479': ['mat_0239', 'mat_0237']}
CHANNELS = {'bc': ('BaseColor', 'sRGB', 'TC_DEFAULT', 'T_K01Starboard_BC'),
            'orm': ('ORM', 'linear', 'TC_MASKS', 'T_K01Starboard_ORM'),
            'n': ('Normal', 'linear', 'TC_NORMALMAP', 'T_K01Starboard_Normal')}
PARENT = '/Game/Exterior408/Materials/M_K01_Surface'
LEFT_TEXTURES = {'bc': 'T_K01Port_BC.png', 'orm': 'T_K01Port_ORM.png'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text('utf-8-sig'))


def package_file(root, name):
    require(isinstance(name, str) and bool(name), 'Empty package path')
    windows = PureWindowsPath(name)
    require(not windows.drive and not windows.root and '..' not in windows.parts
            and ':' not in name, 'Package path must stay relative: ' + name)
    path = (root / name).resolve()
    require(path.is_relative_to(root.resolve()) and path.is_file(), 'Missing/escaping package file: ' + name)
    return path


def inventory(root, digest):
    require(re.fullmatch('[0-9a-f]{64}', digest or ''), 'Full reviewed manifest SHA required')
    sums = package_file(root, 'SHA256SUMS.txt')
    require(sha(sums) == digest, 'Manifest identity changed')
    entries = {}
    for line in sums.read_text('utf-8-sig').splitlines():
        if not line.strip():
            continue
        require(len(line) > 66 and re.fullmatch('[0-9a-fA-F]{64}', line[:64]), 'Malformed checksum entry')
        name = line[64:].strip().removeprefix('*')
        path = package_file(root, name)
        require(path not in entries and sha(path) == line[:64].lower(), 'Duplicate/changed frozen file: ' + name)
        entries[path] = line[:64].lower()
    actual = {p.resolve() for p in root.rglob('*') if p.is_file()}
    require(actual == set(entries) | {sums}, 'Frozen package contains unlisted files')
    return entries


def normalize(spec):
    """Accept the existing flat format or the author's per-material draft format.

    Legacy work-relative reuse hints never grant a filesystem read: the reused
    role resolves only to MAIN412's pinned left material and source hashes.
    """
    import copy
    result = copy.deepcopy(spec)
    roles = result['materials']
    shoulder = result['parts'].get('part_02488', {}).get('slotMaterials', {})
    names = set(shoulder.values())
    require(len(names) == 1, 'Shoulder slots must share one private instance')
    role = next(iter(names))
    require(role != 'K01Port' and role in roles, 'Shoulder must not overwrite/reuse the left atlas')
    own = roles[role]
    nested = {k: own[k] for k in CHANNELS if k in own}
    if 'textures' not in result:
        result['textures'] = nested
    elif nested:
        require(result['textures'] == nested, 'Conflicting flat/per-material texture declarations')
    for name, settings in roles.items():
        allowed = {'cyclesScale', 'instance', 'parent', 'reused', 'bc', 'orm', 'n'}
        require(set(settings) <= allowed, 'Unsupported material controls')
        expected_instance = 'MI_K01Port' if name == 'K01Port' else 'MI_K01StarboardShoulder'
        require(settings.get('instance', expected_instance) == expected_instance, 'Unexpected material instance')
        require(settings.get('parent', PARENT) == PARENT, 'Unexpected material parent')
        require(settings.get('reused', name == 'K01Port') is (name == 'K01Port'), 'Incorrect material reuse flag')
        if name == 'K01Port':
            for channel in set(CHANNELS) & set(settings):
                require(channel in LEFT_TEXTURES, 'Reused cowl cannot add a normal map')
                reference = settings[channel]
                expected = 'candidate-port-section-p0/textures/' + LEFT_TEXTURES[channel]
                require(isinstance(reference, str) and
                        re.fullmatch(r'(?:\.\./)*' + re.escape(expected), reference.replace('\\', '/')),
                        'Unknown left texture reference')
        roles[name] = {'cyclesScale': settings.get('cyclesScale', {})}
    return result


def layout(spec):
    spec = normalize(spec)
    require(set(spec['parts']) == set(SLOTS), 'Exactly two approved starboard parts required')
    require({'bc', 'orm'} <= set(spec['textures']) <= set(CHANNELS), 'One BC/ORM set; optional normal only')
    roles = spec['materials']
    require(bool(roles), 'Missing private shoulder material')
    for pid, item in spec['parts'].items():
        mapping = item['slotMaterials']
        require(set(mapping) == set(SLOTS[pid]), 'Material slot coverage changed: ' + pid)
    shoulder = spec['parts']['part_02488']['slotMaterials']
    require(len(set(shoulder.values())) == 1, 'Shoulder slots must share one private instance')
    role = next(iter(shoulder.values()))
    require(role != 'K01Port' and role in roles, 'Shoulder must not overwrite/reuse the left atlas')
    require(set(spec['parts']['part_02479']['slotMaterials'].values()) == {'K01Port'}, 'Cowl must reuse K01Port')
    require(set(roles) <= {role, 'K01Port'}, 'Unexpected material role')
    for name, settings in roles.items():
        require(re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,63}', name), 'Unsafe material role')
        require(set(settings) <= {'cyclesScale'}, 'Unsupported material controls')
        scales = settings.get('cyclesScale', {})
        require(set(scales) <= {'metal_scale', 'rough_scale'}, 'Unsupported material scales')
        for value in scales.values():
            require(isinstance(value, (int, float)) and not isinstance(value, bool)
                    and math.isfinite(value) and 0 <= value <= 2, 'Invalid material scale')
        require(name != 'K01Port' or all(v == 1 for v in scales.values()), 'Reused left material cannot be retuned')
    return role


def binding_paths(pid, actual_slots):
    require(pid in SLOTS and actual_slots == SLOTS[pid], 'Native slot names/order changed')
    material = ('/Game/Exterior412/Materials/MI_K01StarboardShoulder' if pid == 'part_02488'
                else '/Game/Exterior408/Materials/MI_K01Port')
    return [material] * len(actual_slots)


def prepare(root, digest):
    """Pure CPU reader, also usable with a disposable synthetic package in check.py."""
    entries = inventory(root, digest)
    original_spec = read(package_file(root, 'data/candidate.json'))
    spec = normalize(original_spec)
    role = layout(spec)
    parts = []
    for pid, item in spec['parts'].items():
        path = package_file(root, item['fbx'])
        require(path in entries and path.suffix.lower() == '.fbx', 'Missing checked FBX')
        parts.append({'id': pid, 'file': str(path), 'sha256': entries[path], 'slots': SLOTS[pid],
                      'materials': binding_paths(pid, SLOTS[pid]),
                      'destination': '/Game/Exterior412/Meshes/batch_013_' + pid})
    textures = []
    for channel, name in spec['textures'].items():
        path = package_file(root, name)
        require(path in entries and path.suffix.lower() == '.png', 'Missing checked PNG')
        parameter, color, compression, asset = CHANNELS[channel]
        textures.append({'channel': channel, 'parameter': parameter, 'file': str(path),
                         'sha256': entries[path], 'colorSpace': color, 'compression': compression,
                         'destination': '/Game/Exterior412/Textures/' + asset})
    normal = 'n' in spec['textures']
    return {'candidateManifestSha256': digest, 'packageIdentityPassed': True, 'files': len(entries) + 1,
            'parts': parts, 'textures': textures, 'shoulderRole': role,
            'shoulderScales': spec['materials'][role].get('cyclesScale', {}),
            'parent': PARENT,
            'authorTextureLayout': 'flat' if 'textures' in original_spec else 'per-material',
            'newAssetCount': 5 if not normal else None,
            'requiresNormalParentAdaptation': normal,
            'normalNote': 'The existing parent has no Normal input. Do not silently drop the map or edit the left parent; review a private parent extension first.' if normal else None,
            'bindingPlanReady': not normal, 'nativeImportReady': False,
            'nativeExecuted': False, 'gpuVerified': False, 'installed': False,
            'scope': 'File identity and binding plan only; geometry, image contents, native import and visual quality pending.'}


def production(digest):
    contract, integration = read(CONTRACT), read(INTEGRATION)
    require(sha(CONTRACT) == integration['contract']['sha256'], 'Contract identity changed')
    require(PACKAGE == ROOT / contract['output'], 'Unexpected delivery directory')
    require(PACKAGE.resolve() == PACKAGE.absolute(), 'Linked delivery directory refused')
    for path, expected in integration['existingResourcesVerified'].items():
        require(sha(LAB / path) == expected, 'Installed baseline changed: ' + path)
    for item in contract['materials']['reusedAuthorFiles']:
        # These are engineering-owned, pinned contract paths, not author path hints.
        path = (ROOT / item['path']).resolve()
        require(path.is_relative_to(ROOT.resolve()) and sha(path) == item['sha256'], 'Approved reuse source changed')
    result = prepare(PACKAGE, digest)
    result['contractSha256'] = sha(CONTRACT)
    result['reusedNativeFiles'] = {p: h for p, h in integration['existingResourcesVerified'].items()
                                   if '/Meshes/' not in p}
    destination = OUT / digest / 'input-plan.json'
    require(not destination.exists(), 'Existing receipt retained; reuse instead of overwriting')
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', 'utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sha')
    args = parser.parse_args()
    if not (PACKAGE / 'SHA256SUMS.txt').is_file():
        print(json.dumps({'status': 'awaiting-frozen-candidate', 'path': str(PACKAGE),
                          'nativeExecuted': False, 'gpuVerified': False}, ensure_ascii=False))
    else:
        require(args.sha is not None, 'Delivery exists: supply its reviewed SHA, never auto-trust it')
        result = production(args.sha)
        print(json.dumps({k: result[k] for k in ['packageIdentityPassed', 'files', 'newAssetCount',
                                                'requiresNormalParentAdaptation', 'nativeExecuted']}, ensure_ascii=False))
