"""Match original entry frames and verify the fixed rail's clearance from the working gear."""
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01BoardingGrip980.model import out as model,ev,key
from K01NoseSkid976.review import panel
from Workflow.shared_markdown import replace_section
read=lambda p:json.loads(p.read_bytes())
root=model.parent
review=root/"review"
dest=Path(read(root/"selected-assets.json")["directory"])
before=ev/"K01DoorLeaf974/shipping/5832e640dc82/entry/1080"
after=root/"shipping"/dest.name/"entry/1080"

def clearances():
    lab=ev.parents[1]
    stock=read(lab/"SourceData/import-manifest.json")["parts"]
    bind=read(lab/"SourceData/runtime-bindings.json")
    nodes={r["source"]:r for r in bind["nodes"]}
    parents={r["id"]:r["parent"] for r in nodes.values()}
    attachments={r["actor"]:r["node"] for r in bind["actors"]}
    def belongs(part,groups):
        part=attachments.get(part,part)
        while part:
            if part in groups:return True
            part=parents.get(part)
        return False
    motion=bind["motion"]
    door=motion["doors"][1]
    door_nodes={nodes[tag]["id"] for tag in door["panels"]}
    rootmat=np.array(nodes[door["id"]]["world"]).reshape(4,4)
    # In the existing mechanism the two panels translate on local UE Y = Unity X.
    # This parent maps that axis to ship X. Allow the tiny float residual along ship Y.
    y_drift=abs(rootmat[0,0])*(1.5*door["halfWidth"]+.05)*100
    envelope=read(model/"fit.json")["boundsCm"]
    app=read(ev/"K01DoorLeaf974/model/manifest.json")["parts"]
    reach=[]
    for r in stock:
        if belongs(r["id"],door_nodes):
            candidate=app.get("batch_005_"+r["id"])
            forward=r["boundsMax"][1] if candidate is None else candidate["boundsLocalCm"][1][1]+candidate["pivotCm"][1]
            reach.append(forward)
    assert len(reach)>=14 and y_drift<.001
    door_gap=envelope[0][1]-max(reach)-y_drift
    boarding=motion["boarding"]
    rail_ids={nodes[tag]["id"] for entry in boarding["railSets"] for tag in [entry["grip"],*entry["pivots"]]}
    rail_ids.add(nodes[boarding["backRail"]]["id"])
    rows=read(ev/"K01Access954/model/manifest.json")["parts"]
    gaps=[]
    for r in stock:
        if belongs(r["id"],rail_ids):
            current=rows.get("batch_002_"+r["id"])
            if current:
                lo,hi=np.array(current["boundsLocalCm"])+current["pivotCm"]
            else:lo,hi=np.array([r["boundsMin"],r["boundsMax"]])
            gap=np.maximum.reduce([np.array(envelope[0])-hi,lo-envelope[1],np.zeros(3)])
            gaps.append((float(np.linalg.norm(gap)),r["id"]))
    assert len(gaps)>=13 and door_gap>15 and min(gaps)[0]>20
    return dict(doorFullTravelYBoundCm=door_gap,extendedStairRailBoxBoundCm=min(gaps)[0],nearestRail=min(gaps)[1])

def main():
    a,b=[read(d/"capture_summary.json") for d in (before,after)]
    for k in ("binarySha256","localEye","localAim","fov","seedSha256","height"): assert a[k]==b[k]
    assert read(dest/"create.json")==read(dest/"reopen.json")
    info=read(root/"playable.json")
    assert Path(info["launcher"]).is_file() and not info["installedOnDesktop"]
    for x,y in zip(a["samples"],b["samples"],strict=True):
        for k in ("file","camera","rotation","fov","exposure","extension","parts"):assert x[k]==y[k]
    phase=read(after/"phase-110.json")
    assert phase["actualPackagedClient"] and phase["passed"] and not phase["personalSaveAccessed"]
    checks=phase["presentationMetrics"]["checks382"]
    gaps=[s["clearGapCm"] for s in checks if "clearGapCm" in s]
    assert np.allclose(gaps,[0,9.025],atol=.08)
    name="leaf-opening.png"
    titles=("原机位 · 改前实拍","B · 隔离版实拍")
    for file,box,width in [("entry-pair.jpg",(1330,201,1920,850),460),("entry-full.jpg",None,750)]:
        panel(review/file,[(title,d/name,box) for title,d in zip(titles,(before,after))],width)
    panel(review/"grey-views.jpg",[(label,review/("grey-"+tag+".png"),None) for tag,label in
          (("face","正面 · 固定门柱"),("oblique","斜侧 · 回弯与脚座"),("back","背面 · 单独看扶手"))],335)
    box=(1625,278,1782,735)
    pics=[np.asarray(Image.open(d/name).convert("RGB").crop(box),int) for d in (before,after)]
    diff=np.abs(pics[0]-pics[1]).max(2)
    count=int((diff>15).sum());assert count>2000,count
    result=dict(**clearances(),native=read(dest/"reopen.json")[key],
                grip=read(model/"fit.json"),observedDoorGapsCm=gaps,matchedExposure=b["samples"][0]["exposure"],
                changedPixelsInGripROI=count,before=str(before/name),after=str(after/name),launcher=info["launcher"])
    (review/"verification.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    print({k:v for k,v in result.items() if k.endswith("Cm")},count)
    replace_section(ev.parents[2]/"Starship-Interior/docs/并行开发.md","## MAIN980 ·","## MAIN979 ·",
            "## MAIN980 · 红隼登船口斜置回弯扶手 B（隔离）\n\n玩家确认 MAIN979 机鼻护板。在该版固定船壳右门柱增加 B 扶手，弯管两端按柱面收脚，原有三角与材质保留。原登梯机位 1080p 普通 Shipping 闭门及初开两帧通过，复用 MAIN974 同机位改前；侧向开门全程与扶手的保守间隔 %.1f cm，舷梯展开时栏杆的包围盒间隔至少 %.1f cm。原片、多视角灰模和对照见 Automation/Evidence/K01BoardingGrip980/review，同级 playable.json 为隔离入口。\n\n"%(result["doorFullTravelYBoundCm"],result["extendedStairRailBoxBoundCm"]))

if __name__=="__main__": main()
