"""Compare the boarding-side original frames at identical pixel coordinates."""
from pathlib import Path
import json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate
from K01NoseCheek883.review import capture,digest
BASE='K01RubRail887';out=plate.EVIDENCE/HERE.name
def main():
    folder=out/'review';folder.mkdir(exist_ok=True);plate.OUT=folder
    before,after=[capture(case) for case in (BASE,HERE.name)]
    selected=Path(plate.read(out/'selected-assets.json')['directory'])
    mesh='SM_K01_ForwardShell829'
    assert digest(HERE/'model'/(mesh+'.fbx'))==plate.read(selected/'recipe.json')['rows'][mesh]['sha256']
    assert digest(selected/'mounted/files.json')==plate.read(out/'playable.json')['bundleSha256']
    roi=(943,565,1046,657)
    report={}
    for height in [720,1080]:
        q=[p/str(height) for p in (before,after)]
        snapshots=[plate.read(p/'captures.json') for p in q]
        assert snapshots[0]['clientSha256']==snapshots[1]['clientSha256']
        samples=[next(x for x in frame['samples'] if x['file']=='haven-glass.png') for frame in snapshots]
        assert all(samples[0][key]==samples[1][key] for key in ['camera','rotation','fov','exposure'])
        for p in q:
            receipt=plate.read(p/'phase-110.json')
            assert receipt['actualPackagedClient'] and receipt['passed'] and not receipt['personalSaveAccessed']
        imgs=[plate.original(p/'haven-glass.png') for p in q]
        delta=np.max(abs(np.asarray(imgs[0],int)-np.asarray(imgs[1],int)),axis=2)>12
        x,y,r,b=np.round(np.array(roi)*height/1080).astype(int)
        changed=int(delta[y:b,x:r].sum())
        assert changed>20
        report[height]=dict(camera=samples[0]['camera'],fov=samples[0]['fov'],exposure=samples[0]['exposure'],originalFiles=[digest(p/'haven-glass.png') for p in q],changedPixelsInCrop=changed)
    a,b=imgs
    plate.board('jamb-reference.jpg',[('选定设计原图',plate.original(plate.REFERENCE).crop((825,508,917,590))),('MAIN887 · 改前实拍',a.crop(roi)),('MAIN888 · 改后实拍',b.crop(roi))],(316,282),3)
    plate.board('boarding-pair.jpg',[(label,im.crop((346,353,1596,787))) for label,im in [('登船侧 · MAIN887',a),('登船侧 · MAIN888',b)]],(790,275),1)
    plate.board('clay-pair.jpg',[(caption+' · '+label,plate.original(folder/('clay-'+state+'-'+view+'.png'))) for view,caption in [('side','正侧灰模'),('oblique','斜侧灰模')] for state,label in [('before','改前'),('after','改后')]],(416,249),2)
    (folder/'verified.json').write_text(json.dumps(report,indent=2))
    print(report)
if __name__=='__main__':main()
