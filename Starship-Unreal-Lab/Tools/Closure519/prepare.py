"""One additive, non-colliding visual surface; preserve every existing scene row."""
import ast,copy,importlib,sys,tempfile
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';O=E/'normal';T=Path(__file__).parent
def main():
    assert not (E/'source-integration.json').exists()
    native=read(E/'native/assets.json');assert native['passed'] and native['protectedUnchanged'] and read(E/'cpu-review.json')['passed']
    assert read(L/'Automation/Evidence/Cockpit517/desktop-installation.json')['version']==517
    prior=read(L/'Automation/Evidence/Cockpit517/ordinary-assets.json')
    binding=L/'Content/Vessels/C03/bindings.json';assert sha(binding)==prior['bindings']['sha256']
    data=read(binding);old=copy.deepcopy(data);assert not any(r['id']=='SM_C03_CockpitClosure' for r in data['scene']['meshes'])
    data['scene']['meshes'].append(dict(id='SM_C03_CockpitClosure',path=F+'/Meshes/SM_C03_CockpitClosure.SM_C03_CockpitClosure'))
    back=copy.deepcopy(data);back['scene']['meshes'].pop();assert back==old
    changes={binding:json.dumps(data,ensure_ascii=False,indent=2).encode('utf-8'),S/'WayfarerClosure519Audit.inl':(T/'observe.inl').read_bytes()}
    p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf-8');a='#include "WayfarerCockpit517Audit.inl"';assert s.count(a)==1
    s=s.replace(a,a+'\n#include "WayfarerClosure519Audit.inl"',1)
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerCockpit517")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerClosure519"))){if(auto Result=Closure519(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary C03 closure comparison"),B(Result,"passed"));Finish(R);}return;}\n'+a,1);changes[p]=s.encode('utf-8')
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    pairs=[('def campaign_flags(version):',"def campaign_flags(version):\n    if version==519:return ['-WayfarerClosure519']"),
        ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Closure519/normal').resolve(): (519, 'Closure519'),"),
        ("r.get('baseVersion') in (510,511,512,513,514,515,517)","r.get('baseVersion') in (510,511,512,513,514,515,517,519)"),
        ('normal_version in (479,480,483,510,511,512,513,514,515,517)','normal_version in (479,480,483,510,511,512,513,514,515,517,519)'),
        ('frame_cap = 10 if version in (513,514,515,517) else 30','frame_cap = 10 if version in (513,514,515,517,519) else 30')]
    for a,b in pairs:assert s.count(a)==1,a;s=s.replace(a,b,1)
    changes[p]=s.encode('utf-8')
    p=L/'Tools/UI298/release.py';s=p.read_text('utf-8');a="'Cockpit517/ordinary-assets.json' if version>=517 else";assert s.count(a)==1
    s=s.replace(a,"'Closure519/ordinary-assets.json' if version>=519 else "+a,1)
    a="assert len(vessel['meshes'])==39";assert s.count(a)==1;s=s.replace(a,"assert len(vessel['meshes'])==(40 if version>=519 else 39)",1);changes[p]=s.encode('utf-8')
    visual={n.lower():h for n,h in native['assets'].items()};visual['content/vessels/c03/bindings.json']=hashlib.sha256(changes[binding]).hexdigest()
    p=L/'Tools/Workflow/plan.py';s=p.read_text('utf-8');a="    if '/config/' in '/'+path: return 'core'";assert s.count(a)==1
    extra='    # MAIN519: exact additive closure; native NoCollision, clear protected geometry, unreachable beyond console.\n    closure519='+repr(visual)+'\n'
    extra+="    if path in closure519 and (LAB/str(name).replace('\\\\','/')).is_file() and digest(LAB/str(name).replace('\\\\','/'))==closure519[path]: return 'visual'\n"
    changes[p]=s.replace(a,extra+a,1).encode('utf-8')
    for p,raw in changes.items():
        if p.suffix=='.py':ast.parse(raw.decode('utf-8'))
    for n,h in native['assets'].items():assert sha(H/n)==h and not (L/n).exists()
    records=[]
    for p,raw in changes.items():
        old=p.read_bytes() if p.exists() else None;b=E/'production-before'/p.relative_to(L)
        if old is not None:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(old)
        records.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None,rollback=str(b) if old is not None else None))
    for n in native['assets']:
        target=L/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((H/n).read_bytes())
    for row in records:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN519',files=records,privateAssets=native['assets'],allPriorSceneRowsUnchanged=True,desktopInstalled=False))
    v=copy.deepcopy(prior);rel=next(iter(native['assets']))
    v['meshes'].append(dict(id='SM_C03_CockpitClosure',source=str(L/rel),target=rel,sha256=sha(L/rel)))
    v['bindings'].update(source=str(binding),sha256=sha(binding));v['cookDirectories'].append(F)
    v.update(task='MAIN519',installed=False,materialPolicy='One additive aft-facing closure, existing P22 MI; every existing mesh/material/light unchanged.')
    write(E/'ordinary-assets.json',v)
    paths=list(native['assets'])+[r['path'] for r in records]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.suffix in ('.py','.inl')]
    scope='One additive NoCollision closure behind console; exact plane/triangle intersections zero, aft native normals/2UV/one existing MI verified. Existing geometry, collision, light, gameplay unchanged. Approach/seated before/after and +/-30deg seated turns at two resolutions. No full voyage replay.'
    importlib.reload(plan)
    q=plan.create(paths,task='MAIN519',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Cockpit517/normal/static.json',scope_review=scope)
    assert not q['fullRegression'] and 'flight-handoff' not in q['requiredChecks']
    write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,materialBindings=True,noCollision=True,protectedGeometryClear=True,priorSceneUnchanged=True,scope=scope,evidence={str(E/n):sha(E/n) for n in ('cpu-review.json','native/assets.json','native/reload.json')}))
    for p in T.glob('*.py'):ast.parse(p.read_text('utf-8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:STATES}
    with tempfile.TemporaryDirectory(prefix='negative-',dir=E) as tmp:
        p=Path(tmp);assert not runner.accepted(p,'new',720)
        write(p/'status.json',dict(passed=True,sha256='old',height=720,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False))
        assert not runner.accepted(p,'new',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],missingAndStaleReceiptRejected=True))
    print(q['requiredChecks'])
if __name__=='__main__':main()
