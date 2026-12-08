"""Record the reviewed ordinary pairs, then promote exactly the tested assets."""
import hashlib,json,statistics,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/RockMaterial578';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance,shared_markdown as md
from RockMaterial578.check_frames import metrics
read=lambda p:json.loads(p.read_bytes());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ref=lambda p:dict(path=str(p),sha256=sha(p))
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def review():
    plan=read(O/'acceptance-plan.json');identity=read(O/'plan.json')['normalExecutableSHA']
    observations=read(E/'visual-observations.json');assert observations['passed'] and observations['directlyInspected'] and observations['sha256']==identity
    images=[];timing={}
    for h in (720,1080):
        receipt=O/f'client{h}.json';r=read(receipt);assert r['passed'] and r['normalEntry'] and r['pid'] is None and r['sha256']==identity
        output=Path(r['output']);p=read(output/'phase-108.json')['presentationMetrics'];metrics(p)
        timing[str(h)]={}
        for s in p['samples']:
            image=output/s['file'];images.append(dict(height=h,state=image.stem,**ref(image),sourceReceipt=str(receipt)))
            values=s['frameDeltasMs'];timing[str(h)][image.stem]=dict(samples=len(values),medianMs=statistics.median(values),maxMs=max(values))
    packaged=read(O/'packaged-world/review.json');assert packaged['passed'] and packaged['actualInstances']==packaged['expectedInstances']==108
    assert sha(Path(packaged['pak']['path']))==packaged['pak']['sha256']
    write(O/'visual-review.json',dict(observations,images=images,frameTiming=timing,timingLimit='Short stationary samples only; not a cross-hardware performance benchmark.'))
    checks={}
    for name,kind in plan['requiredChecks'].items():
        p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=['/passed']+(['/normalEntry'] if kind=='client' else []))
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,578))
    write(E/'originals-for-claude.json',dict(task='MAIN578',ordinaryClient=True,syntheticSave=True,sha256=identity,
          images=images,visualAccepted=True,visualReview=str(O/'visual-review.json'),authorReworkRequired=False))
    print('Both ordinary resolutions accepted; eight originals indexed.')
def promote():
    assert read(O/'acceptance-verified.json')['passed']
    assets=read(E/'native-r3/assets.json')['assets'];assert len(assets)==7
    for rel,digest in assets.items():
        assert rel.startswith('Content/World428/RockMaterial578/') and not (L/rel).exists()
        assert sha(L/'Automation/Work/Release382Assets'/rel)==digest
    target=L/'Content/World428/Data/assembly.json';record=read(E/'assembly-baseline.json')
    assert sha(target)==record['source']['sha256'],'Production world changed during acceptance'
    baseline=E/'production-assembly-before.json';assert not baseline.exists();baseline.write_bytes(target.read_bytes())
    # All seven are additive private paths. Original mother rock/shared materials remain.
    for rel in assets:
        p=L/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/'Automation/Work/Release382Assets'/rel).read_bytes())
    target.write_bytes((E/'assembly-candidate.json').read_bytes())
    write(E/'production-install.json',dict(installed=True,files=assets,assembly=ref(target),backup=ref(baseline),
          rollback='Restore only belt_mine/foundation574/rock00 asset path to /Game/World428/Foundation574/Meshes/SM_W14_MotherRock; retain unrelated later assembly edits.',
          originalAssetRetained=True,personalSaveAccessed=False,authorPackagesChanged=False))
    print('Seven private assets and one world asset path promoted; baseline retained.')
def desktop():
    prior=L/'Automation/Evidence/Surface577/desktop-installation-r10.json';r=read(prior)
    installed=read(O/'installed.json');assert installed['installed']
    identity=read(O/'plan.json')['normalExecutableSHA']
    assert sha(Path(r['executable']))==identity
    assert all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=578,revision='p0',executableSha256=identity,programReceipt=str(O/'installed.json'),priorReceipt=str(prior),
             buildRoot=str(L/'Builds/Wayfarer-Playable-578/Windows'),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False,
             packagedWorld=ref(O/'packaged-world/review.json'))
    write(E/'desktop-installation.json',r)
    print('Desktop MAIN578 program identity and unchanged shortcut/save arguments verified.')
if __name__=='__main__':{'review':review,'promote':promote,'desktop':desktop}[sys.argv[1]]()
