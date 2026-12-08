"""Locate catalogue stars in unmagnified flight screenshots using the logged body bearings."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
from PIL import Image

LAB=Path(__file__).resolve().parents[2]
E=LAB/"Automation/Evidence"
ART=LAB.parent/"Starship-Interior/artifacts/gameplay-art/ART-WORLD-01-system-foundation-v1/staging-p0"

def read(file):
    return json.loads(file.read_text("utf-8-sig"))

def camera_basis(disks,centres):
    # Body centres are fixed. Subtraction removes the unknown camera origin.
    # The orthogonal fit also supports a change of handedness.
    system=np.array([centres[d["id"]] for d in disks])
    cam=np.array([np.array(d["cameraRay"])*d["distanceM"] for d in disks])
    x=system-system.mean(axis=0);y=cam-cam.mean(axis=0)
    u,_,vt=np.linalg.svd(x.T@y)
    basis=u@vt
    assert np.max(np.abs(x@basis-y))<2., "Frame metadata does not define a common sky"
    return basis

def visible_points(grey,points,external):
    h,w=grey.shape
    fine=[]
    for idx,x,y in points:
        x,y=int(round(x)),int(round(y))
        if not ((.08 if external else .23)*w<x<.71*w and .15*h<y<(.68 if external else .56)*h):continue
        # Use the same dark, locally even sky and the same contrast test for
        # both the catalogue and the displaced control. Avoid panel edges.
        cut=grey[y-9:y+10,x-9:x+10]
        med=np.median(cut)
        if med>55 or np.percentile(cut,90)-np.percentile(cut,10)>10:continue
        def peak(dx,dy):
            return float(grey[y+dy-2:y+dy+3,x+dx-2:x+dx+3].max()-med)
        fine.append((int(idx),peak(0,0),peak(-7,5),peak(7,-5)))
    return fine

def review(height, phases):
    state=read(E/"World279-20261101"/f"shipping-{height}.json")
    root=Path(state["output"])
    cat=read(ART/"data/starfield-catalog.json")["stars"]
    atlas=ART/"textures/T_W01_StarField_equirect.png"
    assert hashlib.sha256(atlas.read_bytes()).hexdigest()=="d67489ca172e217c05eb6cdb11c1544abccea3cd433fd771ff51cc50fc1da16f"
    stars=np.array([s["d"] for s in cat if s["m"]<=4.])
    centres={b["id"]:b["centerMetres"] for b in read(ART/"data/system-layout.json")["proposed"]["bodies"]}
    rows=[]
    for phase in phases:
        data=read(root/f"phase-{phase}.json")
        assert data["passed"] and data["actualPackagedClient"] and not data["personalSaveAccessed"]
        for shot in data["presentationMetrics"]["images"]:
            info=shot["world278"]
            if not info["valid"]:continue
            basis=camera_basis(info["disks"],centres)
            rays=stars@basis;front=rays[:,0]>.25
            with Image.open(root/shot["file"]) as im:
                w,h=im.size
                assert [w,h]==state["resolution"]
                grey=np.asarray(im.convert("RGB"))@np.array([.2126,.7152,.0722])
            focal=w*.5/np.tan(np.deg2rad(info["horizontalFovDeg"]*.5))
            visible=rays[front]
            sample=visible_points(grey,zip(np.flatnonzero(front),w*.5+focal*visible[:,1]/visible[:,0],h*.5-focal*visible[:,2]/visible[:,0]),shot["external"])
            hits=[r[0] for r in sample if r[1]>=8]
            rows.append(dict(file=shot["file"],view="chase" if shot["external"] else "cockpit",phase=shot["phase"],
                       time=shot["time"],tested=len(sample),catalogueHits=len(hits),catalogueIds=hits,
                       controlHits=[sum(r[col]>=8 for r in sample) for col in (2,3)]))
    return dict(source=str(root),height=height,rows=rows,method="Magnitude <=4, rendered peak >=8 display luma levels over median in a 5x5 aperture. Compare two offset apertures on each same dark, even patch. Counts are positive matches only, not the total number of stars visible.")

if __name__=="__main__":
    height=int(sys.argv[1])
    report=review(height,[int(p) for p in sys.argv[2:]] or [35,36])
    dest=E/"Flight286-20261101"
    dest.mkdir(exist_ok=True)
    (dest/f"stars-{height}.json").write_text(json.dumps(report,indent=2),"utf8")
    for r in report["rows"]:print(r["file"],r["phase"],r["view"],r["tested"],r["catalogueHits"],r["controlHits"])
