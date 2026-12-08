"""One NullRHI binding step after two-resolution texture acceptance."""
import os,sys,importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Cabin482/wear-binding-r1';H=L/'Automation/Work/Release382Assets'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve
s=importlib.util.spec_from_file_location('guard482',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
g.idle(H);assert not E.exists();E.mkdir(parents=True)
assert read(E.parent/'isolated-visual-review.json')['passed']
protected={str(p):sha(p) for folder in ('Content/Wayfarer/Materials','Content/Wayfarer/Inspection471','Content/Wayfarer/Inspection472','Content/Wayfarer/Inspection482') for p in (H/folder).rglob('*.uasset')}
env=dict(os.environ,WF482_LAB=str(L),WF482_OUT=str(E),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(T/'wear_meshes482.py'),*g.FLAGS]
with reserve('texture',timeout=60):code=g.hidden(args,H,env,'binding',E)
assert code==0 and read(E/'bindings.json')['passed']
assert all(sha(Path(p))==v for p,v in protected.items())
assets={str(p.relative_to(H)):sha(p) for p in (H/'Content/Wayfarer/Inspection482/Wear/Meshes').glob('*.uasset')};assert len(assets)==3
write(E/'assets.json',dict(passed=True,assets=assets,protectedUnchanged=True,unrealVerified=True,installed=False))
print('Three private mesh copies retain exact geometry and accepted material overrides.')
