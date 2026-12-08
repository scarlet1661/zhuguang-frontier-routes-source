"""Exercise the existing packaged loading/unloading path with an independent synthetic fixture."""
import shutil
import uuid
from pathlib import Path
from client import art,game,out

art.use_host_shell()
build=game.read(out/"playable.json")
root=Path(build["workingDirectory"]);binary=Path(build["executable"])
test=out/"cargo-check"/build["binarySha256"][:12]
test.mkdir(exist_ok=True,parents=True)
key=uuid.uuid4().hex
fixture=root/"WayfarerCandidate/Automation/Verification"/("save_package_"+key)
fixture.mkdir(parents=True)
shutil.copy2(art.SEED,fixture/"crew-seed.json")
with art.background_scope(test,task="K01 lowered freight-deck transfer / isolated save"):
    game.run_tool([str(binary),"-WayfarerPackageAudit","-WayfarerAuditId="+key,"-WayfarerAuditPhase=110",
        "-WayfarerCargo380CPU","-RenderOffScreen","-windowed","-ResX=640","-ResY=360","-UserDir="+str(fixture/"UserData"),
        "-unattended","-nosplash","-nosound","-NoAudio","-NoCrashDialog","-NoEpicPortal","-notraceserver",
        "-UseFixedTimeStep","-FPS=60"],root,"transfer",test)
p=game.read(fixture/"phase-110.json")
game.write(test/"phase-110.json",p)
assert not p["startupError"],p["startupError"]
seq=p["presentationMetrics"]["checks382"]
assert any(s.get("carried") and not s.get("busy") for s in seq)
assert any(s["pass"] and s["name"].startswith("review382 unload:") for s in p["checks"])
assert not p["personalSaveAccessed"]
print("Normal load and unload completed in the isolated fixture.")
