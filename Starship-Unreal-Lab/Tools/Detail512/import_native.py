"""Isolated P18r1 native import, gated by current reviewed FBX identity."""
import sys,os,importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Detail512/native';H=L/'Automation/Work/Release382Assets'
sys.path.insert(0,str(L/'Tools'));from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve
s=importlib.util.spec_from_file_location('native512guard',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
cpu=read(E.parent/'cpu-review.json');assert cpu['passed'] and sha(Path(cpu['candidatePath']))==cpu['candidateSHA256']
busy={pid:name for pid,name in g.guard.processes().items() if name in ('unrealeditor.exe','unrealeditor-cmd.exe','dotnet.exe','wayfarercandidate-win64-shipping.exe')}
assert not busy,('Engine/client/build active',busy)
assert not E.exists();E.mkdir(parents=True)
protected={str(p):sha(p) for folder in ('Content/Wayfarer/Materials','Content/Wayfarer/Inspection482','Content/Wayfarer/Inspection509','Content/Wayfarer/Inspection511') for p in (H/folder).rglob('*.uasset')}
write(E/'protected.json',protected)
env=dict(os.environ,WF512_LAB=str(L),WF512_OUT=str(E),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
for phase in ('create','reload'):
    env['WF512_PHASE']=phase
    args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(T/'native_assets.py'),*g.FLAGS]
    with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,E)
    assert code==0 and read(E/(phase+'.json'))['passed'],phase
assert all(sha(Path(p))==h for p,h in protected.items())
assets={str(p.relative_to(H)):sha(p) for p in (H/'Content/Wayfarer/Inspection512/C03Hull').rglob('*.uasset')};assert len(assets)==1
write(E/'assets.json',dict(passed=True,assets=assets,protectedUnchanged=True,unrealVerified=True,installed=False))
print('P18r1 imported/reopened; existing exterior materials and P16/P17 unchanged.')
