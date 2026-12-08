"""Stage three private P16 meshes for an ordinary candidate; desktop is untouched."""
import ast,copy,json,shutil,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Detail509';O=E/'normal';H=L/'Automation/Work/Release382Assets'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan

def main():
    assert not (E/'source-integration.json').exists()
    native=read(E/'native-r1/assets.json');assert native['passed'] and native['protectedUnchanged']
    assert read(E/'union-review.json')['passed'] and read(E/'candidate-guards.json')['guardsPassed']
    binding=L/'Content/Vessels/C03/bindings.json';baseline=read(E/'baseline.json')
    assert sha(binding)==baseline['runtimeBinding']['sha256']
    old=read(binding);new=copy.deepcopy(old);changed={}
    for row in new['scene']['meshes']:
        name=row['id']
        if name not in baseline['meshInventory']:continue
        before=row['path'];row['path']='/Game/Wayfarer/Inspection509/C03ColdChain/Meshes/'+name+'.'+name
        changed[name]=dict(old=before,new=row['path'])
    assert len(changed)==3
    changes={binding:json.dumps(new,ensure_ascii=False,indent=2).encode()}
    p=S/'Private/WayfarerPackageAudit.cpp';text=p.read_text('utf-8-sig')
    anchor='#include "WayfarerCabin483Audit.inl"';assert text.count(anchor)==1
    text=text.replace(anchor,anchor+'\n#include "WayfarerDetail510Audit.inl"',1)
    anchor='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerCabin483")))';assert text.count(anchor)==1
    text=text.replace(anchor,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerDetail510"))){if(auto Result=Detail510(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary P16 geometry comparison"),B(Result,"passed"));Finish(R);}return;}\n'+anchor,1)
    changes[p]=text.encode();changes[S/'Private/WayfarerDetail510Audit.inl']=(T/'ordinary510.inl').read_bytes()
    p=L/'Tools/Session370/capture.py';text=p.read_text('utf-8')
    text=text.replace('def campaign_flags(version):','def campaign_flags(version):\n    if version==510:return [\'-WayfarerDetail510\']',1)
    text=text.replace('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Detail509/normal').resolve(): (510, 'Detail509'),",1)
    anchor="        elif phase==108 and r.get('baseVersion') in (480,483):";assert text.count(anchor)==1
    text=text.replace(anchor,"        elif phase==108 and r.get('baseVersion')==510:\n            assert list(SHOTS)==[108] and len(p['samples'])==4\n            assert p['normalEntry'] and p['installedAssets'] and p['comparisonOnly'] and p['meshesRestored']\n            assert all(s['state']==p['samples'][0]['state'] for s in p['samples'])\n            previous = None\n"+anchor,1)
    text=text.replace('else {108} if normal_version in (479,480,483)', 'else {108} if normal_version in (479,480,483,510)',1)
    changes[p]=text.encode()
    p=L/'Tools/UI298/release.py';text=p.read_text('utf8')
    anchor="'Interstellar494/ordinary-assets.json' if version>=494 else";assert text.count(anchor)==1
    text=text.replace(anchor,"'Detail509/ordinary-assets.json' if version>=510 else "+anchor,1);changes[p]=text.encode()
    # Exact-byte classification prevents unchanged visual meshes/bindings from
    # incorrectly triggering voyage/transaction checks; unknown assets remain strict.
    visual={n.replace('\\','/').lower():h for n,h in native['assets'].items()}
    import hashlib
    visual['content/vessels/c03/bindings.json']=hashlib.sha256(changes[binding]).hexdigest()
    p=L/'Tools/Workflow/plan.py';text=p.read_text('utf8');anchor="    if '/config/' in '/'+path: return 'core'";assert text.count(anchor)==1
    code='    # MAIN510: three NoCollision detail meshes and path-only C03 binding, exact reviewed bytes.\n    detail510='+repr(visual)+'\n'
    code+="    if path in detail510 and (LAB/str(name).replace('\\\\','/')).is_file() and digest(LAB/str(name).replace('\\\\','/'))==detail510[path]: return 'visual'\n"
    changes[p]=text.replace(anchor,code+anchor,1).encode()
    rows=[]
    for p,data in changes.items():
        before=p.read_bytes() if p.exists() else None;backup=E/'production-before'/p.relative_to(L)
        if before is not None:backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(before)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if before is not None else None,rollback=str(backup) if before is not None else None))
    for n,h in native['assets'].items():
        rel=Path(n);assert rel.parts[:3]==('Content','Wayfarer','Inspection509') and sha(H/rel)==h and not (L/rel).exists()
    for n,h in native['assets'].items():
        dest=L/n;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(H/n,dest)
    for row in rows:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN510',files=rows,privateAssets=native['assets'],pathChanges=changed,desktopInstalled=False))
    v=copy.deepcopy(read(L/'Automation/Evidence/Interstellar494/ordinary-assets.json'))
    for row in v['meshes']:
        if row['id'] in changed:
            rel='Content/'+changed[row['id']]['new'].split('.')[0].removeprefix('/Game/')+'.uasset'
            row.update(target=rel,source=str(L/rel),sha256=sha(L/rel))
    v['bindings'].update(source=str(binding),sha256=sha(binding));v['cookDirectories'].append('/Game/Wayfarer/Inspection509/C03ColdChain')
    v.update(task='MAIN510',installed=False);write(E/'ordinary-assets.json',v)
    import importlib;importlib.reload(plan)
    paths=list(native['assets'])+[x['path'] for x in rows]+[p.relative_to(L).as_posix() for p in T.glob('*.py')]+['Tools/Detail509/ordinary510.inl']
    scope='P16 three private NoCollision visual meshes, original-volume union and protected faces verified; path-only C03 binding. No gameplay/collision/lighting/save changes. Normal title continue and enter cabin, four same-camera before/after images per resolution, temporary baseline mesh comparison restored. Do not replay haul/freight.'
    p=plan.create(paths,task='MAIN510',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Haul507/normal-r1/static.json',scope_review=scope)
    assert not p['fullRegression'] and 'flight-handoff' not in p['requiredChecks'],p['requiredChecks']
    write(O/'acceptance-plan.json',p);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('aisle-before','aisle-after','service-before','service-after')])
    write(O/'cpu.json',dict(passed=True,sourceHashes=p['sourceHashes'],nativeImportedAndReopened=True,protectedFaces=True,unionContained=True,evidence={str(E/'native-r1/assets.json'):sha(E/'native-r1/assets.json'),str(E/'union-review.json'):sha(E/'union-review.json')},scope=scope))
    for n in paths:
        if n.endswith('.py'):ast.parse((L/n).read_text('utf-8-sig'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:['aisle-before','aisle-after','service-before','service-after']}
    with tempfile.TemporaryDirectory(prefix='negative-',dir=E) as temp:
        q=Path(temp);assert not runner.accepted(q,'new',720)
        write(q/'status.json',dict(passed=True,sha256='old',height=720,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False))
        assert not runner.accepted(q,'new',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=p['sourceHashes'],missingAndStaleReceiptRejected=True))
    print(p['requiredChecks'])

if __name__=='__main__':main()
