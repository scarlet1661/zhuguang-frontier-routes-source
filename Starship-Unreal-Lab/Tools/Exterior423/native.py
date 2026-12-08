"""Guarded single-mesh NullRHI import and fresh-process reopen; no GPU or release."""
import os
from pathlib import Path
import shutil
import sys
sys.dont_write_bytecode=True
import common as c


def main():
    deps=c.preflight();g=c.guard();g.idle(c.HOST)
    c.require(not c.HOST.exists() and not (c.ROOT/'native').exists(), 'Prior attempt retained; inspect before retry')
    c.HOST.mkdir(parents=True)
    shutil.copyfile(c.OLD_HOST/'HostProject.uproject',c.HOST/'HostProject.uproject')
    shutil.copytree(c.OLD_HOST/'Config',c.HOST/'Config')
    for name,(source,h) in deps.items():
        target=c.HOST/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    c.write(c.ROOT/'native/input.json',dict(task='MAIN423',candidateManifestSha256=c.SHA,
        dependencies={n:h for n,(_,h) in deps.items()},cpuReceiptSha256=c.sha(c.CPU),
        scripts={n:c.sha(Path(__file__).parent/n) for n in ('common.py','assets.py','native.py','material.py')},testOnly=True))
    sys.path.insert(0,str(c.LAB/'Tools/Workflow'));import resource_budget
    engine=Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
    for phase in ('create','reload'):
        env=dict(os.environ,WF423_PHASE=phase,PYTHONDONTWRITEBYTECODE='1',WAYFARER_COMMANDLET='1')
        args=[str(engine),str(c.HOST/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('assets.py')),*g.FLAGS]
        with resource_budget.reserve('texture',timeout=60):
            code=g.hidden(args,c.HOST,env,phase,c.ROOT/'native')
        c.require(code==0 and (c.ROOT/'native'/(phase+'.json')).exists(), 'Native '+phase+' failed; evidence retained')
    first,last=(c.read(c.ROOT/'native'/(p+'.json')) for p in ('create','reload'))
    c.require({k:v for k,v in first.items() if k!='phase'}=={k:v for k,v in last.items() if k!='phase'}, 'Fresh reopen changed asset')
    for name,(source,h) in deps.items():
        c.require(c.sha(source)==h and c.sha(c.HOST/name)==h, 'Reused dependency modified')
    files={p.relative_to(c.HOST).as_posix():c.sha(p) for p in (c.HOST/'Content/Exterior423').rglob('*.uasset')}
    c.require(set(files)=={'Content/Exterior423/Meshes/batch_013_part_02484.uasset','Content/Exterior423/Materials/MI_K01TopAftR2.uasset','Content/Exterior423/Textures/T_K01TopAftR2_BC.uasset','Content/Exterior423/Textures/T_K01TopAftR2_ORM.uasset'}, 'Unexpected new assets')
    result=dict(task='MAIN423',candidateManifestSha256=c.SHA,reopened=True,nativeExecuted=True,
        files=files,reusedFiles={n:h for n,(_,h) in deps.items()},testOnly=True,gpuVerified=False,installed=False)
    c.write(c.ROOT/'native/native-assets.json',result)
    print('Single T2 mesh imported and reopened; existing dependencies unchanged.')


if __name__=='__main__':main()
