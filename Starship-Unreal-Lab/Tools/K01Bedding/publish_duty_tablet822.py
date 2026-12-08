"""Promote the reviewed K-01 duty tablet B over the complete installed MAIN821."""
import sys
from pathlib import Path

from publish_berth_wall import LAB, command, exact_link
from Workflow import acceptance, duty_tablet822 as tablet, plan
from Workflow.builds import digest, load, safe, write

OUT = LAB/tablet.STUDY
NORMAL = OUT/'normal'
BASE = (LAB/tablet.BASELINE).parent
GUIDE = '开始游玩.txt'
TOOLS = ['Tools/K01Bedding/publish_duty_tablet822.py','Tools/Workflow/duty_tablet822.py',
         'Tools/Workflow/acceptance.py','Tools/Workflow/plan.py','Tools/Flight275/playable.py']


def prepare():
    base = load(BASE/'static.json')
    prior = load(BASE/'installed.json')
    assert base['version'] == prior['version'] == 821 and prior['installed'] and base['hashes'] == prior['hashes']
    scope = plan.create([plan.TABLET_SELECTION_822,*TOOLS],task='MAIN822',publish=True,baseline_runtime=True,
          baseline=BASE/'static.json',scope_review='Only the photographed duty tablet B and its screen. Keep the complete ordinary MAIN821 binary and contents. Reuse full-HD matched views and the verified entry on that binary.')
    assert not scope['sourceDelta'] and scope['sourceHashes'] == base['sourceHashes']
    assert scope['configHashes'] == load(BASE/'acceptance-plan.json')['configHashes']
    folder, frames = tablet.capture(LAB,1080)
    write(NORMAL/'acceptance-plan.json',scope)
    write(NORMAL/'capture-plan.json',[dict(height=1080,state=Path(n).stem) for n in frames['images']])
    lock = acceptance.freeze(NORMAL,822)
    stage = load(OUT/'stage.json')
    for name,key in (('native-reopen.json','meshReopen'),('sections-reopen.json','sectionsReopen'),
                     ('finish/materials-reopen.json','finishesReopen')):
        assert digest(OUT/name) == stage[key]
    ordinary = stage_existing_program(base,tablet.release_files(LAB),NORMAL,822)
    assert ordinary == stage['ordinaryShipping']
    write(NORMAL/'plan.json',dict(version=822,testOnly=False,hostRestored=True,normalExecutableSHA=stage['ordinaryShipping'],
          acceptancePlanSHA256=lock['planSHA256'],previousBuildSHA256=stage['baseManifest'],
          selectionSHA256=tablet.SELECTION_SHA,usedExistingCookedContent=True,rebuiltExecutable=False))
    observer = NORMAL/'reused-observer-1080.json'
    write(observer,dict(passed=True,testOnly=True,height=1080,output=str(folder),observerSHA256=frames['clientSha256'],
          captureSHA256=digest(folder/'captures.json'),selectionSHA256=tablet.SELECTION_SHA))
    native = NORMAL/'native.json'
    write(native,dict(passed=True,sourceHashes=scope['sourceHashes'],reopened={k:stage[k] for k in
          ('meshReopen','finishesReopen','sectionsReopen')},cookedPackages=stage['mountedPackages']))
    try:
        plan.create([*scope['paths'],plan.DINING_SELECTION_820],task='MAIN822',publish=True,
                    baseline=scope['baseline']['path'],scope_review=scope['scopeReview'],**scope['options'])
    except ValueError as exc:
        if 'MAIN822 requires its reviewed cabin selection' not in str(exc):
            raise
    else:
        raise ValueError('Unreviewed second selection entered the tablet release')
    workflow = NORMAL/'workflow.json'
    write(workflow,dict(passed=True,inputHashes=scope['inputs'],foreignSelectionRejected=True))
    cases = {'focused-native':(native,'/passed'),'workflow-tests':(workflow,'/foreignSelectionRejected'),
             'affected-client-1080':(observer,'/passed'),'normal-entry':(BASE/'client720.json','/normalEntry')}
    visual = NORMAL/'visual-review.json'
    write(visual,dict(passed=True,sha256=stage['ordinaryShipping'],matchedSHA256=tablet.MATCHED_SHA,
          judgement='Dining-area and arm’s-length images from the isolated Shipping observer show the selected tablet B. Its unchanged ordinary executable and the three installed content files are bound to the photographed revisions.',
          images=[dict(height=1080,state=Path(n).stem,path=str(folder/n),sha256=h,sourceReceipt=str(observer))
                  for n,h in frames['images'].items()]))
    write(NORMAL/'acceptance.json',dict(planSHA256=lock['planSHA256'],visualReview=str(visual),
          checks={name:dict(receipt=str(path),sha256=digest(path),assertions=[key]) for name,(path,key) in cases.items()}))


