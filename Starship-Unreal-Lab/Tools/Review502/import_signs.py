import os,sys,shutil
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review496.import_assets import H,g
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve
E=L/'Automation/Evidence/Review502/native'
def main():
    assert read(E.parent/'cpu.json')['passed'];g.idle(H);assert not E.exists();E.mkdir(parents=True)
    p=L/'Content/Station434/Meshes/SM_W05_SignBlade.uasset';q=H/p.relative_to(L)
    if q.exists():assert sha(q)==sha(p)
    else:q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
    protected={str(p):sha(p) for f in ('Content/Industrial495','Content/Station434') for p in (H/f).rglob('*.uasset')};write(E/'protected.json',protected)
    env=dict(os.environ,WF496_LAB=str(L),WF496_OUT=str(E),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    for phase in ('create','reload'):
        env['WF496_PHASE']=phase
        args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('sign_native.py')),*g.FLAGS]
        with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,E)
        assert code==0 and read(E/(phase+'.json'))['passed'],phase
    assert all(sha(Path(p))==h for p,h in protected.items())
    new={p.relative_to(H).as_posix():sha(p) for p in (H/'Content/Industrial495').rglob('*.uasset') if str(p) not in protected}
    assert len(new)==4;write(E/'assets.json',dict(passed=True,assets=new,protectedUnchanged=True,installed=False,gpuVerified=False))
    print('Two private signs imported/reopened; originals unchanged.')
if __name__=='__main__':main()
