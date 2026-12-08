"""Reuse the guarded native host; save no production/shared asset."""
import os,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,E,read,write,sha,module
H=L/'Automation/Work/Release382Assets';O=E/'drive-material/native'
TARGET='Content/Wayfarer/Inspection577/K01DriveMaterials'

def main():
    global O
    mesh_only='--resume-meshes' in sys.argv
    resume='--resume' in sys.argv or mesh_only
    if resume:O=E/('drive-material/native-r3' if mesh_only else 'drive-material/native-r2')
    assert read(E/'drive-material/cpu.json')['passed'] and not O.exists()
    guard=module('driveCandidateGuard577',L/'Tools/World279/native.py');guard.idle(H)
    if resume:
        previous=E/('drive-material/native-r2' if mesh_only else 'drive-material/native')
        assert read(previous/'create-safety.json')['exitCode']!=0 and not (previous/'create.json').exists()
        expected_error="has no attribute 'imported_material_slot_name'" if mesh_only else 'assert edit.set_material_instance_texture_parameter_value'
        assert expected_error in (previous/'create.log').read_text('utf8')
        saved={p.relative_to(H).as_posix():sha(p) for p in (H/TARGET).rglob('*.uasset')}
        expected={TARGET+'/Textures/T_K01Drive_'+n+'.uasset' for n in ('BC','ORM')}
        if mesh_only:expected|={TARGET+'/Materials/MI_K01Drive'+n+'.uasset' for n in ('Coat','Trim','Heat')}
        assert set(saved)==expected
    else:assert not (H/TARGET).exists()
    queue=['/Game/Exterior408/Materials/M_K01_Surface']+['/Game/Wayfarer/Meshes/batch_013_'+p for p in ('part_02511','part_02512')]
    deps={}
    while queue:
        asset=queue.pop();rel='Content/'+asset.removeprefix('/Game/')+'.uasset'
        if rel in deps:continue
        p=L/rel
        if not p.is_file():assert p.with_suffix('').is_dir(),rel;continue
        deps[rel]=sha(p);queue.extend(x.decode() for x in set(re.findall(rb'/Game/[A-Za-z0-9_/-]+',p.read_bytes())) if x.decode()!=asset)
    for rel,h in deps.items():
        if (H/rel).exists():assert sha(H/rel)==h,rel
    O.mkdir(parents=True);write(O/'dependencies.json',deps);made=[]
    if resume:write(O/'recovery.json',dict(unchangedExistingAssets=saved,oldFailure=str(previous/'create.log'),cause='Use get_editor_property for imported slot names.' if mesh_only else 'UE setters always return false; validate actual readback.',authorOrDesignChanged=False))
    try:
        for rel in deps:
            p=H/rel
            if not p.exists():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/rel).read_bytes());made.append(rel)
        sys.path.insert(0,str(L/'Tools/Workflow'));from resource_budget import reserve
        for phase in ('create','reload'):
            env=dict(os.environ,WF577_LAB=str(L),WF577_OUTPUT=str(O),WF577_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
            args=[str(guard.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native_drive_candidate.py')),*guard.FLAGS]
            with reserve('texture',timeout=60):code=guard.hidden(args,H,env,phase,O)
            assert code==0 and read(O/(phase+'.json'))['passed'],phase
        assets={p.relative_to(H).as_posix():sha(p) for p in (H/TARGET).rglob('*.uasset')};assert len(assets)==7
        write(O/'assets.json',dict(passed=True,assets=assets,importedAndReopened=True,unrealVerified=True,gpuVerified=False,installed=False))
    finally:
        assert all(sha(L/rel)==h for rel,h in deps.items())
        for rel in made:
            p=H/rel;assert p.resolve().is_relative_to(H.resolve()) and sha(p)==deps[rel];p.unlink()
        write(O/'protection.json',dict(productionUnchanged=True,temporaryCopiesRemoved=len(made),personalSaveAccessed=False))
    print('Two meshes, two textures and three private material instances imported/reopened.')

if __name__=='__main__':main()
