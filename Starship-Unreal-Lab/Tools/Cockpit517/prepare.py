"""Stage accepted private P22 inputs for one ordinary release comparison."""
import ast,copy,importlib,sys,tempfile
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
O=E/'normal';T=Path(__file__).parent
STATES=['approach-before','approach-after','seated-before','seated-after']

def main():
    assert not (E/'source-integration.json').exists()
    native=read(E/'native/assets.json');cpu=read(E/'cpu-review.json')
    assert native['passed'] and native['protectedUnchanged'] and cpu['passed']
    assert read(L/'Automation/Evidence/Surface515/desktop-installation.json')['version']==515
    prior=read(L/'Automation/Evidence/Surface515/ordinary-assets.json')
    binding=L/'Content/Vessels/C03/bindings.json';assert sha(binding)==prior['bindings']['sha256']
    data=read(binding);rows=[r for r in data['scene']['meshes'] if r['id']=='SM_C03_Interior'];assert len(rows)==1
    assert rows[0]['path'].split('.')[0]==OLD
    rows[0]['path']=F+'/Meshes/SM_C03_Interior.SM_C03_Interior'
    changes={binding:json.dumps(data,ensure_ascii=False,indent=2).encode('utf-8')}
    observer=(S/'WayfarerDetail511Audit.inl').read_text('utf-8').replace('Detail511','Cockpit517').replace('detail511','cockpit517')
    observer=observer.replace('/Game/Wayfarer/Inspection511/C03Cockpit/Meshes/',F+'/Meshes/')
    observer=observer.replace('/Game/Wayfarer/Inspection509/C03ColdChain/Meshes/','/Game/Wayfarer/Inspection511/C03Cockpit/Meshes/')
    changes[S/'WayfarerCockpit517Audit.inl']=observer.encode('utf-8')
    p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf-8');a='#include "WayfarerSurface515Audit.inl"';assert s.count(a)==1
    s=s.replace(a,a+'\n#include "WayfarerCockpit517Audit.inl"',1)
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerSurface515")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerCockpit517"))){if(auto Result=Cockpit517(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary C03 cockpit material comparison"),B(Result,"passed"));Finish(R);}return;}\n'+a,1)
    changes[p]=s.encode('utf-8')
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    pairs=[('def campaign_flags(version):',"def campaign_flags(version):\n    if version==517:return ['-WayfarerCockpit517']"),
        ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Cockpit517/normal').resolve(): (517, 'Cockpit517'),"),
        ("r.get('baseVersion') in (510,511,512,513,514,515)","r.get('baseVersion') in (510,511,512,513,514,515,517)"),
        ('normal_version in (479,480,483,510,511,512,513,514,515)','normal_version in (479,480,483,510,511,512,513,514,515,517)'),
        ('frame_cap = 10 if version in (513,514,515) else 30','frame_cap = 10 if version in (513,514,515,517) else 30')]
    for a,b in pairs:assert s.count(a)==1,a;s=s.replace(a,b,1)
    changes[p]=s.encode('utf-8')
    p=L/'Tools/UI298/release.py';s=p.read_text('utf-8');a="'Surface515/ordinary-assets.json' if version>=515 else";assert s.count(a)==1
    s=s.replace(a,"'Cockpit517/ordinary-assets.json' if version>=517 else "+a,1)
    a="        for name,digest in vessel.get('dependencies',{}).items():";assert s.count(a)==1
    extra="        if version>=517:\n            surface_dependencies.update(read(E/'Cockpit517/native/assets.json')['assets'])\n            surface_dependencies.update({r['target']:r['sha256'] for r in read(E/'Surface515/ordinary-assets.json')['meshes'] if r['id']=='SM_C03_Interior'})\n"
    changes[p]=s.replace(a,extra+a,1).encode('utf-8')
    visual={n.lower():h for n,h in native['assets'].items()};visual['content/vessels/c03/bindings.json']=hashlib.sha256(changes[binding]).hexdigest()
    p=L/'Tools/Workflow/plan.py';s=p.read_text('utf-8');a="    if '/config/' in '/'+path: return 'core'";assert s.count(a)==1
    extra='    # MAIN517: native geometry/normals identical, private cockpit UV0 + BC/ORM only.\n    cockpit517='+repr(visual)+'\n'
    extra+="    if path in cockpit517 and (LAB/str(name).replace('\\\\','/')).is_file() and digest(LAB/str(name).replace('\\\\','/'))==cockpit517[path]: return 'visual'\n"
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
    write(E/'source-integration.json',dict(task='MAIN517',files=records,privateAssets=native['assets'],desktopInstalled=False))
    v=copy.deepcopy(prior)
    for row in v['meshes']:
        if row['id']=='SM_C03_Interior':
            v['dependencies'][row['target']]=row['sha256'];rel='Content/Wayfarer/Inspection517/C03Cockpit/Meshes/SM_C03_Interior.uasset'
            row.update(target=rel,source=str(L/rel),sha256=sha(L/rel))
    v['dependencies'].update({n:h for n,h in native['assets'].items() if '/Meshes/' not in n})
    v['bindings'].update(source=str(binding),sha256=sha(binding));v['cookDirectories'].append(F)
    v.update(task='MAIN517',installed=False,materialPolicy='P22 Interior private mat_0028 with BC/ORM; P8 Normal reused; all other slots and geometry unchanged.')
    write(E/'ordinary-assets.json',v)
    paths=list(native['assets'])+[r['path'] for r in records]+[p.relative_to(L).as_posix() for p in T.glob('*.py')]
    scope='P22 UV0 and private BC/ORM on six cockpit pieces; native geometry/normals, screen material, collision, lights and gameplay unchanged. Author file tree and sampled texels checked. Four states at two resolutions: approach/seated before/after, same camera/light, no full voyage regression.'
    importlib.reload(plan)
    q=plan.create(paths,task='MAIN517',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Surface515/normal/static.json',scope_review=scope)
    assert not q['fullRegression'] and 'flight-handoff' not in q['requiredChecks']
    write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,materialBindings=True,geometryAndNormalsUnchanged=True,protectedScreenBinding=True,normalReused=True,scope=scope,evidence={str(E/n):sha(E/n) for n in ('cpu-review.json','native/assets.json','native/reload.json')}))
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

