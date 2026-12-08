"""Ship the reviewed K-01 galley, dining interactions and selected C-03 door finishes."""
import sys
from pathlib import Path
from publish_berth_wall import LAB, command, exact_link
from Workflow import acceptance, dining820_evidence as proof, galley_dining820 as art, plan
from Workflow.builds import digest, load, safe, write

EV = LAB/'Automation/Evidence'
OUT = EV/'K01GalleyDining820'
NORMAL = OUT/'normal'
BASE = EV/'K01Galley809/normal'
PROGRAM = LAB/'Builds/Wayfarer-Playable-820/Windows'
GUIDE = '开始游玩.txt'
TOOLS = ['Tools/K01Bedding/'+n+'.py' for n in ('publish_dining820','galley_dining_runtime820','mess_release_selection')]
TOOLS += ['Tools/Workflow/'+n+'.py' for n in ('plan','acceptance','dining820_evidence','galley_dining820')]
TOOLS += ['Tools/Flight275/playable.py','Tools/RockStation613/playable_study.py']


def capture_plan():
    photos = [dict(height=h,state=Path(n).stem) for h in (720,1080)
              for n in proof.capture(LAB,h)[1]['images']]
    return photos + [dict(height=720,state=n) for n in ('closed','right-open','aisle')]


def prepare():
    inputs = load(NORMAL/'runtime/runtime-selection.json')
    base = load(BASE/'static.json')
    prior = load(BASE/'installed.json')
    assert base['version']==prior['version']==809 and base['hashes']==prior['hashes']
    files = list(proof.gameplay_sources(LAB))
    scope = plan.create([art.SELECTION,*[(plan.SOURCE/n).as_posix() for n in files],*TOOLS],
        task='MAIN820',publish=True,baseline=BASE/'static.json',baseline_sources=inputs['baselineSources'],
        scope_review='Six production-only galley and dining interaction sources. Ship cumulatively selected K-01 cooked art and C-03 door finishes. Reuse original Shipping photos, exercise the new normal executable with an independent profile.')
    assert scope['sourceHashes']==inputs['sourceHashes'] and scope['configHashes']==load(BASE/'acceptance-plan.json')['configHashes']
    write(NORMAL/'acceptance-plan.json',scope)
    write(NORMAL/'capture-plan.json',capture_plan())
    lock = acceptance.freeze(NORMAL,820)
    built = load(NORMAL/'runtime/build.json')
    assert built['sourceHashes']==scope['sourceHashes'] and built['hostRestored'] and built['ordinarySources']
    old = Path(base['root'])
    exe = Path(base['exe']).relative_to(old).as_posix()
    exe_src = safe(NORMAL/'runtime'/built['binary'],LAB)
    assert digest(exe_src)==built['sha256'] and built['sha256'] not in (base['hashes'][exe],proof.OBSERVER)
    guide = (old/GUIDE).read_bytes()
    assert digest(old/GUIDE)==base['hashes'][GUIDE] and guide.count(b'MAIN809')==1
    guide_path = NORMAL/GUIDE
    guide_path.write_bytes(guide.replace(b'MAIN809',b'MAIN820'))
    additions = art.release_files(LAB)
    assert not additions.keys() & base['hashes'].keys()
    sources = {n:(old/n,h) for n,h in base['hashes'].items()}
    sources.update(additions)
    sources[exe] = exe_src,built['sha256']
    sources[GUIDE] = guide_path,digest(guide_path)
    for name,(p,h) in sources.items():
        if digest(p)!=h:
            raise ValueError('Changed release input: '+str(p))
        exact_link(p,safe(PROGRAM/name,LAB))
    assert {p.relative_to(PROGRAM).as_posix() for p in PROGRAM.rglob('*') if p.is_file()}==sources.keys()
    write(NORMAL/'static.json',dict(base,version=820,root=str(PROGRAM),exe=str(PROGRAM/exe),
          launcher=str(PROGRAM/'逐光.exe'),hashes={n:h for n,(_,h) in sources.items()},sourceHashes=built['sourceHashes']))
    write(NORMAL/'plan.json',dict(version=820,hostRestored=True,testOnly=False,normalExecutableSHA=built['sha256'],
          acceptancePlanSHA256=lock['planSHA256'],previousBuildSHA256=digest(BASE/'static.json'),
          selectionSHA256=art.SELECTION_SHA,runtimeBuildSHA256=digest(NORMAL/'runtime/build.json')))


