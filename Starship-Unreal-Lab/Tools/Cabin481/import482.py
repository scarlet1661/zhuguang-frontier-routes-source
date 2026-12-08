"""Import only new assets into the existing isolated, idle NullRHI asset host."""
import sys,os,importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Cabin482/native';H=L/'Automation/Work/Release382Assets'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve
from Workflow.plan import create
s=importlib.util.spec_from_file_location('guard482',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
g.idle(H)
if '--recheck' in sys.argv:E=E.parent/'native-r1'
assert not E.exists();E.mkdir(parents=True)
assert read(L/'Automation/Evidence/Cabin482/package-review.json')['transforms']
write(E/'plan.json',create(['Tools/Cabin481/assets482.py','Tools/Cabin481/import482.py'],task='MAIN482',test_only=True,impacts=('visual',),
 scope_review='Two 200-triangle fixtures, private emissive material, two texture deltas and four private MI; import/reopen only, no gameplay/collision/source changes.'))
protected={str(p):sha(p) for folder in ('Content/Wayfarer/Materials','Content/Wayfarer/Inspection471','Content/Wayfarer/Inspection472') for p in (H/folder).rglob('*.uasset')}
write(E/'protected.json',protected)
env=dict(os.environ,WF482_LAB=str(L),WF482_OUT=str(E),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
if '--recheck' in sys.argv:
 protected=read(E.parent/'native/protected.json')
 write(E/'reused-assets.json',dict(reason='All nine assets were saved before Python inspection used a non-exposed body_setup attribute; use get_editor_property and reopen only.',failedLog=str(E.parent/'native/create.log'),assets={str(p.relative_to(H)):sha(p) for p in (H/'Content/Wayfarer/Inspection482').rglob('*.uasset')}))
for phase in (('reload',) if '--recheck' in sys.argv else ('create','reload')):
 env['WF482_PHASE']=phase
 args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(T/'assets482.py'),*g.FLAGS]
 with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,E)
 assert code==0 and read(E/(phase+'.json'))['passed'],phase
assert all(sha(Path(p))==v for p,v in protected.items())
assets={str(p.relative_to(H)):sha(p) for p in (H/'Content/Wayfarer/Inspection482').rglob('*.uasset')}
assert len(assets)==9
write(E/'assets.json',dict(passed=True,assets=assets,protectedUnchanged=True,unrealVerified=True,gpuVerified=False,installed=False))
print('P12 and P7-r1 native import/reopen passed; only isolated private assets written.')
