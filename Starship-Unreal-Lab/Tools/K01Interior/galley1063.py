"""Apply the H19 author maps to a private cook after the baseline material bake."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

from PIL import Image

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / 'Automation/Evidence/K01Interior1032'
AUTHOR = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-h19-galley-finish-calibration'
MANIFEST = 'd7a129689487f5b1cab9b505a02da4dffdf73c4369920675ecbb5fe39e92a2ef'
FAMILIES = {'coat': 'Coat1035', 'basin': 'Basin1032', 'glaze': 'Glaze1035'}
R2 = AUTHOR.parent / 'candidate-h19-door-glaze-r2'
R2_MANIFEST = 'd141c7e23f137d0bd3091663ef6b28e26508c55ea7b2028a9a6351c8cd2661a2'


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def apply_maps(folder):
    listing = AUTHOR / 'SHA256SUMS.txt'
    if digest(listing) != MANIFEST:
        raise ValueError('Author manifest changed')
    receipt = {}
    for family, finish in FAMILIES.items():
        manifest = json.loads((AUTHOR / family / 'manifest.json').read_bytes())
        for channel, entry in manifest['exported'].items():
            dest = folder / f'T_{finish}_{channel}.png'
            source = AUTHOR / entry['file']
            if source.name != dest.name or digest(source) != entry['sha256']:
                raise ValueError(source)
            with Image.open(source) as image:
                if image.mode != 'RGB' or list(image.size) != manifest['size']:
                    raise ValueError(f'Unexpected channel layout or dimensions: {source}')
            if digest(dest) != entry['replacesSHA256'] or dest.stat().st_nlink != 1:
                raise ValueError(f'Baseline texture mismatch or shared destination: {dest}')
            shutil.copyfile(source, dest)
            receipt[dest.name] = digest(dest)
            if receipt[dest.name] != entry['sha256']:
                raise ValueError(dest)
    (folder / 'galley-maps.json').write_text(json.dumps(dict(manifest=MANIFEST, maps=receipt), indent=2))


def apply_revision(folder):
    if digest(R2 / 'SHA256SUMS.txt') != R2_MANIFEST:
        raise ValueError('H19 R2 manifest changed')
    receipt = {}
    for family in ('coat', 'glaze'):
        manifest = json.loads((R2 / family / 'manifest.json').read_bytes())
        for channel in ('BaseColor', 'ORM', 'Normal'):
            entry = manifest['files'][channel]
            source = R2 / family / f'T_{FAMILIES[family]}_{channel}.png'
            dest = folder / source.name
            if source != R2 / entry['file'] or digest(source) != entry['sha256']:
                raise ValueError(source)
            if dest.stat().st_nlink != 1 or digest(dest) != manifest['rollback']['to63A'][channel]:
                raise ValueError(dest)
            with Image.open(source) as image:
                if image.mode != 'RGB' or list(image.size) != manifest['size']:
                    raise ValueError(source)
            shutil.copyfile(source, dest)
            receipt[dest.name] = digest(dest)
            if receipt[dest.name] != entry['sha256']:
                raise ValueError(dest)
    (folder / 'galley-r2-maps.json').write_text(json.dumps(dict(manifest=R2_MANIFEST, maps=receipt), indent=2))


def stage(zone):
    if not zone.isalnum() or not zone.startswith('H08R3DHab14') or not zone.endswith(('63A', '66A')):
        raise ValueError(zone)
    before, after = OUT / zone[:-3], OUT / zone
    cooked = json.loads((before / 'cooked.json').read_bytes())
    if digest(before / 'K01-helm.glb') != cooked['glb']:
        raise ValueError('Staged geometry does not match cooked baseline')
    after.mkdir(exist_ok=True)
    for name in ('changes.json', 'K01-helm.glb', 'runtime.json', 'source-map.json', 'materials-source.json',
                 'degenerate-source.json', 'selection.json', 'screen-planes.json', 'source-lights.json'):
        source, dest = before / name, after / name
        if not dest.exists():
            dest.hardlink_to(source)
        if not source.samefile(dest):
            raise ValueError(dest)


if __name__ == '__main__':
    stage(sys.argv[1])
