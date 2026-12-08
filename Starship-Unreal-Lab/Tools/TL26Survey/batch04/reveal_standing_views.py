from pathlib import Path
import os,shutil,sys
sys.path.insert(0,"Tools/TL26Survey/batch04")
from reveal_photo import OUT,PRIOR,client,read,sha,write
from reveal_review import pair
root=OUT/"standing"
(root/"mounted").mkdir(parents=True,exist_ok=True)
sums=read(OUT/"mounted/files.json")
for n in sums:
    dst=root/"mounted"/n
    if not dst.exists():
        os.link(OUT/"mounted"/n,dst)
write(root/"mounted/files.json",sums)
cams=[("whole-outside",[840,-930,115],[790,-445,104]),("standing-sill",[799,-268,115],[790,-445,22]),("standing-head",[799,-268,115],[790,-445,185])]
prior=read(PRIOR/"shipping/after/720/capture.json")
build=next(f for f in PRIOR.glob("observer-*/build.json") if read(f)["sha256"]==prior["inputs"]["binary"])
exe=build.parent/read(build)["binary"]
client.OUT=root
out={}
for state in ("before","after"):
    plan=read(OUT/state/"inspection-plan.json")
    plan["shots"]=[dict(name=n,eye=e,target=a,hfov=76,transforms={}) for n,e,a in cams]
    plan.update(routes=[],openings=[],mechanisms=[],cycle=[])
    write(root/state/"inspection-plan.json",plan)
    client.capture(exe,state,1080)
    folder=root/"shipping"/state/"1080"
    r=read(folder/"capture.json")
    native=read(folder/"tl26-run.json")
    assert native["submittedBoxCount"]==86 and len(native["meshes"])==47
    for c in native["images"]:
        f=c["file"]
        out.setdefault(f,{})[state]=dict(path=str(folder/f),sha256=r["images"][f]["sha256"],eye=c["measuredEye"],target=c["target"],fov=c["hfov"],light=native["inspectionLightScale"])
for n,p in out.items():
    assert all(p["before"][k]==p["after"][k] for k in ("eye","target","fov","light"))
    pair([(p["before"]["path"],"返修前"),(p["after"]["path"],"返修后")],OUT/"review"/(Path(n).stem+".jpg"))
write(root/"originals.json",out)
print("validated 3 additional 1080p matched photo pairs",flush=True)