def stage_existing_program(base, additions, normal, version):
    old = Path(base['root'])
    program = LAB/f'Builds/Wayfarer-Playable-{version}/Windows'
    exe = Path(base['exe']).relative_to(old).as_posix()
    files = {n:(old/n,h) for n,h in base['hashes'].items()}
    assert not files.keys() & additions.keys()
    files.update(additions)
    guide = (old/GUIDE).read_bytes()
    prior_tag = f"MAIN{base['version']}".encode('ascii')
    assert digest(old/GUIDE) == base['hashes'][GUIDE] and guide.count(prior_tag) == 1
    new_guide = normal/GUIDE
    expected = guide.replace(prior_tag,f'MAIN{version}'.encode('ascii'))
    if not new_guide.exists():
        new_guide.write_bytes(expected)
    assert new_guide.read_bytes() == expected
    files[GUIDE] = new_guide,digest(new_guide)
    for name,(source,sha) in files.items():
        assert digest(source) == sha, name
        exact_link(source,safe(program/name,LAB))
    assert {p.relative_to(program).as_posix() for p in program.rglob('*') if p.is_file()} == files.keys()
    write(normal/'static.json',dict(base,version=version,root=str(program),exe=str(program/exe),
          launcher=str(program/'逐光.exe'),hashes={n:h for n,(_,h) in files.items()}))
    return files[exe][1]


def install_content(base, normal, version, selection_sha, ordinary_entry):
    assert not (LAB/'Automation/stop-shipping-acceptance').exists()
    prior = load(base/'installed.json')
    desktop = load(base.parent/'desktop-installation.json')
    live = Path(prior['target'])
    stamp = normal/'installed.json'
    current = load(stamp) if stamp.exists() else prior
    prefix = 'WayfarerCandidate/Content/Paks/'
    assert {p.relative_to(live).as_posix() for p in (live/prefix).iterdir() if p.is_file()} == {
        n for n in current['hashes'] if n.startswith(prefix)}
    assert all(digest(Path(row['path'])) == row['sha256'] for row in desktop['links'])
    if not stamp.exists():
        command('Tools/Workflow/planned_release.py','install','--version',str(version),'--evidence',normal,
                '--previous-receipt',base/'installed.json')
    done = load(stamp)
    spec = load(normal/'static.json')
    assert done['installed'] and done['version'] == version and not done['personalSaveAccessed'] and done['hashes'] == spec['hashes']
    assert all(digest(Path(done['rollback'])/n) == sha for n,sha in prior['hashes'].items())
    assert all(digest(live/n) == sha for n,sha in done['hashes'].items() if sha != prior['hashes'].get(n))
    assert digest(Path(desktop['executable'])) == desktop['executableSha256']
    assert all(digest(Path(row['path'])) == row['sha256'] for row in desktop['links'])
    write(normal.parent/'desktop-installation.json',dict(desktop,task=f'MAIN{version}',version=version,previousVersion=prior['version'],
          rollback=done['rollback'],programReceipt=str(stamp),visualReview=str(normal/'visual-review.json'),
          selectionSHA256=selection_sha,ordinaryClientSmoke=str(ordinary_entry)))
    command('Tools/Workflow/versions.py')
    versions = load(LAB/'Automation/Evidence/Workflow290/versions.json')['entries']
    assert all(next(row['version'] for row in versions if row['role'] == role) == f'MAIN{version}'
               for role in ('桌面快捷方式','本机可玩版'))
    print(f"Verified MAIN{version} desktop, program manifest and MAIN{prior['version']} rollback.",flush=True)


def install():
    install_content(BASE,NORMAL,822,tablet.SELECTION_SHA,BASE/'client720.json')


if __name__ == '__main__':
    {'prepare':prepare,'install':install}[sys.argv[1]]()
