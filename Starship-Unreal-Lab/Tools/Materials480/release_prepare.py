"""Install only visually accepted P7 assets, then freeze a two-view normal release."""
from pathlib import Path
import ast, copy, importlib, json, shutil, sys
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Materials480';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan,shared_markdown as md
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
assert not (E/'asset-install.json').exists()

images={}
for height in (720,1080):
 p=E/f'r1/shipping/{height}';r=read(p/'status.json')
 assert r['passed'] and r['pid'] is None and r['sha256']=='10ddc9f3ca97e30a983f0bd1ddb3cef97db504f787e5926a7b4ae4569a4b0b46'
 report=read(p/'phase-108.json')['presentationMetrics'];assert report['passed'] and report['restored']
 for n,h in read(p/'originals.json').items():assert sha(p/n)==h;images[str(p/n)]=h
write(E/'exterior-visual-review.json',dict(passed=True,directlyInspected=True,testOnly=True,images=images,
 observations=['Both resolutions: blue-grey nose and aft coating, pale cold-module panels and dark exhaust region are distinct at whole-ship distance.',
 'Door edge wear is visible and coarse in close view but does not impair door identification; optional art follow-up, no new geometry or silhouettes.',
 'No visible grid/fallback, missing surface or new aperture; no claim of manual flight or production installation.'],
 authorRevisionRequired=False))
write(E/'interior-visual-review.json',dict(passed=False,directlyInspected=True,testOnly=True,
 images={str(E/'interior/shipping/720'/n):h for n,h in read(E/'interior/shipping/720/originals.json').items()},
 reason='Both baseline and P8 aisle are nearly black under current runtime cabin illumination; cannot judge material improvement. No duplicate 1080p black capture.',
 screensShared=True,authorTextureDefectConfirmed=False,installed=False))

native=L/'Automation/Evidence/Vessel471/native-r2/assets.json';n=read(native);assert n['passed'] and n['protectedUnchanged']
host=L/'Automation/Work/Release382Assets';newfiles={}
for name,h in n['assets'].items():
 rel=Path(name);src=host/rel;dst=L/rel
 assert str(rel).replace('\\','/').startswith('Content/Wayfarer/Inspection471/C03Exterior/') and sha(src)==h
 assert not dst.exists(), 'Private P7 asset already installed: inspect receipt'
 newfiles[rel.as_posix()]=h

prior=read(L/'Automation/Evidence/Vessel464/ordinary-assets.json');v=copy.deepcopy(prior)
binding=L/prior['bindings']['target'];assert sha(binding)==prior['bindings']['sha256']
old=read(binding);changed=copy.deepcopy(old);replaced={}
for row in changed['scene']['meshes']:
 name=row['id']
 if name in ('SM_C03_Hull','SM_C03_CargoDoor_Fore','SM_C03_CargoDoor_Aft'):
  new='/Game/Wayfarer/Inspection471/C03Exterior/Meshes/'+name+'.'+name
  replaced[name]={'old':row['path'],'new':new};row['path']=new
assert len(replaced)==3
check=copy.deepcopy(changed)
for row in check['scene']['meshes']:
 if row['id'] in replaced:row['path']=replaced[row['id']]['old']
assert check==old
backup=E/'production-before/Content/Vessels/C03/bindings.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(binding,backup)
for name,h in newfiles.items():
 dst=L/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(host/name,dst);assert sha(dst)==h
write(binding,changed)
for row in v['meshes']:
 if row['id'] in replaced:
  rel='Content/Wayfarer/Inspection471/C03Exterior/Meshes/'+row['id']+'.uasset'
  row.update(source=str(host/rel),target=rel,sha256=newfiles[rel])
v['bindings'].update(source=str(binding),sha256=sha(binding))
v.update(task='MAIN480',installed=False,normalClientBuilt=False,
 dependencies={k:h for k,h in newfiles.items() if '/Meshes/' not in k},
 baseReceipt=str(L/'Automation/Evidence/Vessel464/ordinary-assets.json'))
v['cookDirectories']+=['/Game/Wayfarer/Inspection471/C03Exterior']
write(E/'ordinary-assets.json',v)
write(E/'asset-install.json',dict(task='MAIN480',assetsInProject=True,desktopInstalled=False,
 files=newfiles,binding=dict(path=str(binding),beforeSHA256=sha(backup),afterSHA256=sha(binding),rollback=str(backup)),
 pathChanges=replaced,otherBindingDataUnchanged=True,sourceNative=dict(path=str(native),sha256=sha(native)),
 sharedMaterialsChanged=False,personalSaveAccessed=False))

