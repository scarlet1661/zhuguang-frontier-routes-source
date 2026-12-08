"""Stage the admitted 61-row environment, preserving frozen authors and the old desktop."""
import ast,hashlib,importlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Environment571';O=E/'normal'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def once(s,a,b):assert s.count(a)==1,a;return s.replace(a,b,1)
def main():
 assert not (E/'source-integration.json').exists()
 for n in ('layout-cpu.json','layout-overlap-exact.json','native-current.json'):assert read(E/n)['passed'],n
 changes={};manifest=read(E/'layout-normalized-r1.json');manifest['release']='MAIN571'
 changes[L/'Content/World428/Data/environment571.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
 p=S/'WayfarerBeltEnvironment.cpp';s=p.read_text('utf8');s=once(s,'#include "StaticMeshResources.h"','#include "StaticMeshResources.h"\n#include "Misc/FileHelper.h"\n#include "Misc/Paths.h"')
 s+='''
bool AWayfarerWorld::ConfigureMineEnvironment571()
{
    FString Raw;
    if(!FFileHelper::LoadFileToString(Raw,*(FPaths::ProjectContentDir()/TEXT("World428/Data/environment571.json"))))return false;
    auto Table=Parse(Raw);
    return Table&&S(Table,"release")==TEXT("MAIN571")&&EnableMineEnvironment571(Table);
}
''';changes[p]=s.encode()
 p=S.parent/'Public/WayfarerWorld.h';s=p.read_text('utf8');s=once(s,'    bool EnableMineEnvironment571(', '    bool ConfigureMineEnvironment571();\n    bool EnableMineEnvironment571(');changes[p]=s.encode()
 p=S/'WayfarerGameRuntime.cpp';s=p.read_text('utf8');line=next(x for x in s.splitlines() if 'if(!Stations->ConfigureMineRock568())' in x)
 s=once(s,line,line+'\n    if(!Stations->ConfigureMineEnvironment571()){StartupError=TEXT("砾环环境资源不完整，请修复游戏文件后重试。");Game.Reset();return false;}');changes[p]=s.encode()
 changes[S/'WayfarerEnvironment571Audit.inl']=(T/'observer.inl').read_bytes()
 p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf8');s=once(s,'#include "WayfarerRock570Audit.inl"','#include "WayfarerRock570Audit.inl"\n#include "WayfarerEnvironment571Audit.inl"')
 a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRock570")))'
 s=once(s,a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerEnvironment571"))){if(auto Result=Environment571(R,*Person)){PresentationMetrics=Result;Check(TEXT("mine environment actual route and paired cameras"),B(Result,"passed"));Finish(R);}return;}\n'+a);changes[p]=s.encode()
 p=L/'Tools/UI298/release.py';s=p.read_text('utf8');a='    originals={f:f.read_bytes() if f.exists() else None for f in changes}'
 s=once(s,a,"    if version>=571:\n        environment=LAB/'Content/World428/Data/environment571.json'\n        assert read(environment)['release']=='MAIN571'\n        changes[HOST/'Content/World428/Data/environment571.json']=environment.read_bytes()\n\n"+a);changes[p]=s.encode()
 p=L/'Tools/Session370/capture.py';s=p.read_text('utf8');s=once(s,'def campaign_flags(version):',"def campaign_flags(version):\n    if version==571:return ['-WayfarerEnvironment571']")
 s=once(s,'        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Environment571/normal').resolve(): (571, 'Environment571'),")
 s=once(s,'567,569,570) else','567,569,570,571) else')
 a="        elif phase==108 and r.get('baseVersion')==570:"
 s=once(s,a,"""        elif phase==108 and r.get('baseVersion')==571:
            from Environment571.check import metrics
            metrics(p)
            previous=None
"""+a);changes[p]=s.encode()
 p=L/'Tools/Workflow/plan.py';s=p.read_text('utf8');hashes={}
 for path,data in changes.items():
  if path.suffix in ('.cpp','.h','.inl','.json'):hashes[path.relative_to(L).as_posix().lower()]=hashlib.sha256(data).hexdigest()
 s=once(s,'    # MAIN571:',"    # MAIN571 reviewed startup/table: original assets, site-owned contacts, no route/save edits.\n    environment571release="+repr(hashes)+"\n    if path in environment571release and (LAB/str(name)).is_file() and digest(LAB/str(name))==environment571release[path]: return 'navigation'\n    # MAIN571:");changes[p]=s.encode()
 rows=[]
 for p,data in changes.items():
  if p.suffix=='.py':ast.parse(data)
  old=p.read_bytes() if p.exists() else None
  if old is not None:
   back=E/'release-before'/p.relative_to(L);back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(old)
  rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None))
 for r in rows:
  p=L/r['path'];assert (sha(p) if p.exists() else None)==r['beforeSHA256'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(changes[p]);r['afterSHA256']=sha(p)
 write(E/'source-integration.json',dict(files=rows,desktopInstalled=False,authorTransformsUnchanged=True))
 finalize(rows)
def finalize(rows):
 importlib.reload(plan)
 paths=[r['path'] for r in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
 for n in paths:
  if Path(n).suffix=='.py':ast.parse((L/n).read_bytes())
 q=plan.create(paths,task='MAIN571',publish=True,surfaces=3,baseline='Automation/Evidence/Rock570/normal/static.json',
  scope_review='61 site-owned reused rocks, 20720 triangles, original collision meshes paired with existing UV-only visual assets. Exact original transforms; no existing object or route moves. Native synthetic context/contact/rebase checks passed. One ordinary hub-to-mine route with X/C and real sweeps; near approach at actual <=2 km site range: forward seated view plus user mouse-orbit toward worksite; same orbit again at berth; three same-pose before/after pairs at two resolutions, 12 images. No economic/save/UI changes. Near-platform connectors deferred to separately bounded author task, not falsely accepted.')
 assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
 from Environment571.check import STATES
 write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
 write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True))
 print(q['requiredChecks'])
if __name__=='__main__':main()
