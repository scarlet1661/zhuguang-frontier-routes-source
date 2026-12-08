"""Compare actual Mining Shipping frames with fixed camera, light and TSR."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

LAB=Path(__file__).resolve().parents[2]
RUN=LAB/"Automation/Evidence/MineMaterial284-20261101"
ART=LAB.parent/"Starship-Interior/artifacts/gameplay-art/ART-WORLD-03-mining-surroundings-v1"
LUMA=np.array([.2126,.7152,.0722])


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def pond_mask(width,height,eye,fov):
    obj=ART/"staging-p0/obj/SM_W03_GroundPaint.obj"
    vertices=[]
    faces=[]
    slot=""
    for line in obj.read_text().splitlines():
        token=line.split()
        if token[:1]==["v"]:
            x,y,z=map(float,token[1:4])
            vertices.append([y*100,x*100,z*100])
        elif token[:1]==["usemtl"]:slot=token[1]
        elif token[:1]==["f"] and slot=="MI_AGP005B_VPond":
            faces.append([int(i)-1 for i in token[1:]])
    assert len(faces)==3
    eye=np.asarray(eye)
    forward=np.array([23000,-9500,-2500])-eye
    forward=forward/np.linalg.norm(forward)
    right=np.cross([0,0,1.],forward);right/=np.linalg.norm(right)
    up=np.cross(forward,right)
    mask=Image.new("L",(width,height))
    draw=ImageDraw.Draw(mask)
    focal=width/(2*np.tan(np.deg2rad(fov)/2))
    for face in faces:
        relative=np.array(vertices)[face]-eye
        depth=relative@forward
        assert (depth>0).all()
        xy=np.column_stack((width/2+focal*(relative@right)/depth,height/2-focal*(relative@up)/depth))
        draw.polygon([tuple(p) for p in xy],fill=255)
    return np.asarray(mask)>0, np.asarray(mask.filter(ImageFilter.MinFilter(7)))>0


def compare(a,b):
    delta=np.abs(a-b)
    return dict(meanRGBLevels=float(delta.mean()),p95RGBLevels=float(np.percentile(delta,95)))


def detail_correlation(a,b):
    # Different lighting can change the overall rock tone. Compare the spatial
    # contrast of the texture as well, on the same lit patch and the same grid.
    def detail(img):
        grey=img@LUMA
        return grey[2:-2,2:-2]-(grey[2:-2,:-4]+grey[2:-2,4:]+grey[:-4,2:-2]+grey[4:,2:-2])*.25
    aa,bb=detail(a),detail(b)
    if aa.std()<1e-8 or bb.std()<1e-8:return None
    return float(np.corrcoef(aa.ravel(),bb.ravel())[0,1])


def measure(height,revised=False):
    current=RUN.with_name("MineMaterial285-20261101") if revised else RUN
    label="mine285" if revised else "mine284"
    state=read(current/f"shipping-{height}.json")
    assert state["passed"] and state["actualGameViewport"]
    root=Path(state["out"])
    phase=read(root/"phase-37.json")
    assert phase["actualPackagedClient"] and phase["passed"] and not phase["personalSaveAccessed"]
    all_shots=phase["presentationMetrics"]["images"]
    shots=[s for s in all_shots if "switchFrame" not in s]
    assert [s["file"] for s in shots]==[f"{label}-{i:02d}.png" for i in range(13 if revised else 11)]
    assert [s["frame"] for s in shots[:11]]==[0,0,0,0,0,1,2,0,1,2,0]
    assert [s["localSampling"] for s in shots[:11]]==[False]*7+[True]*4
    assert np.allclose([s["roughness"] for s in shots[:4]],[.2,.35,.50,.2])
    assert np.ptp([s["sunIntensity"] for s in shots])<1e-5 and all(abs(s["elevation"]-19.04477)<.001 for s in shots)
    w,h=state["resolution"]
    pond,inner=pond_mask(w,h,shots[0]["siteEye"],shots[0]["fov"])
    def load(i):
        with Image.open(root/shots[i]["file"]) as image:
            assert image.size==(w,h)
            return np.asarray(image.convert("RGB"),np.int16)
    pond_rows=[]
    for i in ([0,1,2,3,11] if revised else range(4)):
        p=load(i)[pond]
        core=load(i)[inner]
        values=core@LUMA
        pond_rows.append(dict(file=shots[i]["file"],roughness=shots[i]["roughness"],coveragePixels=len(p),
            nearWhite=float((p.min(axis=1)>=250).mean()),nearWhiteInterior=float((core.min(axis=1)>=250).mean()),
            interiorLumaP10P50P90=np.percentile(values,[10,50,90]).tolist(),interiorOver230=float((values>=230).mean())))
    # This crop stays on the near rock face, clear of terrain edges and UI.
    roi=[round(.475*w),round(.45*h),round(.66*w),round(.67*h)]
    rocks=[load(i)[roi[1]:roi[3],roi[0]:roi[2]] for i in range(4,11)]
    comparisons={}
    for name,i,j in (("oldTranslation",0,1),("oldTurn",0,2),("localTranslation",3,4),("localTurn",3,5),("localRepeat",3,6)):
        assert np.linalg.norm(np.subtract(shots[4+i]["siteEye"],shots[4+j]["siteEye"]))<.1
        comparisons[name]=dict(**compare(rocks[i],rocks[j]),detailCorrelation=detail_correlation(rocks[i],rocks[j]))
    switch=[]
    if revised:
        assert shots[11]["roughness"]==.5 and shots[11]["localSampling"] and shots[12]["playerChase"]
        rows=[s for s in all_shots if "switchFrame" in s]
        assert [s["switchFrame"] for s in rows]==list(range(1,9))
        assert np.all(np.diff([s["historyFrames"] for s in rows])==1)
        for s in rows:
            with Image.open(root/s["file"]) as img:
                grey=np.asarray(img.convert("RGB").crop(roi))@LUMA
            switch.append(dict(file=s["file"],median=float(np.median(grey)),visibleFraction=float((grey>12).mean()),std=float(grey.std())))
    correlations=[comparisons[k]["detailCorrelation"] for k in ("localTranslation","localTurn","localRepeat")]
    readable=all(value is not None and value>.85 for value in correlations)
    visual=readable and all(row["visibleFraction"]>.95 and row["std"]>2 for row in switch)
    return dict(folder=str(root),resolution=[w,h],checks=len(phase["checks"]),stage=phase["stage"],pond=pond_rows,
                repeatedBaseline=compare(load(0)[inner],load(3)[inner]),rockCrop=roi,rock=comparisons,firstSwitchFrames=switch,
                rockVisualPassed=visual,readyWaitFrames=phase["presentationMetrics"].get("materialReadyWaitFrames"))


if __name__=="__main__":
    import sys
    height=int(sys.argv[1])
    revised=sys.argv[2:]==["--staged"]
    report=measure(height,revised)
    dest=LAB/"Automation/Evidence/MineMaterial285-20261101"
    dest.mkdir(exist_ok=True)
    name=("staged-" if revised else "")+f"pixels-{height}.json"
    (dest/name).write_text(json.dumps(report,indent=2,allow_nan=False),"utf8")
    print(json.dumps(report,indent=1))
