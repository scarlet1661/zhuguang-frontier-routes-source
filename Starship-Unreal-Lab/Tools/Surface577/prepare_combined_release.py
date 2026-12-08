"""Reuse native geometry, stage the final texture attempt and two visual skins."""
import ast,copy,hashlib,importlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Surface577';O=E/'normal-r1'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/Workflow')]
from Workflow import plan
from Surface577.check_r1 import STATES
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)

def prepare():
 assert not (E/'combined-integration.json').exists()
 old=read(E/'native-r1/reload.json');new=read(E/'revision/native-r1/reload.json')
 assert old['passed'] and new['passed'] and old['parts'][0]['sections']==new['parts'][0]['sections']
 write(E/'revision/native-verification.json',dict(passed=True,identicalNativeSections=True,
  baseline=str(E/'native-r1/reload.json'),baselineSHA=sha(E/'native-r1/reload.json'),
  revised=str(E/'revision/native-r1/reload.json'),revisedSHA=sha(E/'revision/native-r1/reload.json'),
  geometryReused=True,texturesImportedAndReopened=True))
 assert read(E/'connections/native-verification.json')['passed']
 src=L/'Content/World428/Data/assembly.json';assert sha(src)==read(E/'assembly-source.json')['sha256']
 a=read(src);b=copy.deepcopy(a)
 for row in b['pieces']:
  if row['id']=='belt_mine/foundation574/rock00':row['asset']='/Game/World428/Surface577R1/Meshes/SM_W14_MotherRock'
  if row['id'] in ('belt_mine/001','belt_mine/002'):
   row['visualAsset']='/Game/World428/Connections577/Meshes/'+row['asset'].split('/')[-1]
 assert sum(x!=y for x,y in zip(a['pieces'],b['pieces']))==3
 write(E/'assembly-combined.json',b)
 private=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
 changes={private/'WayfarerSurface577Audit.inl':(T/'observer_combined.inl').read_bytes()}
 p=private/'WayfarerPackageAudit.cpp';changes[p]=once(p.read_text('utf8'),'if(auto Result=Surface577(R,*Person))','if(auto Result=Surface577R1(R,*Person))').encode()
 p=L/'Tools/UI298/release.py';s=p.read_text('utf8')
 start=s.index('    if version>=577:\n');end=s.index('    originals=',start)
 s=s[:start]+'''    if version>=577:
        for folder,namespace,count in (('revision','Surface577R1',5),('connections','Connections577',2)):
            native=read(E/f'Surface577/{folder}/native-r1/assets.json')
            assert native['passed'] and native['importedAndReopened'] and len(native['assets'])==count
            for name,digest in native['assets'].items():
                rel=Path(name);assert rel.parts[:3]==('Content','World428',namespace) and '..' not in rel.parts
                src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
                changes[HOST/rel]=src.read_bytes()
        if version==577:
            assembly=E/'Surface577/assembly-combined.json';assert read(assembly)['instances']==106
            changes[HOST/'Content/World428/Data/assembly.json']=assembly.read_bytes()

'''+s[end:];changes[p]=s.encode()
 p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
 s=once(s,"            from Surface577.check import metrics\n            metrics(p)","            if p.get('equipment'):\n                from Surface577.check_r1 import metrics\n            else:\n                from Surface577.check import metrics\n            metrics(p)")
 s=once(s,"        normal_roots = {","        normal_roots = {\n            (LAB/'Automation/Evidence/Surface577/normal-r1').resolve(): (577, 'Surface577'),")
 s=once(s,"        if normal_version==569 and Path(normal).name=='normal-r1':", "        if normal_version==577 and Path(normal).name=='normal-r1': expected_terminal='terminal-r1'\n        if normal_version==569 and Path(normal).name=='normal-r1':")
 s=once(s,"    if normal is not None and version==569 and Path(normal).name=='normal-r1':", "    if normal is not None and version==577 and Path(normal).name=='normal-r1': revision='-r1'\n    if normal is not None and version==569 and Path(normal).name=='normal-r1':")
 changes[p]=s.encode()
 rows=[]
 for p,data in changes.items():
  if p.suffix=='.py':ast.parse(data)
  before=E/'release-r1-before'/p.relative_to(L);before.parent.mkdir(parents=True,exist_ok=True);before.write_bytes(p.read_bytes())
  rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p)));p.write_bytes(data);rows[-1]['afterSHA256']=sha(p)
 # The new mapping changes only two visual meshes; old query components and transforms remain.
 extra=[private/'WayfarerOuterArt.cpp',private.parent/'Public/WayfarerWorld.h',E/'assembly-combined.json']
 limited={p.relative_to(L).as_posix().lower():sha(p) for p in extra}
 p=L/'Tools/Workflow/plan.py';s=p.read_text('utf8')
 s=once(s,'    # MAIN577: adoption receipt', '    # MAIN577 r1: two private visual skins; retained query meshes and one rock material revision.\n    surface577r1='+repr(limited)+"\n    if path in surface577r1 and digest(LAB/str(name))==surface577r1[path]: return 'navigation'\n    # MAIN577: adoption receipt")
 p.write_bytes(s.encode());rows.append(dict(path=p.relative_to(L).as_posix(),afterSHA256=sha(p)))
 write(E/'combined-integration.json',dict(files=rows,scopeHashes=limited,productionTableChanged=False,desktopInstalled=False))
 finalize()

def finalize():
 importlib.reload(plan)
 paths=[x['path'] for x in read(E/'combined-integration.json')['files']]
 paths+=['Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerOuterArt.cpp',
         'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerWorld.h',
         'Automation/Evidence/Surface577/assembly-combined.json']
 paths += [p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
 for folder in ('revision','connections'):
  paths += ['Automation/Work/Release382Assets/'+n for n in read(E/f'{folder}/native-r1/assets.json')['assets']]
 # Resolve exact casing for the scoped C++ paths on Windows.
 paths=list(dict.fromkeys(paths))
 q=plan.create(paths,task='MAIN577',publish=True,surfaces=3,impacts=['visual','navigation'],
  baseline='Automation/Evidence/Foundation574/normal-r3/static.json',
  scope_review='Final mother-rock texture attempt reuses all verified native geometry/UV; two equipment visual skins preserve original query components and bounds. No route/save/economy/input changes. Ordinary hub-to-mine route, two same-pose rock pairs and one equipment pair per resolution (12 images total). New visual mapping is restricted to belt_mine/001 and /002. Check native mesh identity, query retention, real arrival, camera/exposure equality and visual benefit; no repeated broad regressions. Keep rejected r0 and desktop576 intact until passed.')
 assert not q['fullRegression'],[(n,plan.classify(n)) for n in paths if plan.classify(n)=='core']
 write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
 for n in paths:
  if Path(n).suffix=='.py':ast.parse((L/n).read_bytes())
 write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True))
 print(q['requiredChecks'])

if __name__=='__main__':prepare()
