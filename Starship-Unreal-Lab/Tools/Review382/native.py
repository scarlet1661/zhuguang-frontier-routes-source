"""Guarded isolated production-path import, reopen, and narrowly checked installation."""
import importlib.util,json,os,shutil,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;OUT=LAB/'Automation/Evidence/Review382';HOST=LAB/'Automation/Work/Release382Assets'
s=importlib.util.spec_from_file_location('native380',LAB/'Tools/Review380/native.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
OLD='ca6d3a4184c2db01356a6ff03aa91745e7721fe6fcb47bda4c9fbd9bd52abd91';TARGET=Path('Content/Wayfarer/Meshes/batch_010_part_01838.uasset')
def run(action):
 g.g.idle(HOST)
 if action=='install':
  g.g.idle(LAB)
  data=json.loads((OUT/'native-assets.json').read_bytes());assert json.loads((OUT/'native/reload.json').read_bytes())['passed']
  assert json.loads((OUT/'native-roundtrip-review.json').read_bytes())['passed']
  assert g.sha(LAB/TARGET)==OLD and g.sha(LAB/'Automation/Evidence/Review381/rollback'/TARGET.name)==OLD
  assert all(g.sha(HOST/p)==h for p,h in data.items())
  assert not (LAB/'Content/Wayfarer/Runtime/CargoLabels').exists()
  for p,h in data.items():
   dst=LAB/p;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(HOST/p,dst);assert g.sha(dst)==h
  g.write(OUT/'asset-install.json',dict(installed=True,files=data,previousStrut=OLD,rollback=str(LAB/'Automation/Evidence/Review381/rollback'/TARGET.name),personalSaveAccessed=False))
  print('6 production assets installed; map and saves unchanged');return
 assert action in ['import','inspect']
 if action=='import':
  assert not HOST.exists()
  HOST.mkdir(parents=True);(HOST/'Config').mkdir()
  for n in ['HostProject.uproject','Config/DefaultEngine.ini','Config/DefaultGame.ini']:(HOST/n).write_bytes((g.HOST/n).read_bytes())
  for rel in ['Content/Wayfarer/Materials','Content/Wayfarer/Textures']:shutil.copytree(LAB/rel,HOST/rel)
  (HOST/TARGET).parent.mkdir(parents=True);shutil.copy2(LAB/TARGET,HOST/TARGET);assert g.sha(HOST/TARGET)==OLD
 output=OUT/'native';output.mkdir(parents=True,exist_ok=True)
 env=dict(os.environ,WF382_LAB=str(LAB),WF382_OUT=str(output),PYTHONDONTWRITEBYTECODE='1',WAYFARER_COMMANDLET='1')
 base=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(HOST/'HostProject.uproject')]
 for phase in (['create','reload'] if action=='import' else ['reload']):
  env['WF382_PHASE']=phase
  with g.resource_budget.reserve('texture',timeout=120):code=g.g.hidden(base+['-run=pythonscript','-script='+str(HERE/'assets.py')]+g.g.FLAGS,HOST,env,phase,output)
  assert code==0 and json.loads((output/(phase+'.json')).read_bytes())['passed'],phase
 files=[HOST/TARGET,*sorted((HOST/'Content/Wayfarer/Runtime/CargoLabels').glob('*.uasset'))];assert len(files)==6
 g.write(OUT/'native-assets.json',{p.relative_to(HOST).as_posix():g.sha(p) for p in files})
 print('Production-namespaced assets created and reopened in isolated host')
if __name__=='__main__':run(sys.argv[1])
