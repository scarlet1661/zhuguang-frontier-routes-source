"""Accept actual ordinary frames, then promote only the two visual support meshes."""
import copy,hashlib,json,statistics,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Surface577';O=E/'normal-r6';N=E/'supports/native-r2'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/Workflow')]
from Workflow import acceptance
from Surface577.check_supports import metrics
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def review():
    plan=read(O/'acceptance-plan.json');identity=read(O/'plan.json')['normalExecutableSHA']
    observed=read(E/'visual-observations-supports.json')
    assert observed['passed'] and observed['directlyInspected'] and observed['sha256']==identity
    images=[];times={};native=[];rejected=[]
    for h in (720,1080):
        receipt=O/f'client{h}.json';r=read(receipt)
        assert r['passed'] and r['pid'] is None and r['sha256']==identity
        out=Path(r['output']);p=out/'phase-108.json';m=read(p)['presentationMetrics'];metrics(m)
        native.append(dict(path=str(p),sha256=sha(p),padCollisionUnchanged=m['checks']['padCollisionUnchanged'],actualArrival=m['checks']['sameRouteArrived']))
        times[str(h)]={}
        for s in m['samples']:
            img=out/s['file'];images.append(dict(height=h,state=img.stem,path=str(img),sha256=sha(img),sourceReceipt=str(receipt)))
            v=s['frameDeltasMs'];times[str(h)][img.stem]=dict(samples=len(v),medianMs=statistics.median(v),maxMs=max(v))
        for label,mutate in [('collision',lambda d:d['checks'].__setitem__('padCollisionUnchanged',False)),
          ('supports-not-visible',lambda d:d['samples'][1]['supports'][0].__setitem__('visible',False)),
          ('camera',lambda d:d['samples'][1].__setitem__('camera','changed'))]:
            bad=copy.deepcopy(m);mutate(bad)
            try:metrics(bad)
            except AssertionError:rejected.append(dict(height=h,case=label))
            else:raise AssertionError(label)
    assert read(N/'assets.json')['passed'] and read(N/'reload.json')['passed']
    write(O/'cpu.json',dict(passed=True,sourceHashes=plan['sourceHashes'],nativeGeometry=dict(path=str(E/'supports/native-verification.json'),sha256=sha(E/'supports/native-verification.json')),
        currentOrdinaryNative=native,personalSaveAccessed=False))
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=plan['sourceHashes'],rejected=rejected,basis='Mutated current receipts, no extra game runs'))
    write(O/'visual-review.json',dict(observed,images=images,frameTiming=times))
    checks={}
    for name,kind in plan['requiredChecks'].items():
        p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=['/passed']+(['/normalEntry'] if kind=='client' else []))
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,577))
    write(E/'originals-supports-for-claude.json',dict(task='MAIN577 r6',ordinaryClient=True,sha256=identity,syntheticSave=True,
        images=images,visualAccepted=True,visualReview=str(E/'visual-observations-supports.json')))
    print('Ordinary paired berth pictures and unchanged original collision accepted.')
def promote():
    assert read(O/'acceptance-verified.json')['passed']
    source=read(E/'supports/assembly-source.json');table=L/'Content/World428/Data/assembly.json'
    assert sha(table)==source['sha256']
    assets=read(N/'assets.json')['assets']
    for rel,h in assets.items():
        assert rel.startswith('Content/World428/Pad577/') and not (L/rel).exists()
        assert sha(L/'Automation/Work/Release382Assets'/rel)==h
    before=E/'supports/assembly-before.json';assert not before.exists();before.write_bytes(table.read_bytes())
    for rel,h in assets.items():
        p=L/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/'Automation/Work/Release382Assets'/rel).read_bytes())
    table.write_bytes((E/'supports/assembly-candidate.json').read_bytes())
    write(E/'production-supports-install.json',dict(installed=True,files=assets,assemblySHA=sha(table),rollbackAssembly=str(before),
        rollback='Restore the two-row assembly delta and remove these two new meshes; prior desktop program retained by installer.',
        personalSaveAccessed=False,authorPackagesChanged=False,queryUnchanged=True))

def desktop():
    previous=E/'desktop-installation-r4.json';r=read(previous)
    assert read(O/'installed.json')['installed'];identity=read(O/'plan.json')['normalExecutableSHA']
    assert sha(Path(r['executable']))==identity and all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=577,revision='r6',executableSha256=identity,programReceipt=str(O/'installed.json'),priorReceipt=str(previous),
        buildRoot=str(L/'Builds/Wayfarer-Playable-577-r6/Windows'),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation-r6.json',r);write(E/'desktop-installation.json',r)
    print('Desktop MAIN577 r6 verified; shortcut and original save arguments retained.')
if __name__=='__main__':{'review':review,'promote':promote,'desktop':desktop}[sys.argv[1]]()
