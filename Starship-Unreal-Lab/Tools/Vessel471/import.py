"""Ordinary-token guarded import/reopen, never touch production assets."""
import sys, os, importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;ROOT=L/'Automation/Evidence/Vessel471';E=ROOT/('native-r2' if '--resume' in sys.argv else 'native');H=L/'Automation/Work/Release382Assets'
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p7-exterior-material'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve
from Workflow.plan import create
s=importlib.util.spec_from_file_location('guard471',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
g.idle(H);cpu=read(ROOT/'cpu.json');assert cpu['passed'] and sha(P/'SHA256SUMS.txt')==cpu['manifestSHA']
if '--resume' in sys.argv:
    old=ROOT/'native'
    assert read(old/'create-safety.json')['exitCode']!=0
    assert set(p.name for p in (H/'Content/Wayfarer/Inspection471/C03Exterior').rglob('*.uasset'))=={'T_C03_Exterior_BC.uasset','T_C03_Exterior_N.uasset','T_C03_Exterior_ORM.uasset'}
assert not E.exists(),'Inspect existing native result before continuing'
E.mkdir()
write(E/'plan.json',create(['Tools/Vessel471/native.py','Tools/Vessel471/import.py'],task='MAIN471',test_only=True,impacts=('visual',),scope_review='Private 3-mesh UV/material delta, no changed collision/gameplay. Reuse frozen geometry evidence. Import/reopen, buffers and later three normal-view visual comparisons; no freight regression.'))
protected={str(p):sha(p) for p in (H/'Content/Wayfarer/Materials').rglob('*.uasset')}
for item in read(P/'data/rollback.json')['targetedReplacement']:
    for root in (L,H):
        p=root/item['nativeTarget'];assert sha(p)==item['nativeSha256Before'];protected[str(p)]=sha(p)
write(E/'protected.json',protected)
env=dict(os.environ,WF471_LAB=str(L),WF471_OUT=str(E),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
for phase in ('create','reload'):
    env['WF471_PHASE']=phase
    args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(T/'native.py'),*g.FLAGS]
    with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,E)
    assert code==0 and read(E/(phase+'.json'))['passed'],phase
assert all(sha(Path(p))==v for p,v in protected.items())
folder=H/'Content/Wayfarer/Inspection471/C03Exterior'
write(E/'assets.json',dict(passed=True,assets={str(p.relative_to(H)):sha(p) for p in folder.rglob('*.uasset')},protectedUnchanged=True,unrealVerified=True,gpuVerified=False,installed=False))
print('P7 native import and reopen passed; production and author assets unchanged.')
