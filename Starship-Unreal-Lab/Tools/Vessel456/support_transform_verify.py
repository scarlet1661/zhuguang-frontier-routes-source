import os,sys,importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel456/support-native';HOST=LAB/'Automation/Work/Release382Assets'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve
spec=importlib.util.spec_from_file_location('guard',LAB/'Tools/World279/native.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
g.idle(HOST)
assert read(E/'create.json')['passed'] and read(E/'reload.json')['passed'] and read(E/'geometry-review.json')['passed']
out=E/'transform-r1';assert not out.exists();out.mkdir()
env=dict(os.environ,WF456S_LAB=str(LAB),WF456S_OUT=str(out),PYTHONDONTWRITEBYTECODE='1',WAYFARER_COMMANDLET='1')
args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(HOST/'HostProject.uproject'),'-run=pythonscript','-script='+str(HERE/'support_transform_native.py'),*g.FLAGS]
with reserve('texture',timeout=60):code=g.hidden(args,HOST,env,'transforms',out)
assert code==0 and read(out/'transforms.json')['passed']
assets=HOST/'Content/Wayfarer/Inspection456/C03Support'
write(E/'assets.json',dict(passed=True,scope='8 isolated imported/reopened assets and native Transform composition, not full scene acceptance',
 meshes={p.name:dict(path=str(p),sha256=sha(p)) for p in assets.glob('*.uasset')},transforms=str(out/'transforms.json'),installed=False,gpuVerified=False))
print(read(out/'transforms.json'))
