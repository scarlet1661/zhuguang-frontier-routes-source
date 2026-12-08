"""Read real normal-preview on/off viewport pairs. Retain camera and effect metadata."""
from pathlib import Path
import json
import numpy as np
from PIL import Image

OUT=Path(__file__).resolve().parents[2]/"Automation/Evidence/Flight286-20261101/normal"

def read(p):return json.loads(p.read_text("utf-8-sig"))

def luminance(img):
    rgb=np.asarray(img.convert("RGB"),dtype=np.float32)/255
    linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    return linear@np.array([.2126,.7152,.0722])

def main(output, height):
    run=read(output/f"flight{height}.json");root=Path(run["output"])
    assert run["passed"] and run["phases"]==[28,29] and run["pid"] is None
    security=read(root/"security-after.json")
    assert security["readable"] and not security["uacEventCount"] and not security["firewallEvents"]
    rows={}
    for phase in (28,29):
        report=read(root/f"phase-{phase}.json")
        assert report["passed"] and report["actualPackagedClient"] and not report["personalSaveAccessed"]
        meta={s["file"]:s for s in report["presentationMetrics"]["images"]}
        for i in range(9 if phase==28 else 10):
            key=f"flight-{phase}-{i:02d}"
            off,on=[f"{key}-{v}.png" for v in ("off","on")]
            with Image.open(root/off) as a,Image.open(root/on) as b:
                assert a.size==b.size==(height*16//9,height)
                diff=luminance(b)-luminance(a)
            w,h=height*16//9,height
            def region(x,y,xx,yy):
                patch=diff[int(y*h):int(yy*h),int(x*w):int(xx*w)]
                return dict(meanPositive=float(np.maximum(patch,0).mean()),absP95=float(np.percentile(abs(patch),95)),
                            fractionOverPoint005=float((patch>.005).mean()))
            fx=meta[on]["fx"]
            rows[key]=dict(view=meta[on]["view"],phase=meta[on]["phase"],world=region(0,0,1,1),
                windowPatch=region(.26,.12,.70,.55),statusCardInterior=region(.025,.041,.195,.065),
                comparison=meta[off]["fx"]["comparisonHidden"] and not fx["comparisonHidden"],
                atmosphere=fx["atmosphere"],markers=len(fx["markers"]))
    assert all(r["comparison"] for r in rows.values())
    result=dict(rows=rows,source=str(root),scope="Real accelerated-state optical pairs; positive on minus off after sRGB decoding. Other sky layers remain present on both frames.")
    (output/f"paired-pixels-{height}.json").write_text(json.dumps(result,indent=2),"utf8")
    for k,r in rows.items():
        print(k,r["phase"],r["view"],r["atmosphere"],r["markers"],round(r["world"]["meanPositive"],5),round(r["windowPatch"]["meanPositive"],5))

if __name__=="__main__":
    import sys
    main(OUT.with_name("normal-r2") if "--daylight" in sys.argv else OUT,720 if "720" in sys.argv else 1080)
