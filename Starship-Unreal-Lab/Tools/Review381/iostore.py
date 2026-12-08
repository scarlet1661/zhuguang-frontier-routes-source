"""Build a small native IoStore alongside the existing immutable game container."""
import importlib.util,json,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review381'
s=importlib.util.spec_from_file_location('struts381native',Path(__file__).with_name('native.py'));g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
assets=json.loads((OUT/'cooked-assets.json').read_bytes());work=OUT/'asset-iostore';work.mkdir(exist_ok=True)
assert not (work/'Struts381.utoc').exists()
lines=[]
for src,digest in assets.items():
 p=Path(src);assert g.g.sha(p)==digest and p.parent==g.HOST/'Saved/Cooked/Windows/HostProject/Content/Struts381'
 lines.append('"'+str(p)+'" "../../../HostProject/Content/Struts381/'+p.name+'"')
response=work/'response.txt';response.write_text('\n'.join(lines)+'\n','utf8')
commands=work/'commands.txt';commands.write_text('-Output="'+str(work/'Struts381.utoc')+'" -ContainerName=Struts381 -ResponseFile="'+str(response)+'"\n','utf8')
cooked=g.HOST/'Saved/Cooked/Windows';meta=cooked/'HostProject/Metadata'
args=[str(Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealPak.exe')),str(g.HOST/'HostProject.uproject'),'-CreateGlobalContainer='+str(work/'global.utoc'),'-CookedDirectory='+str(cooked),'-Commands='+str(commands),'-ScriptObjects='+str(meta/'scriptobjects.bin'),'-PackageStoreManifest='+str(meta/'packagestore.manifest'),'-unattended','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0']
code=g.g.g.hidden(args,g.HOST,os.environ.copy(),'iostore',work);assert code==0
files={str(work/n):g.g.sha(work/n) for n in ('Struts381.utoc','Struts381.ucas')}
g.g.write(work/'manifest.json',dict(files=files,assets=assets,testOnly=True));print('Native IoStore created')
