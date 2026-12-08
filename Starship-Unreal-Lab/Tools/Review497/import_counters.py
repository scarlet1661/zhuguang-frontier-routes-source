"""Fixed NullRHI asset host. No normal-client inputs or author packages changed."""
import os,sys,shutil
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review496.import_assets import H,g
from Review496.receive import read,write,sha
from Workflow.resource_budget import reserve
E=L/'Automation/Evidence/Review497/native-r1'
def main():
    assert read(E.parent/'cpu.json')['passed'];g.idle(H)
    assert not E.exists();E.mkdir(parents=True)
    for name in ('SM_W05_Counter','SM_W05_CounterBackboard'):
        p=L/'Content/Station434/Meshes'/f'{name}.uasset';q=H/p.relative_to(L)
        if q.exists():assert sha(q)==sha(p)
        else:q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
    protected={str(p):sha(p) for f in ('Content/Industrial495','Content/Station434') for p in (H/f).rglob('*.uasset')}
    write(E/'protected.json',protected)
    env=dict(os.environ,WF496_LAB=str(L),WF496_OUT=str(E),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    for phase in ('create','reload'):
        env['WF496_PHASE']=phase
        args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('counter_native.py')),*g.FLAGS]
        with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,E)
        assert code==0 and read(E/(phase+'.json'))['passed'],phase
    assert all(sha(Path(p))==s for p,s in protected.items())
    meshes=[H/'Content/Industrial495/Interior'/f'{n}.uasset' for n in ('SM_W06I_Counter','SM_W06I_CounterBackboard')]
    write(E/'assets.json',dict(passed=True,assets={str(p.relative_to(H)):sha(p) for p in meshes},protectedUnchanged=True,installed=False,gpuVerified=False))
    print('Two private counters imported/reopened; installed north assets and collision unchanged.')
if __name__=='__main__':main()
