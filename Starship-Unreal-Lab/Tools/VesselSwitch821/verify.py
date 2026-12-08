"""One real collision probe and one ordinary C03 release journey, independent of player saves."""
import os
import shutil
import tempfile
import uuid
from pathlib import Path

from VesselSwitch821.candidate import BASE, LAB, OUT, compile_candidate, game

SEED = LAB / "Automation/Evidence/Vessel464/terminal-r3/shipping/720/crew-seed.json"
SHOTS = ("c03-fleet","c03-exterior","c03-cockpit","c03-cabinet","c03-deck")


def physical():
    exe = compile_candidate(True)
    target = OUT / "observer/shipping/720"
    criteria = ("closedDoorBlocked","openDoorClear","innerSkinHit","outerSkinHit","normalSessionUnchanged")
    def checked(data):
        assert all(data.get(k) is True for k in criteria), data
    if not (target/"captures.json").is_file():
        game.capture("Distribution725", binary=exe, base_content_only=True, base_version=820, seed=SEED,
                     height=720,folder=target, fixed_step=True,expected_images=[],distribution_check=checked)
    phase=game.read(target/"phase-110.json")
    checked(phase["presentationMetrics"])
    assert game.read(target/"captures.json")["clientSha256"]==game.digest(exe)
    assert phase["passed"] and phase["actualPackagedClient"] and not any(phase[k] for k in ("osInput","personalSaveAccessed","nativeWindow"))
    safety=game.read(target/"client-safety.json")
    assert safety["exitCode"]==safety["windows"]==safety["endpoints"]==0
    game.write(OUT/"observer/physics.json",dict(**phase["presentationMetrics"],sha256=game.digest(exe),
               bindingSHA256=game.digest(LAB/"Content/Vessels/C03/bindings.json"),phaseSHA=game.digest(target/"phase-110.json")))


def release():
    folder=OUT/"normal"
    manifest=game.read(folder/"static.json")
    assert manifest["passed"] and manifest["version"]==821 and manifest["testOnly"] is False
    target=folder/"shipping/720";target.mkdir(parents=True,exist_ok=True)
    built=game.read(OUT/"ordinary/build.json")
    assert manifest["hashes"][game.exe.as_posix()]==built["sha256"] and manifest["sourceHashes"]==built["sourceHashes"]
    if not (target/"phase-125.json").exists():
        source=Path(manifest["root"]).resolve()
        with tempfile.TemporaryDirectory(dir=LAB/"Builds",prefix="VesselSwitch821-qa-") as work:
            run=Path(work).resolve()
            assert run.parent==(LAB/"Builds").resolve() and run!=source
            for relname,digest in manifest["hashes"].items():
                rel=Path(relname)
                assert not rel.is_absolute() and ".." not in rel.parts
                assert not {"saved","playerdata","userdata"}.intersection(s.casefold() for s in rel.parts)
                if len(rel.parts)==1:continue
                src=source/rel
                assert game.digest(src)==digest, rel
                dest=run/rel
                dest.parent.mkdir(exist_ok=True,parents=True)
                os.link(src,dest)
            ident=uuid.uuid4().hex
            fixture=run/"WayfarerCandidate/Automation/Verification"/("save_package_"+ident)
            user=fixture/"UserData";config=user/"Saved/Config/Windows";config.mkdir(parents=True)
            (config/"Engine.ini").write_bytes(b"[SystemSettings]\nt.MaxFPS=30\n")
            shutil.copy2(SEED,fixture/"crew-seed.json")
            args=[str(run/game.exe),"-WayfarerPackageAudit","-WayfarerVessel464","-WayfarerAuditPhase=125",
                  "-WayfarerAuditId="+ident,"-UserDir="+str(user),"-RenderOffScreen","-windowed","-ForceRes",
                  "-ResX=1280","-ResY=720","-unattended","-nosplash","-nosound","-NoAudio","-NoLoadingScreen",
                  "-NoCrashDialog","-NoEpicPortal","-notraceserver","-UseFixedTimeStep","-FPS=60"]
            try:
                game.run_tool(args,run,"client",target)
            finally:
                for f in fixture.iterdir():
                    if f.is_file() and f.suffix in (".json",".png"):
                        shutil.copy2(f,target/f.name)
    phase=game.read(target/"phase-125.json")
    m=phase["presentationMetrics"]
    assert phase["passed"] and phase["actualPackagedClient"] and m["passed"] and m["normalEntry"] and m["transactionRecovery"] and m["flightHandoff"]
    assert not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
    assert [row["file"] for row in m["samples"]]==[s+".png" for s in SHOTS]
    safety=game.read(target/"client-safety.json")
    assert safety["exitCode"]==safety["windows"]==safety["endpoints"]==0
    imgs={row["file"]:game.digest(target/row["file"]) for row in m["samples"]}
    game.write(target/"captures.json",dict(images=imgs,samples=m["samples"],clientSha256=built["sha256"],testOnly=False))
    game.write(folder/"client720.json",dict(passed=True, pid=None, sha256=built["sha256"],normalEntry=True,testOnly=False,
               transactionRecovery=True,flightHandoff=True,phaseSHA=game.digest(target/"phase-125.json"),
               photosSHA=game.digest(target/"captures.json"),output=str(target),personalSaveAccessed=False,
               osInput=False,nativeWindows=0,resolution=[1280,720],sourceSeed=game.digest(SEED)))


def run(action):
    if action=="physics":physical()
    elif action=="release":release()
    else:raise ValueError(action)
