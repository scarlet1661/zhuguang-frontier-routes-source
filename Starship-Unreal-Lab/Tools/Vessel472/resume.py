"""Verify saved P8 assets; original placeholder tangent defect is reported separately."""
import os,sys,importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Vessel472/native-r2';H=L/'Automation/Work/Release382Assets'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve
s=importlib.util.spec_from_file_location('guard472r2',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
g.idle(H);old=E.parent/'native';assert read(old/'create-safety.json')['exitCode']!=0
protected=read(old/'protected.json');assert all(sha(Path(p))==h for p,h in protected.items())
assert not E.exists();E.mkdir()
assets={str(p.relative_to(H)):sha(p) for p in (H/'Content/Wayfarer/Inspection472/C03Interior').rglob('*.uasset')};assert len(assets)==12
write(E/'before.json',assets)
env=dict(os.environ,WF472_LAB=str(L),WF472_OUT=str(E),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
for phase in ('validate','reload'):
    env['WF472_PHASE']=phase
    args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(T/'native.py'),*g.FLAGS]
    with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,E)
    assert code==0 and read(E/(phase+'.json'))['passed'],phase
assert all(sha(Path(p))==h for p,h in protected.items()) and all(sha(H/p)==h for p,h in assets.items())
write(E/'assets.json',dict(passed=True,assets=assets,protectedUnchanged=True,sourceReceipt=str(old),unrealVerified=True,gpuVerified=False,installed=False,
    correction='Previous test incorrectly required legacy placeholder UVs to provide valid tangents. All new normal-mapped slots still require valid tangents; legacy and protected-screen counts remain explicit. No reimport.'))
print('P8 native verification and reopen passed; shared screens unchanged.')
