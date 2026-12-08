"""Isolated NullRHI wall import/reopen; production and frozen packages stay read-only."""
import hashlib,importlib.util,json,os,re,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];H=L/'Automation/Work/Release382Assets';E=L/'Automation/Evidence/Hangar556'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'))
from Workflow.resource_budget import reserve
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    floor='--floor' in sys.argv
    out=E/('native-floor' if floor else 'native-wall-r2');assert not out.exists(),'Preserve prior attempt'
    r=read(E/('floor-review.json' if floor else 'wall-review.json'));assert r['passed']
    assert sha(Path(r['package'])/'SHA256SUMS.txt')==r['packageSHA256']
    spec=importlib.util.spec_from_file_location('guard556',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g);g.idle(H)
    partial=read(E/('native-wall-r2/assets.json' if floor else 'native-wall/partial-assets.json'))['assets']
    actual={p.relative_to(H).as_posix():sha(p) for p in (H/'Content/Wayfarer/Hangar556').rglob('*.uasset')}
    assert actual==partial,'Only exact assets from the interrupted import may be reused'
    deps={};queue=[r['parent']]
    while queue:
        asset=queue.pop();rel='Content/'+asset.removeprefix('/Game/')+'.uasset'
        if rel in deps:continue
        p=L/rel
        if not p.is_file():assert p.with_suffix('').is_dir(),('Missing dependency',p);continue
        deps[rel]=sha(p)
        queue.extend(v.decode() for v in set(re.findall(rb'/Game/[A-Za-z0-9_/-]+',p.read_bytes())) if v.decode()!=asset)
    for n,digest in deps.items():
        if (H/n).exists():assert sha(H/n)==digest,('Host dependency differs',n)
    originals={x['baseline']:sha(L/('Content/'+x['baseline'].removeprefix('/Game/')+'.uasset')) for x in r['parts']}
    write(out/'dependencies.json',deps);made=[]
    try:
        for n,digest in deps.items():
            p=H/n
            if not p.exists():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/n).read_bytes());made.append(n)
        for phase in ('create','reload'):
            env=dict(os.environ,WF556_LAB=str(L),WF556_PHASE=phase,WF556_FLOOR='1' if floor else '0',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
            args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native_wall.py')),*g.FLAGS]
            with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,out)
            assert code==0 and read(out/(phase+'.json'))['passed'],phase
        assets={p.relative_to(H).as_posix():sha(p) for p in (H/'Content/Wayfarer/Hangar556').rglob('*.uasset')};assert len(assets)==(27 if floor else 22)
        if floor:assert all(assets[n]==h for n,h in partial.items()),'Wall assets changed'
        write(out/'assets.json',dict(passed=True,assets=assets,packageSHA256=r['packageSHA256'],importedAndReopened=True,unrealVerified=True,gpuVerified=False,installed=False))
    finally:
        assert all(sha(L/n)==s for n,s in deps.items())
        assert all(sha(L/('Content/'+a.removeprefix('/Game/')+'.uasset'))==s for a,s in originals.items())
        for n in made:
            p=H/n;assert p.resolve().is_relative_to(H.resolve()) and sha(p)==deps[n];p.unlink()
        write(out/'protection.json',dict(productionUnchanged=True,temporaryCopiesRemoved=len(made),personalSaveAccessed=False))
    print('Reviewed candidate assets imported and reopened; production unchanged.')
if __name__=='__main__':main()
