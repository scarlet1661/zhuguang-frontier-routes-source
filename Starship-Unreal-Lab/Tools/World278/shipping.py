"""Package the accepted astronomical inputs into a test-only Windows client."""
import ctypes, importlib.util, shutil, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("flightbase", HERE.parent/"Flight275/shipping.py")
flight = importlib.util.module_from_spec(spec)
spec.loader.exec_module(flight)
LAB, E, HOST, SOURCE = flight.LAB, flight.E, flight.HOST, flight.SOURCE
base, guard, read, write, sha = flight.base, flight.guard, flight.read, flight.write, flight.sha
OUT = E/"World278-20261101"
DEST = LAB/"Builds"/("World278-test-"+HOST.name)
MARK = HOST/"world278-shipping-marker.json"

def assets():
    n = read(E/"World261-20261031/acceptance-summary.json")["native"]
    h = Path(n["host"])
    inputs = read(h/"SourceData/world276-plan.json")["textures"]
    assert set(inputs)=={"Agri","Moon","Giant","Clouds","Night"}
    rels = ["Content/"+p.removeprefix("/Game/")+".uasset" for p in inputs.values()]
    refs = {p:n["assets"][p] for p in rels}
    refs["Content/World276/Materials/M_WorldReference.uasset"]="91dcb6b26deb13a3aac0f07537a1c1d26905fe6e61a7988ff8d433a3dab35bf7"
    return h,refs

def prepare():
    assert not MARK.exists() and not DEST.exists() and not (OUT/"plan.json").exists()
    old=read(E/"Flight275-20261031/playable/plan.json")
    assert old==read(HOST/"playable275-marker.json") and old["host"]==str(HOST)
    assert HOST.resolve().parent==base.TEMP.resolve() and shutil.disk_usage(HOST).free>15*1024**3
    assert flight.hashes(HOST)==old["hostSourceHashes"] and all(sha(HOST/"Config"/n)==d for n,d in old["configHashes"].items())
    q="Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('dotnet.exe','UnrealEditor-Cmd.exe','UnrealEditor.exe','WayfarerCandidate-Win64-Shipping.exe')} | Select-Object -ExpandProperty CommandLine"
    r=subprocess.run(["powershell","-NoProfile","-NonInteractive","-Command",q],capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    assert str(HOST).lower() not in r.stdout.decode(errors="replace").lower()
    prior=read(E/"World276-20261031/run.json")
    assert prior["passed"] and prior["productionUnchanged"] and prior["pid"] is None
    protected=read(Path(prior["evidence"])/"production-before.json")
    assert all(sha(LAB/n)==h for n,h in protected.items())
    native,refs=assets()
    assert all(sha(native/n)==h and not (HOST/n).exists() for n,h in refs.items())
    priv=HOST/SOURCE/"WayfarerRuntime/Private"
    audit=(LAB/SOURCE/"WayfarerRuntime/Private/WayfarerPackageAudit.cpp").read_text("utf-8-sig")
    once=base.replace_once
    audit=once(audit,'#include "WayfarerPackageAudit.h"','#include "WayfarerPackageAudit.h"\n#include "WayfarerSmoothFlight.h"\n#include "WayfarerWorldReference.h"')
    audit=once(audit,'#include "WayfarerRepair232.inl"','#include "WayfarerRepair232.inl"\n#include "Observe.inl"\n#include "FlightRuntime.inl"')
    audit=once(audit,'Phase!=28&&Phase!=29)','Phase!=28&&Phase!=29&&Phase!=35&&Phase!=36)')
    audit=once(audit,'Phase==26||Phase==28){','Phase==26||Phase==28||Phase==35){')
    anchor='    if(Phase==28||Phase==29){if(auto Result=WFPackageFlightVisual'
    audit=once(audit,anchor,'    if(Phase==35||Phase==36){if(auto Result=FlightRuntime275(R)){PresentationMetrics=Result;Finish(R);}return;}\n'+anchor)
    fixture=once(flight.INPUT.read_text("utf-8-sig"),'{"diagnostic",false}','{"diagnostic",false},{"world278",ObserveWorld278(R,*PC)}')
    config=HOST/"Config/DefaultGame.ini"
    cfg=once(config.read_text("utf-8-sig"),"ChaseCamera=True","ChaseCamera=True\nWorldReferences=True")
    cfg+='\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/World276")\n'
    # Leave textures dependency-only: a missed material binding must be visible in the final container.
    backup=OUT/"host-before"
    shutil.copytree(HOST/SOURCE,backup/"Source");shutil.copytree(HOST/"Config",backup/"Config")
    shutil.copytree(LAB/SOURCE,HOST/SOURCE,dirs_exist_ok=True)
    for n,h in refs.items():base.checked_copy(native/n,HOST/n,h)
    (priv/"WayfarerPackageAudit.cpp").write_text(audit,"utf-8")
    (priv/"FlightRuntime.inl").write_text(fixture,"utf-8")
    base.checked_copy(HERE/"Observe.inl",priv/"Observe.inl",sha(HERE/"Observe.inl"))
    config.write_text(cfg,"utf-8")
    p=dict(task="MAIN278",testOnly=True,desktopEligible=False,host=str(HOST),candidate=str(DEST),
           acceptedAssets=refs,sourceHashes=flight.hashes(LAB),hostHashes=flight.hashes(HOST),
           production=protected,configHashes={i.name:sha(i) for i in (HOST/"Config").glob("*.ini")})
    write(OUT/"plan.json",p);write(MARK,p)

def paths():
    p=read(OUT/"plan.json")
    assert p==read(MARK) and p["testOnly"] and not p["desktopEligible"] and p["candidate"]==str(DEST)
    assert p["sourceHashes"]==flight.hashes(LAB) and p["hostHashes"]==flight.hashes(HOST)
    assert all(sha(LAB/n)==h for n,h in p["production"].items())
    assert all(sha(HOST/n)==h for n,h in p["acceptedAssets"].items())
    assert all(sha(HOST/"Config"/n)==h for n,h in p["configHashes"].items())
    return HOST,DEST

if __name__=="__main__":
    assert len(sys.argv)==2 and sys.argv[1] in ("prepare","build")
    assert guard.normal_token(guard.kernel.GetCurrentProcess())
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    if sys.argv[1]=="prepare":prepare()
    else:
        base.paths=paths;base.OUT=OUT;base.build();paths()
