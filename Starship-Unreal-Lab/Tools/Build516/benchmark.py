"""Build-only checks of the ordinary staging path; never install or launch a game."""
import argparse
import ctypes
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import time

L=Path(__file__).resolve().parents[2]
E=L/'Automation/Evidence/Build516'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/UI298')]
import release
from Workflow.resource_budget import check_ubt_trace_access
spec=importlib.util.spec_from_file_location('build516guard',L/'Tools/World279/native.py')
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
H=release.HOST;ENGINE=g.base.ENGINE
DOTNET=ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'
CPP=H/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerBenchMotion.cpp'
UFS=H/'Content/Vessels/C03/bindings.json'


def commands(mode, dest):
    project=str(H/'WayfarerCandidate.uproject')
    if mode=='assets':
        return [str(DOTNET),str(ENGINE/'Binaries/DotNET/AutomationTool/AutomationTool.dll'),
            '-NoCompile','-UTF8Output','BuildCookRun','-project='+project,'-noP4','-unattended',
            '-build','-cook','-stage','-pak','-package','-archive','-archivedirectory='+str(dest),
            '-targetplatform=Win64','-clientconfig=Shipping','-nullrhi','-NoXGE',
            '-UbtArgs=-NoUBA -NoXGE -MaxParallelActions=8',
            '-AdditionalCookerOptions=-nullrhi -unattended -nosplash -nosound -NoAudio -SkipZenStore -notraceserver',
            '-map=/Game/Wayfarer/Maps/WayfarerPlay']
    return [str(DOTNET),str(ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
        '-Target=WayfarerCandidateEditor Win64 Development -Project='+project,
        '-Target=WayfarerCandidate Win64 Shipping -Project='+project+' -remoteini="'+str(H)+'" -NoUBA -NoXGE -MaxParallelActions=8 -skipdeploy',
        '-NoUBA','-NoXGE','-MaxParallelActions=8']


def main(mode, run):
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert release.playable.guard.normal_token(release.playable.guard.kernel.GetCurrentProcess())
    out=E/run;assert not out.exists(),'Keep previous evidence; diagnose before rerun'
    release.OUT=out;release.DEST=L/'Automation/Work/Build516'/run
    assert not release.DEST.exists()
    production=release.playable.candidate.hashes(L)
    out.mkdir(parents=True)
    env=dict(os.environ,WAYFARER_COMMANDLET='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',
        DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',uebp_LogFolder=str(H/'UATLogs'),uebp_FinalLogFolder=str(H/'FinalLogs'))
    start=time.monotonic()
    with release.staged_inputs(515):
        if mode=='local':CPP.write_bytes(CPP.read_bytes()+b'\n// MAIN516 isolated incremental-build probe; no gameplay change.\n')
        if mode=='assets':UFS.write_bytes(UFS.read_bytes()+b'\n \n')
        inputs={str(p.relative_to(H)):release.sha(p) for p in (CPP,UFS)}
        args=commands(mode,release.DEST);check_ubt_trace_access(args)
        (out/'command.json').write_text(json.dumps(args,ensure_ascii=False,indent=2),'utf-8')
        code=g.hidden(args,H,env,'build',out)
        assert code==0,'Build failed; see '+str(out/'build.log')
        exe=H/'Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
        executable=release.sha(exe)
        if mode=='assets':
            archived=release.DEST/'Windows/WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
            assert release.sha(archived)==executable
            (out/'expected-bindings.json').write_bytes(UFS.read_bytes())
    elapsed=time.monotonic()-start
    assert release.playable.candidate.hashes(L)==production
    log=(out/'build.log').read_text('utf-8-sig',errors='replace')
    compile_lines=[s.strip() for s in log.splitlines() if re.search(r'\[\d+/\d+\] Compile ',s)]
    build_seconds=re.findall(r'Total execution time: ([\d.]+) seconds',log)
    report=dict(mode=mode,passed=True,sourceUnchanged=True,personalSaveAccessed=False,
        testOnly=True,desktopEligible=False,desktopInstalled=False,executableSHA=executable,
        wallSeconds=round(elapsed,3),ubtSeconds=[float(s) for s in build_seconds],
        compileCount=len(compile_lines),compileLines=compile_lines,inputs=inputs,
        cache=release.read(out/'incremental-build.json'),gpuUsed=False,
        nativeWindows=0,osInput=False,output=str(release.DEST) if mode=='assets' else None)
    release.write(out/'result.json',report)
    print(json.dumps({k:report[k] for k in ('mode','compileCount','ubtSeconds','wallSeconds','executableSHA','cache')},ensure_ascii=False),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['prime','noop','local','restore','assets']);p.add_argument('--run',required=True)
    a=p.parse_args();main(a.mode,a.run)
