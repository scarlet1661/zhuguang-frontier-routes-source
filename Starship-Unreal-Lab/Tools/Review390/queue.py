"""Queue current-hash ordinary Shipping checks, without starting a GPU client."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;LAB=HERE.parents[1];E=LAB/'Automation/Evidence/Review390'
sys.path.insert(0,str(HERE));import publish
sys.path.insert(0,str(HERE.parent/'Workflow'));import gpu_queue as q
publish.configure();digest=publish.identity();db=q.connect(q.DB)
jobs=[]
try:
    for lane,heights in (('input390',(720,1080)),('flight390',(720,1080)),('freight390',(1080,))):
        for h in heights:
            name=f'{lane}/{h}';i=q.enqueue(db,name,390,digest);jobs.append(dict(id=i,lane=name,sha256=digest))
finally:db.close()
q.write(E/'pending-captures.json',dict(task='MAIN390',clientSHA=digest,jobs=jobs,
    views=publish.SHOTS,heights=[720,1080],focusCheck='phase114 title cancel/keyboard, legacy-pane double click and paused/result controls; phase112 existing patch cancellation/Space regression',
    review='Inspect the new same-hash originals individually, then review.py terminal and review.py flight. No MAIN388 image substitution.',
    guards='No player games; continuous 20 seconds GPU <=15%; normal token, RenderOffScreen, no OS input/window/UAC; independent saves only',
    after='publish.py install then desktop.ps1 after all five receipts and both visual reviews pass; editor separately build/install/VerifyClient',graphicalTestStarted=False))
print(json.dumps(jobs,ensure_ascii=False))
