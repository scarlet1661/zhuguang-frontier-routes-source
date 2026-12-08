"""Normal-token hidden NullRHI import/reopen of the isolated large-panel copy."""
import os,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,E,read,write,sha,ref,module
H=L/'Automation/Work/Release382Assets';O=E/'large-panels/native-r2'
TARGET='Content/Wayfarer/Inspection577/K01LargePanels'

def main():
    assert not O.exists() and not any((H/TARGET).rglob('*.uasset'))
    assert read(E/'large-panels/cpu-corrected.json')['passed']
    guard=module('largePanelsGuard577',L/'Tools/World279/native.py');guard.idle(H)
    queue=['/Game/Exterior417/Meshes/batch_013_part_02484'];deps={}
    while queue:
        asset=queue.pop();rel='Content/'+asset.removeprefix('/Game/')+'.uasset'
        if rel in deps:continue
        p=L/rel
        if not p.is_file():
            assert p.with_suffix('').is_dir(),rel
            continue
        deps[rel]=sha(p)
        queue.extend(x.decode() for x in set(re.findall(rb'/Game/[A-Za-z0-9_/-]+',p.read_bytes())) if x.decode()!=asset)
    for rel,h in deps.items():
        if (H/rel).exists():assert sha(H/rel)==h,('Different host dependency',rel)
    O.mkdir(parents=True);write(O/'dependencies.json',deps);made=[]
    try:
        for rel in deps:
            p=H/rel
            if not p.exists():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/rel).read_bytes());made.append(rel)
        sys.path.insert(0,str(L/'Tools/Workflow'));from resource_budget import reserve
        for phase in ('create','reload'):
            env=dict(os.environ,WF577_LAB=str(L),WF577_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
            args=[str(guard.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript',
                '-script='+str(Path(__file__).with_name('native_large_panels.py')),*guard.FLAGS]
            with reserve('texture',timeout=60):code=guard.hidden(args,H,env,phase,O)
            assert code==0 and read(O/(phase+'.json'))['passed'],phase
        files={p.relative_to(H).as_posix():sha(p) for p in (H/TARGET).rglob('*.uasset')}
        assert len(files)==1
        write(O/'assets.json',dict(passed=True,assets=files,importedAndReopened=True,unrealVerified=True,gpuVerified=False,installed=False))
    finally:
        assert all(sha(L/rel)==h for rel,h in deps.items())
        for rel in made:
            p=H/rel;assert p.resolve().is_relative_to(H.resolve()) and sha(p)==deps[rel];p.unlink()
        write(O/'protection.json',dict(productionUnchanged=True,temporaryCopiesRemoved=len(made),personalSaveAccessed=False))
    print('One corrected hull mesh imported and reopened; production assets unchanged.')

if __name__=='__main__':main()
