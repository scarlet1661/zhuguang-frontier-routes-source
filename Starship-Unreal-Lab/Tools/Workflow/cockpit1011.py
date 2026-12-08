"""Release the edited flight-deck geometry on the published R17 production program."""
from pathlib import Path

try:
    from . import acceptance, plan
    from .builds import digest, load, safe, write
except ImportError:
    import acceptance, plan
    from builds import digest, load, safe, write


OUT = Path('Automation/Evidence/IntegratedDeparture')
BASE = OUT / 'normal-r17'
NORMAL = OUT / 'normal-r18'
ART = Path('Automation/Evidence/K01HelmIntegration')
MODEL = ART / 'craft-r18/assembly.json'
NATIVE = ART / 'native-r18'
STAGE = Path('Builds/Wayfarer-Playable-1011/Windows')
EXE = 'WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
CONFIG = 'WayfarerCandidate/Content/Vessels/K01/flightdeck.json'
HASH = 'ef92591f1a71e190bc66bd2bed9e113b3a3b72e0c6eb980889980580edf57cac'
STATIC_HASH = '21df552b2cdc08fe0088bb811e723ada53f8715aba4301c10fab183cc3c9219d'
INSTALLED_HASH = '0d6c9e99a2b082d05066f9ab059ffbc55e4df20d8960a6f103bb53b40f3e7651'
RULES = ['Tools/Workflow/cockpit1011.py', 'Tools/Workflow/plan.py', 'Tools/Workflow/acceptance.py',
         'Tools/Flight275/playable.py', 'Tools/IntegratedDeparture/cockpit_r18.py',
         'Tools/IntegratedDeparture/cockpit_r18_views.py', 'Tools/IntegratedDeparture/stage_r13.py',
         'Tools/K01HelmIntegration/native/reimport_modules.py', 'Tools/K01HelmIntegration/native/export_repaired_modules.py',
         'Tools/K01HelmIntegration/craft/verify_install_fit.py','Tools/K01HelmIntegration/fit/heel_contact.py',
         'Tools/IntegratedDeparture/desktop_cockpit_repair.py']
VIEWS = {1080: ('pilot-workspace-clean', 'over-shoulder-clean', 'port-hand-clean', 'starboard-hand-clean',
                'port-screen-pillar', 'starboard-screen-pillar', 'seat-back-clean', 'heels-clean', 'look-roof', 'look-aft',
                'roof-hatch-clean'),
         720: ('pilot-workspace-clean',)}


def files(root):
    editable = safe(Path(load(root / MODEL)['source']), root)
    return [s.as_posix() for s in (BASE/'installed.json', BASE/'static.json', MODEL, editable.relative_to(root),
            NATIVE/'cooked.json', NATIVE/'installed-fit.json', NATIVE/'reimport-verified.json', NATIVE/'shipping-flightdeck.json')]+RULES


def roof_retirements(root, model):
    names = model['retireVisuals']
    allowed = {'part_02282', *(f'part_{n:05d}' for n in range(1232,1238))}
    actors = {r['actor']:r for r in load(root/'SourceData/runtime-bindings.json')['actors']}
    if len(names) != len(allowed) or set(names) != allowed or any(actors[n]['kind'] != 'visual'
            or actors[n]['mechanism'] or actors[n]['collisionEnabled'] or actors[n]['blocksPawn'] for n in names):
        raise ValueError('Expected the seven original non-interactive overhead display meshes')
    return names


def replacements(root):
    before = load(root / BASE / 'static.json')
    baseline = load(root / ART / 'native-r17/cooked.json')
    old = load(root / BASE / 'installed.json')
    if (digest(root / BASE / 'static.json') != STATIC_HASH or digest(root / BASE / 'installed.json') != INSTALLED_HASH
            or before['version'] != 1010 or not old['installed'] or old['hashes'] != before['hashes']):
        raise ValueError('Published R17 baseline changed')
    authored = load(root / MODEL)
    native = root / NATIVE
    cook, fit, rep = (load(native / file) for file in ('cooked.json','installed-fit.json','reimport-verified.json'))
    if (digest(safe(Path(authored['source']), root)) != authored['sha256'] or authored['sha256'] != cook['source']
            or authored['baseSourceSHA256'] != baseline['source'] or rep['originalGeometry'] != baseline['glbSHA256']
            or not rep['passed'] or rep['edits'] != authored['changes'] or rep['geometry'] != cook['glbSHA256']
            or fit['compiledSourceGLB'] != rep['geometry'] or fit['intersections']
            or set(fit['addedParts']) != {x['object'] for x in authored['changes'] if x['action'] != 'remove'}
            or min(fit['closestDoorSweptBoundsCm'].values()) <= 0):
        raise ValueError('R18 model, fit or native import differs from its manifest')
    prev = load(Path(before['root']) / CONFIG)
    active = load(native / 'shipping-flightdeck.json')
    changes = {r['module'] for r in authored['changes']}
    retired = roof_retirements(root, authored)
    if (set(retired) & set(prev['retire']) or active['retire'] != prev['retire'] + retired
            or dict(active, modules=[], retire=[]) != dict(prev, modules=[], retire=[])
            or not len(active['modules']) == len(prev['modules']) == cook['modules']
            or any(b != (dict(a, triangles=b['triangles']) if a['name'] in changes else a)
                   for a, b in zip(prev['modules'], active['modules']))):
        raise ValueError('A mount, instrument, original travel path or lamp changed')
    selections = {CONFIG: (native / 'shipping-flightdeck.json', digest(native / 'shipping-flightdeck.json'))}
    for name, row in cook['patch'].items():
        path = native / 'cooked_patch' / name
        if digest(path) != row['sha256']:
            raise ValueError('Changed native container ' + name)
        selections['WayfarerCandidate/Content/Paks/' + name] = (path, row['sha256'])
    if len(selections) != 4 or not selections.keys() <= before['hashes'].keys():
        raise ValueError('Expected three cockpit containers and its runtime assembly')
    return selections


