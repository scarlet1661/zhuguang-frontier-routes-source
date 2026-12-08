"""Guarded create and second-process reopen; no production asset writes."""
import hashlib,importlib.util,json,os,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=L/'Automation/Work/Release382Assets';E=L/'Automation/Evidence/RockMain583';out=E/'native-r1'
sys.path.insert(0,str(L/'Tools'))
from Workflow.resource_budget import reserve
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_bytes())
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,indent=2)+'\n').encode())
assert not out.exists()

target=H/'Content/World428/RockMain583'
assert not target.exists(), 'Fresh isolated target only'
r=read(E/'package-review.json');assert r['passed'] and sha(Path(r['package'])/'SHA256SUMS.txt')==r['sha256sums']
spec=importlib.util.spec_from_file_location('guard583',L/'Tools/World279/native.py');guard=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard);guard.idle(H)
dependencies={};queue=['/Game/World428/RockMaterial578/Materials/M_W14_RockTwoScale','/Game/World428/Finish568/Meshes/SM_W04_Mine_RockMain']
while queue:
 asset=queue.pop();rel='Content/'+asset.removeprefix('/Game/')+'.uasset'
 if rel in dependencies:continue
 p=L/rel
 if not p.is_file():assert p.with_suffix('').is_dir();continue
 dependencies[rel]=sha(p)
 queue.extend(x.decode() for x in set(re.findall(rb'/Game/[A-Za-z0-9_/-]+',p.read_bytes())) if x.decode()!=asset)
for rel,digest in dependencies.items():assert not (H/rel).exists() or sha(H/rel)==digest,rel
made=[];write(out/'dependencies.json',dependencies)

try:
 for rel in dependencies:
  p=H/rel
  if not p.exists():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/rel).read_bytes());made.append(rel)
 for phase in ('create','reload'):
  env=dict(os.environ,WF561_LAB=str(L),WF561_PHASE=phase,WF561_RUN='native-r1',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
  args=[str(guard.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native.py')),*guard.FLAGS]
  with reserve('texture',timeout=60):code=guard.hidden(args,H,env,phase,out)
  assert code==0 and read(out/(phase+'.json'))['passed'],phase
 assets={p.relative_to(H).as_posix():sha(p) for p in (H/'Content/World428/RockMain583').rglob('*.uasset')};assert len(assets)==3
 write(out/'assets.json',dict(passed=True,assets=assets,importedAndReopened=True,unrealVerified=True,gpuVerified=False,installed=False,packageSHA256SUMS=r['sha256sums']))
finally:
 assert all(sha(L/rel)==digest and sha(H/rel)==digest for rel,digest in dependencies.items())
 for rel in made:
  p=H/rel;assert p.resolve().is_relative_to(H.resolve()) and not p.is_symlink();p.unlink()
 write(out/'protection.json',dict(productionUnchanged=True,dependenciesUnchanged=True,temporaryCopiesRemoved=len(made),personalSaveAccessed=False))
print('Three isolated assets imported and reopened; shared assets unchanged.')
