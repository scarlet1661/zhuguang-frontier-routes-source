import hashlib,importlib.util,json,os,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];H=L/'Automation/Work/Release382Assets';E=L/'Automation/Evidence/Route553'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Workflow.resource_budget import reserve
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
if __name__=='__main__':
    spec=importlib.util.spec_from_file_location('guard553',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g);g.idle(H)
    name='Content/Wayfarer/Route552/M_InstrumentPixelAnimation.uasset';original=read(L/'Automation/Evidence/Route552/native/assets.json')['assets'][name]
    resume=sys.argv[1:]==['resume'];assert sha(L/name)==original;back=E/'before'/name;dest=H/name
    if resume:assert sha(back)==original and sha(dest)==original
    else:
        assert not dest.exists() and not back.exists();back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes((L/name).read_bytes())
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((L/name).read_bytes())
    for phase in ('create','reload'):
        env=dict(os.environ,WF553_LAB=str(L),WF553_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
        args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native_widget.py')),*g.FLAGS]
        label=phase+'-pin-name' if resume else phase
        with reserve('texture',timeout=60):code=g.hidden(args,H,env,label,E/'native')
        assert code==0 and read(E/f'native/{phase}.json')['passed']
    assets={name:sha(dest)};write(E/'native/assets.json',dict(passed=True,importedAndReopened=True,assets=assets,rollbackSHA=original))
    assert sha(L/name)==original;(L/name).write_bytes(dest.read_bytes());assert sha(L/name)==assets[name]
    assert dest.resolve().is_relative_to(H.resolve());dest.unlink();print('Instrument temporal output created and reopened, depth test preserved.')
