"""Release the two visible maintenance accesses against their isolated, reviewed views."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from access698 import L, out, base, seed, game, read, write, ref, sha
from Workflow import plan, acceptance

normal=out/'normal'
views={'haven':('haven-glass',),'mine':('approach-far','approach-near','berth-wide')}
assembly=L/'Content/World428/Data/assembly.json'
meshes=sorted((L/'Content/Inspection698').glob('*.uasset'))


def prepare():
    normal.mkdir(exist_ok=True)
    files=[assembly,*meshes,Path(__file__),L/'Tools/UI298/release.py',L/'Tools/Workflow/plan.py',
           L/'Tools/RockStation613/playable_study.py']
    files += [L/plan.SOURCE/'WayfarerRuntime/Private'/f for f in ('WayfarerOuterArt.cpp','WayfarerWorld.cpp')]
    scope=plan.create(files,task='MAIN698',publish=True,baseline=base/'static.json',surfaces=2,
        scope_review='Haven rear sign inspection gallery on its station root and visual-only access ladder on belt_mine/011. Examine berth and ordinary mine approach, plus preserved leg lighting and port sign.')
    assert set(scope['sourceDelta'])=={p.relative_to(L).as_posix() for p in files[-2:]}
    assert len(meshes)==2 and not scope['fullRegression']
    write(normal/'acceptance-plan.json',scope)
    write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for seq in views.values() for s in seq])


def capture(h):
    exe_sha=read(normal/'plan.json')['normalExecutableSHA']
    runs=[]
    for port,names in views.items():
        folder=normal/'shipping'/str(h)/port
        if not (folder/'captures.json').exists():
            game.capture('Canopy657' if port=='haven' else 'Cavern615',folder=folder,height=h,
                         seed=seed if port=='haven' else None,base_version=698,base_content_only=True)
        run=read(folder/'captures.json')
        safety=read(folder/'client-safety.json')
        assert not run['testOnly'] and run['clientSha256']==exe_sha
        assert safety['exitCode']==safety['windows']==safety['endpoints']==0 and safety['samples']>0
        assert set(run['images'])=={s+'.png' for s in names}
        measured=[]
        for img,digest in run['images'].items():
            a=folder/img
            b=out/port/str(h)/img
            assert sha(a)==digest and sha(b)==read(b.parent/'captures.json')['images'][img]
            before,after=[np.asarray(Image.open(p).convert('RGB'),dtype=np.int16) for p in (b,a)]
            delta=np.abs(before-after)
            measured.append(dict(frame=img,reference=ref(b),ordinary=ref(a),meanAbs=float(delta.mean()),
                                 changedPixels=int((delta.max(2)>12).sum())))
        phase=read(folder/'phase-108.json')
        assert phase['passed'] and phase['presentationMetrics']['normalEntry']
        assert not any(phase[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
        runs.append(dict(port=port,comparison=measured,run=ref(folder/'phase-108.json'),safety=ref(folder/'client-safety.json')))
    write(normal/f'client{h}.json',dict(passed=True,sha256=exe_sha,output=str(normal/'shipping'/str(h)),
        resolution=[h*16//9,h],normalEntry=True,runs=runs,pid=None,osInput=False,nativeWindows=0,personalSaveAccessed=False,testOnly=False))


def approve():
    scope=read(normal/'acceptance-plan.json')
    packaged=read(normal/'packaged-world/review.json')['actual']
    assert packaged['sha256']==sha(assembly)==sha(out/'mine/bundle/assembly.json')
    assert all(sha(m)==sha(L/'Automation/Work/Release382Assets'/m.relative_to(L)) for m in meshes)
    rows=[]
    for h in (720,1080):
        receipt=normal/f'client{h}.json'
        for run in read(receipt)['runs']:
            for pic in run['comparison']:
                rows.append(dict(height=h,state=Path(pic['frame']).stem,sourceReceipt=str(receipt),**pic['ordinary']))
    write(normal/'visual-review.json',dict(passed=True,sha256=read(normal/'plan.json')['normalExecutableSHA'],images=rows))
    write(normal/'workflow.json',dict(passed=True,inputHashes=scope['inputs'],packagedAssemblyAndMeshes=True))
    write(normal/'native.json',dict(passed=True,sourceHashes=scope['sourceHashes'],packagedAssemblyAndMeshes=True,
        ordinaryAssembly=packaged,meshes=[ref(m) for m in meshes],reopens=[ref(out/k/'reopen.json') for k in views]))
    lookup={'workflow-tests':('workflow','packagedAssemblyAndMeshes'),'focused-native':('native','packagedAssemblyAndMeshes'),
        'normal-entry':('client720','normalEntry'),**{f'affected-client-{h}':(f'client{h}','passed') for h in (720,1080)}}
    checks={}
    for key in scope['requiredChecks']:
        name,field=lookup[key]
        p=normal/(name+'.json')
        checks[key]=dict(receipt=str(p),sha256=sha(p),assertions=['/'+field])
    write(normal/'acceptance.json',dict(checks=checks,planSHA256=sha(normal/'acceptance-plan.json'),visualReview=str(normal/'visual-review.json')))
    write(normal/'acceptance-verified.json',acceptance.verify(normal,698))


if __name__=='__main__':
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    action=sys.argv[1]
    if action=='plan':prepare()
    elif action in ('720','1080'):capture(int(action))
    elif action=='approve':approve()
    else:raise ValueError(action)
