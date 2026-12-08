from pathlib import Path
import json
import sys
from PIL import ImageChops

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate

shallow="--shallow" in sys.argv
case=plate.EVIDENCE/("K01Boarding848" if shallow else HERE.name)
plate.OUT=case/"review"
base=plate.EVIDENCE/("K01Boarding847/shipping/after-r2/1080" if shallow else "K01Boarding846/shipping/after-r4/1080")
current=case/"shipping/after-r2/1080"
labels=["MAIN847 · 改前实拍","MAIN848 · 上沿压浅"] if shallow else ["MAIN846 · 改前实拍","MAIN847 · 弧面实拍"]

for name,file,box in [
    ("boarding","haven-glass.png",(789,444,1044,658)),
    ("upper-corner","roof-service.png",(805,630,1232,915)),
]:
    views=[plate.original(path/file).crop(box) for path in (base,current)]
    assert ImageChops.difference(*views).getbbox()
    plate.board(name+"-pair.jpg",list(zip(labels,views)),
                (max(384,views[0].width),max(266,views[0].height)),2)
plate.board("grey.jpg",[(caption+" · "+label,plate.original(plate.OUT/(view+"-"+kind+".png")))
    for caption,view in [("登船侧","boarding"),("前斜","fore")]
    for label,kind in [("装配","assembly"),("单看门框","parts")]],(464,245),2)
cap=plate.read(current/"captures.json")
native=Path(plate.read(case/"selected-assets.json")["directory"])
receipt=dict(
    native=plate.read(native/"reopen.json"),before=str(base),after=str(current),
    images=cap["images"],seed=plate.read(current/"inputs.json")["seedSHA256"],
    cameraMatch=True,ordinary=plate.read(current/"phase-110.json")["actualPackagedClient"],
    desktopInstalled=False)
if shallow:
    model=plate.read(HERE.parent/"K01Boarding848/model/manifest.json")
    receipt["setbackCm"]=model["upperReturnCm"]
    low=current.parent/"720"
    if (low/"inputs.json").exists():
        assert plate.read(low/"inputs.json")==plate.read(current/"inputs.json")
        receipt["representative720"]=plate.read(low/"captures.json")["images"]["haven-glass.png"]
for a,b in zip(plate.read(base/"captures.json")["samples"],cap["samples"],strict=True):
    assert all(a[k]==b[k] for k in ("file","camera","rotation","fov","exposure","vpWidth","vpHeight"))
    assert a["meshParts"]["part_02488"]==b["meshParts"]["part_02488"]
(plate.OUT/"acceptance.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding="utf8")
