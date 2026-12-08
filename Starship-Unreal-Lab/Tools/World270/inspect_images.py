"""Summarize actual saved player frames. Always keep the original Shipping PNGs."""
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw
import numpy as np

OUT=Path(__file__).resolve().parents[2]/"Automation/Evidence/StationViews270-20261031"
def inspect(height):
    status=json.loads((OUT/f"shipping-{height}.json").read_text(encoding="utf-8"))
    assert status["passed"] and status["phases"]==[31,32]
    folder=Path(status["output"])
    report=json.loads((folder/"phase-31.json").read_text(encoding="utf-8-sig"))
    rows=report["presentationMetrics"]["images"]
    stats=[];pairs=[]
    for row in rows:
        with Image.open(folder/row["file"]) as image:
            rgb=np.asarray(image.convert("RGB"))
        scene=rgb[height//5:height*4//5,rgb.shape[1]//5:rgb.shape[1]*4//5]
        stats.append({"file":row["file"],"port":row["port"],"pixelsAbove12":float((scene.max(axis=2)>12).mean()),
                      "lumaMedian":float(np.median(scene@np.array([.2126,.7152,.0722]))),
                      "signTargetReady":row["signTargetReady"],"signProjected":row["signProjected"],
                      "cameraPenetrating":row["cameraPenetrating"]})
    for start in [2,8]:
        on,off=rows[start:start+2]
        assert on["diagnostic"] and off["diagnostic"] and on["crownOn"] and not off["crownOn"]
        assert np.allclose(on["eyeCm"],off["eyeCm"]) and on["forward"]==off["forward"]
        with Image.open(folder/on["file"]) as a,Image.open(folder/off["file"]) as b:
            diff=np.asarray(ImageChops.difference(a.convert("RGB"),b.convert("RGB")))
        roi=diff[height//5:height*4//5,diff.shape[1]//5:diff.shape[1]*4//5]
        pairs.append({"port":on["port"],"sameCamera":True,"scenePixelsChangedOver16":int((roi.max(axis=2)>16).sum()),
                      "fullFrameChangedOver16":int((diff.max(axis=2)>16).sum()),"signPixel":on["signPixel"]})
    telemetry=OUT/f"shipping-lod-{height}.json"
    witnessFolder=folder
    if telemetry.exists():
        diagnostic=json.loads(telemetry.read_text(encoding="utf-8-sig"));assert diagnostic["passed"] and diagnostic["phases"]==[32]
        witnessFolder=Path(diagnostic["output"])
    reopened=json.loads((witnessFolder/"phase-32.json").read_text(encoding="utf-8-sig"))["presentationMetrics"]["images"]
    lod=[]
    if len(reopened)>=13:
        for distance in range(3):
            variants=reopened[1+distance*4:5+distance*4]
            assert [v["forcedLodModel"] for v in variants]==list(range(4))
            assert all(v["lodRange"]==distance and np.allclose(v["eyeCm"],variants[0]["eyeCm"]) and v["forward"]==variants[0]["forward"] for v in variants)
            frames=[]
            for entry in variants:
                with Image.open(witnessFolder/entry["file"]) as im:
                    rgb=np.asarray(im.convert("RGB"),dtype=np.int16)
                    frames.append(rgb[height//4:height*3//4,rgb.shape[1]*3//8:rgb.shape[1]*5//8])
            # Compare on pixels where the forced variants actually disagree to
            # avoid treating an unchanged sky or HUD as proof of an LOD match.
            changed=np.ptp(np.stack(frames[1:]),axis=0).max(axis=2)>12
            errors=[float(np.abs(frames[0]-v)[changed].mean()) if np.any(changed) else None for v in frames[1:]]
            lod.append({"range":distance,"informativePixels":int(changed.sum()),"MAEvsForcedLOD012":errors,
                        "closestPixelMatch":int(np.argmin(errors)) if np.any(changed) else None,
                        "rendererLOD":[v.get("renderThreadProxyLOD") for v in variants],
                        "cookedThresholds":variants[0].get("cookedScreenSizes")})
    glass=None
    if len(reopened)==15:
        on,off=reopened[-2:];assert on["glassView"] and off["glassView"] and on["glassOn"] and not off["glassOn"]
        assert on["eyeCm"]==off["eyeCm"] and on["forward"]==off["forward"]
        with Image.open(witnessFolder/on["file"]) as a, Image.open(witnessFolder/off["file"]) as b:
            diff=np.asarray(ImageChops.difference(a.convert("RGB"),b.convert("RGB")))
            roi=diff[height//5:height*4//5,diff.shape[1]//5:diff.shape[1]*4//5]
            glass={"on":str(witnessFolder/on["file"]),"off":str(witnessFolder/off["file"]),
                   "sameCamera":True,"scenePixelsChangedOver16":int((roi.max(axis=2)>16).sum())}
    board=Image.new("RGB",(1280,774),(14,20,25));draw=ImageDraw.Draw(board)
    indices=[0,6,1,7,2,8]
    for i,index in enumerate(indices):
        row=rows[index];x=(i%2)*640;y=(i//2)*258
        with Image.open(folder/row["file"]) as im:
            im.thumbnail((640,230));board.paste(im,(x+(640-im.width)//2,y+23))
        label=("180 m | default","95 m | chase","Crown | fixed camera")[i//2]
        draw.text((x+12,y+5),row["port"].upper()+"   "+label,fill=(225,234,240))
    board.save(OUT/f"stations-shipping-{height}.jpg",quality=91)
    (OUT/f"image-check-{height}.json").write_text(json.dumps({"source":str(folder),"diagnosticSource":str(witnessFolder),"pixels":stats,"crownPairs":pairs,"lodComparisons":lod,"glass":glass,
        "scope":"Pixel checks on actual Shipping frames. The contact sheet scales screenshots; use originals for readability."},indent=2),encoding="utf-8")
if __name__=="__main__":
    import sys
    inspect(int(sys.argv[1]))
