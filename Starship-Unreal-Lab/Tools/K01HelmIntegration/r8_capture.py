"""Photograph the original and installed K-01 flight deck from identical player viewpoints."""
import argparse
import hashlib
import os
from pathlib import Path
import sys
import tempfile

import stage_client as helm

LAB = helm.LAB
sys.path.insert(0,str(LAB/"Tools"))
from Workflow.builds import digest,load,write

R7 = helm.OUT/"native-r7-finish"
R8 = helm.OUT/"native-r8"
OUT = helm.OUT/"craft-r8"
RELEASE = LAB/"Automation/Evidence/IntegratedDeparture"
NORMAL = RELEASE/"normal"
PREVIOUS = LAB/"Automation/Evidence/K01HelmDesktop/normal"
EXE = Path("WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe")
STAGE = LAB/"Builds/Wayfarer-Playable-1009/Windows"
HAVEN = ("pilot-workspace-clean","over-shoulder-clean","walk-in-clean","heels-clean",
         "port-service-wall-clean","starboard-service-wall-clean")
OUTER = ("forward","departed")
JOINTS = {"entry-headliner-clean":([576,9,165],[512,-151,224],73),
          "port-knee-sill-clean":([757,13,157],[780,-92,65],72)}


def frames(names):
    shots = []
    for name in names:
        if name in JOINTS:
            eye,target,fov=JOINTS[name]
            shots.append(dict(name=name,eye=eye,target=target,fov=fov,standing=True,clean=True))
        elif name in ("port-service-wall-clean","starboard-service-wall-clean"):
            side = -1 if name.startswith("port") else 1
            shots.append(dict(name=name,eye=[681,2*side,167],target=[807,145*side,130],
                              fov=69,standing=True,clean=True))
        else:
            shots.extend(helm.angles([name]))
    return shots


def photograph(static, native, port, height, names, report, base_program=None):
    stage = Path(static["root"])
    program=base_program or static
    ordinary_exe=Path(program.get("exe") or Path(program["root"])/EXE)
    exe_sha = program["hashes"][EXE.as_posix()]
    if digest(ordinary_exe)!=exe_sha:
        raise ValueError("Selected Shipping program differs from the release")
    helm.NATIVE = native
    mount = load(native/"cooked.json")
    folder = (report if port=="outer_hub" else report/port)/str(height)
    camera = frames(names)
    existing = folder/"player-camera.json"
    camera_digest = hashlib.sha256(str(camera).encode()).hexdigest()
    if existing.is_file():
        old = load(existing)
        if old["cameraSignature"]!=camera_digest or old["clientSHA256"]!=exe_sha or old["geometry"]!=mount["glbSHA256"]:
            raise ValueError("Existing camera evidence is for different shots, geometry or executable")
        if all(digest(folder/k)==v for k,v in old["screenshots"].items()):
            return old
        raise ValueError("Previously photographed original changed")
    # A capture can create Saved/ and Verification/ in its process working directory.
    # Link only staged program files into a new private root, including the original
    # cooked resources, and keep that writable process state away from the release.
    OUT.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(prefix="client-",dir=OUT) as temporary:
        client = Path(temporary).resolve()
        if client.parent!=OUT.resolve():
            raise ValueError("Unexpected temporary client location")
        for key in static["hashes"]:
            rel = Path(key)
            if rel.is_absolute() or ".." in rel.parts or any(s.lower() in ("saved","playerdata","userdata","verification") for s in rel.parts):
                raise ValueError(f"Unexpected program payload: {key}")
            if rel.suffix.lower()==".pdb":
                continue
            dst = client/rel
            dst.parent.mkdir(exist_ok=True,parents=True)
            os.link(ordinary_exe if rel==EXE else stage/rel,dst)
        helm.CLIENT, helm.REPORT = client, report
        helm.observe(client/EXE,height,camera,port)
    capture = load(folder/"phase-108.json")
    install = load(folder/"installation.json")
    results = capture["presentationMetrics"]
    if (not capture["actualPackagedClient"] or not capture["passed"] or not capture["checks"]
            or not all(c["pass"] for c in capture["checks"])
            or any(capture[k] for k in ("osInput","nativeWindow","personalSaveAccessed"))
            or results["modules"]!=mount["modules"] or results["missing"]
            or install["geometry"]!=mount["glbSHA256"] or install["client"]!=exe_sha
            or set(install["views"])!={n+".png" for n in names}
            or any(digest(folder/k)!=h for k,h in install["views"].items())):
        raise ValueError("Incomplete ordinary camera capture")
    if "departed" in names:
        m={x["view"]:x for x in results["samples"]}
        if m["forward"]["dock"]!=port or m["forward"]["cruise"] or m["departed"]["dock"] or not m["departed"]["seated"] or not m["departed"]["cruise"]:
            raise ValueError("Original seat failed to depart normally")
    receipt=dict(clientSHA256=exe_sha,geometry=mount["glbSHA256"],modules=results["modules"],cameraSignature=camera_digest,
                 screenshots=install["views"],rawSHA256=digest(folder/"phase-108.json"),port=port,height=height)
    write(existing, receipt)
    return receipt


def before():
    spec=load(PREVIOUS/"static.json")
    known=[PREVIOUS/"shipping/720", PREVIOUS/"shipping/haven/1080",helm.OUT/"craft-r7/shipping/haven/1080"]
    base_glb=load(R7/"cooked.json")["glbSHA256"]
    wanted={p+".png" for p in HAVEN+OUTER}
    sources={}
    for folder in known:
        manifest=load(folder/"installation.json")
        if manifest["geometry"]!=base_glb:
            raise ValueError("Reference camera geometry changed")
        for name,sha in manifest["views"].items():
            if name in wanted and name not in sources:
                file=folder/name
                if digest(file)!=sha:raise ValueError(str(file))
                sources[name]={"path":str(file),"sha256":sha,"clientSHA256":manifest["client"]}
    missing=[n for n in HAVEN if n+".png" not in sources]
    if missing:
        r=photograph(spec,R7,"haven",1080,missing,OUT/"before-extra")
        for k,v in r["screenshots"].items():
            sources[k]={"path":str(OUT/"before-extra/haven/1080"/k),"sha256":v,"clientSHA256":r["clientSHA256"]}
    if set(sources)!=wanted:raise ValueError("Missing original cockpit viewpoint")
    write(OUT/"before.json",sources)


def after():
    spec=load(NORMAL/"static.json")
    if spec["version"]!=1009 or Path(spec["root"])!=STAGE:
        raise ValueError("Expected the integrated 1009 Shipping candidate")
    for height,location,names in ((1080,"haven",HAVEN),(720,"outer_hub",OUTER)):
        photograph(spec,R8,location,height,names,OUT/"shipping")


def joints():
    for folder,record,native in (('before',PREVIOUS,R7),('after',NORMAL,R8)):
        photograph(load(record/'static.json'),native,'haven',1080,JOINTS,OUT/'detail-cameras'/folder)


def art_review():
    old=load(PREVIOUS/'static.json')
    new=load(NORMAL/'static.json')
    photograph(new,R8,'haven',1080,HAVEN,OUT/'visual-1008',base_program=old)
    photograph(new,R8,'haven',1080,JOINTS,OUT/'visual-1008-details',base_program=old)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("before","after","joints","art-review"))
    arguments=parser.parse_args()
    {"before":before,"after":after,"joints":joints,"art-review":art_review}[arguments.action]()
