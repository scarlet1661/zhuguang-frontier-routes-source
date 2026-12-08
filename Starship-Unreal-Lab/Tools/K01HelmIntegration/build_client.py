"""Build the normal K01 cabin entry and its observation-only Shipping harness in a private host."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
OUT = LAB / "Automation/Evidence/K01HelmIntegration"
HOST = Path(tempfile.gettempdir()) / "ZGHelmNative"
TEMPLATE = Path(tempfile.gettempdir()) / "WayfarerPackaging/20261031-182805-0c5b8b53"
ENGINE = Path("C:/Program Files/Epic Games/UE_5.8/Engine")


def update(src, dst):
    if not dst.is_file() or src.read_bytes() != dst.read_bytes():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)


def build():
    project = HOST / "WayfarerCandidate.uproject"
    update(TEMPLATE / project.name, project)
    for directory in ("Config", "Intermediate/Source"):
        if not (HOST / directory).is_dir():
            shutil.copytree(TEMPLATE / directory, HOST / directory)
    plugin = Path("Plugins/WayfarerRuntime")
    update(LAB / plugin / "WayfarerRuntime.uplugin", HOST / plugin / "WayfarerRuntime.uplugin")
    src = LAB / plugin / "Source"
    audit = Path("WayfarerRuntime/Private/WayfarerPackageAudit.cpp")
    for file in src.rglob("*"):
        if file.is_file() and file.relative_to(src) != audit:
            update(file, HOST / plugin / "Source" / file.relative_to(src))
    private = HOST / plugin / "Source" / audit.parent
    update(HERE / "HelmInstallAudit.inl", private / "HelmInstallAudit.inl")
    new = (src / audit).read_text(encoding="utf-8")
    include = '#include "WayfarerCockpit600Audit.inl"'
    entry = '    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerCockpit600")))'
    if new.count(include) != 1 or new.count(entry) != 1:
        raise ValueError("Package observer entry changed")
    new = new.replace(include, include+'\n#include "HelmInstallAudit.inl"')
    new = new.replace(entry, '    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("K01HelmInspect"))){if(auto Result=KestrelHelmInstallation(R,*Person)){PresentationMetrics=Result;Check(TEXT("K01 helm installation"),B(Result,"passed"));Finish(R);}return;}\n'+entry)
    dest = private / audit.name
    if not dest.is_file() or dest.read_text(encoding="utf8") != new:
        dest.write_text(new,encoding="utf8")
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = [str(ENGINE / "Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe"),
           str(ENGINE / "Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll"),
           "WayfarerCandidate","Win64","Shipping",f"-Project={project}",
           "-WaitMutex","-NoHotReload","-NoUBA","-NoXGE","-NoUBTMakefiles","-MaxParallelActions=3",
           f"-log={OUT / 'shipping-build.log'}"]
    with (OUT / "compiler-output.log").open("w",encoding="utf8") as log:
        subprocess.run(cmd,cwd=HOST,stdout=log,stderr=subprocess.STDOUT,check=True,
                       env={**os.environ,"DOTNET_CLI_TELEMETRY_OPTOUT":"1"},
                       creationflags=subprocess.CREATE_NO_WINDOW)
    exe=HOST / "Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe"
    with exe.open("rb") as f:
        sha=hashlib.file_digest(f,"sha256").hexdigest()
    (OUT / "build.json").write_text(json.dumps({"exe":str(exe),"sha256":sha},indent=2),encoding="utf8")


if __name__=="__main__":
    build()
