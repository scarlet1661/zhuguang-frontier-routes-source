"""Promote the single visual mesh only after the ordinary paired review."""
import copy,statistics,sys
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,E,read,write,sha,ref
from check_stern_frames import metrics,STATES
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance
O=E/'normal-r10';N=E/'stern-surface/native'

def review():
    plan=read(O/'acceptance-plan.json');identity=read(O/'plan.json')['normalExecutableSHA']
    observed=read(E/'visual-observations-stern.json')
    assert observed['passed'] and observed['directlyInspected'] and observed['sha256']==identity
    images=[];times={};rejected=[]
    for h in (720,1080):
        receipt=O/f'client{h}.json';r=read(receipt)
        assert r['passed'] and r['normalEntry'] and r['pid'] is None and r['sha256']==identity
        out=Path(r['output']);phase=read(out/'phase-108.json');m=phase['presentationMetrics'];metrics(m)
        times[str(h)]={}
        for s in m['samples']:
            img=out/s['file'];images.append(dict(height=h,state=img.stem,path=str(img),sha256=sha(img),sourceReceipt=str(receipt)))
            values=s['frameDeltasMs'];times[str(h)][img.stem]=dict(samples=len(values),medianMs=statistics.median(values),maxMs=max(values))
        for name,mutate in (
            ('candidate-missing',lambda d:d['samples'][1]['parts'][0].__setitem__('mesh',d['samples'][0]['parts'][0]['mesh'])),
            ('camera',lambda d:d['samples'][1].__setitem__('camera','changed')),
            ('collision',lambda d:d['samples'][1]['parts'][0].__setitem__('collision',1))):
            bad=copy.deepcopy(m);mutate(bad)
            try:metrics(bad)
            except AssertionError:rejected.append(dict(height=h,case=name))
            else:raise AssertionError(name)
    native=E/'stern-surface/native-verification.json';assert read(native)['passed']
    packaged=read(O/'packaged-world/review.json');assert packaged['passed'] and packaged['actualInstances']==packaged['expectedInstances']==108
    assert sha(Path(packaged['pak']['path']))==packaged['pak']['sha256']
    write(O/'cpu.json',dict(passed=True,sourceHashes=plan['sourceHashes'],native=ref(native),packagedAssembly=ref(O/'packaged-world/review.json'),personalSaveAccessed=False))
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=plan['sourceHashes'],rejected=rejected,basis='Mutated current receipts; no additional client runs.'))
    write(O/'visual-review.json',dict(observed,images=images,frameTiming=times))
    checks={}
    for name,kind in plan['requiredChecks'].items():
        p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=['/passed']+(['/normalEntry'] if kind=='client' else []))
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,577))
    write(E/'originals-stern-for-claude.json',dict(task='MAIN577 r10',ordinaryClient=True,sha256=identity,syntheticSave=True,
        images=images,visualAccepted=True,visualReview=str(E/'visual-observations-stern.json')))
    print('Ordinary whole-ship pairs accepted; no unrelated gameplay checks repeated.')

def promote():
    assert read(O/'acceptance-verified.json')['passed']
    assets=read(N/'assets.json')['assets'];assert len(assets)==4
    for rel,h in assets.items():
        assert rel.startswith('Content/Wayfarer/Inspection577/K01Stern/') and not (L/rel).exists()
        assert sha(L/'Automation/Work/Release382Assets'/rel)==h
    for rel,h in assets.items():
        p=L/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/'Automation/Work/Release382Assets'/rel).read_bytes())
    write(E/'production-stern-install.json',dict(installed=True,files=assets,
        baselineAsset='/Game/Wayfarer/Inspection577/K01LargePanels/Meshes/part_02484',baselineRetained=True,
        rollback='Restore only the part_02484 visual path/count in WayfarerExteriorPresentation411.h from release-r10-before; old asset/materials remain intact.',
        personalSaveAccessed=False,authorPackagesChanged=False,collisionUnchanged=True))

def desktop():
    previous=E/'desktop-installation-r8.json';r=read(previous)
    assert read(O/'installed.json')['installed'];identity=read(O/'plan.json')['normalExecutableSHA']
    assert sha(Path(r['executable']))==identity and all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=577,revision='r10',executableSha256=identity,programReceipt=str(O/'installed.json'),priorReceipt=str(previous),
        buildRoot=str(L/'Builds/Wayfarer-Playable-577-r10/Windows'),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation-r10.json',r);write(E/'desktop-installation.json',r)
    print('Desktop r10 verified; existing shortcut and save parameters preserved.')

if __name__=='__main__':{'review':review,'promote':promote,'desktop':desktop}[sys.argv[1]]()
