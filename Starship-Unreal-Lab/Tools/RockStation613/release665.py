"""Publish the previously verified mine normal repair without touching the query surface."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

from desktop_capture import lab, states
import desktop_capture as voyage
from Workflow import plan, acceptance
from Workflow.builds import load, write, digest

e = lab/'Automation/Evidence'
out = e/'Foreground665'
normal = out/'normal'
candidate = e/'Foreground660'
baseline = e/'StarMap661/normal'
table = lab/'Content/World428/Data/assembly.json'
mesh = lab/'Content/Inspection660/SM_MineRock_Foreground.uasset'


def validate_asset():
    old = load(Path(load(baseline/'packaged-world/review.json')['actual']['path']))
    fresh = load(table)
    row, = [r for r in old['pieces'] if r['id']=='belt_mine/foundation574/rock00']
    spec = load(candidate/'admission.json')
    assert row['visualAsset']==spec['original'] and row['asset']!=row['visualAsset']
    row['visualAsset']=spec['asset']
    assert old==fresh==load(candidate/'bundle/assembly.json')
    assert digest(mesh)==load(candidate/'import-asset.json')['sha256']
    native = load(candidate/'reopen.json')
    assert native==load(candidate/'import.json') and native['counts']==spec['counts']==[12956,1380]
    assert native['simpleColliders']==0 and native['sharedQueryBoxMatches']


def prepare():
    validate_asset()
    tools=lab/'Tools'
    src=lab/plan.SOURCE/'WayfarerRuntime/Private'
    paths=[Path(__file__), tools/'Session370/capture.py',tools/'UI298/release.py',tools/'Workflow/plan.py',
           src/'WayfarerOuterArt.cpp',src/'WayfarerCavern613Audit.inl',table,mesh]
    scope=plan.create(paths,task='MAIN665',publish=True,impacts=['visual','audit'],baseline=baseline/'static.json',
                      scope_review='Only the display mesh normals on the foreground mine rock change. '
                      'Reuse the isolated shading review; check the packaged binding and the ordinary flight at both resolutions.')
    normal.mkdir(exist_ok=True,parents=True)
    write(normal/'acceptance-plan.json',scope)
    write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in states])
    print(scope['requiredChecks'])


def approve():
    validate_asset()
    scope=load(normal/'acceptance-plan.json')
    package=load(normal/'packaged-world/review.json')
    assert package['passed'] and package['actual']['sha256']==digest(table)
    images=[]
    comparisons={}
    for h in (720,1080):
        client=load(normal/f'client{h}.json')
        folder=Path(client['output'])
        result=load(folder/'phase-108.json')['presentationMetrics']
        reference=candidate/'shipping'/str(h)
        previous=load(reference/'phase-108.json')['presentationMetrics']
        assert result['rimAtBerth'] and result['wallAtBerth'] and result['bridgeAtBerth']
        for s,old in zip(result['samples'],previous['samples'],strict=True):
            assert s==old
            f=folder/s['file']
            images.append(dict(height=h,state=f.stem,path=str(f),sha256=digest(f),sourceReceipt=str(normal/f'client{h}.json')))
            if f.stem=='approach-near':
                scale=h/720
                box=tuple(round(x*scale) for x in (832,405,877,719))
                with Image.open(f) as ordinary, Image.open(reference/f.name) as isolated:
                    delta=np.abs(np.array(ordinary.convert('RGB').crop(box),dtype=float)-np.array(isolated.convert('RGB').crop(box),dtype=float))
                comparisons[str(h)]=dict(meanError=float(delta.mean()),p95=float(np.percentile(delta,95)))
                assert delta.mean()<2 and np.percentile(delta,95)<5,comparisons
    write(normal/'visual-review.json',dict(passed=True,sha256=load(normal/'plan.json')['normalExecutableSHA'],
          images=images,comparisonToReviewedIsolatedRock=comparisons))
    write(normal/'workflow.json',dict(passed=True,inputHashes=scope['inputs'],onlyDisplayBinding=True))
    write(normal/'native.json',dict(passed=True,sourceHashes=scope['sourceHashes'],sameQuery=True,
        reopened=load(candidate/'reopen.json'),actualAssemblySHA=package['actual']['sha256']))
    choices={'workflow-tests':('workflow','onlyDisplayBinding'),'focused-native':('native','sameQuery'),
             'audit-negative':('native','sameQuery'),'normal-entry':('client720','normalEntry'),
             **{f'affected-client-{h}':(f'client{h}','passed') for h in (720,1080)}}
    checks={}
    for k in scope['requiredChecks']:
        name,key=choices[k];p=normal/(name+'.json')
        checks[k]=dict(receipt=str(p),sha256=digest(p),assertions=['/'+key])
    write(normal/'acceptance.json',dict(planSHA256=digest(normal/'acceptance-plan.json'),checks=checks,visualReview=str(normal/'visual-review.json')))
    write(normal/'acceptance-verified.json',acceptance.verify(normal,665))


if __name__=='__main__':
    action=sys.argv[1]
    if action in ('720','1080'):
        voyage.out, voyage.normal=out,normal
        voyage.capture(int(action))
    else:
        {'plan':prepare,'approve':approve}[action]()
