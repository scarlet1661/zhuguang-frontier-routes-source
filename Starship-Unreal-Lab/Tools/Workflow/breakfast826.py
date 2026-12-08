"""Bind the cumulative breakfast overlay to the MAIN822 program and final Shipping image."""
from pathlib import Path
try:
    from .builds import digest, load
except ImportError:
    from builds import digest, load

EVIDENCE = Path('Automation/Evidence')
STUDY = EVIDENCE/'K01Breakfast826'
BASE = EVIDENCE/'K01DutyTablet822/normal'
SELECTION = (STUDY/'photography/matched.json').as_posix()
SELECTION_SHA = '29a97a9063663aa013c45a76b92c3858c607472b445bd7952444795bd0e90ea7'
PREVIOUS_VIEW_SHA = '1e7bb7cf57ff70480e7bd3e8a173205458e74ae3098ff12852aa6e24ef720a2a'
PAKS = 'WayfarerCandidate/Content/Paks/'


def release_files(root):
    study = root/STUDY
    assert digest(root/SELECTION) == SELECTION_SHA
    photographed = load(root/SELECTION)['cumulativeContainers']
    assert photographed == load(study/'mounted/files.json')
    base = load(root/BASE/'static.json')
    previous = load(root/EVIDENCE/'VesselSwitch821/normal/static.json')
    tablet = load(root/BASE.parent/'bundle/files.json')
    assert base['version'] == 822 and previous['version'] == 821
    combined = previous['hashes'] | {PAKS+n:h for n,h in tablet.items()}
    assert base['hashes'].keys() == combined.keys() and {
        n for n,h in combined.items() if h != base['hashes'][n]} == {'开始游玩.txt'}
    assert load(root/EVIDENCE/'K01Breakfast823/stage.json')['staticSHA'] == digest(root/BASE/'static.json')
    additions = {}
    for version in (823,824,825,826):
        origin = root/EVIDENCE/f'K01Breakfast{version}'
        cooked = load(origin/'bundle/files.json')
        assert cooked == load(origin/'stage.json')['delta']
        assert {Path(name).suffix for name in cooked} == {'.ucas','.utoc','.pak'} and len(cooked) == 3
        assert not additions.keys() & cooked.keys()
        additions.update(cooked)
    assert photographed == tablet | additions
    assert all(digest(study/'mounted'/name) == h for name,h in additions.items())
    return {PAKS+n:(study/'mounted'/n,h) for n,h in additions.items()}


def capture(root, height):
    study = root/STUDY
    assert height == 1080 and digest(root/SELECTION) == SELECTION_SHA
    current = load(root/SELECTION)
    prior = root/EVIDENCE/'K01Breakfast825/photography/matched.json'
    assert digest(prior) == PREVIOUS_VIEW_SHA and load(prior)['afterSHA'] == current['beforeSHA']
    for directory, review in ((prior.parent,load(prior)),(study/'photography',current)):
        folder = directory/'1080'
        frames = load(folder/'captures.json')
        inputs = load(folder/'inputs.json')
        phase = load(folder/'phase-110.json')
        safety = load(folder/'client-safety.json')
        assert frames['testOnly'] and frames['clientSha256'] == inputs['camera']
        assert frames['images'] == {'breakfast-close.png':review['afterSHA']}
        assert digest(folder/'breakfast-close.png') == review['afterSHA']
        assert frames['samples'] == [review['camera']] == phase['presentationMetrics']['samples']
        assert all(phase['presentationMetrics'][k] for k in ('passed','normalEntry','normalSessionUnchanged'))
        assert phase['passed'] and phase['actualPackagedClient'] and not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
        assert safety['exitCode'] == safety['windows'] == safety['endpoints'] == 0
        assert inputs['mount'] == digest(directory.parent/'mounted/files.json')
    return folder, frames


def native(root):
    study = root/STUDY
    stage = load(study/'stage.json')
    assert digest(study/'native-reopen.json') == stage['native']
    mesh = 'Content/Wayfarer/Meshes/batch_001_part_00180.uasset'
    assert digest(study/'native'/mesh) == stage['reopenedMeshPackage'] == load(root/SELECTION)['nativeMeshSHA']
    middle = root/EVIDENCE/'K01Breakfast825'
    assert digest(middle/'native'/mesh) == stage['baseMesh'] != stage['reopenedMeshPackage']
    assert digest(middle/'finish/source-check.json') == load(middle/'stage.json')['reopenedRGB']
    assert load(middle/'finish/source-check.json')['identicalToAuthoredPNG']
    for asset,sha in stage['reusedFoodAssets'].items():
        directory = middle if asset.endswith('_BC') else root/EVIDENCE/'K01Breakfast823/finish'
        assert digest(directory/'native/Content'/(asset[6:]+'.uasset')) == sha
    return dict(mesh=stage['reopenedMeshPackage'],foodMaterials=stage['reusedFoodAssets'],
                sourceRGB=digest(middle/'finish/source-check.json'),geometrySourceSHA=stage['authoredFBX'])
