"""Hidden ordinary-token NullRHI import/reopen of the four private hood assets."""
import os, re, sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(L/'Tools/Surface577'))
from diagnose import read, write, sha, module
E=L/'Automation/Evidence/Hood588';H=L/'Automation/Work/Release382Assets';O=E/'native'
TARGET='Content/Wayfarer/Inspection588/K01Hood'
assert read(E/'cpu.json')['passed'] and not O.exists() and not (H/TARGET).exists()
guard=module('hood588_native_guard',L/'Tools/World279/native.py');guard.idle(H)
queue=['/Game/Exterior408/Materials/M_K01_Surface','/Game/Wayfarer/Meshes/batch_013_part_02463'];deps={}
while queue:
    asset=queue.pop();rel='Content/'+asset.removeprefix('/Game/')+'.uasset'
    if rel in deps: continue
    path=L/rel
    if not path.is_file(): assert path.with_suffix('').is_dir(),rel;continue
    deps[rel]=sha(path)
    queue.extend(x.decode() for x in set(re.findall(rb'/Game/[A-Za-z0-9_/-]+',path.read_bytes())) if x.decode()!=asset)
for rel,h in deps.items():
    if (H/rel).exists(): assert sha(H/rel)==h,rel
O.mkdir(parents=True);write(O/'dependencies.json',deps);made=[]
try:
    for rel in deps:
        p=H/rel
        if not p.exists(): p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/rel).read_bytes());made.append(rel)
    sys.path.insert(0,str(L/'Tools/Workflow'));from resource_budget import reserve
    for phase in ('create','reload'):
        env=dict(os.environ,WF588_LAB=str(L),WF588_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
        args=[str(guard.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),
              '-run=pythonscript','-script='+str(Path(__file__).with_name('native.py')),*guard.FLAGS]
        with reserve('texture',timeout=60): code=guard.hidden(args,H,env,phase,O)
        assert code==0 and read(O/(phase+'.json'))['passed'],phase
    assets={p.relative_to(H).as_posix():sha(p) for p in (H/TARGET).rglob('*.uasset')};assert len(assets)==4
    write(O/'assets.json',dict(passed=True,assets=assets,importedAndReopened=True,unrealVerified=True,gpuVerified=False,installed=False))
finally:
    assert all(sha(L/rel)==h for rel,h in deps.items())
    for rel in made:
        p=H/rel;assert p.resolve().is_relative_to(H.resolve()) and sha(p)==deps[rel];p.unlink()
    write(O/'protection.json',dict(productionUnchanged=True,temporaryCopiesRemoved=len(made),personalSaveAccessed=False))
print('MAIN588 isolated native import and reopen passed; production assets unchanged.')
