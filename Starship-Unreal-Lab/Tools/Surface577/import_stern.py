"""Guarded, hidden NullRHI import/reopen; temporary dependencies removed exactly."""
import os,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,E,read,write,sha,module
H=L/'Automation/Work/Release382Assets';O=E/'stern-surface/native';TARGET='Content/Wayfarer/Inspection577/K01Stern'
assert read(O.parent/'cpu.json')['passed'] and not O.exists() and not (H/TARGET).exists()
guard=module('sternNativeGuard577',L/'Tools/World279/native.py');guard.idle(H)
queue=['/Game/Exterior408/Materials/M_K01_Surface','/Game/Wayfarer/Inspection577/K01LargePanels/Meshes/part_02484'];deps={}
while queue:
    asset=queue.pop();rel='Content/'+asset.removeprefix('/Game/')+'.uasset'
    if rel in deps:continue
    p=L/rel
    if not p.is_file():assert p.with_suffix('').is_dir(),rel;continue
    deps[rel]=sha(p);queue.extend(x.decode() for x in set(re.findall(rb'/Game/[A-Za-z0-9_/-]+',p.read_bytes())) if x.decode()!=asset)
for rel,h in deps.items():
    if (H/rel).exists():assert sha(H/rel)==h,rel
O.mkdir(parents=True);write(O/'dependencies.json',deps);made=[]
try:
    for rel in deps:
        p=H/rel
        if not p.exists():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/rel).read_bytes());made.append(rel)
    sys.path.insert(0,str(L/'Tools/Workflow'));from resource_budget import reserve
    for phase in ('create','reload'):
        env=dict(os.environ,WF577_LAB=str(L),WF577_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
        args=[str(guard.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native_stern.py')),*guard.FLAGS]
        with reserve('texture',timeout=60):code=guard.hidden(args,H,env,phase,O)
        assert code==0 and read(O/(phase+'.json'))['passed'],phase
    assets={p.relative_to(H).as_posix():sha(p) for p in (H/TARGET).rglob('*.uasset')};assert len(assets)==4
    write(O/'assets.json',dict(passed=True,assets=assets,importedAndReopened=True,unrealVerified=True,gpuVerified=False,installed=False))
finally:
    assert all(sha(L/rel)==h for rel,h in deps.items())
    for rel in made:
        p=H/rel;assert p.resolve().is_relative_to(H.resolve()) and sha(p)==deps[rel];p.unlink()
    write(O/'protection.json',dict(productionUnchanged=True,temporaryCopiesRemoved=len(made),personalSaveAccessed=False))
print('Stern mesh, private MI and two textures imported/reopened; formal assets unchanged.')
