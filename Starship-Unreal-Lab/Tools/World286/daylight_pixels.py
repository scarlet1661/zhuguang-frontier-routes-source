"""Compare the same unobstructed sky windows in normal Shipping before/after daylight attenuation."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageFilter

OUT=Path(__file__).resolve().parents[2]/"Automation/Evidence/Flight286-20261101"

def measure(folder,name,height):
    with Image.open(folder/name) as im:
        w,h=im.size
        assert h==height
        # These windows exclude the corner UI, centre sight and silhouette
        # in the specified fixed surface / seated views.
        crop=im.convert("L").crop((round(w*.28),round(h*.14),round(w*.70),round(h*.39)))
    luma=np.asarray(crop,np.int16)
    high=luma-np.asarray(crop.filter(ImageFilter.GaussianBlur(4*h/1080)),np.int16)
    # Count distinct peaks, not every pixel in the same small light.
    coords=np.argwhere(high>=6)
    coords=coords[np.argsort(high[tuple(coords.T)])[::-1]]
    taken=np.zeros(luma.shape,bool)
    peaks=[]
    for y,x in coords:
        if taken[y,x] or min(y,x,luma.shape[0]-1-y,luma.shape[1]-1-x)<6:continue
        peaks.append([int(x),int(y),int(high[y,x])])
        taken[y-5:y+6,x-5:x+6]=True
    return dict(count=len(peaks),medianDisplayLuma=float(np.median(luma)),strongest=peaks[:12])

def main():
    report={}
    for ident,h in (("normal",1080),("normal-r2",1080),("normal-r2",720)):
        status=json.loads((OUT/ident/f"flight{h}.json").read_bytes());assert status["passed"]
        folder=Path(status["output"])
        report[f"{ident}-{h}"]={key:measure(folder,name,h) for key,name in (
            ("agriDay","flight-29-07-on.png"),("airlessMine","flight-29-09-on.png"),("cruiseCockpit","flight-28-02-on.png"))}
    (OUT/"daylight-pixels.json").write_text(json.dumps(report,indent=2),"utf8")
    for k,row in report.items():print(k,{name:(v["count"],v["medianDisplayLuma"]) for name,v in row.items()})

if __name__=="__main__":main()
