import importlib.util,os,sys
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow.resource_budget import reserve
def main():
    assert read(E/'cpu-review.json')['passed']
    out=E/'native';assert not out.exists()
    s=importlib.util.spec_from_file_location('guard517',L/'Tools/World279/native.py')
    g=importlib.util.module_from_spec(s);s.loader.exec_module(g);g.idle(H)
    refs=['Content/Wayfarer/Inspection511/C03Cockpit/Meshes/SM_C03_Interior.uasset']
    refs += [p.relative_to(L).as_posix() for p in (L/'Content/Wayfarer/Inspection472/C03Interior').rglob('*.uasset')]
    refs += ['Content/Wayfarer/Materials/Instances/MI_mat_0003.uasset']
    protected={str(root/n):sha(root/n) for root in (L,H) for n in refs}
    assert all(sha(L/n)==sha(H/n) for n in refs)
    write(out/'protected.json',protected)
    env=dict(os.environ,WF517_LAB=str(L),WF517_OUT=str(out),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    for phase in ('create','reload'):
        env['WF517_PHASE']=phase
        args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native_assets.py')),*g.FLAGS]
        with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,out)
        assert code==0 and read(out/(phase+'.json'))['passed'],phase
    assert all(sha(Path(p))==h for p,h in protected.items())
    assets={p.relative_to(H).as_posix():sha(p) for p in (H/'Content/Wayfarer/Inspection517/C03Cockpit').rglob('*.uasset')}
    assert len(assets)==4
    write(out/'assets.json',dict(passed=True,assets=assets,protectedUnchanged=True,unrealVerified=True,installed=False,gpuVerified=False))
    print('P22 imported and reopened; old geometry/normals, screens and source materials preserved.')
if __name__=='__main__':main()
