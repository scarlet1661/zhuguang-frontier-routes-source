"""Separate C-prime asset host; ordinary-token NullRHI import/reopen/cook."""
import importlib.util,json,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;OUT=LAB/'Automation/Evidence/Review381';HOST=LAB/'Automation/Work/Struts381Assets'
s=importlib.util.spec_from_file_location('cargo_native_reuse',LAB/'Tools/Review380/native.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
def main():
 g.g.idle(HOST);HOST.mkdir(parents=True,exist_ok=True);(HOST/'Config').mkdir(exist_ok=True)
 for name in ['HostProject.uproject','Config/DefaultEngine.ini','Config/DefaultGame.ini']:
  (HOST/name).write_bytes((g.HOST/name).read_bytes())
 engine=Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe');base=[str(engine),str(HOST/'HostProject.uproject')]
 env=dict(os.environ,WF381_LAB=str(LAB),WF381_OUT=str(OUT/'native'),PYTHONDONTWRITEBYTECODE='1',WAYFARER_COMMANDLET='1');(OUT/'native').mkdir(exist_ok=True)
 for phase in ['create','reload']:
  assert not (OUT/'native'/(phase+'.json')).exists();env['WF381_PHASE']=phase
  with g.resource_budget.reserve('texture',timeout=120):code=g.g.hidden(base+['-run=pythonscript','-script='+str(HERE/'assets.py')]+g.g.FLAGS,HOST,env,phase,OUT/'native')
  assert code==0 and json.loads((OUT/'native'/(phase+'.json')).read_bytes())['passed']
 with g.resource_budget.reserve('cook',timeout=120):code=g.g.hidden(base+['-run=Cook','-TargetPlatform=Windows','-CookDir='+str(HOST/'Content/Struts381'),'-NoZenStore','-unversioned','-nop4']+g.g.FLAGS,HOST,env,'cook',OUT/'native')
 assert code==0
 g.write(OUT/'cooked-assets.json',{str(p):g.sha(p) for p in (HOST/'Saved/Cooked/Windows/HostProject/Content/Struts381').glob('*') if p.is_file()})
 print('C-prime imported, reopened and cooked in isolated namespace')
if __name__=='__main__':main()
