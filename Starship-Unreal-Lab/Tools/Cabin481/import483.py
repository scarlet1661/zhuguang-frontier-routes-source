import sys,os,importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Cabin483/native';H=L/'Automation/Work/Release382Assets'
sys.path.insert(0,str(L/'Tools'));from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve
s=importlib.util.spec_from_file_location('guard483',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g);g.idle(H)
assert read(E.parent/'cpu.json')['passed'];assert not E.exists();E.mkdir(parents=True)
protected={str(p):sha(p) for folder in ('Content/Wayfarer/Materials','Content/Wayfarer/Inspection452','Content/Wayfarer/Inspection482') for p in (H/folder).rglob('*.uasset')};write(E/'protected.json',protected)
env=dict(os.environ,WF483_LAB=str(L),WF483_OUT=str(E),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
for phase in ('create','reload'):
 env['WF483_PHASE']=phase;args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(T/'assets483.py'),*g.FLAGS]
 with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,E)
 assert code==0 and read(E/(phase+'.json'))['passed'],phase
assert all(sha(Path(p))==h for p,h in protected.items())
assets={str(p.relative_to(H)):sha(p) for p in (H/'Content/Wayfarer/Inspection483').rglob('*.uasset')};assert len(assets)==8
write(E/'assets.json',dict(passed=True,assets=assets,protectedUnchanged=True,unrealVerified=True,installed=False));print('Thin fixture and boarding material imported and reopened.')
