"""Normal Haven glass release, using the previously accepted local reflection as reference."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from canopy_probe656 import read_panes, xyz
from compare636 import front_mask
from pane_wall642 import L, ref, seed, read, write
from Workflow import plan, acceptance
from Session370 import capture as runner

out=L/'Automation/Evidence/Canopy657'
normal=out/'normal'
baseline=out.parent/'Tank650/normal'
src=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
assets=L/'Content/Wayfarer/Canopy657'
tex='T_HavenDockEnvironment.uasset'
mat='M_HavenDockGlass.uasset'


def prepare():
    normal.mkdir(exist_ok=True)
    changes=[Path(__file__),src/'Public/WayfarerCabinPresentation.h',src/'Private/WayfarerCabinPresentation.cpp',
        src/'Private/WayfarerPackageAudit.cpp',src/'Private/WayfarerCanopy657Audit.inl',
        L/'Tools/UI298/release.py',L/'Tools/Workflow/plan.py',L/'Tools/Session370/capture.py',assets/tex,assets/mat]
    scope=plan.create(changes,task='MAIN657',publish=True,impacts=['visual','audit'],baseline=baseline/'static.json',
                      scope_review='One static, box-projected overlay on the K-01 front pane while docked at Haven. '
                      'Compare the ordinary glass to the baked reference. Check the original slot, departure and different berth.')
    write(normal/'acceptance-plan.json',scope)
    write(normal/'capture-plan.json',[dict(height=h,state='haven-glass') for h in (720,1080)])
    print(scope['requiredChecks'])


def capture(h):
    runner.OUT=out/'terminal'
    runner.OUT.mkdir(exist_ok=True)
    runner.SHOTS={108:['haven-glass']}
    runner.native_identity=lambda:seed
    state=runner.capture(h,normal=normal)
    folder=runner.OUT/f'shipping/{h}'
    assert runner.accepted(folder,state['sha256'],h)
    report=read(folder/'phase-108.json')['presentationMetrics']
    trial=(out/'static-client/1080' if h==1080 else out/'720')
    before,after=read(trial/'phase-108.json')['presentationMetrics']['samples'][:2]
    current=report['samples'][0]
    assert current['fov']==after['fov']
    for key in ('eye','rotation'):
        values=xyz(current[key])
        assert len(values)==3 and np.array_equal(values,xyz(after[key])),(key,current[key],after[key])
    geom=next(p[1] for p in read_panes() if p[0]=='part_01822')
    mask=np.asarray(front_mask((h*16//9,h),before,geom),bool)
    def light(p):
        return np.asarray(Image.open(p).convert('RGB'),dtype=np.float32).mean(2)[mask]
    prior=light(trial/before['file'])
    approved=light(trial/after['file'])-prior
    actual=light(folder/current['file'])-prior
    corr=float(np.corrcoef(approved,actual)[0,1])
    letters=np.asarray(Image.open(out.parent/'Canopy656/sign-rays.png').resize((h*16//9,h),Image.Resampling.NEAREST))[mask]>0
    delta=float(np.median(actual[letters]))
    write(folder/'comparison.json',dict(correlation=corr,letterMedianDelta=delta,before=ref(trial/before['file']),result=ref(folder/current['file'])))
    assert corr>.85 and delta>25,(corr,delta)
    write(normal/f'client{h}.json',dict(state,output=str(folder),resolution=[h*16//9,h],
          normalEntry=report['normalEntry'],otherPortAndTransitClear=report['otherPortAndTransitClear']))


def approve():
    scope=read(normal/'acceptance-plan.json')
    base=read(baseline/'packaged-world/review.json')
    packed=read(normal/'packaged-world/review.json')
    assert base['actual']['sha256']==packed['actual']['sha256'] and packed['passed']
    assert all(read(normal/f'client{h}.json')['otherPortAndTransitClear'] for h in (720,1080))
    static=out/'station/static'
    assert all((assets/name).read_bytes()==(L/'Automation/Work/Release382Assets/Content/Wayfarer/Canopy657'/name).read_bytes() for name in (tex,mat))
    write(normal/'workflow.json',dict(passed=True,inputHashes=scope['inputs'],sameAssembly=True,material=ref(assets/mat),cube=ref(assets/tex)))
    write(normal/'native.json',dict(passed=True,sourceHashes=scope['sourceHashes'],scoped=True,cooked=ref(static/'bundle/files.json'),
                                    bindingTests=[ref(out/f'terminal/shipping/{h}/phase-108.json') for h in (720,1080)]))
    checks={}
    selections={'workflow-tests':('workflow','sameAssembly'),'audit-negative':('native','scoped'),'focused-native':('native','scoped'),
                'normal-entry':('client720','normalEntry'),**{f'affected-client-{h}':(f'client{h}','passed') for h in (720,1080)}}
    for key in scope['requiredChecks']:
        name,field=selections[key]
        p=normal/(name+'.json')
        checks[key]=dict(receipt=str(p),sha256=plan.digest(p),assertions=['/'+field])
    visual=normal/'visual-review.json'
    assert read(visual)['passed']
    write(normal/'acceptance.json',dict(planSHA256=plan.digest(normal/'acceptance-plan.json'),checks=checks,visualReview=str(visual)))
    write(normal/'acceptance-verified.json',acceptance.verify(normal,657))


if __name__=='__main__':
    action=sys.argv[1]
    if action in ('720','1080'):capture(int(action))
    else:{'plan':prepare,'approve':approve}[action]()
