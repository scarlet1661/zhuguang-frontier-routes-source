"""Pair unchanged camera projections and retain provenance for the instrument assembly."""
import json
from pathlib import Path
import sys

from k01_production_evidence import digest, load_json, sheet


old, new = map(Path, sys.argv[1:3])
records = {}
shots = [("over-shoulder","椅后全景",old/"day"),("look-down","驾驶位低头",old/"day"),
         ("pilot-workspace","同一坐姿看两侧操纵台",new/"before"),
         ("port-working","推力台近景",new/"before"),("wing-handover","左副台与主屏接点",new/"before")]
for shot, title, source in shots:
    before_record=load_json(source/"cameras.json")[shot]
    after_record=load_json(new/"final-day"/"cameras.json")[shot]
    for field in ("eye","matrix","horizontalFov","width","samples"):
        if before_record[field] != after_record[field]:
            raise RuntimeError(f"{shot}: {field} changed")
    before=source/(shot+".png")
    after=new/"final-day"/(shot+".png")
    sheet(before,after,(title+"　上一版",title+"　本轮"),new/(shot+"-pair.jpg"))
    records[shot]={"before":digest(before),"after":digest(after),"camera":after_record}
out={"baseline":digest(old/"K01-production-helm.blend"),
     "revision":digest(new/"K01-working-flightdeck.blend"),"images":records,
     "mode":"Blender Cycles native renders in the isolated assembly","shippingVerified":False}
(new/"comparison.json").write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf8")
