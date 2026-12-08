"""Review the user's exact oblique-view crop against the selected wide frame."""
from pathlib import Path
import json
import sys
from PIL import Image
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Outer862.review import plate,frame

if __name__=='__main__':
    shots=[frame('K01Bend861'),frame(HERE.name)]
    keys=('camera','rotation','fov','exposure','vpWidth','vpHeight')
    assert all(shots[0][1][k]==shots[1][1][k] for k in keys)
    assert shots[0][2]==shots[1][2]
    r=plate.EVIDENCE/HERE.name/'review'
    plate.OUT=r
    names=('MAIN861 · 改前','MAIN863 · 改后')
    for name,box,size in [('pointed-corner',(486,639,630,761),(360,305)),('oblique-pair',(410,222,1700,934),(780,430))]:
        pics=[(label,shot[0].crop(box).resize(size,Image.Resampling.LANCZOS)) for label,shot in zip(names,shots)]
        plate.board(name+'.jpg',pics,size,2)
    plate.board('three-views.jpg',[(label+' · 灰模',plate.original(r/('assembly-'+view+'.png')))
                 for view,label in [('quarter','斜前'),('front','正前'),('overhead','俯斜')]],(450,307),3)
    owners=('part_01838','part_01839','part_02460','part_02462')
    counts=[]
    for case in ('K01Bend861',HERE.name):
        labels=np.array(plate.read(r/(case+'-tags.json')))
        owner=labels[np.load(r/(case+'-hits.npy'))]
        counts.append(int(np.isin(owner,owners).sum()))
    raw=[]
    for case in ('K01Bend861',HERE.name):
        root=plate.EVIDENCE/case
        asset=Path(plate.read(root/'selected-assets.json')['directory']).name
        source=root/'detail'/('after-'+asset)
        raw.append(dict(path=str((source/'windshield-close.png').relative_to(plate.EVIDENCE)),
                        sha256=plate.read(source/'captures.json')['images']['windshield-close.png']))
    capture=dict(camera={k:shots[0][1][k] for k in keys},clientSha256=shots[0][2],rawFrames=raw,
                 crop=[486,639,630,761],oldExposedTrimFirstHits=counts,totalSampledPixels=122*144)
    (r/'capture-review.json').write_text(json.dumps(capture,indent=2),encoding='utf8')

