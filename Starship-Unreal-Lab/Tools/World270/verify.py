"""Fixed, unpublished two-station Shipping preview. Uses only an isolated host and synthetic campaigns."""
import argparse
import ctypes
import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import uuid

sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parents[1]
LAB = TOOLS.parent
sys.path.insert(0, str(TOOLS))
from verify_player_package import manifest

spec = importlib.util.spec_from_file_location("shipping_guard", TOOLS / "Verify-ShippingRuntime.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)

E = LAB / "Automation/Evidence"
OUT = E / "StationViews270-20261031"
PREVIOUS = E / "World269-20261031"
KIT = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p1"
ENGINE = Path("C:/Program Files/Epic Games/UE_5.8/Engine")
TEMP = Path(os.environ["TEMP"]) / "WayfarerPackaging"
BASE = TEMP / "20261031-001700-ca683258"
SOURCE = Path("Plugins/WayfarerRuntime/Source")
INPUT = TOOLS / "World270/StationViews.inl"

def read(path):
    return guard.read(path)

def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    guard.write(path, data)

def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def checked_copy(source, target, digest):
    if sha(source) != digest:
        raise ValueError(f"Input differs from accepted receipt: {source}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    if sha(target) != digest:
        raise IOError(f"Copy verification failed: {target}")

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Shipping audit dispatch changed: {old}")
    return text.replace(old, new)

def audit_source():
    audit=(LAB/SOURCE/"WayfarerRuntime/Private/WayfarerPackageAudit.cpp").read_text(encoding="utf-8-sig")
    audit=replace_once(audit,'#include "WayfarerPackageAudit.h"', '#include "WayfarerPackageAudit.h"\n#include "LodObserver.h"\n#include "Engine/Font.h"\n#include "Widgets/Layout/SBox.h"\n#include "Widgets/Text/STextBlock.h"')
    audit=replace_once(audit,'#include "WayfarerRepair232.inl"', '#include "WayfarerRepair232.inl"\n#include "StationViews.inl"')
    audit=replace_once(audit,'Phase!=28&&Phase!=29)', 'Phase!=28&&Phase!=29&&Phase!=31&&Phase!=32)')
    audit=replace_once(audit,'Phase==26||Phase==28){','Phase==26||Phase==28||Phase==31){')
    return replace_once(audit,'    if(Phase==28||Phase==29){if(auto Result=WFPackageFlightVisual',
        '    if(Phase==31||Phase==32){if(auto Result=StationViews(R)){PresentationMetrics=Result;Finish(R);}return;}\n'
        '    if(Phase==28||Phase==29){if(auto Result=WFPackageFlightVisual')

def prepare():
    if (OUT / "plan.json").exists():
        raise RuntimeError("A prepared candidate already exists. Use build or render.")
    review = read(PREVIOUS / "review.json")
    assert review["nativeImportedAndVerified"] and sha(KIT / "SHA256SUMS.txt") == review["authorPackage"]["sha256sums"]
    assert read(PREVIOUS / "native-independent.json")["passed"]
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8]
    host = TEMP / stamp
    candidate = LAB / "Builds" / ("Station270-test-" + stamp)
    assert str(host).isascii() and host.parent.resolve() == TEMP and not host.exists() and not candidate.exists()
    if min(shutil.disk_usage(LAB).free, shutil.disk_usage(TEMP).free) < 25 * 1024**3:
        raise RuntimeError("Insufficient space for an isolated candidate")
    prior = read(E / "Client266-20261031/plan.json")
    assert prior["testOnly"] and Path(prior["host"]) == BASE
    host.mkdir(parents=True)
    for rel, digest in read(BASE / "package-source-manifest.json").items():
        assert rel.startswith("Content/") and ".." not in Path(rel).parts
        checked_copy(LAB / rel, host / rel, digest)
    prepared = Path(review["native"]["readyAssetHost"])
    for rel, digest in read(PREVIOUS / "ready-assets.json").items():
        if rel.replace("\\", "/").startswith("Content/World269Ready/") and rel.endswith(".uasset"):
            checked_copy(prepared / rel, host / rel, digest)
    plan = read(KIT / "data/assembly.json")
    assert len(plan["units"]) == 38
    write(host / "Content/World270Fixture/plan.json", {"units": [
        {k: row[k] for k in ("unit", "station", "pivotUeCm")} for row in plan["units"]]})
    shutil.copytree(LAB / SOURCE, host / SOURCE)
    for rel in ["WayfarerCandidate.uproject", "Config/DefaultInput.ini", "Config/DefaultEngine.ini", "Config/DefaultGame.ini"]:
        checked_copy(BASE / rel, host / rel, sha(BASE / rel))
    checked_copy(LAB / "Plugins/WayfarerRuntime/WayfarerRuntime.uplugin",
                 host / "Plugins/WayfarerRuntime/WayfarerRuntime.uplugin",
                 sha(LAB / "Plugins/WayfarerRuntime/WayfarerRuntime.uplugin"))
    # A fresh host needs an editor module for the cook as well as the Shipping binary.
    private = host / SOURCE / "WayfarerRuntime/Private"
    audit = private / "WayfarerPackageAudit.cpp"
    audit.write_text(audit_source(), encoding="utf-8")
    checked_copy(INPUT, private / INPUT.name, sha(INPUT))
    config = host / "Config/DefaultGame.ini"
    with config.open("a", encoding="utf-8") as stream:
        stream.write('\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/World269Ready")\n+DirectoriesToAlwaysStageAsUFS=(Path="World270Fixture")\n')
    for name in ["UATLogs", "FinalLogs"]:
        (host / name).mkdir()
    project = {"task":"MAIN270","host":str(host),"candidate":str(candidate),"testOnly":True,"desktopEligible":False,
               "auditHash":sha(audit),"fixtureHash":sha(INPUT),"kitSha":sha(KIT / "SHA256SUMS.txt")}
    observer_files(host,project)
    write(host / "world270-marker.json",project)
    write(OUT / "plan.json",project)
    print("Prepared isolated Shipping host", host, flush=True)

def paths():
    plan = read(OUT / "plan.json")
    host,candidate = Path(plan["host"]),Path(plan["candidate"])
    assert host.parent == TEMP and host.resolve() == host and candidate.parent == LAB / "Builds"
    revision = plan.get("revision",1)
    assert candidate.name == "Station270-test-" + host.name + (f"-r{revision}" if revision>1 else "") and plan == read(host / "world270-marker.json")
    assert plan["testOnly"] and not plan["desktopEligible"]
    private = host / SOURCE / "WayfarerRuntime/Private"
    assert sha(INPUT) == sha(private / INPUT.name) == plan["fixtureHash"]
    assert sha(private / "WayfarerPackageAudit.cpp") == plan["auditHash"]
    if "observerHash" in plan:
        assert sha(private/"LodObserver.h")==plan["observerHash"]==sha(Path(__file__).with_name("LodObserver.h"))
    return host,candidate

def observer_files(host,plan):
    private=host/SOURCE/"WayfarerRuntime/Private"
    header=Path(__file__).with_name("LodObserver.h")
    checked_copy(header,private/header.name,sha(header))
    rules=host/SOURCE/"WayfarerRuntime/WayfarerRuntime.Build.cs"
    source=(LAB/SOURCE/"WayfarerRuntime/WayfarerRuntime.Build.cs").read_text("utf-8-sig")
    rules.write_text(replace_once(source,'"RenderCore","RHI"', '"RenderCore","RHI","Renderer"'),"utf-8")
    plan["observerHash"]=sha(header)

def refresh():
    plan=read(OUT/"plan.json");host=Path(plan["host"])
    assert host.resolve().parent==TEMP and plan==read(host/"world270-marker.json") and plan["testOnly"]
    private=host/SOURCE/"WayfarerRuntime/Private"
    assert sha(private/INPUT.name)==plan["fixtureHash"] and sha(private/"WayfarerPackageAudit.cpp")==plan["auditHash"]
    import subprocess
    query="Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('dotnet.exe','UnrealEditor-Cmd.exe','WayfarerCandidate-Win64-Shipping.exe')} | Select-Object -ExpandProperty CommandLine"
    active=subprocess.run(["powershell","-NoProfile","-Command",query],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    assert str(host).lower() not in active.stdout.decode(errors="replace").lower(),"Isolated host occupied"
    if (OUT/"static.json").exists() and Path(read(OUT/"static.json")["root"]).parent==Path(plan["candidate"]):
        oldRevision=plan.get("revision",1)
        history=OUT/f"revision-{oldRevision}"
        history.mkdir()
        for f in OUT.iterdir():
            if f.is_file() and f.suffix.lower() in (".json",".jpg",".png"):
                shutil.copy2(f,history/f.name)
        for f in OUT.glob("shipping-*.json"):
            assert read(f)["pid"] is None
        plan["revision"]=oldRevision+1
        plan["candidate"]=str(LAB/"Builds"/f"Station270-test-{host.name}-r{plan['revision']}")
        assert not Path(plan["candidate"]).exists()
    backup=OUT/("fixture-before-"+plan["fixtureHash"][:12]);backup.mkdir(exist_ok=True)
    for name in (INPUT.name,"WayfarerPackageAudit.cpp"):shutil.copy2(private/name,backup/name)
    if "observerHash" in plan:
        assert sha(private/"LodObserver.h")==plan["observerHash"]
        shutil.copy2(private/"LodObserver.h",backup/(plan["observerHash"][:12]+"-LodObserver.h"))
    checked_copy(INPUT,private/INPUT.name,sha(INPUT));(private/"WayfarerPackageAudit.cpp").write_text(audit_source(),encoding="utf-8")
    plan.update(fixtureHash=sha(INPUT),auditHash=sha(private/"WayfarerPackageAudit.cpp"))
    observer_files(host,plan)
    write(host/"world270-marker.json",plan);write(OUT/"plan.json",plan)

def build():
    host,candidate = paths()
    env=os.environ.copy()
    env.update(WAYFARER_COMMANDLET="1",DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
               uebp_LogFolder=str(host/"UATLogs"),uebp_FinalLogFolder=str(host/"FinalLogs"))
    project = str(host / "WayfarerCandidate.uproject")
    dotnet = ENGINE/"Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe"
    commands=[
        ("editor",[str(dotnet),str(ENGINE/"Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll"),"UnrealEditor","Win64","Development",
          "-Project="+project,"-NoHotReload","-NoUBTMakefiles","-NoUBA","-NoXGE","-MaxParallelActions=8"]),
        ("cook",[str(dotnet),str(ENGINE/"Binaries/DotNET/AutomationTool/AutomationTool.dll"),"-NoCompile","-UTF8Output","BuildCookRun",
          "-project="+project,"-noP4","-unattended","-build","-cook","-stage","-pak","-package","-archive","-archivedirectory="+str(candidate),
          "-targetplatform=Win64","-clientconfig=Shipping","-nullrhi","-NoXGE","-UbtArgs=-NoUBA -NoXGE -MaxParallelActions=8",
          "-AdditionalCookerOptions=-nullrhi -unattended -nosplash -nosound -NoAudio -SkipZenStore -notraceserver","-map=/Game/Wayfarer/Maps/WayfarerPlay"])]
    for name,args in commands:
        if name=="editor" and (host/"Binaries/Win64/WayfarerCandidateEditor.target").is_file():
            continue  # BuildCookRun builds this host's editor target before cooking.
        log = OUT / (name+"-"+datetime.datetime.now().strftime("%H%M%S")+".log")
        print(name,log,flush=True)
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        from Workflow.resource_budget import reserve
        with reserve('cook' if name=='cook' else 'build'), log.open("wb") as f:
            result=subprocess.run(args,cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,
                                  creationflags=subprocess.CREATE_NO_WINDOW,timeout=1800)
        if result.returncode:
            raise RuntimeError(f"{name} failed ({result.returncode}): {log}")
    root=candidate/"Windows"
    exe=root/"WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe"
    target=read(host/"Binaries/Win64/WayfarerCandidate-Win64-Shipping.target")
    assert target["Configuration"]=="Shipping" and target["Platform"]=="Win64"
    for binary in (exe, root/"WayfarerCandidate.exe"): manifest(binary)
    code=exe.read_bytes()
    for marker in ("Control listening on port","Trace.Send","ToggleChannels","UdpMessaging","TcpMessaging"):
        assert marker.encode() not in code and marker.encode("utf-16-le") not in code
    assert all(not v["Enabled"] for v in read(host/"WayfarerCandidate.uproject")["Plugins"] if v["Name"]!="WayfarerRuntime")
    outputMeshes=list((host/"Saved/Cooked/Windows/WayfarerCandidate/Content/World269Ready/Meshes").glob("*.uasset"))
    assert len(outputMeshes)==38, len(outputMeshes)
    write(OUT/"static.json",{"root":str(root),"exe":str(exe),"hashes":{p.relative_to(root).as_posix():sha(p) for p in root.rglob("*") if p.is_file()},
                            "cookedMeshes":38,"passed":True,"asInvoker":True,"testOnly":True})
    print("Shipping candidate statically verified",flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["prepare","build","refresh"])
    action=parser.parse_args().action
    assert not ctypes.windll.shell32.IsUserAnAdmin()
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    {"prepare":prepare,"build":build,"refresh":refresh}[action]()
