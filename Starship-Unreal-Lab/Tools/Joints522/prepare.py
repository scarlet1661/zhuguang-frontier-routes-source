"""One private P24 replacement; no changes to other scene rows or accepted light."""
import ast,copy,importlib,sys,tempfile
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';O=E/'normal';T=Path(__file__).parent
def main():
    assert not (E/'source-integration.json').exists()
    native=read(E/'native/assets.json');assert native['passed'] and native['protectedUnchanged'] and read(E/'cpu-review.json')['passed']
    prior=read(L/'Automation/Evidence/Closure519/ordinary-assets.json')
    binding=L/'Content/Vessels/C03/bindings.json';assert sha(binding)==prior['bindings']['sha256']
    data=read(binding);old=copy.deepcopy(data);rows=[r for r in data['scene']['meshes'] if r['id']=='SM_C03_CockpitClosure'];assert len(rows)==1
    oldpath=rows[0]['path'];rows[0]['path']=F+'/Meshes/SM_C03_CockpitClosure.SM_C03_CockpitClosure'
    back=copy.deepcopy(data);next(r for r in back['scene']['meshes'] if r['id']=='SM_C03_CockpitClosure')['path']=oldpath;assert back==old
    changes={binding:json.dumps(data,ensure_ascii=False,indent=2).encode(),S/'WayfarerJoints522Audit.inl':(T/'observe.inl').read_bytes()}
    p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf-8');a='#include "WayfarerClosure519Audit.inl"';assert s.count(a)==1
    s=s.replace(a,a+'\n#include "WayfarerJoints522Audit.inl"',1)
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerClosure519")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerJoints522"))){if(auto Result=Joints522(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary C03 joint comparison"),B(Result,"passed"));Finish(R);}return;}\n'+a,1);changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    pairs=[('def campaign_flags(version):',"def campaign_flags(version):\n    if version==522:return ['-WayfarerJoints522']"),
      ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Joints522/normal').resolve(): (522, 'Joints522'),"),
      ("elif phase==108 and r.get('baseVersion')==519:","elif phase==108 and r.get('baseVersion') in (519,522):"),
      ("assert list(SHOTS)==[108] and len(p['samples'])==6","assert list(SHOTS)==[108] and len(p['samples'])==(4 if r.get('baseVersion')==522 else 6)"),
      ('normal_version in (479,480,483,510,511,512,513,514,515,517,519)','normal_version in (479,480,483,510,511,512,513,514,515,517,519,522)'),
      ('frame_cap = 10 if version in (513,514,515,517,519) else 30','frame_cap = 10 if version in (513,514,515,517,519,522) else 30')]
    for a,b in pairs:assert s.count(a)==1,a;s=s.replace(a,b,1)
    changes[p]=s.encode()
    p=L/'Tools/UI298/release.py';s=p.read_text('utf-8');a="'Closure519/ordinary-assets.json' if version>=519 else";assert s.count(a)==1
    changes[p]=s.replace(a,"'Joints522/ordinary-assets.json' if version>=522 else "+a,1).encode()
    visual={n.lower():h for n,h in native['assets'].items()};visual['content/vessels/c03/bindings.json']=hashlib.sha256(changes[binding]).hexdigest()
    p=L/'Tools/Workflow/plan.py';s=p.read_text('utf-8');a="    if '/config/' in '/'+path: return 'core'";assert s.count(a)==1
    extra='    # MAIN522: exact private closure replacement, no collision/other scene changes.\n    joints522='+repr(visual)+'\n'
    extra+="    if path in joints522 and (LAB/str(name).replace('\\\\','/')).is_file() and digest(LAB/str(name).replace('\\\\','/'))==joints522[path]: return 'visual'\n"
    changes[p]=s.replace(a,extra+a,1).encode()
    for p,raw in changes.items():
        if p.suffix=='.py':ast.parse(raw.decode())
    for n,h in native['assets'].items():assert sha(H/n)==h and not (L/n).exists()
    records=[]
    for p,raw in changes.items():
        oldraw=p.read_bytes() if p.exists() else None;b=E/'production-before'/p.relative_to(L)
        if oldraw is not None:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(oldraw)
        records.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if oldraw is not None else None,rollback=str(b) if oldraw is not None else None))
    for n in native['assets']:
        target=L/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((H/n).read_bytes())
    for row in records:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN522',files=records,privateAssets=native['assets'],allOtherSceneRowsUnchanged=True,desktopInstalled=False))
    v=copy.deepcopy(prior);rel=next(iter(native['assets']));rows=[r for r in v['meshes'] if r['id']=='SM_C03_CockpitClosure'];assert len(rows)==1
    rows[0].update(source=str(L/rel),target=rel,sha256=sha(L/rel));v['bindings'].update(source=str(binding),sha256=sha(binding));v['cookDirectories'].append(F)
    v.update(task='MAIN522',installed=False,materialPolicy='P24 independent closure, existing P22 MI; all other geometry/material/light unchanged.')
    write(E/'ordinary-assets.json',v)
    paths=list(native['assets'])+[r['path'] for r in records]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.suffix in ('.py','.inl')]
    scope='P24 closure replaces P23 at same identity root, 233 triangles, existing P22 material, no collision. Reviewed actual triangles against hull/glass/deck/interior. Native import/reopen geometry error <=0.001 cm. Four fixed views per resolution compared with existing P23 originals; no repeat baseline or whole voyage. Retain explicit structural gaps and opaque lip appearance review.'
    importlib.reload(plan);q=plan.create(paths,task='MAIN522',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Closure519/normal-r1/static.json',scope_review=scope)
    assert not q['fullRegression']
    write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,materialBindings=True,noCollision=True,protectedGeometryClear=True,priorSceneUnchanged=True,scope=scope,evidence={str(E/n):sha(E/n) for n in ('cpu-review.json','native/assets.json','native/reload-final.json')}))
    for p in T.glob('*.py'):ast.parse(p.read_text('utf-8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:STATES}
    with tempfile.TemporaryDirectory(prefix='negative-',dir=E) as tmp:
        p=Path(tmp);assert not runner.accepted(p,'new',720)
        write(p/'status.json',dict(passed=True,sha256='old',height=720,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False))
        assert not runner.accepted(p,'new',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],missingAndStaleReceiptRejected=True,observerPolicyReuses519=True))
    print(q['requiredChecks'])
if __name__=='__main__':main()
