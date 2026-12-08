"""Promote reviewed WORLD04 data into ordinary-build inputs, not into the live client."""
import ast, hashlib, json, sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]; E=LAB/'Automation/Evidence/Outer429'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan
from Outer425.capture import SHOTS
HOST=Path.home()/'AppData/Local/Temp/WayfarerRuntimeBuild/20261029-200714-340daa6c'

def prepare():
    old=LAB/'Automation/Evidence/Planet428'; ready=read(old/'outer-ready/receipt.json')
    review=read(old/'world04-review.json'); visual=read(old/'world04-visual-review.json')
    assert ready['passed'] and review['gpuVerified'] and review['unrealVerified'] and not review['authorBlockers']
    assert visual['passed'] and ready['assemblySha256']==sha(old/'outer-ready/assembly.json')
    assert all(sha(HOST/p)==h for p,h in ready['assets'].items())
    data=read(old/'outer-ready/assembly.json')
    assert data['testOnly'] and data['instances']==105
    data['testOnly']=False;data['release']='MAIN429'
    # Only publication metadata differs. Geometry/axes/material assets remain exact.
    assert data['pieces']==read(old/'outer-ready/assembly.json')['pieces']
    target=E/'content/World428/Data/assembly.json';write(target,data)
    receipt=dict(task='MAIN429',passed=True,assetHost=str(HOST),assets=ready['assets'],
        manifest=str(target),manifestSHA256=sha(target),geometryUnchanged=True,
        authorPackageSHA256=review['packageSHA256'],
        reusedReview={str(old/n):sha(old/n) for n in ('world04-review.json','world04-visual-review.json','outer-ready/receipt.json')},
        desktopInstalled=False,editorInstalled=False,personalSaveAccessed=False)
    write(E/'build-inputs.json',receipt)
    baseline='Automation/Evidence/Outer425/normal/static.json'
    before=read(LAB/baseline)['sourceHashes'];now=plan.source_hashes()
    paths=[str(plan.SOURCE/n) for n in sorted(set(before)|set(now)) if before.get(n)!=now.get(n)]
    paths+=['Plugins/WayfarerRuntime/WayfarerRuntime.uplugin','Tools/UI298/release.py','Tools/Planet428/verify.py']
    paths += [p.relative_to(LAB).as_posix() for p in (LAB/'Tools/Outer429').glob('*') if p.suffix in ('.py','.inl')]
    paths += [target.relative_to(LAB).as_posix(),(E/'build-inputs.json').relative_to(LAB).as_posix()]
    paths += [str(old/n) for n in ('world04-review.json','world04-visual-review.json','outer-ready/receipt.json')]
    scope='Ordinary startup admission of the exact 105 reviewed WORLD04 pieces, guarded staged manifest and original material/collision assets. No market/save/catalog changes from MAIN425. Unpublished planetary modules remain opt-in and disabled; ordinary analytic-body path stays unchanged. Reuse WORLD04 imports/meshes/static sweep and original milestone transactions; test new startup disabled/invalid/valid, actual full-map routes and a separate reopen. Ordinary client 4 representative pictures per resolution through existing regional cargo/recovery fixture; no duplicate art preview suite. No installation until actual ordinary-client acceptance.'
    p=plan.create(paths,task='MAIN429',publish=True,impacts=['core','navigation','visual'],surfaces=2,baseline=baseline,scope_review=scope)
    write(E/'normal/acceptance-plan.json',p)
    write(E/'normal/capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for names in SHOTS.values() for n in names])
    for path in paths:
        if path.endswith('.py'):ast.parse((LAB/path).read_text('utf-8-sig'))
    print(dict(assets=len(ready['assets']),instances=105,sourceDelta=len(p['sourceDelta']),captures=8,installed=False))

if __name__=='__main__':prepare()