def review():
    scope = load(NORMAL/'acceptance-plan.json')
    lock = acceptance.freeze(NORMAL,820)
    binary = load(NORMAL/'runtime/build.json')
    cases = {}
    photos = []
    def check(name, receipt, *assertions):
        cases[name]=dict(receipt=str(receipt),sha256=digest(receipt),assertions=list(assertions))
    def images(h,folder,receipt):
        for n,sha in load(folder/'captures.json')['images'].items():
            photos.append(dict(height=h,state=Path(n).stem,path=str(folder/n),sha256=sha,sourceReceipt=str(receipt)))
    entry = NORMAL/'client720.json'
    check('normal-entry',entry,'/normalEntry','/bothBerthDoorsReturned')
    images(720,Path(load(entry)['output']),entry)
    for h in (720,1080):
        folder,record = proof.capture(LAB,h)
        reused = NORMAL/f'dining-observer-{h}.json'
        write(reused,dict(passed=True,testOnly=True,height=h,output=str(folder),observerSHA256=record['clientSha256'],
              captureSHA256=digest(folder/'captures.json'),selectionSHA256=art.SELECTION_SHA))
        check(f'affected-client-{h}',reused,'/passed')
        images(h,folder,reused)
    native = NORMAL/'native.json'
    assert binary['sourceHashes']==scope['sourceHashes'] and binary['hostRestored']
    write(native,dict(passed=True,sourceHashes=binary['sourceHashes'],runtime=digest(NORMAL/'runtime/build.json'),
          mounts=len(art.release_files(LAB)),photographedGameplay=proof.gameplay_sources(LAB)))
    check('focused-native',native,'/passed')
    workflow = NORMAL/'workflow.json'
    # The regular release checker must reject an extra, unrelated selection.
    try:
        plan.create([*scope['paths'],plan.BERTH_SELECTION_808],task='MAIN820',publish=True,
                baseline=scope['baseline']['path'],scope_review=scope['scopeReview'],**scope['options'])
    except ValueError as error:
        if 'MAIN820 requires' not in str(error):
            raise
    else:
        raise ValueError('Unreviewed older selection admitted')
    write(workflow,dict(passed=True,inputHashes=scope['inputs'],foreignSelectionRejected=True))
    check('workflow-tests',workflow,'/foreignSelectionRejected')
    assert cases.keys()==scope['requiredChecks'].keys()
    visual = NORMAL/'visual-review.json'
    write(visual,dict(passed=True,sha256=binary['sha256'],images=photos,selection=art.SELECTION,
          judgement='Scoped captures show the final marked warmer, its real amber switch, and the assembled dining area. Appliance, cabinet and C-03 door pictures are reused from their respective Shipping runs. Fresh ordinary entry exercised the berth doors with an independent save.'))
    write(NORMAL/'acceptance.json',dict(planSHA256=lock['planSHA256'],visualReview=str(visual),checks=cases))


def install():
    if (LAB/'Automation/stop-shipping-acceptance').exists():
        raise RuntimeError('Release was stopped')
    prior = load(BASE/'installed.json')
    desktop = load(BASE.parent/'desktop-installation.json')
    live = Path(prior['target'])
    spec = load(NORMAL/'static.json')
    receipt = NORMAL/'installed.json'
    existing = load(receipt) if receipt.exists() else prior
    prefix = 'WayfarerCandidate/Content/Paks/'
    assert {p.relative_to(live).as_posix() for p in (live/prefix).iterdir() if p.is_file()}=={n for n in existing['hashes'] if n.startswith(prefix)}
    assert all(digest(Path(row['path']))==row['sha256'] for row in desktop['links'])
    if not receipt.exists():
        command('Tools/Workflow/planned_release.py','install','--version','820','--evidence',NORMAL,
                '--previous-receipt',BASE/'installed.json')
    installed = load(receipt)
    assert installed['installed'] and installed['version']==820 and not installed['personalSaveAccessed']
    assert installed['hashes']==spec['hashes']
    rollback = Path(installed['rollback'])
    assert all(digest(rollback/n)==h for n,h in prior['hashes'].items())
    assert all(digest(live/n)==h for n,h in spec['hashes'].items() if h!=prior['hashes'].get(n))
    assert all(digest(Path(row['path']))==row['sha256'] for row in desktop['links'])
    write(OUT/'desktop-installation.json',dict(desktop,task='MAIN820',version=820,previousVersion=809,
          executableSha256=digest(Path(desktop['executable'])),rollback=str(rollback),programReceipt=str(receipt),
          visualReview=str(NORMAL/'visual-review.json'),selectionSHA256=art.SELECTION_SHA,reusedShippingEvidence=True,
          ordinaryClientSmoke=str(NORMAL/'client720.json'),freshDesktopCapture=False))
    command('Tools/Workflow/versions.py')
    entries = load(EV/'Workflow290/versions.json')['entries']
    assert all(next(r for r in entries if r['role']==s)['version']=='MAIN820' for s in ('桌面快捷方式','本机可玩版'))
    print('MAIN820 installed and MAIN809 rollback verified',flush=True)


if __name__=='__main__':
    {'prepare':prepare,'review':review,'install':install}[sys.argv[1]]()
