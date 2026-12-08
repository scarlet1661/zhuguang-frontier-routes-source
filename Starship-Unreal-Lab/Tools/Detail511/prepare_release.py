"""Stage the single P17 cockpit mesh, retaining P16 as the comparison baseline."""
import ast, copy, hashlib, importlib, json, shutil, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
L=Path(__file__).resolve().parents[2]; T=Path(__file__).parent
E=L/'Automation/Evidence/Detail511'; O=E/'normal'; H=L/'Automation/Work/Release382Assets'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read, write, sha
from Workflow import plan

def main():
    assert not (E/'source-integration.json').exists()
    native=read(E/'native/assets.json'); cpu=read(E/'cpu-review.json')
    assert native['passed'] and native['protectedUnchanged'] and cpu['passed']
    binding=L/'Content/Vessels/C03/bindings.json'
    prior=read(L/'Automation/Evidence/Detail509/ordinary-assets-r1.json')
    assert sha(binding)==prior['bindings']['sha256']
    new=read(binding); matches=[r for r in new['scene']['meshes'] if r['id']=='SM_C03_Interior']; assert len(matches)==1
    oldpath=matches[0]['path']; assert '/Inspection509/' in oldpath
    matches[0]['path']='/Game/Wayfarer/Inspection511/C03Cockpit/Meshes/SM_C03_Interior.SM_C03_Interior'
    changes={binding:json.dumps(new,ensure_ascii=False,indent=2).encode()}
    text=(L/'Tools/Detail509/ordinary510.inl').read_text('utf-8-sig').replace('510','511')
    text=text.replace('{TEXT("aisle-before"),{70,200,140},{-400,290,45},false}', '{TEXT("approach-before"),{760,-110,262},{895,0,150},false}')
    text=text.replace('{TEXT("aisle-after"),{70,200,140},{-400,290,45},true}', '{TEXT("approach-after"),{760,-110,262},{895,0,150},true}')
    text=text.replace('{TEXT("service-before"),{-170,170,140},{-330,280,100},false}', '{TEXT("seated-before"),{842,0,220},{1842,0,220},false}')
    text=text.replace('{TEXT("service-after"),{-170,170,140},{-330,280,100},true}', '{TEXT("seated-after"),{842,0,220},{1842,0,220},true}')
    text=text.replace('Parts.Num()==3','Parts.Num()==1').replace('three changed meshes','one changed mesh')
    text=text.replace('if(N!=TEXT("SM_C03_Interior")&&N!=TEXT("SM_C03_Cooling_A")&&N!=TEXT("SM_C03_Cooling_B"))continue;', 'if(N!=TEXT("SM_C03_Interior"))continue;')
    text=text.replace('/Inspection509/C03ColdChain/', '/Inspection511/C03Cockpit/').replace('/Inspection472/C03Interior/', '/Inspection509/C03ColdChain/')
    assert 'aisle-' not in text and 'service-' not in text and 'Parts.Num()==3' not in text
    changes[S/'WayfarerDetail511Audit.inl']=text.encode()
    p=S/'WayfarerPackageAudit.cpp'; text=p.read_text('utf-8-sig')
    anchor='#include "WayfarerDetail510Audit.inl"'; assert text.count(anchor)==1
    text=text.replace(anchor,anchor+'\n#include "WayfarerDetail511Audit.inl"',1)
    anchor='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerDetail510")))'; assert text.count(anchor)==1
    text=text.replace(anchor,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerDetail511"))){if(auto Result=Detail511(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary P17 cockpit comparison"),B(Result,"passed"));Finish(R);}return;}\n'+anchor,1)
    changes[p]=text.encode()
    p=L/'Tools/Session370/capture.py'; text=p.read_text('utf-8')
    text=text.replace('def campaign_flags(version):',"def campaign_flags(version):\n    if version==511:return ['-WayfarerDetail511']",1)
    text=text.replace('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Detail511/normal').resolve(): (511, 'Detail511'),",1)
    text=text.replace("elif phase==108 and r.get('baseVersion')==510:","elif phase==108 and r.get('baseVersion') in (510,511):",1)
    text=text.replace('else {108} if normal_version in (479,480,483,510)', 'else {108} if normal_version in (479,480,483,510,511)',1)
    changes[p]=text.encode()
    p=L/'Tools/UI298/release.py'; text=p.read_text('utf8')
    anchor="'Detail509/ordinary-assets-r1.json' if version>=510 else"; assert text.count(anchor)==1
    text=text.replace(anchor,"'Detail511/ordinary-assets.json' if version>=511 else "+anchor,1)
    anchor="(version>=494 and rel.parts[:3]==('Content','Wayfarer','Inspection484'))"
    assert text.count(anchor)==1
    # Comparison dependency is exactly the accepted P16 Interior, not arbitrary inspection assets.
    relold='Content/Wayfarer/Inspection509/C03ColdChain/Meshes/SM_C03_Interior.uasset'
    expected=sha(L/relold)
    text=text.replace(anchor,anchor+f" or (version>=511 and rel.as_posix()=={relold!r} and digest=={expected!r})",1)
    changes[p]=text.encode()
    visual={n.replace('\\','/').lower():h for n,h in native['assets'].items()}
    visual['content/vessels/c03/bindings.json']=hashlib.sha256(changes[binding]).hexdigest()
    p=L/'Tools/Workflow/plan.py'; text=p.read_text('utf8'); anchor="    if '/config/' in '/'+path: return 'core'"; assert text.count(anchor)==1
    code='    # MAIN511: one reviewed NoCollision cockpit mesh and path-only binding.\n    detail511='+repr(visual)+'\n'
    code+="    if path in detail511 and (LAB/str(name).replace('\\\\','/')).is_file() and digest(LAB/str(name).replace('\\\\','/'))==detail511[path]: return 'visual'\n"
    changes[p]=text.replace(anchor,code+anchor,1).encode()
    rows=[]
    for p,data in changes.items():
        old=p.read_bytes() if p.exists() else None; backup=E/'production-before'/p.relative_to(L)
        if old is not None: backup.parent.mkdir(parents=True,exist_ok=True); backup.write_bytes(old)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None,rollback=str(backup) if old is not None else None))
    for n,h in native['assets'].items():
        assert Path(n).parts[:3]==('Content','Wayfarer','Inspection511') and sha(H/n)==h and not (L/n).exists()
    for n,h in native['assets'].items():
        dest=L/n; dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(H/n,dest)
    for row in rows:
        p=L/row['path']; assert (sha(p) if p.exists() else None)==row['beforeSHA256']; p.write_bytes(changes[p]); row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN511',files=rows,privateAssets=native['assets'],oldPath=oldpath,newPath=matches[0]['path'],desktopInstalled=False))
    v=copy.deepcopy(prior)
    for row in v['meshes']:
        if row['id']=='SM_C03_Interior':
            v['dependencies'][row['target']]=row['sha256']
            rel='Content/Wayfarer/Inspection511/C03Cockpit/Meshes/SM_C03_Interior.uasset'
            row.update(target=rel,source=str(L/rel),sha256=sha(L/rel))
    v['bindings'].update(source=str(binding),sha256=sha(binding));v['cookDirectories'].append('/Game/Wayfarer/Inspection511/C03Cockpit')
    v.update(task='MAIN511',installed=False);write(E/'ordinary-assets.json',v)
    importlib.reload(plan)
    paths=list(native['assets'])+[r['path'] for r in rows]+[p.relative_to(L).as_posix() for p in T.glob('*.py')]
    scope='P17 one private NoCollision Interior mesh, six cockpit components +252 triangles; 2635 ordered protected faces and 18 screen faces unchanged, native import/reopen and 105 finite screen rays passed. P16 cabinets/materials/lighting/gameplay/save unchanged. Normal title continue and cabin entry; two fixed-camera before/after pairs, baseline P16 swap restored. No repeat voyage/repair/freight tests.'
    q=plan.create(paths,task='MAIN511',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Detail509/normal-r2/static.json',scope_review=scope)
    assert not q['fullRegression'] and 'flight-handoff' not in q['requiredChecks'],q['requiredChecks']
    write(O/'acceptance-plan.json',q)
    write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('approach-before','approach-after','seated-before','seated-after')])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,protectedFaces=True,screenSightlines=True,evidence={str(E/'native/assets.json'):sha(E/'native/assets.json'),str(E/'cpu-review.json'):sha(E/'cpu-review.json')},scope=scope))
    for n in paths:
        if n.endswith('.py'): ast.parse((L/n).read_text('utf-8-sig'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:['approach-before','approach-after','seated-before','seated-after']}
    with tempfile.TemporaryDirectory(prefix='negative-',dir=E) as tmp:
        p=Path(tmp); assert not runner.accepted(p,'new',720)
        write(p/'status.json',dict(passed=True,sha256='old',height=720,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False))
        assert not runner.accepted(p,'new',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],missingAndStaleReceiptRejected=True))
    print(q['requiredChecks'])

if __name__=='__main__': main()
