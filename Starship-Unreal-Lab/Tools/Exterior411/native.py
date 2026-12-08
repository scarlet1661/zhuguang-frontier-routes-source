"""Import only the repaired shoulder into a small copied, private asset host."""
import os
from pathlib import Path
import shutil
import sys
import delta as d
LAB,HOST,OUT=d.LAB,d.HOST,d.OUT
sha,read,write=d.sha,d.read,d.write

def preflight(digest):
    report=read(OUT/'cpu.json')
    d.require(report['passed'] and report['candidateManifestSha256']==digest,'Reviewed CPU delta required')
    d.require(sha(d.PACKAGE/'SHA256SUMS.txt')==digest,'Package identity changed')
    expected=read(OUT/'package-files.json')
    d.require(all(sha(d.PACKAGE/p)==h for p,h in expected.items()),'Frozen input changed')
    return report

def run(digest):
    report=preflight(digest);base=d.baseline()
    guard=d.load('guard411',LAB/'Tools/World279/native.py');guard.idle(HOST)
    d.require(not HOST.exists(),'Existing host retained; do not overwrite')
    original=d.load('native409deps',LAB/'Tools/Exterior409/native.py')
    dependencies=original.source_dependencies()
    HOST.mkdir(parents=True)
    for n in ['HostProject.uproject','Config/DefaultEngine.ini','Config/DefaultGame.ini']:
        p=HOST/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(d.OLDHOST/n,p)
    for n,h in {**dependencies,**base['files']}.items():
        src=LAB/n if n in dependencies else d.OLDHOST/n
        dst=HOST/n
        d.require(dst.resolve().is_relative_to(HOST.resolve()) and not dst.exists() and sha(src)==h,'Unsafe/changed asset copy')
        dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
    target=OUT/'native'/digest
    write(target/'input.json',dict(**report,sourceDependencies=dependencies))
    sys.path.insert(0,str(LAB/'Tools/Workflow'));import resource_budget
    engine=Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
    for phase in ['create','reload']:
        env=dict(os.environ,WF406_PHASE=phase,WF406_MANIFEST_SHA=digest,WF406_OUTPUT=str(target),
                 PYTHONDONTWRITEBYTECODE='1',WAYFARER_COMMANDLET='1')
        args=[str(engine),str(HOST/'HostProject.uproject'),'-run=pythonscript','-script='+str(d.HERE/'assets.py'),*guard.FLAGS]
        with resource_budget.reserve('texture',timeout=60):code=guard.hidden(args,HOST,env,phase,target)
        d.require(code==0 and read(target/(phase+'.json'))['passed'],'Native '+phase+' failed')
    a,b=read(target/'create.json'),read(target/'reload.json')
    d.require(a['meshes']==b['meshes'] and a['textures']==b['textures'],'Reopened resources differ')
    files={p:sha(HOST/p) for p in base['files']}
    d.require(all(files[p]==h for p,h in report['reusedNativeFiles'].items()),'Unchanged private resource rewritten')
    d.require(all(sha(HOST/p)==h and sha(LAB/p)==h for p,h in dependencies.items()),'Source material changed')
    d.require(files[d.MESH]!=base['files'][d.MESH],'Repaired native mesh not changed')
    result=dict(candidateManifestSha256=digest,reopened=True,files=files,nativeExecuted=True,
                gpuVerified=False,installed=False,testOnly=True,nativeReceipt=str(target/'reload.json'),
                changedAssets=[d.MESH],reusedFrom=str(d.OLDOUT/'native'/d.OLD/'native-assets.json'))
    write(target/'native-assets.json',result);return result
