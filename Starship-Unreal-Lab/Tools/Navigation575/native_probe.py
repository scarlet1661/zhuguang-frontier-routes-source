"""Isolated navigation controller check; no production or personal save changes."""
import ctypes,datetime,hashlib,json,os,shutil,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Navigation575'
sys.path[:0]=[str(L/'Tools/UI298'),str(L/'Tools'),str(L/'Tools/World279')]
import release
import native as guard
from Workflow.resource_budget import check_ubt_trace_access
from Workflow import plan
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_bytes())
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())

def main():
    ctypes.windll.kernel32.SetErrorMode(0x8003);check_ubt_trace_access(['UnrealBuildTool.dll'])
    host=release.HOST;guard.idle(host)
    out=E/'native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out.mkdir(parents=True)
    release.OUT=out/'staged';release.DEST=L/'Builds/Navigation575-not-a-release'
    originals=plan.source_hashes();write(out/'source-hashes.json',originals)
    checks={str(p.relative_to(L)):sha(p) for p in T.iterdir() if p.is_file()};write(out/'test-hashes.json',checks)
    engine=guard.base.ENGINE;project=str(host/'WayfarerCandidate.uproject');assert Path(project).is_file()
    prefix=host/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    cpp=prefix/'WayfarerProcessing268AuditCommandlet.cpp';h=cpp.with_suffix('.h')
    assert not cpp.exists() and not h.exists(),'Do not overwrite an existing harness'
    extra=[prefix/'WayfarerNavigationMap.h',prefix/'WayfarerNavigationMap.cpp']
    assert not any(p.exists() for p in extra),'Do not overwrite an existing controller'
    binaries=[p for p in [*(host/'Plugins/WayfarerRuntime/Binaries/Win64').glob('UnrealEditor*'),host/'Binaries/Win64/UnrealEditor.target'] if p.is_file()]
    assert len(binaries)>=3
    for p in binaries:
        b=out/'editor-before'/p.relative_to(host);b.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,b)
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WF575_FIXED='MAIN575',WF575_OUT=str(out),PYTHONDONTWRITEBYTECODE='1',DOTNET_CLI_TELEMETRY_OPTOUT='1')
    print(out,flush=True)
    with release.staged_inputs(570):
        for target in extra:target.write_bytes((T/target.name).read_bytes())
        cpp.write_bytes((T/'native_probe.cpp').read_bytes());h.write_bytes((L/'Tools/Processing268'/h.name).read_bytes())
        try:
            build=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
                'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
            code=guard.hidden(build,host,env,'compile',out);assert code==0,'Native compile failed; inspect preserved log'
            code=guard.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*guard.FLAGS],host,env,'scene',out)
            assert code==0 and read(out/'result.json')['passed'],'Native scene failed; inspect preserved result/log'
        finally:
            for p in (cpp,h,*extra):p.unlink()
            for p in binaries:shutil.copy2(out/'editor-before'/p.relative_to(host),p)
            write(out/'editor-restored.json',dict(passed=all(sha(p)==sha(out/'editor-before'/p.relative_to(host)) for p in binaries),harnessRemoved=not any(p.exists() for p in (cpp,h,*extra))))
    assert originals==plan.source_hashes()
    assert checks=={n:sha(L/n) for n in checks}
    write(E/'native-current.json',dict(passed=True,folder=str(out),sourceHashes=originals,hostRestored=True,authorCandidateReviewed=False,gpuVerified=False,installed=False,personalSaveAccessed=False))
    print('Navigation preview/commit controller passed; isolated host restored. Not wired to Slate or released.',flush=True)
if __name__=='__main__':main()
