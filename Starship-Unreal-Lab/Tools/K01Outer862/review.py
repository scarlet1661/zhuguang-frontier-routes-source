"""Pair the held Shipping view; measure the pale land along normals to its fixed black edge."""
from pathlib import Path
import json
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Brow852.review import plate,sha

def frame(case):
    root=plate.EVIDENCE/case
    asset=Path(plate.read(root/'selected-assets.json')['directory'])
    cap=root/'detail'/('after-'+asset.name)
    book=plate.read(cap/'captures.json')
    shot=next(s for s in book['samples'] if s['file']=='windshield-close.png')
    path=cap/shot['file']
    assert sha(path)==book['images'][path.name]
    assert plate.read(asset/'import.json')==plate.read(asset/'reopen.json')
    assert sha(asset/'mounted/files.json')==plate.read(root/'playable.json')['bundleSha256']
    return plate.original(path),shot,book['clientSha256']

if __name__=='__main__':
    plate.OUT=plate.EVIDENCE/HERE.name/'review'
    shots=[frame(c) for c in ('K01Bend861',HERE.name)]
    assert shots[0][2]==shots[1][2]
    for k in ('camera','rotation','fov','exposure','vpWidth','vpHeight'):
        assert shots[0][1][k]==shots[1][1][k],k
    names=('MAIN861 · 改前','MAIN862 · 改后')
    for f,box,size in [('corner-pair',(420,425,814,797),(394,372)),
                       ('oblique-pair',(410,222,1700,934),(780,430))]:
        plate.board(f+'.jpg',[(n,s[0].crop(box)) for n,s in zip(names,shots)],size,2)
    plate.board('three-views.jpg',[(label+' · 灰模',plate.original(plate.OUT/('assembly-'+view+'.png')))
                for view,label in [('quarter','斜前'),('front','正前'),('overhead','俯斜')]],(450,307),3)
    record=dict(camera={k:shots[0][1][k] for k in ('camera','rotation','fov','exposure','vpHeight','vpWidth')},
                beforeAfterSha256=[sha(p/'windshield-close.png') for p in [
                    plate.EVIDENCE/c/'detail'/('after-'+Path(plate.read(plate.EVIDENCE/c/'selected-assets.json')['directory']).name)
                    for c in ('K01Bend861',HERE.name)]],clientSha256=shots[0][2])
    # Register these screen-space transects once on the fixed MAIN861 gasket.
    # Read both photographic edges from colour. The adjacent hull paint has
    # nearly neutral RGB, while the warm frame has a red-blue gap above 20.
    transects = [
        ([566.488,671.611],[-.874346,-.485303]),
        ([597.227,628.096],[-.817594,-.575795]),
        ([630.045,594.737],[-.561963,-.827163]),
        ([664.219,577.086],[-.368287,-.929712]),
        ([804.444,537.286],[-.271139,-.962540]),
    ]
    record['warmFrameWidthsPx']=[]
    for origin,direction in transects:
        pts=np.rint(origin+np.arange(128)[:,None]*direction).astype(int)
        widths=[]
        for photo,_,_ in shots:
            rgb=np.asarray(photo.convert('RGB'),dtype=int)[pts[:,1],pts[:,0]]
            neutral=rgb[:,0]-rgb[:,2]<17
            runs=np.flatnonzero(np.convolve(neutral.astype(int),[1]*4,mode='valid')==4)
            outside=runs[runs>38]
            widths.append(int(outside[0]) if len(outside) else None)
        record['warmFrameWidthsPx'].append(dict(origin=origin,direction=direction,beforeAfter=widths))
    (plate.OUT/'capture-review.json').write_text(json.dumps(record,indent=2),encoding='utf-8')

