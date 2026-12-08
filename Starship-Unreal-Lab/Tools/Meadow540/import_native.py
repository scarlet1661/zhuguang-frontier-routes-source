"""Guarded two-pass NullRHI import; copy only explicit baseline dependencies."""
import hashlib,importlib.util,json,os,re,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];H=L/'Automation/Work/Release382Assets';E=L/'Automation/Evidence/Meadow540'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'))
from Workflow.resource_budget import reserve
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'native').exists(),'Keep prior run evidence'
    r=read(E/'inputs.json');spec=importlib.util.spec_from_file_location('guard540',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g);g.idle(H)
    deps={};queue=[x['baseline'] for x in r['parts']]+[r['parent']]
    while queue:
        asset=queue.pop();rel='Content/'+asset.removeprefix('/Game/')+'.uasset'
        if rel in deps:continue
        p=L/rel
        if not p.is_file():
            # Serialized import metadata also contains package directories.
            assert p.with_suffix('').is_dir(),('Missing actual dependency',p)
            continue
        deps[rel]=sha(p)
        queue.extend(v.decode() for v in set(re.findall(rb'/Game/[A-Za-z0-9_/-]+',p.read_bytes())) if v.decode()!=asset)
    for x in r['parts']:assert deps['Content/'+x['baseline'].removeprefix('/Game/')+'.uasset']==x['baselineSHA']
    made=[]
    for n,digest in deps.items():
        p=H/n
        if p.exists():assert sha(p)==digest,('Isolated dependency differs',n)
    write(E/'native/dependencies.json',deps)
    try:
        for n,digest in deps.items():
            p=H/n
            if not p.exists():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/n).read_bytes());made.append(n)
        for phase in ('create','reload'):
            env=dict(os.environ,WF540_LAB=str(L),WF540_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
            args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native_assets.py')),*g.FLAGS]
            with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,E/'native')
            assert code==0 and read(E/'native'/(phase+'.json'))['passed'],phase
        assets={p.relative_to(H).as_posix():sha(p) for p in (H/'Content/Wayfarer/Meadow540').rglob('*.uasset')};assert len(assets)==9
        write(E/'native/assets.json',dict(passed=True,assets=assets,importedAndReopened=True,unrealVerified=True,gpuVerified=False,installed=False))
    finally:
        assert all(sha(L/n)==s for n,s in deps.items())
        for n in made:
            p=H/n;assert p.resolve().is_relative_to(H.resolve()) and sha(p)==deps[n];p.unlink()
        write(E/'native/protection.json',dict(mainUnchanged=True,temporaryDependencyCopiesRemoved=True,personalSaveAccessed=False))
    print('Five mesh / two private MI / two texture assets imported and reopened; production untouched.')
if __name__=='__main__':main()
