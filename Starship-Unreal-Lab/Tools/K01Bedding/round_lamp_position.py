"""Build a removable K-01 reading-light overlay from the shipped map's cooked exports."""
import hashlib
import json
import math
import shutil
import struct
import subprocess
import sys
from pathlib import Path


LAB = Path(__file__).resolve().parents[2]
STUDY = LAB / 'Automation/Evidence/K01BeddingStudy/berth-reading-lamp-c'
VERSIONS = {
    'original': (STUDY, 'light', 32, 'K01BerthLampPosition_797_P'),
    'calibrate': (STUDY, 'light-calibrated', 33, 'K01BerthLampCalibration_797_P'),
    'convex': (STUDY / 'convex-body', 'light', 35, 'K01BerthConvexLamp_798_P'),
    'reference': (STUDY / 'reference-fit', 'light', 37, 'K01BerthRoundDownlight_799_P'),
}
VERSION = sys.argv[1] if len(sys.argv) > 1 else 'original'
MODEL, LIGHT_FOLDER, ORDER, TITLE = VERSIONS[VERSION]
CALIBRATE = VERSION != 'original'
OUT = MODEL / LIGHT_FOLDER
CONTAINER = 'z' * ORDER + TITLE
PORT = Path('WayfarerCandidate/Content/Wayfarer/Maps/WayfarerPlay')
BUILD = Path('C:/Users/A/AppData/Local/Temp/WayfarerPackaging/20261031-182805-0c5b8b53')
COOK = BUILD / 'Saved/Cooked/Windows'
PAK = Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealPak.exe')
FLAGS = ['-unattended', '-NoCrashDialog', '-notraceserver', '-notracethreading', '-traceautostart=0']


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def tool(step, *args):
    with (OUT / (step + '.log')).open('wb') as log:
        subprocess.run([str(PAK), *map(str, args), *FLAGS, '-abslog=' + str(OUT / (step + '-engine.log'))],
                       cwd=OUT, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                       creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS,
                       check=True, timeout=120)


def extract(label, toc):
    dest = OUT / label
    dest.mkdir(exist_ok=True)
    tool(label, toc, '-Extract', dest, '-Filter=*/WayfarerPlay.*')
    results = {}
    for ext in ('.uheader', '.uexp'):
        found = list(dest.rglob('WayfarerPlay' + ext))
        assert len(found) == 1, (dest, ext, found)
        results[ext] = found[0]
    return results


