"""Stage four reviewed P19 assets for the ordinary candidate; desktop stays MAIN512."""
import ast,copy,hashlib,importlib,shutil,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Detail513';O=E/'normal';H=L/'Automation/Work/Release382Assets'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan
from capture import STATES

def main():
    assert not (E/'source-integration.json').exists()
    native=read(E/'native/assets.json');cpu=read(E/'cpu-review.json');assert native['passed'] and cpu['passed'] and native['protectedUnchanged']
    prior=read(L/'Automation/Evidence/Detail512/ordinary-assets.json');binding=L/'Content/Vessels/C03/bindings.json';assert sha(binding)==prior['bindings']['sha256']==cpu['bindingsSHA256']
    current=read(binding);new=copy.deepcopy(current);names={r['name'] for r in cpu['parts']}
    for row in new['scene']['meshes']:
        if row['id'] in names:row['path']='/Game/Wayfarer/Inspection513/C03Boarding/Meshes/'+row['id']+'.'+row['id']
    import json
    changes={binding:json.dumps(new,ensure_ascii=False,indent=2).encode(),S/'WayfarerDetail513Audit.inl':(T/'ordinary513.inl').read_bytes()}
    p=S/'WayfarerPackageAudit.cpp';text=p.read_text('utf-8-sig');anchor='#include "WayfarerDetail512Audit.inl"';assert text.count(anchor)==1
    text=text.replace(anchor,anchor+'\n#include "WayfarerDetail513Audit.inl"',1)
    anchor='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerDetail512")))';assert text.count(anchor)==1
    text=text.replace(anchor,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerDetail513"))){if(auto Result=Detail513(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary P19 boarding and loading comparison"),B(Result,"passed"));Finish(R);}return;}\n'+anchor,1);changes[p]=text.encode()
    p=L/'Tools/Session370/capture.py';text=p.read_text('utf8')
    replacements=[('def campaign_flags(version):',"def campaign_flags(version):\n    if version==513:return ['-WayfarerDetail513']"),
        ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Detail513/normal').resolve(): (513, 'Detail513'),"),
        ("elif phase==108 and r.get('baseVersion') in (510,511,512):\n            assert list(SHOTS)==[108] and len(p['samples'])==4", "elif phase==108 and r.get('baseVersion') in (510,511,512,513):\n            assert list(SHOTS)==[108] and len(p['samples'])==(6 if r.get('baseVersion')==513 else 4)"),
        ('normal_version in (479,480,483,510,511,512)','normal_version in (479,480,483,510,511,512,513)')]
    for a,b in replacements:assert text.count(a)==1,a;text=text.replace(a,b,1)
    changes[p]=text.encode()
    p=L/'Tools/UI298/release.py';text=p.read_text('utf8');anchor="'Detail512/ordinary-assets.json' if version>=512 else";assert text.count(anchor)==1
    changes[p]=text.replace(anchor,"'Detail513/ordinary-assets.json' if version>=513 else "+anchor,1).encode()
    p=L/'Tools/Workflow/gpu_queue.py';text=p.read_text('utf8');anchor='CLIENT_LANES={';assert text.count(anchor)==1
    changes[p]=text.replace(anchor,anchor+"\n    'detail513':(513,EV/'Detail513/normal','../Detail513/capture.py','client',[108]),",1).encode()
    visual={n.replace('\\','/').lower():h for n,h in native['assets'].items()};visual['content/vessels/c03/bindings.json']=hashlib.sha256(changes[binding]).hexdigest()
    p=L/'Tools/Workflow/plan.py';text=p.read_text('utf8');anchor="    if '/config/' in '/'+path: return 'core'";assert text.count(anchor)==1
    code='    # MAIN513: four reviewed NoCollision meshes, path-only bindings; rigid-sweep containment proved.\n    detail513='+repr(visual)+'\n'
    code+="    if path in detail513 and (LAB/str(name).replace('\\\\','/')).is_file() and digest(LAB/str(name).replace('\\\\','/'))==detail513[path]: return 'visual'\n"
    changes[p]=text.replace(anchor,code+anchor,1).encode()
    for p,data in changes.items():
        if p.suffix=='.py':ast.parse(data.decode('utf-8-sig'))
    rows=[]
    for p,data in changes.items():
        old=p.read_bytes() if p.exists() else None;backup=E/'production-before'/p.relative_to(L)
        if old is not None:backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(old)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None,rollback=str(backup) if old is not None else None))
    for n,h in native['assets'].items():assert Path(n).parts[:3]==('Content','Wayfarer','Inspection513') and sha(H/n)==h and not (L/n).exists()
    for n,h in native['assets'].items():dest=L/n;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(H/n,dest)
    for row in rows:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN513',files=rows,privateAssets=native['assets'],desktopInstalled=False))
    v=copy.deepcopy(prior)
    for row in v['meshes']:
        if row['id'] in names:
            v['dependencies'][row['target']]=row['sha256'];rel='Content/Wayfarer/Inspection513/C03Boarding/Meshes/'+row['id']+'.uasset'
            row.update(target=rel,source=str(L/rel),sha256=sha(L/rel))
    v['bindings'].update(source=str(binding),sha256=sha(binding));v['cookDirectories'].append('/Game/Wayfarer/Inspection513/C03Boarding');v.update(task='MAIN513',installed=False);write(E/'ordinary-assets.json',v)
    importlib.reload(plan)
    paths=list(native['assets'])+[r['path'] for r in rows]+[p.relative_to(L).as_posix() for p in T.glob('*.py')]+['Tools/Detail513/ordinary513.inl']
    scope='Four P19 visual NoCollision lift meshes, +216 triangles. Exact carrying quads, whole convex-solid containment and unchanged rig prove no new intrusion for every rigid pose. Native import/reopen passed. No gameplay, save, lighting, collision, capacity or material changes. Three fixed normal-client before/after pairs (boarding unchanged, ground lift, deck lift), pose/mesh swaps restored. Reuse P16/P17/P18r1 and original rig acceptance; no repeat voyage, repair, trades.'
    q=plan.create(paths,task='MAIN513',publish=True,impacts=['visual'],surfaces=3,baseline='Automation/Evidence/Detail512/normal/static.json',scope_review=scope)
    assert not q['fullRegression'] and 'flight-handoff' not in q['requiredChecks']
    write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in STATES])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,protectedFaces=True,clearance=True,evidence={str(E/'native/assets.json'):sha(E/'native/assets.json'),str(E/'cpu-review.json'):sha(E/'cpu-review.json')},scope=scope))
    for n in paths:
        if n.endswith('.py'):ast.parse((L/n).read_text('utf-8-sig'))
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
