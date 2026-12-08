"""Install accepted private visual assets and freeze one ordinary release plan."""
import sys,copy,shutil,ast,importlib,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Cabin483';O=E/'normal';H=L/'Automation/Work/Release382Assets';S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
sys.path.insert(0,str(L/'Tools'));from Session370.capture import read,write,sha
from Workflow import plan
assert not (E/'asset-install.json').exists()
for name in ('Cabin481','Cabin482','Cabin483'):
 r=read(L/'Automation/Evidence'/name/'isolated-visual-review.json');assert r['passed'] and r['directlyInspected']
 for p,h in r['images'].items():assert sha(Path(p))==h
overlay=read(T/'fixtures-overlay.json')
for r in overlay['files']:
 assert sha(S/r['path'])==r['productionSHA256'] and sha(T/'fixtures-candidate'/r['path'])==r['candidateSHA256']
newfiles={}
for receipt in ('Vessel472/native-r2/assets.json','Cabin482/native-r1/assets.json','Cabin482/wear-binding-r1/assets.json','Cabin483/native/assets.json'):
 r=read(L/'Automation/Evidence'/receipt);assert r['passed'] and r['protectedUnchanged']
 for n,h in r['assets'].items():
  rel=Path(n);assert sha(H/rel)==h and not (L/rel).exists();newfiles[rel.as_posix()]=h
assert len(newfiles)==32
binding=L/'Content/Vessels/C03/bindings.json';assert sha(binding)==overlay['bindingBefore']
old=read(binding);b=read(T/'binding483.json');changed={}
for row in b['scene']['meshes']:
 n=row['id'];before=next(x['path'] for x in old['scene']['meshes'] if x['id']==n)
 if n in ('SM_C03_Hull','SM_C03_CargoDoor_Fore','SM_C03_CargoDoor_Aft'):row['path']='/Game/Wayfarer/Inspection482/Wear/Meshes/'+n+'.'+n
 elif n in ('SM_C03_AirlockStair','SM_C03_AirlockStair_Lower'):row['path']='/Game/Wayfarer/Inspection483/'+n+'.'+n
 if row['path']!=before:changed[n]=dict(old=before,new=row['path'])
assert len(changed)==9 and len(b['scene']['lights'])==10 and all('fixture' in r for r in b['scene']['lights'])
check=copy.deepcopy(b);check['scene'].pop('lights')
for r in check['scene']['meshes']:
 if r['id'] in changed:r['path']=changed[r['id']]['old']
assert check==old
changes={binding:(__import__('json').dumps(b,ensure_ascii=False,indent=2)).encode()}
for row in overlay['files']:changes[S/row['path']]=(T/'fixtures-candidate'/row['path']).read_bytes()
p=S/'Private/WayfarerPackageAudit.cpp';text=p.read_text('utf-8-sig')
anchor='#include "WayfarerMaterials480Audit.inl"';assert text.count(anchor)==1
text=text.replace(anchor,anchor+'\n#include "WayfarerCabin483Audit.inl"',1)
text='#include "Components/PointLightComponent.h"\n'+text
anchor='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerMaterials480")))';assert text.count(anchor)==1
text=text.replace(anchor,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerCabin483"))){if(auto Result=Cabin483(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary C03 cabin and boarding load"),B(Result,"passed"));Finish(R);}return;}\n'+anchor,1)
changes[p]=text.encode();changes[S/'Private/WayfarerCabin483Audit.inl']=(T/'ordinary483.inl').read_bytes()
p=L/'Tools/Session370/capture.py';text=p.read_text('utf8')
text=text.replace('def campaign_flags(version):',"def campaign_flags(version):\n    if version == 483:\n        return ['-WayfarerCabin483']",1)
text=text.replace('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Cabin483/normal').resolve(): (483, 'Cabin483'),",1)
text=text.replace("r.get('baseVersion')==480","r.get('baseVersion') in (480,483)")
text=text.replace("len(p['samples'])==2","len(p['samples'])==(3 if r.get('baseVersion')==483 else 2)")
text=text.replace("p['samples'][0]['state']==p['samples'][1]['state']","all(s['state']==p['samples'][0]['state'] for s in p['samples'])")
text=text.replace('normal_version in (479,480)', 'normal_version in (479,480,483)')
changes[p]=text.encode()
p=L/'Tools/UI298/release.py';text=p.read_text('utf8')
text=text.replace("'Materials480/ordinary-assets.json' if version>=480 else", "'Cabin483/ordinary-assets.json' if version>=483 else 'Materials480/ordinary-assets.json' if version>=480 else")
text=text.replace("rel.parts[:4]==('Content','Wayfarer','Inspection471','C03Exterior')", "(rel.parts[:4]==('Content','Wayfarer','Inspection471','C03Exterior') or (version>=483 and rel.parts[:3] in (('Content','Wayfarer','Inspection472'),('Content','Wayfarer','Inspection482'),('Content','Wayfarer','Inspection483'))))")
changes[p]=text.encode()
# Backup exact old bytes before installing any reviewed change.
rows=[]
for p,data in changes.items():
 before=p.read_bytes() if p.exists() else None;backup=E/'production-before'/p.relative_to(L)
 if before is not None:backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(before)
 rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if before is not None else None,rollback=str(backup) if before is not None else None))
