"""Reuse an idle asset-only host; add exactly one model, no production writes."""
import os,sys,importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;OUT=LAB/'Automation/Evidence/Manufacturing446/model-native';HOST=LAB/'Automation/Work/Release382Assets'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve
s=importlib.util.spec_from_file_location('guard446',LAB/'Tools/World279/native.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
g.idle(HOST);assert read(OUT.parent/'art-cpu-review.json')['passed'];OUT.mkdir(exist_ok=True)
before={str(p):sha(p) for root in ('Content/Wayfarer/Materials','Content/Wayfarer/Textures') for p in (HOST/root).rglob('*.uasset')}
assert before and all(sha(LAB/p.relative_to(HOST))==h for k,h in before.items() if (p:=Path(k)).name in ('MI_mat_0028.uasset','M_Industrial.uasset'))
write(OUT/'prior-materials.json',before)
env=dict(os.environ,WF446_LAB=str(LAB),WF446_OUT=str(OUT),PYTHONDONTWRITEBYTECODE='1',WAYFARER_COMMANDLET='1')
for phase in ('create','reload'):
 assert not (OUT/(phase+'.json')).exists(),'Preserve evidence; diagnose before retry'
 env['WF446_PHASE']=phase
 args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(HOST/'HostProject.uproject'),'-run=pythonscript','-script='+str(HERE/'preview_asset.py'),*g.FLAGS]
 with reserve('texture',timeout=120):code=g.hidden(args,HOST,env,phase,OUT)
 assert code==0 and read(OUT/(phase+'.json'))['passed']
assert all(sha(Path(k))==v for k,v in before.items())
asset=HOST/'Content/Wayfarer/Runtime/Manufacturing/SM_ColdChainComponent.uasset'
write(OUT/'asset.json',dict(path=str(asset),sha256=sha(asset),passed=True,installed=False,gpuVerified=False,materialDependenciesUnchanged=True))
print('One model imported/reopened in isolated asset host; no production asset changed.')
