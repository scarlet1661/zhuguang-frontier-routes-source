"""The specific B duty tablet container and its two approved full-HD Shipping views."""
from pathlib import Path
try:
    from .builds import digest, load
except ImportError:
    from builds import digest, load

STUDY = Path('Automation/Evidence/K01DutyTablet822')
BASELINE = Path('Automation/Evidence/VesselSwitch821/normal/static.json')
SELECTION_SHA = 'c22a016da7f52b951667c1b86428634b5c6840a4184087b5065a9485b747b5cf'
MATCHED_SHA = 'fd957693c8abd0ae12cb5c79bc1d1ad06f5bc128725a41676fea597d4380138b'


def release_files(root):
    study = root/STUDY
    assert digest(study/'stage.json') == SELECTION_SHA
    stage = load(study/'stage.json')
    assert stage['baseManifest'] == digest(root/BASELINE)
    bundle = study/'bundle'
    assert digest(bundle/'files.json') == stage['deltaManifest']
    entries = load(bundle/'files.json')
    assert entries == stage['delta']
    assert all(digest(bundle/name) == sha for name,sha in entries.items())
    return {'WayfarerCandidate/Content/Paks/'+name:(bundle/name,sha) for name,sha in entries.items()}


def capture(root, height):
    study = root/STUDY
    folder = study/'photography/after/1080'
    matched = study/'photography/matched.json'
    assert height == 1080 and digest(matched) == MATCHED_SHA
    captures = load(folder/'captures.json')
    assert captures == load(matched)['after'] and captures['testOnly']
    stage = load(study/'stage.json')
    inputs = load(folder/'inputs.json')
    assert inputs['delta'] == stage['deltaManifest'] and inputs['base'] == stage['baseManifest']
    assert inputs['camera'] == captures['clientSha256'] != stage['ordinaryShipping']
    phase = load(folder/'phase-110.json')
    assert phase['passed'] and phase['actualPackagedClient'] and phase['presentationMetrics']['normalEntry']
    assert phase['presentationMetrics']['samples'] == captures['samples']
    assert not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    safety = load(folder/'client-safety.json')
    assert safety['exitCode'] == safety['windows'] == safety['endpoints'] == 0
    assert all(digest(folder/name) == sha for name,sha in captures['images'].items())
    return folder, captures
