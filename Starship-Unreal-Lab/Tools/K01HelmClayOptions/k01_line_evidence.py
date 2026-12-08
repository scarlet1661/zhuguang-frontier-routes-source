"""Pair the final seated, detail and berth views against the verified working cockpit."""
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from k01_production_evidence import digest, load_json, sheet

previous, current = map(Path, sys.argv[1:3])
result={"renderer":"Blender Cycles", "shippingVerified":False,
        "baselineSHA256":digest(previous/"K01-working-flightdeck.blend"),
        "candidateSHA256":digest(current/"K01-line-flightdeck.blend"),"images":{}}
shots=(("pilot-workspace","原驾驶位"),("over-shoulder","椅后全景"),("look-down","低头看仪表"),
       ("bridge-three-quarter","仪表斜侧"),("knee-service","膝侧进风口"),
       ("heels","脚蹬与跟托"),("demist-service","风挡除雾口"))
for shot,title in shots:
    last=previous/"final-day" if (previous/"final-day"/(shot+".png")).exists() else current/"before"
    new=current/"day"
    a,b=(load_json(path/"cameras.json")[shot] for path in (last,new))
    if a!=b:
        raise ValueError("Camera or sampling changed for "+shot)
    oldpic, newpic=(path/(shot+".png") for path in (last,new))
    sheet(oldpic,newpic,(title+"　上一版",title+"　本轮"),current/(shot+"-pair.jpg"))
    result["images"][shot]={"before":digest(oldpic),"after":digest(newpic),"camera":a}

for label in ("pilot-workspace","bridge-three-quarter"):
    day,after=(current/phase/(label+".png") for phase in ("day","evening"))
    if load_json(current/"day/cameras.json")[label]!=load_json(current/"evening/cameras.json")[label]:
        raise ValueError("Changed camera for dusk "+label)
    sheet(day,after,("白天靠泊","傍晚靠泊　舱内岸电接通"),current/(label+"-light.jpg"))
# Fixed region falls on the bare original floor between the pedals. Exclude
# both pedals and both metal heel trays. Record display-referred luma only.
patch=[689,617,753,648]
def patch_luma(path):
    crop=np.asarray(Image.open(path).convert("RGB").crop(patch),dtype=float)
    y=crop@np.array((.2126,.7152,.0722))
    return {"median":round(float(np.median(y)),2),"p95":round(float(np.percentile(y,95)),2)}
result["inspectionLightRevision"]={"box1440":patch,"metric":"PNG code values, Rec.709 weighted",
        "before":patch_luma(current/"dev/combined/pilot-workspace.png"),
        "after":patch_luma(current/"day/pilot-workspace.png")}
(current/"comparison.json").write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
