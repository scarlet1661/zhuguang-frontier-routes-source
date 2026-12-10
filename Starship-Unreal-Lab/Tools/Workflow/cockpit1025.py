"""Release the R34 native cockpit round on the installed R22 production program (MAIN1025).

R24 to R34 were kept as isolated native rounds. This policy carries the selected round, native-r34, to the desktop
program: the same Shipping executable, three cockpit containers and the cockpit runtime assembly, nothing else.
The release photographs are taken from the staged program itself (see Tools/K01HelmIntegration/offline/r34_desktop.py).
"""
from pathlib import Path

try:
    from . import acceptance, plan
    from .builds import LAB, digest, load, write
except ImportError:
    import acceptance, plan
    from builds import LAB, digest, load, write

VERSION = 1025
OUT = Path('Automation/Evidence/IntegratedDeparture')
BASE = OUT / 'normal-r22'
NORMAL = OUT / 'normal-r34'
ART = Path('Automation/Evidence/K01HelmIntegration')
NATIVE = ART / 'native-r34'
PHOTOS = NATIVE / 'release'
OFFLINE = Path('Automation/Evidence/K01HelmOffline/R34')
MASK_REVIEW = Path('Automation/WorkRelay/art-reviews/ZG-ART-K01-R32I-FOOTWELL-DECK-SLAB-FINAL.json')
STAGE = Path('Builds/Wayfarer-Playable-1025/Windows')
EXE = 'WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
CONFIG = 'WayfarerCandidate/Content/Vessels/K01/flightdeck.json'
PAKS = 'WayfarerCandidate/Content/Paks/'
HASH = 'ef92591f1a71e190bc66bd2bed9e113b3a3b72e0c6eb980889980580edf57cac'
STATIC_HASH = 'abb6c501e9b300944b9046a68453a116b8a9a293a2275d95447a8f28bc37c60c'
INSTALLED_HASH = 'af0630c3a3f4dcc8be0283ec702b77f0081786c4f7374ebe92806e38ac13c0b8'
SOURCE_HASH = '5a40f76d8d819e47e901e8f3a716e392f81d6c32782831988ae5f5ad76106d24'
RULES = ['Tools/Workflow/cockpit1025.py', 'Tools/Workflow/plan.py', 'Tools/Workflow/acceptance.py',
         'Tools/Workflow/planned_release.py', 'Tools/Flight275/playable.py',
         'Tools/K01HelmIntegration/offline/r34_desktop.py', 'Tools/K01HelmIntegration/offline/r34_native.py',
         'Tools/K01HelmIntegration/offline/r34_intake.py', 'Tools/K01HelmIntegration/r8_capture.py',
         'Tools/K01HelmIntegration/native/build_native.py', 'Tools/K01HelmIntegration/native/ue_footwell_light.py']
# Every emitted original is reviewed: the surfaces R32 to R34 changed, the footwell mask, and the pilot's own view.
VIEWS = {1080: ('whole', 'overhead', 'wall-starboard', 'deck-tread', 'rear-starboard', 'card', 'lamp-close',
                'strip-low', 'feet', 'pilot', 'windscreen', 'pilot-workspace-clean'),
         720: ('whole', 'overhead', 'pilot-workspace-clean')}
PASSAGE = {'ordinary title continue', 'capsule sweeps the open original cabin doorway',
           'original seat and automatic K01 installation', 'leave and retake original seat'}


def files(root):
    evidence = [BASE/'static.json', BASE/'installed.json', BASE/'acceptance-verified.json',
                OFFLINE/'K01-R34.blend', OFFLINE/'assembly-A.json', OFFLINE/'changes-r34.json',
                NATIVE/'cooked.json', NATIVE/'reimport-verified.json', NATIVE/'shipping-flightdeck.json',
                NATIVE/'isolated-shipping.json', NATIVE/'footwell-light.json', MASK_REVIEW]
    return [p.as_posix() for p in evidence] + RULES


