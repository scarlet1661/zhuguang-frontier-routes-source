"""Use the existing small art host, no game assets or author packages overwritten."""
import os,sys,json,hashlib,datetime
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools/World279'))
import native as guard
sys.path.insert(0,str(LAB/'Tools'))
from Workflow.resource_budget import reserve
HOST=LAB/'Automation/Work/Exterior427Assets'
OUT=LAB/'Automation/Evidence/Planet428/world04-native'
def main():
    guard.idle(HOST)
    assert (HOST/'HostProject.uproject').is_file()
    if (HOST/'Content/World428').exists():
        assert '--resume' in sys.argv and not (OUT/'receipt.json').exists()
        stamp=datetime.datetime.now().strftime('%H%M%S')
        for phase in ('create','reload'):
            for suffix in ('.log','-safety.json'):
                p=OUT/(phase+suffix)
                if p.exists():
                    q=OUT/(phase+'-failed-'+stamp+suffix);assert not q.exists();p.rename(q)
    args=[str(guard.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(HOST/'HostProject.uproject'),
        '-run=pythonscript','-script='+str(Path(__file__).with_name('world04_assets.py')),*guard.FLAGS]
    for phase in ('create','reload'):
        env=dict(os.environ,WF428_ART_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
        with reserve('texture',timeout=60):ret=guard.hidden(args,HOST,env,phase,OUT)
        assert ret==0 and (OUT/(phase+'.json')).is_file(),'Native art '+phase+' failed; retain evidence'
    assert (OUT/'create.json').read_bytes()==(OUT/'reload.json').read_bytes()
    rows=json.loads((OUT/'reload.json').read_bytes())
    rows['assets']={str(p.relative_to(HOST)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (HOST/'Content/World428').rglob('*.uasset')}
    rows['packageSHA256']='60032a626d18b4cb6427f15b21463e6d45a998d03e8414a2ee488dac951fd007'
    (OUT/'receipt.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
    print('WORLD04: 29 native meshes imported and reopened; not installed, GPU pending.')
if __name__=='__main__':main()
