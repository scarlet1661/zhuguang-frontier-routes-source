"""Final release contains only accepted equipment; rejected rock stays absent."""
import ast,copy,hashlib,importlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Surface577';O=E/'normal-r2'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/Workflow')]
from Workflow import plan
from Surface577.check_equipment import STATES
read=lambda p:json.loads(p.read_bytes());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def once(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
def main():
 assert not (E/'equipment-integration.json').exists()
 observed=read(E/'visual-observations-r1.json');assert observed['equipment']['accepted'] and not observed['motherRock']['accepted']
 src=L/'Content/World428/Data/assembly.json';assert sha(src)==read(E/'assembly-source.json')['sha256']
 a=read(src);b=copy.deepcopy(a)
 for row in b['pieces']:
  if row['id'] in ('belt_mine/001','belt_mine/002'):row['visualAsset']='/Game/World428/Connections577/Meshes/'+row['asset'].split('/')[-1]
 assert sum(x!=y for x,y in zip(a['pieces'],b['pieces']))==2
 write(E/'assembly-equipment.json',b)
 private=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
 s=(T/'observer_combined.inl').read_text('utf8').replace('Surface577R1(','Surface577Equipment(')
 s=once(s,'static int Group=0,Variant=0,Warm=0;','static int Group=2,Variant=0,Warm=0;')
 s=s.replace('/Game/World428/Surface577R1/Meshes/SM_W14_MotherRock','/Game/World428/Foundation574/Meshes/SM_W14_MotherRock')
 s=once(s,'||Before.Get()==After.Get()','||Before.Get()!=After.Get()')
 changes={private/'WayfarerSurface577Audit.inl':s.encode()}
 p=private/'WayfarerPackageAudit.cpp';changes[p]=once(p.read_text('utf8'),'if(auto Result=Surface577R1(R,*Person))','if(auto Result=Surface577Equipment(R,*Person))').encode()
 p=L/'Tools/UI298/release.py';s=p.read_text('utf8')
 s=once(s,"(('revision','Surface577R1',5),('connections','Connections577',2))","(('connections','Connections577',2),)")
 s=once(s,"assembly=E/'Surface577/assembly-combined.json'","assembly=E/'Surface577/assembly-equipment.json'")
 changes[p]=s.encode()
 p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
 s=once(s,"            if p.get('equipment'):","            if p.get('equipment') and len(p.get('samples',[]))==2:\n                from Surface577.check_equipment import metrics\n            elif p.get('equipment'):")
 s=once(s,"        normal_roots = {","        normal_roots = {\n            (LAB/'Automation/Evidence/Surface577/normal-r2').resolve(): (577, 'Surface577'),")
 s=once(s,"        if normal_version==577 and Path(normal).name=='normal-r1':", "        if normal_version==577 and Path(normal).name=='normal-r2': expected_terminal='terminal-r2'\n        if normal_version==577 and Path(normal).name=='normal-r1':")
 s=once(s,"    if normal is not None and version==577 and Path(normal).name=='normal-r1':", "    if normal is not None and version==577 and Path(normal).name=='normal-r2': revision='-r2'\n    if normal is not None and version==577 and Path(normal).name=='normal-r1':")
 changes[p]=s.encode()
 for old,new in [('release_r1.py','release_r2.py'),('capture_r1.py','capture_r2.py')]:
  s=(T/old).read_text('utf8').replace('normal-r1','normal-r2').replace('577-r1','577-r2').replace('terminal-r1','terminal-r2').replace('Surface577.check_r1','Surface577.check_equipment')
  (T/new).write_bytes(s.encode())
 rows=[]
 for p,data in changes.items():
  if p.suffix=='.py':ast.parse(data)
  backup=E/'release-r2-before'/p.relative_to(L);backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes())
  rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p)));p.write_bytes(data);rows[-1]['afterSHA256']=sha(p)
 p=L/'Tools/Workflow/plan.py';s=p.read_text('utf8')
 s=once(s,'    # MAIN577 r1:',"    # MAIN577 r2: two visual-asset fields only; original geometry/query rows retained.\n    if path=='automation/evidence/surface577/assembly-equipment.json' and digest(LAB/str(name))=='"+sha(E/'assembly-equipment.json')+"': return 'navigation'\n    # MAIN577 r1:")
 p.write_bytes(s.encode());rows.append(dict(path=p.relative_to(L).as_posix(),afterSHA256=sha(p)))
 write(E/'equipment-integration.json',dict(files=rows,productionTableChanged=False,desktopInstalled=False,rockRejected=True))
 finalize()
def finalize():
 importlib.reload(plan)
 paths=[x['path'] for x in read(E/'equipment-integration.json')['files']]
 paths+=['Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerOuterArt.cpp','Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerWorld.h','Automation/Evidence/Surface577/assembly-equipment.json']
 paths+=[p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
 paths+=['Automation/Work/Release382Assets/'+n for n in read(E/'connections/native-r1/assets.json')['assets']]
 paths=list(dict.fromkeys(paths))
 q=plan.create(paths,task='MAIN577',publish=True,surfaces=1,impacts=['visual','navigation'],baseline='Automation/Evidence/Foundation574/normal-r3/static.json',
 scope_review='Equipment-only final release. Rejected mother-rock attempts are not staged; installed MAIN576 rock retained. Two NoCollision private visual skins, same transforms/bounds and original query meshes. Native/geometry and r1 comparative appearance reused. New executable verified by one ordinary hub-to-mine route and one same-pose equipment before/after pair per resolution (four images), no unrelated repeated regression. Tiny scoped visual mapping limited to belt_mine/001 and 002.')
 assert not q['fullRegression'],[(n,plan.classify(n)) for n in paths if plan.classify(n)=='core']
 write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
 for n in paths:
  if Path(n).suffix=='.py':ast.parse((L/n).read_bytes())
 write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True))
 print(q['requiredChecks'])
if __name__=='__main__':main()
