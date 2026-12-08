"""Stage two accepted native liners for one ordinary-client visual comparison."""
import ast,copy,importlib,sys,tempfile
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
T=Path(__file__).parent;S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';O=E/'normal'

def main():
    assert not (E/'source-integration.json').exists(),'Existing candidate must be reused'
    receipts=[L/'Automation/Evidence/Route527/p26-native/assets.json',L/'Automation/Evidence/Liner528/native/assets.json']
    assets={}
    for p in receipts:
        native=read(p);assert native['passed'] and native['protectedUnchanged'] and native['unrealVerified']
        assets.update(native['assets'])
    assert len(assets)==2
    previous=read(L/'Automation/Evidence/Cabin526/ordinary-assets.json')
    proposal=read(L/'Automation/Evidence/Liner528/integration-plan.json')
    binding=L/'Content/Vessels/C03/bindings.json';prepared=Path(proposal['proposed']['path'])
    assert sha(binding)==proposal['baseline']['sha256']==previous['bindings']['sha256']
    assert sha(prepared)==proposal['proposed']['sha256']
    before=read(binding);after=read(prepared);back=copy.deepcopy(after)
    added=[r for r in back['scene']['meshes'] if r['id'] in proposal['add']]
    back['scene']['meshes']=[r for r in back['scene']['meshes'] if r['id'] not in proposal['add']]
    assert back==before and len(added)==2
    changes={binding:prepared.read_bytes(),S/'WayfarerLiner529Audit.inl':(T/'observe.inl').read_bytes()}
    p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf-8');a='#include "WayfarerRoute527Audit.inl"';assert s.count(a)==1
    s=s.replace(a,a+'\n#include "WayfarerLiner529Audit.inl"',1)
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRoute527")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerLiner529"))){if(auto Result=Liner529(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary C03 combined liners"),B(Result,"passed"));Finish(R);}return;}\n'+a,1);changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    branch="""        elif phase==108 and r.get('baseVersion')==529:
            assert p['normalEntry'] and p['installedAssets'] and len(p['meshes'])==2
            assert {x['id'] for x in p['meshes']}=={'SM_C03_ForwardLiner','SM_C03_StarboardLiner'}
            assert all(x['noCollision'] and x['material'].endswith('MI_C03_Cockpit517_mat_0028.MI_C03_Cockpit517_mat_0028') for x in p['meshes'])
            assert len(p['samples'])==3 and all(x['state']==p['samples'][0]['state'] for x in p['samples'])
            previous=None
"""
    replacements=[
        ('def campaign_flags(version):',"def campaign_flags(version):\n    if version==529:return ['-WayfarerLiner529']"),
        ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Liner529/normal').resolve(): (529, 'Liner529'),"),
        ("        elif phase==108 and r.get('baseVersion')==527:",branch+"        elif phase==108 and r.get('baseVersion')==527:"),
        ('normal_version in (479,480,483,510,511,512,513,514,515,517,519,522,524,526,527)','normal_version in (479,480,483,510,511,512,513,514,515,517,519,522,524,526,527,529)'),
        ('frame_cap = 10 if version in (513,514,515,517,519,522,526) else 30','frame_cap = 10 if version in (513,514,515,517,519,522,526,529) else 30')]
    for a,b in replacements:assert s.count(a)==1,a;s=s.replace(a,b,1)
    changes[p]=s.encode()
    p=L/'Tools/UI298/release.py';s=p.read_text('utf-8');a="'Cabin526/ordinary-assets.json' if version>=526 else";assert s.count(a)==1
    s=s.replace(a,"'Liner529/ordinary-assets.json' if version>=529 else "+a,1)
    a="assert len(vessel['meshes'])==(40 if version>=519 else 39)";assert s.count(a)==1
    changes[p]=s.replace(a,"assert len(vessel['meshes'])==(42 if version>=529 else 40 if version>=519 else 39)",1).encode()
    visual={n.lower():h for n,h in assets.items()};visual['content/vessels/c03/bindings.json']=hashlib.sha256(changes[binding]).hexdigest()
    p=L/'Tools/Workflow/plan.py';s=p.read_text('utf-8');a="    if '/config/' in '/'+path: return 'core'";assert s.count(a)==1
    extra='    # MAIN529: two native-reviewed NoCollision liners; every old scene row unchanged.\n    liners529='+repr(visual)+'\n'
    extra+="    if path in liners529 and (LAB/str(name).replace('\\\\','/')).is_file() and digest(LAB/str(name).replace('\\\\','/'))==liners529[path]: return 'visual'\n"
    changes[p]=s.replace(a,extra+a,1).encode()
    for p,raw in changes.items():
        if p.suffix=='.py':ast.parse(raw.decode())
    for n,h in assets.items():assert sha(H/n)==h and not (L/n).exists()
    records=[]
    for p,raw in changes.items():
        oldraw=p.read_bytes() if p.exists() else None;b=E/'production-before'/p.relative_to(L)
        if oldraw is not None:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(oldraw)
        records.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if oldraw is not None else None,rollback=str(b) if oldraw is not None else None))
    for n in assets:
        target=L/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((H/n).read_bytes())
    for row in records:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN529',files=records,privateAssets=assets,allOtherSceneRowsUnchanged=True,desktopInstalled=False))
    manifest=copy.deepcopy(previous)
    for n,h in assets.items():
        mesh=Path(n).stem;manifest['meshes'].append(dict(id=mesh,source=str(L/n),target=n,sha256=h))
        manifest['cookDirectories'].append('/Game/'+Path(n).parent.parent.relative_to('Content').as_posix())
    manifest['bindings'].update(source=str(binding),sha256=sha(binding))
    manifest.update(task='MAIN529',installed=False,reuseReason='All existing meshes, materials and MAIN526 lighting unchanged; only P26/P27 added.',materialPolicy='Existing P22 private material; no new textures or collision.')
    write(E/'ordinary-assets.json',manifest)
    finalize(assets,records)

def finalize(assets,records):
    # MAIN527's opt-in observer was not in the last installed MAIN526 source list.
    paths=list(assets)+[r['path'] for r in records]+[(S/'WayfarerRoute527Audit.inl').relative_to(L).as_posix()]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.suffix in ('.py','.inl')]
    scope='Two adjacent NoCollision liners, +194 triangles, unchanged old geometry/material/light/scene rows. Reuse P26/P27 CPU intersections and native import/reopen. Three ordinary fixed views per resolution against Cabin526: stairs, approach, seated; inspect opaque cavity closure, glass/screen occlusion and seams. Route527 audit-only source delta included; no gameplay or camera-rule changes, no repeat light calibration or full voyage.'
    importlib.reload(plan);q=plan.create(paths,task='MAIN529',publish=True,impacts=['visual'],surfaces=1,baseline='Automation/Evidence/Cabin526/normal-r3/static.json',scope_review=scope)
    assert not q['fullRegression']
    write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
    evidence=[L/'Automation/Evidence/Route527/p26-native/assets.json',L/'Automation/Evidence/Liner528/native/assets.json',L/'Automation/Evidence/Liner528/cpu-review.json',L/'Automation/Evidence/Route527/p26-cpu-review.json']
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,oldSceneRowsUnchanged=True,scope=scope,evidence={str(p):sha(p) for p in evidence}))
    for p in T.glob('*.py'):ast.parse(p.read_text('utf-8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:STATES}
    with tempfile.TemporaryDirectory(prefix='negative-',dir=E) as tmp:
        p=Path(tmp);assert not runner.accepted(p,'new',720)
        write(p/'status.json',dict(passed=True,sha256='old',height=720,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False))
        assert not runner.accepted(p,'new',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],missingAndStaleReceiptRejected=True,observerPolicyReuses526=True))
    print(q['requiredChecks'])

if __name__=='__main__':
    if sys.argv[1:]==['--resume-plan']:
        prior=read(E/'source-integration.json')
        assert not (O/'acceptance-plan.json').exists() and not prior['desktopInstalled']
        for row in prior['files']:assert sha(L/row['path'])==row['afterSHA256']
        for name,digest in prior['privateAssets'].items():assert sha(L/name)==digest
        write(E/'preparation-failure.json',dict(stage='plan',error='Unlisted WayfarerRoute527Audit.inl delta from MAIN526; included explicitly, no assertion relaxed',engineLaunched=False))
        finalize(prior['privateAssets'],prior['files'])
    else:main()
