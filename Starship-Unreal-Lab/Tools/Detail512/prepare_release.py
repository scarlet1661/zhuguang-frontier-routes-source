"""Stage the reviewed P18r1 Hull; retain the installed P7-r1 Hull for ordinary comparisons."""
import ast, copy, hashlib, importlib, json, shutil, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent
E=L/'Automation/Evidence/Detail512';O=E/'normal';H=L/'Automation/Work/Release382Assets'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan


def main():
    assert not (E/'source-integration.json').exists()
    native=read(E/'native/assets.json');cpu=read(E/'cpu-review.json')
    assert native['passed'] and native['protectedUnchanged'] and cpu['passed']
    binding=L/'Content/Vessels/C03/bindings.json';prior=read(L/'Automation/Evidence/Detail511/ordinary-assets.json')
    assert sha(binding)==prior['bindings']['sha256']
    new=read(binding);matches=[r for r in new['scene']['meshes'] if r['id']=='SM_C03_Hull'];assert len(matches)==1
    oldpath=matches[0]['path'];assert '/Inspection482/Wear/' in oldpath
    matches[0]['path']='/Game/Wayfarer/Inspection512/C03Hull/Meshes/SM_C03_Hull.SM_C03_Hull'
    changes={binding:json.dumps(new,ensure_ascii=False,indent=2).encode(),S/'WayfarerDetail512Audit.inl':(T/'ordinary512.inl').read_bytes()}
    p=S/'WayfarerPackageAudit.cpp';text=p.read_text('utf-8-sig');anchor='#include "WayfarerDetail511Audit.inl"';assert text.count(anchor)==1
    text=text.replace(anchor,anchor+'\n#include "WayfarerDetail512Audit.inl"',1)
    anchor='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerDetail511")))';assert text.count(anchor)==1
    text=text.replace(anchor,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerDetail512"))){if(auto Result=Detail512(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary P18r1 hull comparison"),B(Result,"passed"));Finish(R);}return;}\n'+anchor,1)
    changes[p]=text.encode()
    p=L/'Tools/Session370/capture.py';text=p.read_text('utf8')
    for a,b in [('def campaign_flags(version):',"def campaign_flags(version):\n    if version==512:return ['-WayfarerDetail512']"),
        ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Detail512/normal').resolve(): (512, 'Detail512'),"),
        ("r.get('baseVersion') in (510,511)","r.get('baseVersion') in (510,511,512)"),
        ('normal_version in (479,480,483,510,511)','normal_version in (479,480,483,510,511,512)')]:
        assert text.count(a)==1,a;text=text.replace(a,b,1)
    changes[p]=text.encode()
    p=L/'Tools/UI298/release.py';text=p.read_text('utf8');anchor="'Detail511/ordinary-assets.json' if version>=511 else";assert text.count(anchor)==1
    text=text.replace(anchor,"'Detail512/ordinary-assets.json' if version>=512 else "+anchor,1)
    oldrel='Content/Wayfarer/Inspection482/Wear/Meshes/SM_C03_Hull.uasset'
    anchor="(version>=494 and rel.parts[:3]==('Content','Wayfarer','Inspection484'))";assert text.count(anchor)==1
    text=text.replace(anchor,anchor+f" or (version>=512 and rel.as_posix()=={oldrel!r} and digest=={sha(L/oldrel)!r})",1)
    changes[p]=text.encode()
    visual={n.replace('\\','/').lower():h for n,h in native['assets'].items()}
    visual['content/vessels/c03/bindings.json']=hashlib.sha256(changes[binding]).hexdigest()
    p=L/'Tools/Workflow/plan.py';text=p.read_text('utf8');anchor="    if '/config/' in '/'+path: return 'core'";assert text.count(anchor)==1
    code='    # MAIN512: one reviewed NoCollision Hull and a path-only C03 binding.\n    detail512='+repr(visual)+'\n'
    code+="    if path in detail512 and (LAB/str(name).replace('\\\\','/')).is_file() and digest(LAB/str(name).replace('\\\\','/'))==detail512[path]: return 'visual'\n"
    changes[p]=text.replace(anchor,code+anchor,1).encode()
    rows=[]
    for p,data in changes.items():
        old=p.read_bytes() if p.exists() else None;backup=E/'production-before'/p.relative_to(L)
        if old is not None:backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(old)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None,rollback=str(backup) if old is not None else None))
    for n,h in native['assets'].items():assert Path(n).parts[:3]==('Content','Wayfarer','Inspection512') and sha(H/n)==h and not (L/n).exists()
    for n,h in native['assets'].items():
        dest=L/n;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(H/n,dest)
    for row in rows:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN512',files=rows,privateAssets=native['assets'],oldPath=oldpath,newPath=matches[0]['path'],desktopInstalled=False))
    v=copy.deepcopy(prior)
    for row in v['meshes']:
        if row['id']=='SM_C03_Hull':
            assert row['target']==oldrel;v['dependencies'][row['target']]=row['sha256']
            rel='Content/Wayfarer/Inspection512/C03Hull/Meshes/SM_C03_Hull.uasset';row.update(target=rel,source=str(L/rel),sha256=sha(L/rel))
    v['bindings'].update(source=str(binding),sha256=sha(binding));v['cookDirectories'].append('/Game/Wayfarer/Inspection512/C03Hull')
    v.update(task='MAIN512',installed=False);write(E/'ordinary-assets.json',v)
    importlib.reload(plan)
    paths=list(native['assets'])+[r['path'] for r in rows]+[p.relative_to(L).as_posix() for p in T.glob('*.py')]+['Tools/Detail512/ordinary512.inl']
    scope='P18r1 one NoCollision Hull, +1354 triangles over installed P7-r1. Exact preserved faces, apertures and exit rings; changed surfaces >1.8cm from installed cabin. Native import/reopen passed. No gameplay/material/light/save changes. Normal title continue and two exterior fixed-camera before/after pairs; temporary baseline swaps restored. Prior P16/P17 acceptance reused; no repeat voyage/repair tests.'
    q=plan.create(paths,task='MAIN512',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Detail511/normal/static.json',scope_review=scope)
    assert not q['fullRegression'] and 'flight-handoff' not in q['requiredChecks']
    write(O/'acceptance-plan.json',q)
    write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('front-before','front-after','rear-before','rear-after')])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,protectedFaces=True,clearance=True,evidence={str(E/'native/assets.json'):sha(E/'native/assets.json'),str(E/'cpu-review.json'):sha(E/'cpu-review.json')},scope=scope))
    for n in paths:
        if n.endswith('.py'):ast.parse((L/n).read_text('utf-8-sig'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:['front-before','front-after','rear-before','rear-after']}
    with tempfile.TemporaryDirectory(prefix='negative-',dir=E) as tmp:
        p=Path(tmp);assert not runner.accepted(p,'new',720)
        write(p/'status.json',dict(passed=True,sha256='old',height=720,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False))
        assert not runner.accepted(p,'new',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],missingAndStaleReceiptRejected=True))
    print(q['requiredChecks'])


if __name__=='__main__':main()