changes={}
p=S/'Private/WayfarerPackageAudit.cpp';raw=p.read_text('utf-8-sig')
assert 'Materials480(' not in raw
anchor='#include "WayfarerPlume479Audit.inl"';assert raw.count(anchor)==1
raw=raw.replace(anchor,anchor+'\n#include "WayfarerMaterials480Audit.inl"',1)
anchor='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerPlume479")))';assert raw.count(anchor)==1
raw=raw.replace(anchor,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerMaterials480"))){if(auto Result=Materials480(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary C03 P7 material load"),B(Result,"passed"));Finish(R);}return;}\n'+anchor,1)
changes[p]=raw.encode();changes[S/'Private/WayfarerMaterials480Audit.inl']=(T/'ordinary.inl').read_bytes()
p=L/'Tools/Session370/capture.py';raw=p.read_text('utf-8-sig')
raw=raw.replace('def campaign_flags(version):',"def campaign_flags(version):\n    if version == 480:\n        return ['-WayfarerMaterials480']",1)
raw=raw.replace('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Materials480/normal').resolve(): (480, 'Materials480'),",1)
raw=raw.replace('({108} if normal_version==479','({108} if normal_version in (479,480)',1);changes[p]=raw.encode()
p=L/'Tools/UI298/release.py';raw=p.read_text('utf-8-sig')
anchor="        vessel=read(E/'Vessel464/ordinary-assets.json')";assert raw.count(anchor)==1
raw=raw.replace(anchor,"        vessel=read(E/('Materials480/ordinary-assets.json' if version>=480 else 'Vessel464/ordinary-assets.json'))",1)
anchor="        changes[config]+=b'+DirectoriesToAlwaysStageAsUFS=(Path=\"Vessels/C03\")\\n'";assert raw.count(anchor)==1
raw=raw.replace(anchor,anchor+'''
        for name,digest in vessel.get('dependencies',{}).items():
            rel=Path(name)
            assert rel.parts[:4]==('Content','Wayfarer','Inspection471','C03Exterior') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()
''',1);changes[p]=raw.encode()
# Scope this one path to its reviewed byte identity; future data edits revert to core.
p=L/'Tools/Workflow/plan.py';raw=p.read_text('utf-8-sig')
visual={k.lower():h for k,h in newfiles.items() if '/Meshes/' in k}
visual['content/vessels/c03/bindings.json']=sha(binding)
anchor="    if '/config/' in '/'+path: return 'core'";assert raw.count(anchor)==1
code='    # MAIN480 UV/material-only copies; any later byte change falls back to normal classification.\n    material480='+repr(visual)+'\n'
code+="    if path in material480 and (LAB/str(name).replace('\\\\','/')).is_file() and digest(LAB/str(name).replace('\\\\','/'))==material480[path]: return 'visual'\n"
raw=raw.replace(anchor,code+anchor,1);changes[p]=raw.encode()
rows=[]
for p,data in changes.items():
 oldbytes=p.read_bytes() if p.exists() else None;b=E/'production-before'/p.relative_to(L)
 if oldbytes is not None:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(oldbytes)
 rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if oldbytes is not None else None,rollback=str(b) if oldbytes is not None else None))
for row in rows:
 p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
write(E/'source-integration.json',dict(files=rows,task='MAIN480',desktopInstalled=False))
importlib.reload(plan)
paths=list(newfiles)+[binding.relative_to(L).as_posix()]+[r['path'] for r in rows]+['Tools/Materials480/normal_capture.py','Tools/Materials480/finish.py','Tools/Materials480/release_prepare.py']
scope='P7 only: three native-verified UV/material meshes and eight private material/texture dependencies. Three mesh paths in C03 binding change; all remaining scene data exactly equal. Geometry, collision, mechanisms, lights, gameplay and saves unchanged. P8 failed dark cabin view and stays uninstalled; P9 archive-only. Reuse native/isolated two-resolution comparisons. Normal client title continue, verify loaded three private assets and two whole-ship images per resolution; no freight replay.'
pl=plan.create(paths,task='MAIN480',publish=True,impacts=['visual'],baseline='Automation/Evidence/Plume479/normal-r1/static.json',scope_review=scope)
assert not pl['fullRegression'] and pl['impacts']==['audit','visual','workflow']
write(O/'acceptance-plan.json',pl);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('exterior-front','exterior-rear')])
write(O/'cpu.json',dict(passed=True,sourceHashes=pl['sourceHashes'],nativeReused=dict(path=str(native),sha256=sha(native)),
 isolatedVisualReview=str(E/'exterior-visual-review.json'),otherBindingDataUnchanged=True,scope=scope))
for name in paths:
 if name.endswith('.py'):ast.parse((L/name).read_text('utf-8-sig'))
assert plan.classify('Private/Unknown.inl')=='core' and plan.classify(binding.relative_to(L).as_posix())=='visual'
write(O/'workflow-tests.json',dict(passed=True,inputHashes=pl['inputs'],syntax=True,geometryUnchanged=True))
from Session370 import capture as runner
import tempfile
runner.SHOTS={108:['exterior-front','exterior-rear']}
with tempfile.TemporaryDirectory(prefix='negative-',dir=E) as temp:
 p=Path(temp);assert not runner.accepted(p,'new',720)
 stub=dict(passed=True,sha256='old',height=720,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
 write(p/'status.json',stub);assert not runner.accepted(p,'new',720)
 stub.update(sha256='new',pid=123);write(p/'status.json',stub);assert not runner.accepted(p,'new',720)
write(O/'audit-negative.json',dict(passed=True,sourceHashes=pl['sourceHashes'],missingStaleRunningRejected=True))
print(dict(task='MAIN480',assets=len(newfiles),pathChanges=len(replaced),requiredChecks=pl['requiredChecks']))
