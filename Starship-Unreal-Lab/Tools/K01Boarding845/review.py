"""Present original gameplay pixels at matching crops; the reference has its own camera."""
from pathlib import Path
import sys
import json

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate

case=plate.EVIDENCE/HERE.name
plate.OUT=case/"review"
before=plate.EVIDENCE/"K01Boarding844/shipping/after/1080"
after=case/"shipping/after-r2/1080"
old,new=[plate.original(p/"haven-glass.png") for p in (before,after)]
reference=plate.original(plate.REFERENCE)
labels=["选定设计图","MAIN844 · 改前实拍","MAIN845 · 改后实拍"]
def three(name,ref,screen,size):
    views=[reference.crop(ref),old.crop(screen),new.crop(screen)]
    plate.board(name,list(zip(labels,views)),size,3)

three("door-compare.jpg",(660,382,912,594),(776,432,1021,658),(365,325))
three("left-jamb.jpg",(686,395,759,589),(822,454,889,635),(235,388))
plate.board("oblique.jpg",[(name,plate.original(p/"roof-service.png").crop((740,559,1470,930)))
            for name,p in zip(labels[1:],(before,after))],(525,267),2)
plate.board("clay-views.jpg",[(view+" · "+caption,plate.original(plate.OUT/(direction+"-"+kind+".png")))
            for direction,view in [("boarding","登船侧"),("fore","前斜")]
            for kind,caption in [("assembly","船壳装配"),("parts","门框和内衬")]],(490,259),2)
mesh=plate.read(HERE/"model/manifest.json")
metrics=[plate.read(p/"captures.json") for p in (before,after)]
package=Path(plate.read(case/"selected-assets.json")["directory"])
check=dict(model={k:v for k,v in mesh.items() if k!="parts"},
           reopened=plate.read(package/"reopen.json"),files={p:{state:r["images"][p]
           for state,r in zip(["before","after"],metrics)} for p in metrics[0]["images"]},
           client=metrics[1]["clientSha256"],installedOnDesktop=False)
(plate.OUT/"acceptance.json").write_text(json.dumps(check,indent=2),encoding="utf8")
