"""Hidden import using the existing idle isolated host; never write production assets."""
import os,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
from prepare import L,E,read,sha,write
sys.path.insert(0,str(L/'Tools/Surface577'))
from diagnose import module
H=L/'Automation/Work/Release382Assets';O=E/'native-r2';target='Content/Wayfarer/Inspection603/Console'
C=read(E/'cpu.json');assert C['passed']
existing=sys.argv[1:]==['--verify-existing']
resume=sys.argv[1:]==['--resume-admission']
if resume:
    assert O.exists() and set(p.name for p in O.iterdir())=={'dependencies.json','protection.json'}
    assert not (H/target).exists() and read(O/'protection.json')['productionUnchanged']
if existing:
    assert O.exists() and not (O/'assets.json').exists() and not (O/'reload.json').exists()
    assert len(list((H/target).rglob('*.uasset')))==5
elif not resume:assert not O.exists() and (H/target).exists()
guard=module('console603_native_guard',L/'Tools/World279/native.py');guard.idle(H)
backup=E/'basis-fix-before.uasset';assert not backup.exists();backup.write_bytes((H/target/'Meshes/part_00076.uasset').read_bytes())
prior=read(E/'native/assets.json')['assets'];assert all(sha(H/n)==h for n,h in prior.items())
queue=['/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior']+[p['nativeAsset'] for p in C['parts'].values()];deps={}
while queue:
    asset=queue.pop();rel='Content/'+asset.removeprefix('/Game/')+'.uasset'
    if rel in deps:continue
    path=L/rel
    if not path.is_file():assert path.with_suffix('').is_dir(),rel;continue
    deps[rel]=sha(path)
    queue.extend(x.decode() for x in set(re.findall(rb'/Game/[A-Za-z0-9_/-]+',path.read_bytes())) if x.decode()!=asset)
for rel,h in deps.items():
    if (H/rel).exists():assert sha(H/rel)==h,rel
O.mkdir(parents=True,exist_ok=existing or resume)
if existing or resume:assert read(O/'dependencies.json')==deps
else:write(O/'dependencies.json',deps)
made=[]
try:
    for rel in deps:
        p=H/rel
        if not p.exists():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/rel).read_bytes());made.append(rel)
    sys.path.insert(0,str(L/'Tools/Workflow'));from resource_budget import reserve
    for phase in (('reload',) if existing else ('create','reload')):
        env=dict(os.environ,WF603_LAB=str(L),WF603_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
        args=[str(guard.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native_r2.py')),*guard.FLAGS]
        with reserve('texture',timeout=60):code=guard.hidden(args,H,env,phase,O)
        assert code==0 and read(O/(phase+'.json'))['passed'],phase
    assets={p.relative_to(H).as_posix():sha(p) for p in (H/target).rglob('*.uasset')};assert len(assets)==5
    assert all(assets[n]==h for n,h in prior.items() if '/Meshes/' not in n)
    write(O/'assets.json',dict(passed=True,assets=assets,importedAndReopened=True,installed=False,gpuVerified=False))
finally:
    assert all(sha(L/rel)==h for rel,h in deps.items())
    for rel in made:
        p=H/rel;assert p.resolve().is_relative_to(H.resolve()) and sha(p)==deps[rel];p.unlink()
    write(O/'protection.json',dict(productionUnchanged=True,temporaryCopiesRemoved=len(made),personalSaveAccessed=False))
print('One console shell /3 LODs, 3 textures and private MI imported/reopened; production unchanged.')
