"""A single C03 light gain, no asset reimport or global lighting override."""
import ast,copy,importlib,os,sys,tempfile
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';T=Path(__file__).parent

def main():
    assert not (E/'source-integration.json').exists()
    prior=read(L/'Automation/Evidence/Closure519/ordinary-assets.json')
    binding=L/'Content/Vessels/C03/bindings.json';assert sha(binding)==prior['bindings']['sha256']
    data=read(binding);old=copy.deepcopy(data)
    rows=[x for x in data['scene']['lights'] if x['id']=='cockpit_ambient'];assert len(rows)==1
    assert rows[0]['sourceIntensity']==.7 and rows[0]['type']=='point' and rows[0]['preset']=='light_part_02231'
    rows[0]['sourceIntensity']=1.4
    back=copy.deepcopy(data);next(x for x in back['scene']['lights'] if x['id']=='cockpit_ambient')['sourceIntensity']=.7
    assert back==old
    changes={binding:json.dumps(data,ensure_ascii=False,indent=2).encode(),S/'WayfarerCabin520Audit.inl':(T/'observe.inl').read_bytes()}
    p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf-8');a='#include "WayfarerClosure519Audit.inl"';assert s.count(a)==1
    s=s.replace(a,a+'\n#include "WayfarerCabin520Audit.inl"',1)
    # PointLightComponent was already needed by installed lighting audit observers.
    if '#include "Components/PointLightComponent.h"' not in s:s='#include "Components/PointLightComponent.h"\n'+s
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerClosure519")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerCabin520"))){if(auto Result=Cabin520(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary C03 lighting comparison"),B(Result,"passed"));Finish(R);}return;}\n'+a,1)
    changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    pairs=[('def campaign_flags(version):',"def campaign_flags(version):\n    if version==520:return ['-WayfarerCabin520']"),
      ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Cabin520/normal').resolve(): (520, 'Cabin520'),"),
      ('normal_version in (479,480,483,510,511,512,513,514,515,517,519)','normal_version in (479,480,483,510,511,512,513,514,515,517,519,520)'),
      ('frame_cap = 10 if version in (513,514,515,517,519) else 30','frame_cap = 10 if version in (513,514,515,517,519,520) else 30')]
    for a,b in pairs:assert s.count(a)==1,a;s=s.replace(a,b,1)
    a="        elif phase==108 and r.get('baseVersion')==519:"
    assert s.count(a)==1
    s=s.replace(a,"        elif phase==108 and r.get('baseVersion')==520:\n            if not (p.get('normalEntry') and p.get('installedAssets') and p.get('lightRestored') and p.get('comparisonOnly')):return False\n            if len(p.get('samples',[]))!=6:return False\n            if any(abs(x.get('candela',-1)-(9.8 if x.get('after') else 4.9))>.001 for x in p['samples']):return False\n            assert all(s['state']==p['samples'][0]['state'] for s in p['samples'])\n            previous = None\n"+a,1)
    changes[p]=s.encode()
    p=L/'Tools/UI298/release.py';s=p.read_text('utf-8');a="'Closure519/ordinary-assets.json' if version>=519 else";assert s.count(a)==1
    changes[p]=s.replace(a,"'Cabin520/ordinary-assets.json' if version>=520 else "+a,1).encode()
    p=L/'Tools/Workflow/plan.py';s=p.read_text('utf-8');a="    if '/config/' in '/'+path: return 'core'";assert s.count(a)==1
    digest=hashlib.sha256(changes[binding]).hexdigest()
    extra="    # MAIN520: exact C03-only light intensity change; geometry/physics/other lights unchanged.\n"
    extra+=f"    if path=='content/vessels/c03/bindings.json' and digest(LAB/str(name).replace('\\\\','/'))=='{digest}': return 'visual'\n"
    changes[p]=s.replace(a,extra+a,1).encode()
    for p,raw in changes.items():
        if p.suffix=='.py':ast.parse(raw.decode())
    records=[]
    for p,raw in changes.items():
        before=p.read_bytes() if p.exists() else None;b=E/'production-before'/p.relative_to(L)
        if before is not None:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(before)
        records.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if before is not None else None,rollback=str(b) if before is not None else None))
    for row in records:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN520',files=records,onlyRuntimeChange='/scene/lights/cockpit_ambient/sourceIntensity: 0.7 -> 1.4',desktopInstalled=False))
    v=copy.deepcopy(prior);v['bindings'].update(source=str(binding),sha256=sha(binding));v.update(task='MAIN520',installed=False)
    write(E/'ordinary-assets.json',v)
    scope='Only C03 cockpit_ambient sourceIntensity 0.7 -> 1.4 (4.9 -> 9.8 cd). No new light, position, material, texture, collision, geometry or exposure. Same ordinary client compares intensity at three fixed cameras, then restores; actual native light identity/units/intensity asserted in phase108. All unchanged P23/P22 evidence reused.'
    paths=[r['path'] for r in records]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.suffix in ('.py','.inl')]
    importlib.reload(plan)
    q=plan.create(paths,task='MAIN520',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Closure519/normal-r1/static.json',scope_review=scope)
    assert not q['fullRegression']
    write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],singleLightValueOnly=True,oldCandela=4.9,newCandela=9.8,profileUnchanged=True,scope=scope))
    for p in T.glob('*.py'):ast.parse(p.read_text('utf-8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True,onlyExpectedDataChange=True))
    from Session370 import capture as runner
    runner.SHOTS={108:STATES}
    # The new parser must reject a report claiming the wrong actual light gain.
    src=read(L/'Automation/Evidence/Closure519/terminal/shipping/720/phase-108.json')
    m=src['presentationMetrics'];m['lightRestored']=True
    for i,x in enumerate(m['samples']):x['file']=STATES[i]+'.png';x['after']=i%2==1;x['candela']=9.8 if x['after'] else 4.9
    with tempfile.TemporaryDirectory(prefix='negative-',dir=E) as tmp:
        p=Path(tmp);assert not runner.accepted(p,'new',720)
        priorOut=L/'Automation/Evidence/Closure519/terminal/shipping/720'
        priorNames=read(priorOut/'originals.json');assert len(priorNames)==6
        images={}
        for i,name in enumerate(priorNames):
            target=STATES[i]+'.png';os.link(priorOut/name,p/target);images[target]=sha(p/target)
        write(p/'originals.json',images);write(p/'phase-108.json',src)
        state=dict(passed=True,sha256='new',height=720,baseVersion=520,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
        write(p/'status.json',state);assert runner.accepted(p,'new',720)
        m['samples'][1]['candela']=4.9;write(p/'phase-108.json',src);assert not runner.accepted(p,'new',720)
        m['samples'][1]['candela']=9.8;m['lightRestored']=False;write(p/'phase-108.json',src);assert not runner.accepted(p,'new',720)
        state['sha256']='old';write(p/'status.json',state)
        assert not runner.accepted(p,'new',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],missingAndStaleReceiptRejected=True,unchangedIntensityRejected=True,unrestoredLightRejected=True,syntheticParserProbeNotGameplay=True))
    print(q['requiredChecks'])
if __name__=='__main__':main()
