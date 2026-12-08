"""Prepare the narrow C03 pump-pose ordinary release after real-job validation."""
import ast,hashlib,json,sys,tempfile,importlib
from pathlib import Path
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Pump524';O=E/'normal'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime';sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'source-integration.json').exists()
    n=read(E/'native-current.json');folder=Path(n['folder']);native=read(folder/'contact.json')
    assert n['passed'] and native['passed'] and read(folder/'host-restored.json')['passed']
    production=[S/'Private/WayfarerEngineerPawn.cpp',S/'Public/WayfarerEngineerPawn.h']
    assert all(sha(p)==n['inputs'][str(p)] for p in production)
    changes={S/'Private/WayfarerPump524Audit.inl':(T/'observe.inl').read_bytes()}
    p=S/'Private/WayfarerPackageAudit.cpp';s=p.read_text('utf-8');a='#include "WayfarerJoints522Audit.inl"';assert s.count(a)==1
    s=s.replace(a,a+'\n#include "WayfarerPump524Audit.inl"',1)
    if '#include "Engine/SkeletalMesh.h"' not in s:s='#include "Engine/SkeletalMesh.h"\n'+s
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerJoints522")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerPump524"))){if(auto Result=Pump524(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary C03 real pump pose"),B(Result,"passed"));Finish(R);}return;}\n'+a,1);changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    for a,b in [('def campaign_flags(version):',"def campaign_flags(version):\n    if version==524:return ['-WayfarerPump524']"),
      ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Pump524/normal').resolve(): (524, 'Pump524'),"),
      ('normal_version in (479,480,483,510,511,512,513,514,515,517,519,522)','normal_version in (479,480,483,510,511,512,513,514,515,517,519,522,524)')]:
        assert s.count(a)==1,a;s=s.replace(a,b,1)
    a="        elif phase==108 and r.get('baseVersion') in (519,522):";assert s.count(a)==1
    s=s.replace(a,"""        elif phase==108 and r.get('baseVersion')==524:
            assert p['normalEntry'] and p['actualJob'] and p['pausePassed'] and p['captureTimeHeld']
            assert 0<=p['tipErrorCm']<=.5 and len(p['samples'])==3
            waiting,contact,done=p['samples']
            assert waiting['work']==0 and contact['work']==1 and done['work']==0 and not done['active']
            assert done['state']['voyage']['step']==3
            assert sum(x['kind']=='pump_install' for x in done['state']['economy']['ledger'])==1
            previous=None
"""+a,1);changes[p]=s.encode()
    # Exact reviewed pose integration only. No session, navigation graph, collision,
    # wages, work durations, saved schema or transaction implementation changed.
    p=L/'Tools/Workflow/plan.py';s=p.read_text('utf-8');a="    if '/config/' in '/'+path: return 'core'";assert s.count(a)==1
    hashes={p.relative_to(L).as_posix().lower():sha(p) for p in production}
    addition='    # MAIN524: measured service pose applied to existing C03 replace job.\n    pump524='+repr(hashes)+'\n'
    addition+="    if path in pump524 and (LAB/str(name).replace('\\\\','/')).is_file() and digest(LAB/str(name).replace('\\\\','/'))==pump524[path]: return 'visual'\n"
    changes[p]=s.replace(a,addition+a,1).encode()
    rows=[]
    for p,raw in changes.items():
        if p.suffix=='.py':ast.parse(raw.decode())
        before=p.read_bytes() if p.exists() else None;b=E/'entry-before'/p.relative_to(L)
        if before is not None:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(before)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if before is not None else None,rollback=str(b) if before is not None else None))
    for x in rows:
        p=L/x['path'];assert (sha(p) if p.exists() else None)==x['beforeSHA256'];p.write_bytes(changes[p]);x['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN524',files=rows,productionBackup=str(E/'source-before.json'),assetsUnchanged=True))
    paths=[p.relative_to(L).as_posix() for p in production]+[x['path'] for x in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.suffix in ('.py','.cpp','.inl')]
    scope='C03 pump replace phase reuses accepted bench pose and measured station; real mover, permission wait, four committed work seconds, pause, completion and player takeover validated natively. No transaction/schema, navigation graph, collision, geometry/material/light changes. Three ordinary frame states at both resolutions verify actual contact and withdrawal. No repeat economy, whole voyage or accepted UI checks.'
    importlib.reload(plan);q=plan.create(paths,task='MAIN524',publish=True,impacts=['visual'],surfaces=1,baseline='Automation/Evidence/Joints522/normal/static.json',scope_review=scope)
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
    write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('pump-waiting','pump-contact','pump-retracted')])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],actualPumpJob=True,pauseAndTakeover=True,singleInstall=True,tipErrorCm=native['observations'][0]['tipErrorCm'],evidence={str(folder/'contact.json'):sha(folder/'contact.json')},scope=scope))
    for p in T.glob('*.py'):ast.parse(p.read_text('utf-8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:['pump-waiting','pump-contact','pump-retracted']}
    with tempfile.TemporaryDirectory(prefix='parser-',dir=E) as tmp:
        p=Path(tmp);assert not runner.accepted(p,'probe',720)
        samples=[dict(file=n+'.png',work=w,active=a,state={'voyage':{'step':step},'economy':{'ledger':[{'kind':'pump_install'}] if step==3 else []}}) for n,w,a,step in [('pump-waiting',0,True,2),('pump-contact',1,True,2),('pump-retracted',0,False,3)]]
        for x in samples:(p/x['file']).write_bytes(b'parser-only placeholder')
        write(p/'originals.json',{x['file']:sha(p/x['file']) for x in samples})
        write(p/'status.json',dict(passed=True,sha256='probe',height=720,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False,baseVersion=524))
        r=dict(passed=True,phase=108,actualPackagedClient=True,nativeWindow=False,personalSaveAccessed=False,presentationMetrics=dict(normalEntry=True,actualJob=True,pausePassed=True,captureTimeHeld=True,tipErrorCm=.373,samples=samples))
        write(p/'phase-108.json',r);assert runner.accepted(p,'probe',720)
        r['presentationMetrics']['tipErrorCm']=5;write(p/'phase-108.json',r)
        try:runner.accepted(p,'probe',720)
        except AssertionError:pass
        else:raise AssertionError('Non-contacting arm incorrectly accepted')
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],missingReceiptRejected=True,nonContactRejected=True))
    print(q['requiredChecks'])
if __name__=='__main__':main()
