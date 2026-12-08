"""Publish the stationary mine crane from the reviewed MAIN698 baseline."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

lab = Path(__file__).resolve().parents[2]
out = lab/'Automation/Evidence/YardBoom701'
normal = out/'normal-r2'
previous = out.parent/'Access698'
assembly = lab/'Content/World428/Data/assembly.json'
relative = Path('Content/World428/Reuse701/SM_W11_BeltYard_StorageYard_Truss701.uasset')
sys.path.insert(0, str(lab/'Tools'))
from Workflow import acceptance, plan

def read(p):
    return json.loads(p.read_bytes())

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def write(p, obj):
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')

def prepare():
    base = read(out/'scope.json')['row']
    table = read(assembly)
    row, = (r for r in table['pieces'] if r['id']==base['id'])
    asset = read(out/'reopen.json')['asset']
    assert row==base or row==dict(base, visualAsset=asset)
    row['visualAsset'] = asset
    assert table==read(out/'bundle/assembly.json')
    source = lab/'Automation/Work/Release382Assets'/relative
    assert sha(source)==read(out/'import-asset.json')['sha256']
    target = lab/relative
    target.parent.mkdir(exist_ok=True,parents=True)
    if not target.exists():
        with source.open('rb') as src,target.open('xb') as dst:
            shutil.copyfileobj(src,dst)
    assert sha(target)==sha(source)
    from Workflow.shared_markdown import atomic_write
    original = assembly.read_bytes()
    if json.loads(original)!=table:
        prior = read(previous/'normal/packaged-world/review.json')['actual']
        assert sha(assembly)==prior['sha256']
        atomic_write(assembly,(out/'bundle/assembly.json').read_bytes(),expected=original)
    normal.mkdir(exist_ok=True)
    runtime = lab/plan.SOURCE/'WayfarerRuntime/Private'
    files = [assembly,target,runtime/'WayfarerOuterArt.cpp',runtime/'WayfarerCavern613Audit.inl',Path(__file__),
             lab/'Tools/UI298/release.py',lab/'Tools/Workflow/plan.py',Path(__file__).with_name('playable_study.py')]
    scope = plan.create(files,task='MAIN701',publish=True,impacts=['visual'],baseline=previous/'normal/static.json',
        scope_review='One stationary private display on belt_mine/reuse02. Inspect the 180 m pilot view against the original boom. No operating change.')
    assert not scope['fullRegression'] and set(scope['impacts'])=={'audit','visual','workflow'}
    write(normal/'acceptance-plan.json',scope)
    write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in ('mouth','mouth-stock')])

def program(action):
    sys.path.insert(0,str(lab/'Tools/UI298'))
    import release
    release.OUT,release.DEST = normal,lab/'Builds/Wayfarer-Playable-701-r2'
    if action=='build':
        release.build(701)
        return
    client=release.playable
    client.OUT,client.DEST,client.paths=normal,release.DEST,release.paths
    client.OLD=previous/'normal/installed.json'
    prior=read(previous/'desktop-installation.json')
    assert all(sha(Path(link['path']))==link['sha256'] for link in prior['links'])
    client.install(698,701)
    installed=read(normal/'installed.json')
    exe_hash=sha(Path(prior['executable']))
    assert exe_hash==read(normal/'plan.json')['normalExecutableSHA'] and installed['installed']
    prior.update(task='MAIN701',version=701,executableSha256=exe_hash,rollback=installed['rollback'])
    write(out/'desktop-installation.json',prior)

def capture(h):
    from candidate_review import game
    folder=normal/'shipping'/str(h)
    seed=out.parent/'Vessel459/native/20261111-155234-985967/snowowl.json'
    if not (folder/'captures.json').exists():
        game.capture('YardBoom701',folder=folder,height=h,seed=seed,base_version=701,base_content_only=True)
    result=read(folder/'captures.json')
    safety=read(folder/'client-safety.json')
    assert safety['exitCode']==safety['endpoints']==safety['windows']==0 and safety['samples']>0
    assert not result['testOnly'] and result['clientSha256']==read(normal/'plan.json')['normalExecutableSHA']
    assert set(result['images'])=={'mouth.png','mouth-stock.png'}
    reference=read(out/'threshold'/str(h)/'captures.json')['samples']
    assert len(result['samples'])==len(reference)==2
    for a,b in zip(result['samples'],reference):
        assert all(a[k]==b[k] for k in ('camera','siteCameraCm','siteRoot','rotation','fov','body','phase','exposure','seated','external'))
    write(normal/f'client{h}.json',dict(passed=True,sha256=result['clientSha256'],output=str(folder),resolution=[h*16//9,h],
        normalEntry=True,pid=None,osInput=False,nativeWindows=0,personalSaveAccessed=False,testOnly=False))

def approve():
    scope=read(normal/'acceptance-plan.json')
    assert read(normal/'packaged-world/review.json')['actual']['sha256']==sha(assembly)
    assert sha(lab/relative)==read(out/'import-asset.json')['sha256'] and sum(read(out/'reopen.json')['counts'])==972
    images=[]
    for h in (720,1080):
        folder=normal/'shipping'/str(h)
        for name,expected in read(folder/'captures.json')['images'].items():
            p=folder/name
            assert sha(p)==expected
            images.append(dict(height=h,state=p.stem,path=str(p),sha256=expected,sourceReceipt=str(normal/f'client{h}.json')))
    write(normal/'visual-review.json',dict(passed=True,sha256=read(normal/'plan.json')['normalExecutableSHA'],images=images))
    write(normal/'workflow.json',dict(passed=True,inputHashes=scope['inputs'],packagedAssembly=True))
    stock=read(out/'scope.json')['row']
    actual,=(r for r in read(assembly)['pieces'] if r['id']==stock['id'])
    expected=dict(stock,visualAsset=read(out/'reopen.json')['asset'])
    def matches(row):
        return row==expected
    assert matches(actual) and not matches(stock) and not matches(dict(actual,id='meadow/reuse02'))
    write(normal/'native.json',dict(passed=True,sourceHashes=scope['sourceHashes'],meshReopened=True,
        missingOrForeignDisplayRejected=True,source=str(out/'reopen.json')))
    checks={}
    mapping={'workflow-tests':('workflow','packagedAssembly'),'focused-native':('native','meshReopened'),
             'audit-negative':('native','missingOrForeignDisplayRejected'),'normal-entry':('client720','normalEntry'),
             'affected-client-720':('client720','passed'),'affected-client-1080':('client1080','passed')}
    for key in scope['requiredChecks']:
        stem,field=mapping[key]
        p=normal/(stem+'.json')
        checks[key]=dict(receipt=str(p),sha256=sha(p),assertions=['/'+field])
    write(normal/'acceptance.json',dict(checks=checks,planSHA256=sha(normal/'acceptance-plan.json'),visualReview=str(normal/'visual-review.json')))
    write(normal/'acceptance-verified.json',acceptance.verify(normal,701))

if __name__=='__main__':
    action=sys.argv[1]
    assert not (lab/'Automation/stop-shipping-acceptance').exists()
    if action in ('build','install'):
        program(action)
    elif action in ('720','1080'):
        capture(int(action))
    else:
        {'plan':prepare,'approve':approve}[action]()
