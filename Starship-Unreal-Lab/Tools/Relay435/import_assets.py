"""Guarded private import, no production assets or author packages changed."""
import sys,os,shutil
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];sys.path.insert(0,str(LAB/'Tools'));sys.path.insert(0,str(LAB/'Tools/World279'))
import native as guard
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve
E=LAB/'Automation/Evidence/Relay435';OUT=E/'assets';HOST=LAB/'Automation/Work/Exterior427Assets'
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-06-relay-restoration-v1/candidate-p0'
def main():
    guard.idle(HOST);OUT.mkdir(parents=True,exist_ok=True)
    author=read(E/'author-check.json');assert author['passed']==author['total']==7
    expected=dict(packageSHA256=sha(ART/'SHA256SUMS.txt'),fbxSHA256=sha(ART/'fbx/SM_W06_Relay_ArrayRestored.fbx'))
    if (OUT/'inputs.json').exists():assert read(OUT/'inputs.json')==expected
    else:write(OUT/'inputs.json',expected)
    for name in ('Materials/MI_W04_GreyPanel','Materials/MI_W04_GreyDark','Placed/SM_W04_Relay_TornPanel'):
        rel=Path('Content/World428')/(name+'.uasset');src,dst=LAB/rel,HOST/rel
        if dst.exists():assert sha(src)==sha(dst)
        else:dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
    args=[str(guard.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(HOST/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('assets.py')),*guard.FLAGS]
    for phase in ('create','reload'):
        if (OUT/(phase+'.json')).exists():
            r=read(OUT/(phase+'.json'));assert r['passed'] and all(sha(HOST/n)==h for n,h in r['assets'].items());continue
        log=OUT/(phase+'.log')
        if log.exists():log.rename(OUT/(phase+'-failed-'+str(log.stat().st_mtime_ns)+'.log'))
        with reserve('texture',timeout=60):
            code=guard.hidden(args,HOST,dict(os.environ,WF435_ASSET_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1'),phase,OUT)
        assert code==0 and read(OUT/(phase+'.json'))['passed']
    assert read(OUT/'create.json')['assets']==read(OUT/'reload.json')['assets']
    print('Restored array imported and reopened privately; no installation.',flush=True)
if __name__=='__main__':main()
