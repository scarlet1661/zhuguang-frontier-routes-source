"""Compare the original door shoulder against the previous and current mounted meshes."""
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate

case=plate.EVIDENCE/HERE.name
plate.OUT=case/"review"
before=plate.EVIDENCE/"K01Boarding845/shipping/after-r2/1080"
after=case/"shipping/after-r4/1080"
view="haven-glass.png"
reference=plate.original(plate.REFERENCE)
old=plate.original(before/view)
new=plate.original(after/view)
crop=(645,419,1036,668)
plate.board("door-shoulder.jpg",[
    ("选定设计原图",reference.crop((526,357,909,603))),
    ("改前 · MAIN845 实拍",old.crop(crop)),
    ("改后 · MAIN846 实拍",new.crop(crop))],(443,282),3)
plate.board("high-oblique.jpg",[(label,plate.original(folder/"roof-service.png").crop((516,616,1202,917)))
    for label,folder in [("改前 · 俯看肩壳与门柱",before),("改后 · 同机位",after)]],(550,307),2)
plate.board("joint-grey.jpg",[(angle+" · "+label,plate.original(plate.OUT/(v+"-"+part+".png")))
    for angle,v in [("登船侧","boarding"),("前斜","fore")]
    for label,part in [("装配灰模","assembly"),("肩壳与固定门框","parts")]],(492,260),2)
baseline,candidate=[plate.read(d/"captures.json") for d in (before,after)]
assert baseline["clientSha256"]==candidate["clientSha256"]
for a,b in zip(baseline["samples"],candidate["samples"],strict=True):
    assert all(a[k]==b[k] for k in ("file","camera","rotation","fov","exposure","vpWidth","vpHeight"))
mesh=plate.read(HERE/"model/manifest.json")
receipt=dict(baseline=str(before),candidate=str(after),scene="启明港",clientSha256=candidate["clientSha256"],
             cameras=[{k:r[k] for k in ("file","camera","rotation","fov","exposure")} for r in candidate["samples"]],
             beforeImages=baseline["images"],afterImages=candidate["images"],
             meshes={k:row["sha256"] for k,row in mesh["parts"].items()},
             installedOnDesktop=False)
(plate.OUT/"acceptance.json").write_text(json.dumps(receipt,indent=2,ensure_ascii=False),encoding="utf8")
