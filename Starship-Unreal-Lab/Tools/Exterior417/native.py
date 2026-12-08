"""Guarded NullRHI import/reopen, immutable frozen inputs and new isolated host only."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
sys.dont_write_bytecode=True
import material_adapter as a
LAB,HOST=a.LAB,a.HOST
OUT=LAB/'Automation/Evidence/Exterior417'
read,sha=a.r.read,a.sha

def preflight(digest):
    return a.validate_spec(a.specification(),digest)

def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2),'utf-8')

def run():
    a.validate_spec(a.specification(),a.DIGEST)
    target=OUT/'native'/a.DIGEST
    resume='--resume-textures' in sys.argv
    if resume:
        recovery=read(target/'texture-recovery.json')
        a.require(sha(target/'create.log')==recovery['failedLogSha256'],'Failure evidence changed')
        actual={p.relative_to(HOST).as_posix():sha(p) for p in (HOST/'Content/Exterior417').rglob('*.uasset')}
        a.require(actual==recovery['files'] and len(actual)==2 and all('/Textures/' in n for n in actual),'Recovery must contain exactly two verified textures')
        a.require(not (target/'create.json').exists() and not (target/'create-r2.log').exists(),'Recovery already attempted')
    else:
        a.require(not HOST.exists() and not target.exists(),'Existing attempt retained; inspect before retrying')
    loader=importlib.util.spec_from_file_location('native_guard',LAB/'Tools/World279/native.py')
    g=importlib.util.module_from_spec(loader);loader.loader.exec_module(g)
    g.idle(HOST)
    sys.path.insert(0,str(LAB/'Tools/Workflow'));import resource_budget
    deps=read(OUT/'cpu.json')['reusedNativeFiles']
    a.require(len(deps)==11,'Eleven existing material dependencies expected')
    for name,digest in deps.items():
        a.require(a.sha(LAB/name)==digest,'Installed material dependency changed')
    if not resume:HOST.mkdir(parents=True)
    # Reuse the tested isolated commandlet configuration; do not copy any saves.
    template=LAB/'Automation/Work/Exterior411Assets'
    if not resume:
        shutil.copyfile(template/'HostProject.uproject',HOST/'HostProject.uproject')
        shutil.copytree(template/'Config',HOST/'Config')
        for name in deps:
            dest=HOST/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(LAB/name,dest)
    identity=dict(task='MAIN417',candidateManifestSha256=a.DIGEST,reusedNativeFiles=deps,
        tools={n:a.sha(Path(__file__).parent/n) for n in ['native.py','assets.py','material_adapter.py']},
        testOnly=True,gpuVerified=False,installed=False)
    write(target/('recovery-input.json' if resume else 'input.json'),identity)
    env=dict(os.environ,WF406_MANIFEST_SHA=a.DIGEST,WF406_OUTPUT=str(target),WF406_PROFILE='main',
             PYTHONDONTWRITEBYTECODE='1',WAYFARER_COMMANDLET='1')
    if resume:env['WF415_RESUME_TEXTURES']='1'
    engine=Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
    for phase in ['create','reload']:
        env['WF406_PHASE']=phase
        args=[str(engine),str(HOST/'HostProject.uproject'),'-run=pythonscript',
              '-script='+str(Path(__file__).parent/'assets.py'),*g.FLAGS]
        with resource_budget.reserve('texture',timeout=60):
            code=g.hidden(args,HOST,env,'create-r2' if resume and phase=='create' else phase,target)
        a.require(code==0 and (target/(phase+'.json')).is_file(),'Native '+phase+' failed; retain evidence')
    first=a.r.read(target/'create.json');last=a.r.read(target/'reload.json')
    for key in ['meshes','textures','materialOverrides']:
        a.require(first[key]==last[key],'Reopen differs: '+key)
    a.validate_spec(a.specification(),a.DIGEST)
    for name,digest in deps.items():
        a.require(a.sha(LAB/name)==digest and a.sha(HOST/name)==digest,'Reused material modified')
    files={p.relative_to(HOST).as_posix():a.sha(p) for p in (HOST/'Content/Exterior417').rglob('*.uasset')}
    a.require(len(files)==4,'Exactly four new native assets required')
    result=dict(candidateManifestSha256=a.DIGEST,reopened=True,files=files,nativeExecuted=True,
                gpuVerified=False,installed=False,testOnly=True,nativeReceipt=str(target/'reload.json'),toolIdentity=identity['tools'])
    write(target/'native-assets.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':run()
