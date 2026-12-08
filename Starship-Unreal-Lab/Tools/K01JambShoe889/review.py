"""Original framing and colour from the stock Shipping camera."""
from pathlib import Path
import json
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate
from K01NoseCheek883.review import digest,capture

BASE='K01BeamFoot888'
roi=(943,565,1046,657)

def main(here=HERE,base=BASE):
    out=plate.EVIDENCE/here.name
    folder=out/'review';folder.mkdir(exist_ok=True);plate.OUT=folder
    old,new=map(capture,(base,here.name))
    selection=Path(plate.read(out/'selected-assets.json')['directory'])
    mesh='SM_K01_ForwardShell829'
    assert plate.read(selection/'recipe.json')['rows'][mesh]['sha256']==digest(here/'model'/(mesh+'.fbx'))
    assert plate.read(out/'playable.json')['bundleSha256']==digest(selection/'mounted/files.json')
    frames={}
    for height in (720,1080):
        b,a=[p/str(height) for p in (old,new)]
        meta=[plate.read(p/'captures.json') for p in (b,a)]
        assert meta[0]['clientSha256']==meta[1]['clientSha256']
        cams=[next(s for s in doc['samples'] if s['file']=='haven-glass.png') for doc in meta]
        assert all(cams[0][k]==cams[1][k] for k in ('camera','rotation','fov','exposure'))
        for folder0 in (a,b):
            check=plate.read(folder0/'phase-110.json')
            assert check['actualPackagedClient'] and check['passed'] and not check['personalSaveAccessed']
        pair=[plate.original(p/'haven-glass.png') for p in (b,a)]
        box=tuple(np.rint(np.array(roi)*height/1080).astype(int))
        l,r=[np.array(im.crop(box),int) for im in pair]
        changed=int(np.sum(np.max(abs(l-r),axis=-1)>12))
        assert changed>20
        frames[height]=dict(changedLocalPixels=changed,files=[digest(p/'haven-glass.png') for p in (b,a)])
    before,after=pair
    local=[('MAIN'+base[-3:]+' · 改前实拍',before.crop(roi)),('MAIN'+here.name[-3:]+' · 改后实拍',after.crop(roi))]
    plate.board('joint-reference.jpg',[('选定设计原图',plate.original(plate.REFERENCE).crop((825,508,917,590))),*local],(316,282),3)
    plate.board('boarding-pair.jpg',[(l,im.crop((346,353,1596,787))) for l,im in [('登船侧 · MAIN'+base[-3:],before),('登船侧 · MAIN'+here.name[-3:],after)]],(840,292),1)
    tiles=[]
    for view,caption in [('side','正侧'),('oblique','斜侧')]:
        for case,label in [(base,'改前'),(here.name,'改后')]:
            path=plate.EVIDENCE/case/'review'/('clay-after-'+view+'.png')
            tiles.append((caption+'灰模 · '+label,plate.original(path)))
    plate.board('clay-pair.jpg',tiles,(416,249),2)
    (folder/'verified.json').write_text(json.dumps(frames,indent=2))
    print(frames)
if __name__=='__main__':
    main()
