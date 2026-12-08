"""Match the final kitchen/dining capture to the reviewed meshes and gameplay source."""
try:
    from .builds import digest, load
    from .galley_dining820 import MOUNT_SHA
except ImportError:
    from builds import digest, load
    from galley_dining820 import MOUNT_SHA


STUDY = 'Automation/Evidence/K01BeddingStudy/galley-dining-b/mess-warming-c'
OBSERVER = '90f5f6f93dc849a6fc37c2c97bc787e16c471ddc50e591bfd36987ac63ec2e8b'
CAPTURES = {720:'1a1f282f629578bb24871f206c229ce2ab0c51a411492226caa5f5f319ef3ce7',
            1080:'c4de65147f079323b4004a96a122aaea41d1d3c87f692b60a9927d5fd2f0d19a'}


def gameplay_sources(root):
    frozen = root/STUDY/'observer/build.json'
    if digest(frozen) != '15e1315b7e2f63ed5bc2127b01cc7d486d96d763407f95ccce8897c6e48f42de':
        raise ValueError('Photographed build source manifest changed')
    old = load(root/'Automation/Evidence/K01Galley809/normal/static.json')['sourceHashes']
    frames = load(frozen)
    tested = frames['sourceHashes']
    audit = 'WayfarerRuntime/Private/WayfarerAssets382Audit.inl'
    changes = {n:s for n,s in tested.items() if old.get(n)!=s and n!=audit}
    if (frames['sha256'] != OBSERVER or tested.keys()!=old.keys() or len(changes)!=6
            or tested[audit]==old[audit]):
        raise ValueError('Unexpected difference between the observed and ordinary client')
    return changes


def capture(root, height):
    folder = root/STUDY/'hot-icon/shipping'/str(height)
    data = load(folder/'captures.json')
    phase = load(folder/'phase-110.json')
    inputs = load(folder/'inputs.json')
    measures = phase['presentationMetrics']
    if (digest(folder/'captures.json')!=CAPTURES[height] or inputs['bundle']!=MOUNT_SHA
            or not data['testOnly'] or data['clientSha256']!=OBSERVER or inputs['client']!=OBSERVER
            or not phase['passed'] or not phase['actualPackagedClient'] or phase['personalSaveAccessed']
            or not all(measures[key] for key in ('normalEntry','normalSessionUnchanged','actualBoundE','returnedOff'))
            or data['samples']!=measures['samples']
            or any(digest(folder/n)!=sha for n,sha in data['images'].items())):
        raise ValueError(f'Unmatched dining Shipping evidence at {height}p')
    return folder, data
