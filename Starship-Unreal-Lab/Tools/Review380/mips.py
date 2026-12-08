"""Separate asset-only copy to diagnose atlas mip residency, keeping original evidence."""
import importlib.util,os,shutil,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review380/mips';HOST=LAB/'Automation/Work/Cargo380MipAssets'
s=importlib.util.spec_from_file_location('native380_mips',Path(__file__).with_name('native.py'));g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
assert not HOST.exists();HOST.mkdir(parents=True);OUT.mkdir(parents=True)
for name in ['HostProject.uproject','Config/DefaultEngine.ini','Config/DefaultGame.ini']:
 p=HOST/name;p.parent.mkdir(exist_ok=True);shutil.copy2(g.HOST/name,p)
shutil.copytree(g.HOST/'Content',HOST/'Content')
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',WAYFARER_COMMANDLET='1',WF380_MIP_REPORT=str(OUT/'texture.json'))
base=[str(Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')),str(HOST/'HostProject.uproject')]
with g.resource_budget.reserve('texture',timeout=120):code=g.g.hidden(base+['-run=pythonscript','-script='+str(Path(__file__).with_name('mips_assets.py'))]+g.g.FLAGS,HOST,env,'residency',OUT)
assert code==0
with g.resource_budget.reserve('cook',timeout=120):code=g.g.hidden(base+['-run=Cook','-TargetPlatform=Windows','-CookDir='+str(HOST/'Content/Cargo380'),'-NoZenStore','-unversioned','-nop4']+g.g.FLAGS,HOST,env,'cook',OUT)
assert code==0
g.write(OUT/'cooked-assets.json',{str(p):g.sha(p) for p in (HOST/'Saved/Cooked/Windows/HostProject/Content/Cargo380').glob('*') if p.is_file()})
# Reuse fixed packaging scripts with this one isolated host and output namespace.
g.HOST=HOST
for name in ['pak.py','iostore.py']:
 src=Path(__file__).with_name(name).read_text('utf8')
 start=src.index('s=importlib.util.');end=src.index('\nassets=',start)
 src=src[:start]+src[end:];src=src.replace("OUT=LAB/'Automation/Evidence/Review380'","OUT=LAB/'Automation/Evidence/Review380/mips'")
 exec(compile(src,name,'exec'),dict(__file__=str(Path(__file__).with_name(name)),g=g))
print('Resident shared atlas diagnostic assets cooked; original assets preserved')