def replacements(root):
    """The four program files this release replaces, each tied to the accepted isolated round."""
    before = load(root/BASE/'static.json')
    published = load(root/BASE/'installed.json')
    if (digest(root/BASE/'static.json') != STATIC_HASH or digest(root/BASE/'installed.json') != INSTALLED_HASH
            or before['version'] != 1012 or not published['installed'] or published['hashes'] != before['hashes']
            or before['hashes'][EXE] != HASH):
        raise ValueError('MAIN1025 requires the installed R22 desktop program')
    native = root/NATIVE
    cook, reimport, isolated = (load(native/n) for n in ('cooked.json', 'reimport-verified.json', 'isolated-shipping.json'))
    assembly = load(root/OFFLINE/'assembly-A.json')
    changes = load(root/OFFLINE/'changes-r34.json')
    if (digest(root/OFFLINE/'K01-R34.blend') != SOURCE_HASH or assembly['sha256'] != SOURCE_HASH
            or changes['sha256'] != SOURCE_HASH or cook['source'] != SOURCE_HASH or reimport['source'] != SOURCE_HASH
            or not reimport['passed'] or reimport['edits'] != changes['changes']
            or reimport['geometry'] != cook['glbSHA256'] or digest(native/'K01-helm.glb') != cook['glbSHA256']):
        raise ValueError('R34 editable source, native import and cooked geometry differ')
    old = load(Path(before['root'])/CONFIG)
    new = load(native/'shipping-flightdeck.json')
    if (dict(new, modules=[]) != dict(old, modules=[]) or not new['modules']
            or not len(new['modules']) == len(old['modules']) == cook['modules']
            or any({k: v for k, v in a.items() if k != 'triangles'} != {k: v for k, v in b.items() if k != 'triangles'}
                   for a, b in zip(old['modules'], new['modules']))):
        raise ValueError('A cockpit mount, role, instrument or original travel path changed')
    selections = {CONFIG: (native/'shipping-flightdeck.json', digest(native/'shipping-flightdeck.json'))}
    for name, row in cook['patch'].items():
        path = native/'cooked_patch'/name
        if digest(path) != row['sha256']:
            raise ValueError('Changed native container ' + name)
        selections[PAKS + name] = (path, row['sha256'])
    if len(selections) != 4 or not selections.keys() <= before['hashes'].keys():
        raise ValueError('Expected three cockpit containers and the runtime assembly')
    # The isolated round photographed exactly this executable and these four files with the passage and seat checks.
    if (not isolated['passed'] or isolated['client'] != HASH or isolated['baseline'] != 'normal-r22'
            or isolated['geometry'] != cook['glbSHA256']
            or isolated['replaced'] != {k: sha for k, (_, sha) in selections.items()}):
        raise ValueError('The isolated R34 acceptance covers another payload')
    mask = load(native/'footwell-light.json')
    if mask.get('floorSlab', {}).get('halfExtentsCm') != [31.0, 90.0, 20.0]:
        raise ValueError('Expected the reviewed footwell deck mask')
    review = load(root/MASK_REVIEW)
    if review.get('error') or not str(review.get('answer') or '').strip():
        raise ValueError('The footwell mask has no actual Max review')
    return selections


def verify_program(root, static, build):
    before = load(root/BASE/'static.json')
    paths = replacements(root)
    dest = root/STAGE
    expected = dict(before, version=VERSION, root=str(dest), exe=str(dest/EXE), launcher=str(dest/'逐光.exe'),
                    hashes={**before['hashes'], **{key: sha for key, (_, sha) in paths.items()}})
    if (static != expected or any(digest(dest/k) != sha for k, (_, sha) in paths.items())
            or build['normalExecutableSHA'] != HASH or digest(dest/EXE) != HASH):
        raise ValueError('MAIN1025 is not the installed R22 program with only the R34 cockpit selection replaced')


