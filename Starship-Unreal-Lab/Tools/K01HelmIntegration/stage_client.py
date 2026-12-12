"""Assemble a playable, isolated copy from the installed desktop files and the editable helm."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
EVIDENCE=LAB/"Automation/Evidence"
OUT=EVIDENCE/"K01HelmIntegration"
NATIVE=OUT/"native"
CLIENT=OUT/"playable/Windows"
REPORT=OUT/"shipping"
REF=EVIDENCE/"K01HelmClayOptions/k01-line-cockpit/day"


def read(path):
    return json.loads(path.read_bytes())


def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf8")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def screen(key,corners):
    # The Blender model uses +Y to port. UE uses +Y to starboard.
    import numpy as np
    bl,br,tr,tl=np.asarray(corners)*[1,-1,1]
    right=br-bl; up=tl-bl
    normal=np.cross(up,right)
    normal/=np.linalg.norm(normal)
    centre=(bl+tr)/2
    return dict(key=key,centre=(centre+normal*.12).tolist(),normal=normal.tolist(),
                up=(up/np.linalg.norm(up)).tolist(),width=np.linalg.norm(right)*.995,
                height=np.linalg.norm(up)*.995)


def make_plan():
    native=read(NATIVE/"runtime.json")
    modules=native["modules"]
    retire=read(OUT/"fit/retired.json")+read(OUT/"fit/runtime-retired.json")
    planes=read(NATIVE/"screen-planes.json")
    panels=[screen(key,planes[face]) for key,face in
            (("instrument0","flight"),("instrument1","systems"),("instrument2","berth"),("instrument3","nav"))]
    lamps=[]
    r9_footwell=any(m["name"]=="R9 | Pedal deck service hatch" for m in modules)
    strengths={"Footwell lamp | switchable inspection strip":(.30,82),
               "K01 selector reading lamp":(.16,45),
               "Optics | hooded panel flood":(.38,80),"Optics | hooded panel flood.001":(.38,80)}
    for light in read(NATIVE/"source-lights.json"):
        if light["name"] not in strengths:continue
        cd,radius=strengths[light["name"]]
        height=light["sizeYCm"]
        if r9_footwell and light["name"]=="Footwell lamp | switchable inspection strip":
            cd,radius,height=.65,95,3.5
        to_ue=lambda v:[v[0],-v[1],v[2]]
        lamps.append(dict(centre=to_ue(light["nativePositionCm"]),direction=to_ue(light["nativeDirection"]),
                          rgb=light["rgb"],cd=cd,width=light["sizeCm"],height=height,radius=radius))
    if any(m["name"]=="R10 | Entry wall handhold" for m in modules):
        retire.append("part_01200")
        authored={light["name"]:light for light in read(NATIVE/"source-lights.json")}
        for suffix,cd in ((".003",55.),(".001",24.)):
            light=authored["Liner | reading practical"+suffix]
            lamps.append(dict(centre=to_ue(light["nativePositionCm"]),direction=to_ue(light["nativeDirection"]),
                rgb=light["rgb"],cd=cd,width=light["sizeCm"],height=light["sizeYCm"],radius=225))
    collision=OUT/"fit/equipment-blockers.json"
    contacts=read(collision)
    # The reading lamp is immediately above the instrument eyebrow; the ceiling
    # spot is 63 cm from the headrest. Calibrate these separately from the entry.
    fixtures=[dict(id="light_part_"+idx,gain=gain,specular=spec,radius=radius)
              for idx,gain,spec,radius in (("01238",.18,.07,30),("01239",.13,.025,33),("02231",.58,.12,28))]
    for fixture in fixtures:
        if fixture["id"] in native.get("retiredLegacyLights",[]):
            fixture["gain"]=0
    return dict(schema="k01-flightdeck/1",modules=modules,retire=retire,displays=panels,solidEquipment=contacts,cockpitFixtures=fixtures,
                anchorOrigin=[-860.0000381469727,-185.0000023841858,107.00000524520874],lamps=lamps)


def stage(patch_files):
    desktop=read(EVIDENCE/"TitleDeparture1002/normal/installed.json")
    original=Path(desktop["target"]).resolve()
    client=CLIENT.resolve()
    if client==original or client.is_relative_to(original) or not client.is_relative_to(OUT.resolve()):
        raise ValueError("Unsafe client destination")
    exe_relative=Path("WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe")
    build=read(OUT/"build.json")
    for name in desktop["hashes"]:
        rel=Path(name)
        if any(i.lower() in ("saved","playerdata","automation") for i in rel.parts) or rel.suffix.lower()==".pdb":
            continue
        if rel==exe_relative:
            continue
        src=original/rel
        dst=client/rel
        if dst.exists():continue
        dst.parent.mkdir(parents=True,exist_ok=True)
        if src.suffix.lower() in (".pak",".utoc",".ucas",".dll"):
            os.link(src,dst)
        else:
            shutil.copy2(src,dst)
    exe=client/exe_relative
    exe.parent.mkdir(parents=True,exist_ok=True)
    temp=exe.with_suffix(".new")
    shutil.copy2(build["exe"],temp);os.replace(temp,exe)
    if sha(exe)!=build["sha256"]:raise ValueError("Private build changed")
    for path in patch_files:
        dst=client/"WayfarerCandidate/Content/Paks"/path.name
        tmp=dst.with_suffix(dst.suffix+".new")
        shutil.copy2(path,tmp);os.replace(tmp,dst)
    data=client/"WayfarerCandidate/Content/Vessels/K01"
    plan=make_plan()
    write(data/"flightdeck.json",plan)
    shutil.copy2(EVIDENCE/"K01HelmClayOptions/halcyon-source/LICENSE.txt",data/"Deep-Space-LICENSE.txt")
    return exe


def angles(views):
    source=read(REF/"cameras.json")
    shots=[]
    for name in views:
        if name.endswith("-bayprobe"):
            shot=angles([name.removesuffix("-bayprobe")])[0]
            shots.append(dict(shot,name=name,indoorLightProbe=True,clean=True))
            continue
        if name.endswith("-clean"):
            shot=angles([name.removesuffix("-clean")])[0]
            shots.append(dict(shot,name=name,clean=True))
            continue
        if name=="walk-in":
            shots.append(dict(name=name,eye=[590,0,168],target=[838,0,118],fov=76,standing=True))
            continue
        if name=="brow-detail":
            shots.append(dict(name=name,eye=[803,24,175],target=[878,5,142],fov=75))
            continue
        if name=="seat-binding":
            shots.append(dict(name=name,eye=[642,19,168],target=[685,8,160],fov=66,standing=True))
            continue
        if name in ("forward","departed"):
            eye=[725,0,187]
            target=[1000,0,187]
            if name=="departed":
                base=next(v for v in all_views() if v["name"]=="pilot-workspace")
                shots.append(dict(base,name=name,depart=True))
            else:shots.append(dict(name=name,eye=eye,target=target,fov=76))
            continue
        view=source[name]; matrix=view["matrix"]
        eye=[v*s for v,s in zip(view["eye"],(1,-1,1))]
        target=[eye[i]-matrix[i][2]*sign*200 for i,sign in enumerate((1,-1,1))]
        shots.append(dict(name=name,eye=eye,target=target,fov=view["horizontalFov"]))
    return shots


def all_views():
    return angles(["pilot-workspace","over-shoulder","forward","heels","knee-service","demist-service","bridge-three-quarter"])


def sync_editor_data(acceptance=None):
    # Make reimports and future project cooks see the very same meshes as the verified private client.
    native_dir=NATIVE/"host/Content/K01HelmNative"
    acceptance=acceptance or OUT/"shipping/720/installation.json"
    check=read(acceptance) if acceptance.is_file() else {}
    build=read(NATIVE/"cooked.json")
    if (check.get("package"),check.get("geometry"),check.get("client"))!=(
            NATIVE.name,build["glbSHA256"],read(OUT/"build.json")["sha256"]):
        raise ValueError("Client acceptance is pending")
    plan=make_plan()
    for module in plan["modules"]:
        package=module["asset"].split(".")[0].removeprefix("/Game/K01HelmNative/")
        if not (native_dir/(package+".uasset")).is_file():
            raise FileNotFoundError(package)
    for src in native_dir.rglob("*"):
        if not src.is_file() or src.suffix not in (".uasset",".ubulk",".uexp"):continue
        dst=LAB/"Content/K01HelmNative"/src.relative_to(native_dir)
        dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.is_file() and sha(src)==sha(dst):continue
        temporary=dst.with_name(dst.name+".importing")
        shutil.copy2(src,temporary);os.replace(temporary,dst)
    data=LAB/"Content/Vessels/K01"
    write(data/"flightdeck.json",plan)
    shutil.copy2(EVIDENCE/"K01HelmClayOptions/halcyon-source/LICENSE.txt",data/"Deep-Space-LICENSE.txt")


def observe(exe,height,views,port):
    key=uuid.uuid4().hex
    fixture=CLIENT/"WayfarerCandidate/Automation/Verification"/("save_package_"+key)
    fixture.mkdir(parents=True)
    user=fixture/"UserData"
    config=user/"Saved/Config/Windows/Engine.ini"
    config.parent.mkdir(parents=True)
    config.write_text("[SystemSettings]\nt.MaxFPS=30\n",encoding="ascii")
    seed={"outer_hub":"Relay435/native/20261110-190919-990478/online-at-hub.json",
          "haven":"Access698/normal/shipping/720/haven/crew-seed.json"}[port]
    shutil.copy2(EVIDENCE/seed,fixture/"crew-seed.json")
    write(fixture/"helm-views.json",{"views":views})
    cmd=[str(exe),"-WayfarerPackageAudit",f"-WayfarerAuditId={key}","-WayfarerAuditPhase=108","-K01HelmInspect",
         f"-UserDir={user}","-RenderOffScreen","-windowed","-ForceRes",f"-ResX={height*16//9}",f"-ResY={height}",
         "-unattended","-nosplash","-nosound","-NoAudio","-NoLoadingScreen","-NoCrashDialog","-NoEpicPortal",
         "-notraceserver","-UseFixedTimeStep","-FPS=60"]
    sys.path.insert(0,str(LAB/"Tools/Workflow"))
    from resource_budget import acceptance_session
    with acceptance_session():
        # Continuous tours write one lossless frame per sample; allow the same budget per frame.
        limit=max(300,60+3*len(views)) if any(q.get("continuous") for q in views) else 300
        proc=subprocess.run(cmd,cwd=CLIENT,timeout=limit,creationflags=subprocess.CREATE_NO_WINDOW)
    receipt=fixture/"phase-108.json"
    if not receipt.exists():raise RuntimeError(f"No runtime receipt, exit {proc.returncode}: {fixture}")
    report=read(receipt)
    dest=REPORT
    if any(view.get("indoorLightProbe") for view in views):dest=dest/"lighting-diagnosis"
    if port!="outer_hub":dest=dest/port
    dest=dest/str(height)
    dest.mkdir(parents=True,exist_ok=True)
    for path in [receipt,*fixture.glob("*.png")]:
        shutil.copy2(path,dest/path.name)
    images=list(fixture.glob("*.png"))
    print(json.dumps(dict(passed=report.get("passed"),returncode=proc.returncode,fixture=str(fixture),images=len(images))),flush=True)
    if proc.returncode or not report.get("actualPackagedClient") or not report.get("passed") or len(list(fixture.glob("*.png")))!=len(views):
        raise RuntimeError(f"Incomplete normal-client acceptance: {receipt}")
    cooked=read(NATIVE/"cooked.json")
    write(dest/"installation.json",dict(source=cooked["source"],geometry=cooked["glbSHA256"],
          client=sha(exe),package=NATIVE.name,fixture=str(fixture),views={p.name:sha(p) for p in images}))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("patch",type=Path,help="Directory containing the native cockpit IoStore trio")
    parser.add_argument("--height",type=int,choices=(720,1080),default=720)
    parser.add_argument("--views",nargs="*",default=[])
    parser.add_argument("--verify-flightdeck",action="store_true",help="Capture the installed flight deck at North Hub and Haven in one session")
    parser.add_argument("--port",choices=("outer_hub","haven"),default="outer_hub")
    parser.add_argument("--sync-editor",action="store_true")
    parser.add_argument("--trial",choices=("craft-r7-before","craft-r7"),help="Separate client and captures for the cockpit detail comparison")
    opts=parser.parse_args()
    if opts.trial:
        if opts.sync_editor:raise ValueError("A comparison trial must stay isolated")
        CLIENT=OUT/opts.trial/"playable/Windows"
        REPORT=OUT/opts.trial/"shipping"
    NATIVE=opts.patch.resolve().parent
    if NATIVE.parent != OUT.resolve():
        raise ValueError("Expected a versioned native package from this integration")
    verified=read(NATIVE/"cooked.json")["patch"]
    paths=[opts.patch/name for name in verified]
    if {p.suffix for p in paths}!={".pak",".ucas",".utoc"}:raise ValueError("Missing native cockpit container")
    for p in paths:
        if sha(p)!=verified[p.name]["sha256"]:raise ValueError(f"Cooked patch changed: {p}")
    exe=stage(paths)
    if opts.verify_flightdeck:
        sys.path.insert(0,str(LAB/"Tools/Workflow"))
        from resource_budget import acceptance_session
        with acceptance_session():
            observe(exe,720,angles(["pilot-workspace","over-shoulder","heels","forward","walk-in","knee-service","demist-service","bridge-three-quarter","departed"]),"outer_hub")
            observe(exe,1080,angles(["pilot-workspace-clean","over-shoulder-clean","heels-clean","walk-in-clean","demist-service-clean"]),"haven")
    elif opts.views:observe(exe,opts.height,angles(opts.views),opts.port)
    if opts.sync_editor:sync_editor_data()
