from pathlib import Path
import json
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate

case=plate.EVIDENCE/HERE.name
before=plate.EVIDENCE/"K01Boarding848/shipping/after-r2/1080"
after=case/"shipping/after-r2/1080"
plate.OUT=case/"review"
items=[
    ("shoulder-corner.jpg","haven-glass.png",(811,449,908,529),(388,320)),
    ("boarding-pair.jpg","haven-glass.png",(738,406,1076,675),(406,323)),
    ("roof-pair.jpg","roof-service.png",(805,630,1232,915),(427,285))]
for output,name,box,size in items:
    images=[plate.original(path/name).crop(box) for path in (before,after)]
    assert np.any(np.array(images[0])!=np.array(images[1]))
    plate.board(output,list(zip(["MAIN848　改前实拍","MAIN849　改后实拍"],images)),size,2)
plate.board("grey.jpg",[(description+"　·　"+label,plate.original(plate.OUT/(view+"-"+kind+".png")))
    for view,description in [("boarding","登船侧"),("fore","前斜")]
    for kind,label in [("assembly","装配灰模"),("parts","两件接面")]],(456,241),2)
a,b=[plate.read(p/"captures.json") for p in (before,after)]
for i,j in zip(a["samples"],b["samples"],strict=True):
    assert all(i[k]==j[k] for k in ("file","camera","rotation","fov","exposure","vpWidth","vpHeight"))
sav=plate.read(after/"phase-110.json")
assert sav["actualPackagedClient"] and not sav["personalSaveAccessed"]
report=dict(originalCrop1080=[825,468,878,508],images={"before":a["images"],"after":b["images"]},
            camerasMatched=True,save=plate.read(after/"inputs.json")["seedSHA256"],
            selected=plate.read(case/"selected-assets.json")["directory"],installedOnDesktop=False)
(plate.OUT/"acceptance.json").write_text(json.dumps(report,indent=2),encoding="utf8")