def intensity_offset(header, exports, position, unity_light):
    # FZenPackageSummary / FExportMapEntry in UE5.8 AsyncLoading2.h, lines 302/377.
    start, end = struct.unpack_from('<II', header, 32)
    entry = struct.Struct('<QQIIQQQQQIB3x')
    rows = list(entry.iter_unpack(header[start:end]))
    component_index, = [i for i, row in enumerate(rows)
                         if row[0] <= position and position + 24 <= row[0] + row[1]]
    component = rows[component_index]
    parent = rows[component[4]]
    parent_data = exports[parent[0]:parent[0]+parent[1]]
    assert b'light_part_01315__HabitatOmniLight_1335\0' in parent_data
    expected = struct.pack('<ff', unity_light['range'] * 100, unity_light['intensity'] * 1000)
    component_data = exports[component[0]:component[0]+component[1]]
    assert component_data.count(expected) == 1, 'Cannot uniquely identify range and intensity on this light'
    offset = component[0] + component_data.index(expected) + 4
    return offset, dict(componentExport=component_index, ownerExport=component[4],
                        ownerLabel='light_part_01315__HabitatOmniLight_1335', componentSize=component[1],
                        intensityOffset=offset, importedRadius=round(unity_light['range'] * 100),
                        importedIntensityBefore=round(unity_light['intensity'] * 1000), importedIntensityAfter=10.4,
                        originalCd=1.04, newCd=0.0416)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ship = read(LAB / 'SourceData/ship.json')
    source = next(part for part in ship['parts'] if part['id'] == 'part_01315')
    photometry = next(light for light in ship['lights'] if light['id'] == source['id'])
    assert source['sourceId'] == 'n01335' and photometry['type'] == 'Point'
    old = [source['matrix'][i] * 100 for i in (11, 3, 7)]
    geometry = read(MODEL / 'geometry.json')['geometry']
    normal = geometry['lensNormal']
    distance = 2.5
    new = [p + distance * n / math.hypot(*normal) for p, n in zip(geometry['lensCentre'], normal, strict=True)]
    before, after = struct.pack('<3d', *old), struct.pack('<3d', *new)
    placement = dict(actor='light_part_01315', part=source['id'], baselineUEcm=old, locationUEcm=new,
                     lensCenterUEcm=geometry['lensCentre'], lensOutwardNormal=normal,
                     distanceInFrontCm=distance, lightType='Point', fixtureGeometrySha256=digest(MODEL / 'geometry.json'))
    release = read(LAB / 'Automation/Evidence/K01Bedding786/normal/static.json')
    key = 'WayfarerCandidate/Content/Paks/WayfarerCandidate-Windows.utoc'
    original = Path(release['root']) / key
    assert digest(original) == digest(BUILD / 'Saved/StagedBuilds/Windows' / key) == release['hashes'][key]
    if CALIBRATE:
        base = {ext: next((STUDY / 'light/installed-zen').rglob('WayfarerPlay' + ext))
                for ext in ('.uheader', '.uexp')}
        baseline = read(STUDY / 'light/map-diff.json')
        assert digest(base['.uheader']) == baseline['identicalZenHeader'] and digest(base['.uexp']) == baseline['beforeZenExport']
        assert digest(original) == baseline['originalContainer']
    else:
        base = extract('installed-zen', original)
    original_exp = base['.uexp'].read_bytes()
    assert original_exp.count(before) == 1 and after not in original_exp
    patched = bytearray(original_exp)
    pose_offset = original_exp.index(before)
    patched[pose_offset:pose_offset+24] = after
    properties = ['point light location']
    if VERSION == 'reference':
        from round_lamp_spot import convert, verify
        source_map = COOK / PORT
        native_header, patched, parameters = convert(source_map.with_suffix('.umap').read_bytes(),
            base['.uheader'].read_bytes(), original_exp, old, new)
        placement['lightType'] = 'Spot'
        placement['photometry'] = parameters
        properties = ['one lamp component and actor archetype, position, direction, cone, color and photometry']
    elif CALIBRATE:
        offset, audit = intensity_offset(base['.uheader'].read_bytes(), original_exp, pose_offset, photometry)
        struct.pack_into('<f', patched, offset, audit['importedIntensityAfter'])
        placement['photometry'] = audit
        properties.append('point light intensity')
    write(OUT / 'placement.json', placement)

    # Copy the cooked siblings. Repacking this export avoids loading and resaving the entire map.
    work = OUT / 'cooked/Windows'
    dest = work / PORT
    dest.parent.mkdir(parents=True, exist_ok=True)
    source_map = COOK / PORT
    if VERSION == 'reference':
        dest.with_suffix('.umap').write_bytes(native_header)
    else:
        shutil.copyfile(source_map.with_suffix('.umap'), dest.with_suffix('.umap'))
    source_exp = source_map.with_suffix('.uexp').read_bytes()
    assert source_exp == original_exp
    dest.with_suffix('.uexp').write_bytes(patched)
    response = OUT / 'map-files.txt'
    response.write_text(''.join(f'"{dest.with_suffix(ext)}" "../../../{PORT.with_suffix(ext).as_posix()}"\n'
                                for ext in ('.umap', '.uexp')), encoding='utf-8')
    bundle = OUT / 'bundle'
    bundle.mkdir(exist_ok=True)
    toc = bundle / (CONTAINER + '.utoc')
    commands = OUT / 'map-container.txt'
    commands.write_text(f'-Output="{toc}" -ContainerName={CONTAINER} -ResponseFile="{response}"\n', encoding='utf-8')
    meta = COOK / 'WayfarerCandidate/Metadata'
    tool('iostore', BUILD / 'WayfarerCandidate.uproject', '-CreateGlobalContainer=' + str(OUT / 'global.utoc'),
         '-CookedDirectory=' + str(work), '-Commands=' + str(commands), '-ScriptObjects=' + str(meta / 'scriptobjects.bin'),
         '-PackageStoreManifest=' + str(meta / 'packagestore.manifest'))
    tool('pak', bundle / (CONTAINER + '.pak'), '-Create=' + str(response))
    candidate = extract('isolated-zen', toc)
    candidate_exports=candidate['.uexp'].read_bytes()
    if VERSION == 'reference':
        identical=verify(base['.uheader'].read_bytes(), original_exp, candidate['.uheader'].read_bytes(),candidate_exports,parameters)
        header_review=dict(originalZenHeader=digest(base['.uheader']),candidateZenHeader=digest(candidate['.uheader']),otherExportsByteIdentical=identical,
                           lightActorTagPreserved=True,usingNativeSpotArchetype=True)
    else:
        assert candidate['.uheader'].read_bytes() == base['.uheader'].read_bytes(), 'Zen export names or metadata changed'
        header_review=dict(identicalZenHeader=digest(base['.uheader']))
    assert candidate_exports == patched, 'Unexpected changed scene bytes'
    write(OUT / 'map-diff.json', dict(**header_review,
          beforeZenExport=digest(base['.uexp']), afterZenExport=digest(candidate['.uexp']),
          beforeCookedExport=digest(source_map.with_suffix('.uexp')), afterCookedExport=digest(dest.with_suffix('.uexp')),
          positionOffsetInZen=pose_offset, coordinateFieldSize=24, propertyChanges=properties,
          originalContainer=digest(original), desktopBuild=786))
    write(bundle / 'files.json', {p.name: digest(p) for p in [toc, toc.with_suffix('.ucas'), toc.with_suffix('.pak')]})


if __name__ == '__main__':
    main()