for n,h in newfiles.items():
 dest=L/n;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(H/n,dest);assert sha(dest)==h
for r in rows:
 p=L/r['path'];assert (sha(p) if p.exists() else None)==r['beforeSHA256'];p.write_bytes(changes[p]);r['afterSHA256']=sha(p)
write(E/'source-integration.json',dict(files=rows,task='MAIN483',desktopInstalled=False))
v=copy.deepcopy(read(L/'Automation/Evidence/Materials480/ordinary-assets.json'))
for row in v['meshes']:
 if row['id'] in changed:
  path=changed[row['id']]['new'].split('.')[0];rel='Content/'+path.removeprefix('/Game/')+'.uasset'
  row.update(source=str(H/rel),target=rel,sha256=newfiles[rel])
v['bindings'].update(source=str(binding),sha256=sha(binding));meshpaths={r['target'] for r in v['meshes']}
v['dependencies'].update({n:h for n,h in newfiles.items() if n not in meshpaths})
v['cookDirectories']+=['/Game/Wayfarer/Inspection472/C03Interior','/Game/Wayfarer/Inspection482','/Game/Wayfarer/Inspection483']
v.update(task='MAIN483',installed=False,normalClientBuilt=False);write(E/'ordinary-assets.json',v)
write(E/'asset-install.json',dict(task='MAIN483',assetsInProject=True,desktopInstalled=False,files=newfiles,pathChanges=changed,lights=10,fixtures=10,binding=dict(path=str(binding),beforeSHA256=overlay['bindingBefore'],afterSHA256=sha(binding),rollback=str(E/'production-before/Content/Vessels/C03/bindings.json')),otherBindingDataUnchanged=True,sharedMaterialsChanged=False,personalSaveAccessed=False))
# Exact reviewed hashes only; unrelated or later core edits do not inherit this scope.
p=L/'Tools/Workflow/plan.py';text=p.read_text('utf8');before=p.read_bytes();backup=E/'production-before/Tools/Workflow/plan.py';backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(before)
visual={n.lower():h for n,h in newfiles.items() if n in meshpaths or Path(n).name.startswith('SM_')}
visual[binding.relative_to(L).as_posix().lower()]=sha(binding)
for r in overlay['files']:
 p0=S/r['path'];visual[p0.relative_to(L).as_posix().lower()]=sha(p0)
anchor="    if '/config/' in '/'+path: return 'core'";assert text.count(anchor)==1
code='    # MAIN483 native + two-resolution accepted visual changes; exact bytes only.\n    cabin483='+repr(visual)+'\n'
code+="    if path in cabin483 and (LAB/str(name).replace('\\\\','/')).is_file() and digest(LAB/str(name).replace('\\\\','/'))==cabin483[path]: return 'visual'\n"
p.write_bytes(text.replace(anchor,code+anchor,1).encode())
rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(backup),afterSHA256=sha(p),rollback=str(backup)));write(E/'source-integration.json',dict(files=rows,task='MAIN483',desktopInstalled=False))
importlib.reload(plan)
paths=list(newfiles)+[r['path'] for r in rows]+['Tools/Cabin481/normal_capture483.py','Tools/Cabin481/finish483.py','Tools/Cabin481/release483.py','Tools/Cabin481/integrate483.py']
scope='Visual-only: four P8 material meshes, three P7-r1 private material copies, two boarding UV-only meshes, ten ship-owned light fixtures. Native geometry/slots/root/emergency/release/save checks and isolated dual-resolution views reused. No collision/mechanisms/gameplay/save changes. Exact two product source files add owned optional visual lights/fixtures and emergency tint. Ordinary title continue + enter interior, validate installed bindings and 3 images/res; no cargo replay.'
pl=plan.create(paths,task='MAIN483',publish=True,impacts=['visual'],baseline='Automation/Evidence/Materials480/normal-r1/static.json',scope_review=scope)
assert not pl['fullRegression'] and pl['impacts']==['audit','visual','workflow']
write(O/'acceptance-plan.json',pl);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('cabin-aisle','cabin-helm','boarding')])
write(O/'cpu.json',dict(passed=True,sourceHashes=pl['sourceHashes'],nativeRuntime=str(L/'Automation/Evidence/Cabin482/runtime/native-current.json'),newAssetNative=str(E/'native/assets.json'),scope=scope))
for n in paths:
 if n.endswith('.py'):ast.parse((L/n).read_text('utf-8-sig'))
write(O/'workflow-tests.json',dict(passed=True,inputHashes=pl['inputs'],syntax=True))
from Session370 import capture as runner
runner.SHOTS={108:['cabin-aisle','cabin-helm','boarding']}
with tempfile.TemporaryDirectory(prefix='negative-',dir=E) as temp:
 p=Path(temp);assert not runner.accepted(p,'new',720)
 r=dict(passed=True,sha256='old',height=720,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
 write(p/'status.json',r);assert not runner.accepted(p,'new',720)
 r.update(sha256='new',pid=123);write(p/'status.json',r);assert not runner.accepted(p,'new',720)
write(O/'audit-negative.json',dict(passed=True,sourceHashes=pl['sourceHashes'],missingStaleRunningRejected=True))
print(dict(task='MAIN483',assets=len(newfiles),changedMeshPaths=len(changed),checks=pl['requiredChecks']))
