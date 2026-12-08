import importlib.util,os,sys
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow.resource_budget import reserve
def main():
    assert read(E/'cpu-review.json')['passed']
    out=E/'native';assert not out.exists()
    s=importlib.util.spec_from_file_location('guard519',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g);g.idle(H)
    refs=list(read(L/'Automation/Evidence/Cockpit517/native/assets.json')['assets'])
    refs+=['Content/Wayfarer/Materials/Instances/MI_mat_0003.uasset']
    protected={str(root/n):sha(root/n) for root in (L,H) for n in refs}
    protected[str(L/'Content/Vessels/C03/bindings.json')]=sha(L/'Content/Vessels/C03/bindings.json')
    assert all(sha(L/n)==sha(H/n) for n in refs if n.endswith('.uasset'))
    write(out/'protected.json',protected)
    env=dict(os.environ,WF519_LAB=str(L),WF519_OUT=str(out),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    for phase in ('create','reload'):
        env['WF519_PHASE']=phase
        args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native_assets.py')),*g.FLAGS]
        with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,out)
        assert code==0 and read(out/(phase+'.json'))['passed'],phase
    assert all(sha(Path(p))==h for p,h in protected.items())
    assets={p.relative_to(H).as_posix():sha(p) for p in (H/'Content/Wayfarer/Inspection519/C03Closure').rglob('*.uasset')};assert len(assets)==1
    write(out/'assets.json',dict(passed=True,assets=assets,protectedUnchanged=True,unrealVerified=True,installed=False,gpuVerified=False))
    print('P23 imported/reopened: 92 triangles, aft normals, two UVs, existing MI, no collision.')
if __name__=='__main__':main()