def camera_record(root, height):
    folder = root/PHOTOS/'haven'/str(height)
    receipt, raw, installed = (load(folder/s) for s in ('player-camera.json', 'phase-108.json', 'installation.json'))
    geom = load(root/NATIVE/'cooked.json')
    result = raw['presentationMetrics']
    samples = {s['view']: s for s in result['samples']}
    names = VIEWS[height]
    if (set(samples) != set(names) or installed['package'] != 'native-r34'
            or {n + '.png' for n in names} != receipt['screenshots'].keys()
            or installed['views'] != receipt['screenshots'] or receipt['height'] != height
            or installed['client'] != HASH or receipt['clientSHA256'] != HASH
            or installed['geometry'] != geom['glbSHA256'] or receipt['geometry'] != geom['glbSHA256']
            or result['modules'] != geom['modules'] or result['missing']
            or receipt['rawSHA256'] != digest(folder/'phase-108.json') or not raw['actualPackagedClient']
            or not raw['passed'] or not raw['checks'] or not all(c['pass'] for c in raw['checks'])
            or not PASSAGE <= {c['name'] for c in raw['checks']}
            or any(raw[k] for k in ('nativeWindow', 'personalSaveAccessed', 'osInput'))
            or any(digest(folder/k) != h for k, h in receipt['screenshots'].items())
            or load(folder/'staged-program.json') != dict(root=str(root/STAGE), rawSHA256=receipt['rawSHA256'],
                                                          staticSHA256=digest(root/NORMAL/'static.json'))):
        raise ValueError('MAIN1025 release photographs changed or were not taken from the staged program')
    return dict(passed=True, normalEntry=all(s['dock'] == 'haven' for s in samples.values()), helmActive=True,
                sha256=HASH, pid=None, osInput=False, personalSaveAccessed=False, nativeWindows=0, testOnly=False,
                resolution=[height*16//9, height], output=str(folder), geometry=receipt['geometry'],
                rawSHA256=receipt['rawSHA256'], screenshots=receipt['screenshots'])


def freeze(root=LAB):
    out = root/NORMAL
    p = plan.create(files(root), task=f'MAIN{VERSION}', publish=True, surfaces=4, baseline=BASE/'static.json',
                    scope_review='Installed R22 client with the reviewed R34 native cockpit round: three cockpit '
                                 'containers and the runtime assembly; executable, sources and config unchanged.',
                    root=root)
    for name, data in [('acceptance-plan.json', p), ('capture-plan.json',
                       [dict(height=h, state=n) for h, names in VIEWS.items() for n in names])]:
        path = out/name
        if path.exists() and load(path) != data:
            raise ValueError('Frozen MAIN1025 plan changed: ' + name)
        if not path.exists():
            write(path, data)
    lock = acceptance.freeze(out, VERSION, root)
    build = dict(version=VERSION, testOnly=False, hostRestored=True, normalExecutableSHA=HASH,
                 acceptancePlanSHA256=lock['planSHA256'])
    verify_program(root, load(out/'static.json'), build)
    write(out/'plan.json', build)
    return p, lock


def finish(root, judgement, review):
    out = root/NORMAL
    p, lock = freeze(root)
    if not judgement.strip() or review['status'] != 'reviewed' or not review['maxReviewed']:
        raise ValueError('MAIN1025 needs the main developer judgement of the photographs and the actual Max review')
    checks, images = {}, []
    def bind(name, path, field):
        checks[name] = dict(receipt=str(path), sha256=digest(path), assertions=['/' + field])
    for h in VIEWS:
        cam = camera_record(root, h)
        path = out/f'client{h}.json'
        write(path, cam)
        bind(f'affected-client-{h}', path, 'helmActive')
        if h == 1080:
            bind('normal-entry', path, 'normalEntry')
        for name, sha in cam['screenshots'].items():
            images.append(dict(state=Path(name).stem, height=h, path=str(Path(cam['output'])/name),
                               sha256=sha, sourceReceipt=str(path)))
    for check, name, extra, fact in [('focused-native', 'native.json', {'sourceHashes': p['sourceHashes']}, 'geometryVerified'),
                                     ('workflow-tests', 'workflow.json', {'inputHashes': p['inputs']}, 'allInputsVerified')]:
        path = out/name
        write(path, dict(passed=True, **extra, **{fact: True}))
        bind(check, path, fact)
    if set(checks) != p['requiredChecks'].keys():
        raise ValueError(('Unexpected acceptance checks for the cockpit content update', sorted(p['requiredChecks'])))
    visual = out/'visual-review.json'
    write(visual, dict(passed=True, sha256=HASH, images=images, judgement=judgement, maxReview=review))
    write(out/'acceptance.json', dict(planSHA256=lock['planSHA256'], checks=checks, visualReview=str(visual)))
    write(out/'acceptance-verified.json', acceptance.verify(out, VERSION, root))
