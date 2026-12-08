"""Fixed isolated asset host, CPU-only guarded native validation; no real saves."""
import os,sys,importlib.util,shutil
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Review496/native-r3';H=L/'Automation/Work/Release382Assets'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve
spec=importlib.util.spec_from_file_location('guard496',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
def main():
    g.idle(H);assert read(E.parent/'cpu-deliveries.json')['passed'];assert not E.exists();E.mkdir(parents=True)
    A=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-06-industrial-port-v1'
    binding=read(A/'candidate-exterior-p0/data/bindings.json')
    previous=E.parent/'native-r2'
    assert read(previous/'create-safety.json')['exitCode']!=0 and not (previous/'create.json').exists()
    assert all(sha(Path(p))==s for p,s in read(previous/'protected.json').items())
    partial=sorted((H/'Content/Industrial495').rglob('*.uasset'))
    props=read(A/'props-p0/data/props.json')['props']
    assert {p.stem for p in partial}==set(binding['textures'])|set(binding['instances'])|set(binding['meshes'])|set(props)
    adopted={str(p):sha(p) for p in partial};write(E/'adopted-assets.json',adopted)
    deps=[L/('Content/'+x['replacesInIndustrialPortOnly'].removeprefix('/Game/')+'.uasset') for x in binding['meshes'].values()]
    for folder in ('Content/World428/Materials','Content/Station434/Materials'):deps.extend((L/folder).rglob('*.uasset'))
    copied=[]
    for p in deps:
        dst=H/p.relative_to(L)
        if dst.exists():assert sha(dst)==sha(p),str(dst)
        else:dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dst);copied.append(str(dst))
    protected={str(p):sha(p) for folder in ('Content/World428','Content/Station434','Content/Wayfarer/Materials','Content/Wayfarer/Inspection471') for p in (H/folder).rglob('*.uasset')}
    write(E/'protected.json',protected);write(E/'dependency-copies.json',copied)
    env=dict(os.environ,WF496_LAB=str(L),WF496_OUT=str(E),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    for phase in ('create','reload'):
        env['WF496_PHASE']=phase
        args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(T/'assets.py'),*g.FLAGS]
        with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,E)
        assert code==0 and read(E/(phase+'.json'))['passed'],phase
    assert all(sha(Path(p))==s for p,s in protected.items())
    assert all(sha(Path(p))==s for p,s in adopted.items())
    assets={str(p.relative_to(H)):sha(p) for p in (H/'Content/Industrial495').rglob('*.uasset')}
    core=H/'Content/Wayfarer/Runtime/Manufacturing/SM_JumpCore.uasset';assets[str(core.relative_to(H))]=sha(core)
    write(E/'assets.json',dict(passed=True,assets=assets,protectedUnchanged=True,installed=False,gpuVerified=False))
    print('Native import/reopen complete:',len(assets),'assets; frozen/production assets unchanged.')
if __name__=='__main__':main()
