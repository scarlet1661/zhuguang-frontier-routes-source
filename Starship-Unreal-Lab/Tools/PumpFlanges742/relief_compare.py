"""Keep the chosen drawing distinct from the unretouched, matched Shipping screenshots."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from compare import LAB, OUT as FIRST, digest, pair, read, triangles

OUT=FIRST/"relief-radius"
ART=OUT/"comparison"
DRAWING=LAB/"Automation/Evidence/C02FlangeStudy/b-refined/b1-b2-detail.png"


def section(root):
    # Trace the exported solid across the same pocket in each model. Measure
    # where the wall leaves its floor and how distance is distributed up the wall.
    row=read(root/"geometry.json")["parts"]["part_01711"]
    p=root/"fbx"/row["lods"][0]["file"]
    a,b,c=triangles(p,p.stem).transpose(1,0,2)
    ab,ac=b-a,c-a
    det=ab[:,1]*ac[:,2]-ab[:,2]*ac[:,1]
    usable=np.abs(det)>1.e-9
    det[~usable]=1.
    cos30=np.cos(np.pi/6)
    offsets=np.arange(0,3.61,.025)
    heights=[]
    for v in offsets:
        dy=8.35*cos30-.5*v-a[:,1]
        dz=8.35*.5+v*cos30-a[:,2]
        j=(dy*ac[:,2]-dz*ac[:,1])/det
        k=(ab[:,1]*dz-ab[:,2]*dy)/det
        hits=usable&(j>=-1.e-8)&(k>=-1.e-8)&(j+k<=1.00000001)
        heights.append((a[:,0]+j*ab[:,0]+k*ac[:,0])[hits].max())
    assert min(np.diff(heights))>-.001
    lo,hi=heights[0],heights[-1]
    x=np.interp(lo+(hi-lo)*np.array([.10,.50,.90]),heights,offsets)
    return dict(sectionRadiusCm=8.35,depthCm=round(hi-lo,3),
                transverseTravel10To50Cm=round(x[1]-x[0],3),
                transverseTravel50To90Cm=round(x[2]-x[1],3))


def reference_sheet(crops):
    w,h=crops[0].size
    ref=Image.open(DRAWING).convert("RGB").crop((922,66,1746,868)).resize((w,h),Image.Resampling.LANCZOS)
    sheet=Image.new("RGB",(3*w+24,h+42),(24,28,32))
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
    for i,(im,label) in enumerate(zip([ref,*crops],["选定的 B2 参考图","第一版 · 实拍","修订版 · 实拍"])):
        x=i*(w+12)
        sheet.paste(im,(x,42))
        draw.text((x+10,6),label,font=font,fill=(234,237,240))
    sheet.save(ART/"reference-and-left-1080.png")


def inspect_view(name,h,roots,manifests):
    paths=[d/name for d in roots]
    hashes=[digest(p) for p in paths]
    assert hashes==[m["images"][name] for m in manifests]
    imgs=[Image.open(p).convert("RGB") for p in paths]
    assert all(im.size==(h*16//9,h) for im in imgs)
    close=name=="pump-withdraw.png"
    regions=([(460,322,572,473),(983,380,1135,588)] if close
             else [(521,280,594,371),(795,307,868,414)])
    counts={}
    for side,rect in zip(("left","right"),regions):
        px=[np.asarray(im.crop(tuple(round(v*h/720) for v in rect)),dtype=np.int16) for im in imgs]
        counts[side]=int((np.abs(px[1]-px[0]).max(2)>12).sum())
        assert counts[side]>0,(h,name,side)
    labels=["第一版 · 实拍","修订版 · 实拍"]
    if h==720 and not close:
        pair([im.crop((508,251,956,451)) for im in imgs],labels,ART/"service-720.png")
    if h==1080 and close:
        left=[im.crop((655,463,941,741)) for im in imgs]
        reference_sheet(left)
        pair([im.crop((1436,550,1764,888)) for im in imgs],labels,ART/"right-1080.png")
    return dict(originalFirstAndRevisedSha256=hashes,changedPixelsAbove12=counts)


def main():
    ART.mkdir(exist_ok=True)
    imported=read(OUT/"reopen.json")
    assert imported==read(OUT/"import.json")
    assert digest(DRAWING)==read(DRAWING.parent/"references.json")["images"][0]["sha256"]
    result=dict(testOnly=True, playerJudgmentPending=True, desktopVersion=741,
                referenceSha256=digest(DRAWING),native=imported,views={})
    result["exportedShoulderSections"]={label: section(root) for label,root in
        (("firstB2",FIRST),("straightFlank",FIRST/"relief-r2"),("rounded",OUT))}
    assert set(read(OUT/"native-ready.json")["products"])=={
        "Content/Wayfarer/Meshes/batch_009_"+key+".uasset" for key in ("part_01702","part_01711")}
    for h in (720,1080):
        roots=[r/"shipping"/str(h) for r in (FIRST,OUT)]
        manifests=[read(d/"captures.json") for d in roots]
        a,b=manifests
        assert b["testOnly"] and a["samples"]==b["samples"] and a["clientSha256"]==b["clientSha256"]
        assert digest(roots[0]/"crew-seed.json")==digest(roots[1]/"crew-seed.json")
        run=read(roots[1]/"phase-110.json")
        assert run["actualPackagedClient"] and run["passed"] and run["presentationMetrics"]["normalEntry"]
        assert not any(run[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
        assert any(c["name"]=="C02 wheel turns 45 degrees and gland stays on the pipe" and c["pass"] for c in run["checks"])
        final=read(roots[1]/"repaired.json")
        assert final["voyage"]["resolved"] and final["voyage"]["event"]=="pump"
        v={name:inspect_view(name,h,roots,manifests) for name in ("pump-ready.png","pump-withdraw.png")}
        result["views"][str(h)]=dict(receipts=v,sha256OfClient=b["clientSha256"],repairRecovered=True)
    (ART/"review.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("Compared the first B2 with the machined pair at both real camera positions.")


if __name__=="__main__":
    main()