def verify_program(root, static, build):
    before = load(root / BASE / 'static.json')
    paths = replacements(root)
    dest = root / STAGE
    expected = dict(before, version=1011, root=str(dest), exe=str(dest / EXE), launcher=str(dest / '逐光.exe'),
                    hashes={**before['hashes'], **{key: sha for key, (_, sha) in paths.items()}})
    if (static != expected or any(digest(dest / k) != sha for k, (_, sha) in paths.items())
            or build['normalExecutableSHA'] != HASH or digest(dest / EXE) != HASH):
        raise ValueError('R18 is not the scoped ordinary R17 production program with the selected cockpit updates')


def camera_record(root, height):
    folder = root / ART / 'craft-r18/r18/haven' / str(height)
    receipt, raw, installed = (load(folder / s) for s in ('player-camera.json','phase-108.json','installation.json'))
    geom = load(root / NATIVE / 'cooked.json')
    result = raw['presentationMetrics']
    samples = {s['view']: s for s in result['samples']}
    if (set(samples) != set(VIEWS[height]) or installed['package'] != 'native-r18'
            or {s+'.png' for s in samples} != receipt['screenshots'].keys()
            or installed['views'] != receipt['screenshots'] or receipt['height'] != height
            or installed['client'] != HASH or receipt['clientSHA256'] != HASH or installed['geometry'] != geom['glbSHA256']
            or receipt['geometry'] != geom['glbSHA256'] or result['modules'] != geom['modules'] or result['missing']
            or receipt['rawSHA256'] != digest(folder/'phase-108.json') or not raw['actualPackagedClient'] or not raw['passed']
            or not raw['checks'] or not all(c['pass'] for c in raw['checks'])
            or any(raw[k] for k in ('nativeWindow','personalSaveAccessed','osInput'))
            or any(digest(folder/k) != h for k,h in receipt['screenshots'].items())):
        raise ValueError('R18 ordinary shipping camera evidence changed')
    return dict(passed=True, normalEntry=all(s['dock']=='haven' for s in samples.values()), helmActive=True, sha256=HASH,
                pid=None, osInput=False, personalSaveAccessed=False, nativeWindows=0, testOnly=False,
                resolution=[height*16//9,height], output=str(folder), geometry=receipt['geometry'],
                rawSHA256=receipt['rawSHA256'], screenshots=receipt['screenshots'])


def freeze(root):
    out = root / NORMAL
    p = plan.create(files(root), task='MAIN1011', publish=True, surfaces=4, baseline=BASE/'static.json',
                    scope_review='Installed R17 client with editable cockpit model refinements.', root=root)
    for name, data in [('acceptance-plan.json', p), ('capture-plan.json',
            [dict(height=h,state=name) for h,names in VIEWS.items() for name in names])]:
        path = out / name
        if path.exists() and load(path) != data:
            raise ValueError('Frozen cockpit plan changed: '+name)
        if not path.exists():
            write(path, data)
    lock = acceptance.freeze(out, 1011, root)
    build = dict(version=1011, testOnly=False, hostRestored=True, normalExecutableSHA=HASH,
                 acceptancePlanSHA256=lock['planSHA256'])
    verify_program(root, load(out/'static.json'), build)
    write(out/'plan.json', build)
    return p, lock


def finish(root, judgement, max_review):
    out = root / NORMAL
    p, lock = freeze(root)
    if not judgement.strip() or max_review['status'] != 'reviewed' or not max_review['maxReviewed']:
        raise ValueError('R18 needs the human-facing photograph judgement and actual Max peer review')
    checks, images = {}, []
    def bind(name, path, field):
        checks[name] = dict(receipt=str(path), sha256=digest(path), assertions=['/'+field])
    for h in VIEWS:
        cam = camera_record(root, h); path = out / f'client{h}.json'
        write(path, cam); bind(f'affected-client-{h}', path, 'helmActive')
        if h == 1080:
            bind('normal-entry', path, 'normalEntry')
        for name, sha in cam['screenshots'].items():
            images.append(dict(state=Path(name).stem, height=h, path=str(Path(cam['output'])/name),
                               sha256=sha,sourceReceipt=str(path)))
    for check, name, extra, fact in [('focused-native','native.json',{'sourceHashes':p['sourceHashes']},'geometryVerified'),
            ('workflow-tests','workflow.json',{'inputHashes':p['inputs']},'allInputsVerified')]:
        path = out/name; write(path, dict(passed=True, **extra, **{fact:True})); bind(check,path,fact)
    if set(checks) != p['requiredChecks'].keys():
        raise ValueError('Unexpected acceptance checks for the geometry-only update')
    visual = out/'visual-review.json'
    write(visual,dict(passed=True,sha256=HASH,images=images,judgement=judgement,maxReview=max_review))
    write(out/'acceptance.json',dict(planSHA256=lock['planSHA256'],checks=checks,visualReview=str(visual)))
    write(out/'acceptance-verified.json',acceptance.verify(out,1011,root))
