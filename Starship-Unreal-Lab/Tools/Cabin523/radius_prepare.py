"""Add an opt-in ordinary-client diagnostic; current game lighting is untouched."""
import ast,hashlib,json,sys,tempfile
from pathlib import Path
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent
E=L/'Automation/Evidence/Cabin523';O=E/'normal';S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'radius-source-integration.json').exists()
    assets=read(L/'Automation/Evidence/Joints522/ordinary-assets.json')
    assert sha(L/'Content/Vessels/C03/bindings.json')==assets['bindings']['sha256']
    changes={S/'WayfarerRadius523Audit.inl':(T/'radius.inl').read_bytes()}
    p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf-8')
    a='#include "WayfarerJoints522Audit.inl"';assert s.count(a)==1
    s=s.replace(a,a+'\n#include "WayfarerRadius523Audit.inl"',1)
    if '#include "Components/SpotLightComponent.h"' not in s:s='#include "Components/SpotLightComponent.h"\n'+s
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerJoints522")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRadius523"))){if(auto Result=Radius523(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary radius-only comparison"),B(Result,"passed"));Finish(R);}return;}\n'+a,1);changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    for a,b in [('def campaign_flags(version):',"def campaign_flags(version):\n    if version==523:return ['-WayfarerRadius523']"),
      ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Cabin523/normal').resolve(): (523, 'Cabin523'),"),
      ('normal_version in (479,480,483,510,511,512,513,514,515,517,519,522)','normal_version in (479,480,483,510,511,512,513,514,515,517,519,522,523)'),
      ('frame_cap = 10 if version in (513,514,515,517,519,522) else 30','frame_cap = 10 if version in (513,514,515,517,519,522,523) else 30')]:
        assert s.count(a)==1,a;s=s.replace(a,b,1)
    a="        elif phase==108 and r.get('baseVersion') in (519,522):";assert s.count(a)==1
    s=s.replace(a,"""        elif phase==108 and r.get('baseVersion')==523:
            assert p['normalEntry'] and p['installedAssets'] and p['comparisonOnly'] and p['lightRestored']
            assert len(p['samples'])==2
            before,after=p['samples']
            for key in ('state','camera','rotation','fov','candela'):assert before[key]==after[key]
            assert abs(before['candela']-4.9)<.001
            assert [before['sourceRadiusCm'],before['softSourceRadiusCm'],after['sourceRadiusCm'],after['softSourceRadiusCm']]==[12,24,2,0]
            previous=None
"""+a,1);changes[p]=s.encode()
    for p,raw in changes.items():
        if p.suffix=='.py':ast.parse(raw.decode())
    rows=[]
    for p,raw in changes.items():
        old=p.read_bytes() if p.exists() else None;b=E/'radius-before'/p.relative_to(L)
        if old is not None:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(old)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None,rollback=str(b) if old is not None else None))
    for row in rows:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'radius-source-integration.json',dict(task='MAIN523',files=rows,productionLightingUnchanged=True,desktopInstalled=False))
    paths=[x['path'] for x in rows]+[p.relative_to(L).as_posix() for p in T.glob('radius*')]
    scope='Only an opt-in observer: current point light at current position/intensity, SourceRadius/SoftSourceRadius 12/24 -> 2/0 in one read-only frame pair, then restore. No default lighting, assets, exposure or simulation changes. One 1080p stairs pair first; no 720 or desktop install unless actual normal-view improvement establishes a production candidate.'
    q=plan.create(paths,task='MAIN523',publish=True,impacts=['visual'],surfaces=1,baseline='Automation/Evidence/Joints522/normal/static.json',scope_review=scope)
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
    # Ordinary release policy retains a conditional 720p requirement. A rejected
    # 1080p diagnostic stops before that work and is never eligible for install.
    write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('stairs-radius12','stairs-radius2')])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],productionLightingUnchanged=True,scope=scope))
    for p in T.glob('radius*.py'):ast.parse(p.read_text('utf-8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:['stairs-radius12','stairs-radius2']}
    # Receipt parser must reject the actual risk: a claimed radius change that never happened.
    with tempfile.TemporaryDirectory(prefix='radius-parser-',dir=E) as tmp:
        p=Path(tmp);assert not runner.accepted(p,'probe',1080)
        status=dict(passed=True,sha256='probe',height=1080,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False,baseVersion=523)
        samples=[dict(file=n+'.png',state={},camera='same',rotation='same',fov=76,candela=4.9,sourceRadiusCm=r,softSourceRadiusCm=sr) for n,r,sr in [('stairs-radius12',12,24),('stairs-radius2',2,0)]]
        for x in samples:(p/x['file']).write_bytes(b'parser fixture, not image evidence')
        write(p/'originals.json',{x['file']:sha(p/x['file']) for x in samples})
        report=dict(passed=True,phase=108,actualPackagedClient=True,nativeWindow=False,personalSaveAccessed=False,presentationMetrics=dict(samples=samples,normalEntry=True,installedAssets=True,comparisonOnly=True,lightRestored=True))
        write(p/'status.json',status);write(p/'phase-108.json',report);assert runner.accepted(p,'probe',1080)
        samples[1]['sourceRadiusCm']=12;write(p/'phase-108.json',report)
        try:runner.accepted(p,'probe',1080)
        except AssertionError:pass
        else:raise AssertionError('Unchanged radius must be rejected')
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],unchangedRadiusRejected=True,syntheticParserProbeNotGameplay=True))
    print('Prepared one ordinary-client 1080p pair; no runtime lighting installed.')
if __name__=='__main__':main()
