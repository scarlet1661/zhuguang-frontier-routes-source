"""Pack only the isolated cooked cargo assets; no production container changes."""
import importlib.util,json,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review381'
s=importlib.util.spec_from_file_location('struts381_native',Path(__file__).with_name('native.py'));g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
assets=json.loads((OUT/'cooked-assets.json').read_bytes());work=OUT/'asset-pak';work.mkdir(exist_ok=True)
pak=work/'Struts381_P.pak';assert not pak.exists()
lines=[]
for src,digest in assets.items():
 p=Path(src);assert g.g.sha(p)==digest and p.parent==g.HOST/'Saved/Cooked/Windows/HostProject/Content/Struts381'
 lines.append('"'+str(p)+'" "../../../WayfarerCandidate/Content/Struts381/'+p.name+'"')
response=work/'response.txt';response.write_text('\n'.join(lines)+'\n','utf8')
tool=Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealPak.exe')
flags=['-unattended','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0']
code=g.g.g.hidden([str(tool),str(pak),'-Create='+str(response),*flags],g.HOST,os.environ.copy(),'pack',work)
assert code==0 and pak.stat().st_size>1000
code=g.g.g.hidden([str(tool),str(pak),'-List',*flags],g.HOST,os.environ.copy(),'list',work);assert code==0
g.g.write(work/'manifest.json',dict(file=str(pak),sha256=g.g.sha(pak),assets=assets,testOnly=True))
print('Isolated pak created')
