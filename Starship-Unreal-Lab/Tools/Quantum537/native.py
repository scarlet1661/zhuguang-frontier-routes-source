import hashlib,importlib.util,json,os,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];H=L/'Automation/Work/Release382Assets';E=L/'Automation/Evidence/Quantum537'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'))
from Workflow.resource_budget import reserve
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'native/sources.json').exists(),'Do not rerun an unchanged native operation'
    spec=importlib.util.spec_from_file_location('guard537',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g);g.idle(H)
    mats=['Content/Flight237/Materials/M_FX_'+n+'.uasset' for n in ('Ring','Motes','Sheath','Streak','Exit','Interrupt')]
    tex=['Content/Flight237/Textures/T_FX_'+n+'.uasset' for n in ('Ring','Mote','SheathFlow','Streak','ExitBurst','InterruptBurst')]
    sources=[]
    for n in mats+tex:
        a,b=L/n,H/n;assert a.is_file() and not b.exists(),n
        sources.append(dict(path=n,sha256=sha(a)))
    write(E/'native/sources.json',sources);made={}
    try:
        for r in sources:
            p=H/r['path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/r['path']).read_bytes());made[r['path']]=r['sha256']
        for phase in ('create','reopen'):
            env=dict(os.environ,WF537_EVIDENCE=str(E),WF537_HOST=str(H),WF537_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
            args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native_material.py')),*g.FLAGS]
            with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,E/'native')
            for n in mats:made[n]=sha(H/n)
            assert code==0 and json.loads((E/f'native/{phase}.json').read_bytes())['passed']
        for n in mats:
            b=E/'candidate'/n;b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes((H/n).read_bytes())
        write(E/'native/assets.json',dict(passed=True,importedAndReopened=True,assets={n:sha(E/'candidate'/n) for n in mats}))
    finally:
        for r in sources:
            n=r['path'];assert sha(L/n)==r['sha256']
            p=H/n
            if p.exists():assert p.resolve().is_relative_to(H.resolve()) and sha(p)==made[n];p.unlink()
        write(E/'native/restored.json',dict(mainAssetsUnchanged=True,temporaryCopiesRemoved=True,personalSaveAccessed=False))
    print('Six materials patched and reopened in isolation; production untouched.')
if __name__=='__main__':main()
