"""Bounded, hidden isolated import; never writes production or author files."""
import hashlib,importlib.util,json,os,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=L/'Automation/Work/Release382Assets';E=L/'Automation/Evidence/Foundation574'
sys.path.insert(0,str(L/'Tools'))
from Workflow.resource_budget import reserve
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    run='native-query'
    out=E/run;assert not out.exists(),'Preserve previous attempt'
    r=read(E/'main-review.json');assert r['passed'] and all(sha(Path(p['package'])/'SHA256SUMS.txt')==p['SHA256SUMS'] for p in r['packages'])
    spec=importlib.util.spec_from_file_location('guard561',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    g.idle(H)
    partial={}
    actual={p.relative_to(H).as_posix():sha(p) for p in (H/'Content/World428/Foundation574').rglob('*.uasset')}
    assert actual==read(E/'native-main/assets.json')['assets'], 'Only update our known isolated import collision mode'
    deps={};queue=list({mi['parent'] for mi in r['materialInstances'].values()})+r.get('sharedDependencies',[])
    while queue:
        asset=queue.pop();rel='Content/'+asset.removeprefix('/Game/')+'.uasset'
        if rel in deps:continue
        p=L/rel
        if not p.is_file():assert p.with_suffix('').is_dir(),('Missing dependency',p);continue
        deps[rel]=sha(p);queue.extend(x.decode() for x in set(re.findall(rb'/Game/[A-Za-z0-9_/-]+',p.read_bytes())) if x.decode()!=asset)
    for n,h in deps.items():
        if (H/n).exists():assert sha(H/n)==h,('Host dependency differs',n)
    originals={x['baseline']:sha(L/('Content/'+x['baseline'].removeprefix('/Game/')+'.uasset')) for x in r['parts']}
    write(out/'dependencies.json',deps);made=[]
    try:
        for n,h in deps.items():
            p=H/n
            if not p.exists():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/n).read_bytes());made.append(n)
        for phase in ('create','reload'):
            env=dict(os.environ,WF561_LAB=str(L),WF561_PHASE=phase,WF561_RUN=run,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
            args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native_main.py')),*g.FLAGS]
            with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,out)
            assert code==0 and read(out/(phase+'.json'))['passed'],phase
        assets={p.relative_to(H).as_posix():sha(p) for p in (H/'Content/World428/Foundation574').rglob('*.uasset')};assert len(assets)==1
        assert all(assets[n]==h for n,h in partial.items())
        write(out/'assets.json',dict(passed=True,assets=assets,packages=r['packages'],importedAndReopened=True,unrealVerified=True,gpuVerified=False,installed=False))
    finally:
        assert all(sha(L/n)==h for n,h in deps.items())
        assert all(sha(L/('Content/'+a.removeprefix('/Game/')+'.uasset'))==h for a,h in originals.items())
        for n in made:
            p=H/n;assert p.resolve().is_relative_to(H.resolve()) and sha(p)==deps[n];p.unlink()
        write(out/'protection.json',dict(productionUnchanged=True,temporaryCopiesRemoved=len(made),personalSaveAccessed=False))
    print('Mining main candidate imported and reopened; production unchanged.')
if __name__=='__main__':main()
