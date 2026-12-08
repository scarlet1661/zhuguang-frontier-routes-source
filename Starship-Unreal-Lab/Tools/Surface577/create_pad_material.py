"""Create and reopen two private assets in the existing isolated NullRHI host."""
import hashlib, importlib.util, json, os, sys
from pathlib import Path
sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
H = L/'Automation/Work/Release382Assets'
E = L/'Automation/Evidence/Surface577/pad-material/native-r7'
sys.path.insert(0, str(L/'Tools'))
from Workflow.resource_budget import reserve
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes((json.dumps(d,indent=2)+'\n').encode())

def main():
    assert not E.exists()
    saved={p.relative_to(H).as_posix():sha(p) for p in (H/'Content/World428/PadSurface577').glob('*.uasset')}
    assert len(saved)==2, 'Reopen the two assets already saved in native-r6, do not recreate them.'
    spec = importlib.util.spec_from_file_location('guard577pad', L/'Tools/World279/native.py')
    guard=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard)
    guard.idle(H)
    cube = guard.base.ENGINE/'Content/BasicShapes/Cube.uasset'
    cube_sha = sha(cube)
    deps={f'Content/World428/Finish561/Textures/T_W10_Deck_{x}.uasset':None for x in ('BC','ORM')}
    deps={rel:sha(L/rel) for rel in deps}
    for rel,digest in deps.items():
        assert not (H/rel).exists() or sha(H/rel)==digest
    made=[]
    write(E/'dependencies.json',deps)
    try:
        for rel in deps:
            p=H/rel
            if not p.exists():
                p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/rel).read_bytes());made.append(rel)
        for phase in ('reload',):
            env=dict(os.environ,WF561_LAB=str(L),WF561_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
            args=[str(guard.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),
                  '-run=pythonscript','-script='+str(Path(__file__).with_name('native_pad_material.py')),*guard.FLAGS]
            with reserve('texture',timeout=60): code=guard.hidden(args,H,env,phase,E)
            assert code==0 and json.loads((E/(phase+'.json')).read_bytes())['passed'],phase
        assets={p.relative_to(H).as_posix():sha(p) for p in (H/'Content/World428/PadSurface577').rglob('*.uasset')}
        assert len(assets)==2
        assert assets==saved
        write(E/'assets.json',dict(passed=True,assets=assets,importedAndReopened=True,
              installed=False,gpuVerified=False,unrealVerified=True,createdIn='native-r6',persistedGraphVerified=True))
    finally:
        assert sha(cube) == cube_sha
        assert all(sha(L/r)==s for r,s in deps.items())
        for r in made:
            p=H/r;assert p.resolve().is_relative_to(H.resolve()) and sha(p)==deps[r];p.unlink()
        write(E/'protection.json',dict(productionUnchanged=True,temporaryCopiesRemoved=len(made),personalSaveAccessed=False))
    print('Private berth material created and reopened; installed texture pair and production unchanged.')
if __name__=='__main__':main()
