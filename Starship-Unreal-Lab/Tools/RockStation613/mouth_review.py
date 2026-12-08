"""Compare the mounted study with the existing release photographs at identical cameras."""
import sys

import numpy as np
from PIL import Image, ImageDraw
from continuous_mouth import EV,work,xyz
from candidate_review import game
from views import text


def board(left,right,box,title,subtitle,output,labels=('现装','连续岩壁灰模')):
    sheet=Image.new('RGB',(1440,720),'#172027')
    draw=ImageDraw.Draw(sheet)
    text(draw,(20,12),title,28,bold=True)
    text(draw,(20,52),subtitle,18,'#c2cdd1')
    for index,(img,label) in enumerate(zip((left,right),labels)):
        x=20+710*index
        frame=img.copy()
        frame.thumbnail((686,386))
        sheet.paste(frame,(x,112))
        text(draw,(x,81),label,20,'#e5e6df')
        crop=img.crop(box)
        scale=min(686/crop.width,184/crop.height)
        crop=crop.resize((round(crop.width*scale),round(crop.height*scale)),Image.Resampling.LANCZOS)
        sheet.paste(crop,(x,522))
    sheet.save(output,quality=94)


def compare(h):
    folder=work/str(h)
    raw=EV/f'Gantry618/terminal/shipping/{h}'
    receipt=game.read(folder/'captures.json')
    assert receipt['clientSha256']==game.read(EV/'Gantry618/normal/plan.json')['normalExecutableSHA']
    reports=[game.read(p/'phase-108.json')['presentationMetrics'] for p in (raw,folder)]
    assert all(r['arrived'] and r['manualAndResume'] and r['reason']=='returned to hub' for r in reports)
    regions=game.read(work/'blockout.json')['regions']
    photos={}
    for a,b in zip(*(r['samples'] for r in reports),strict=True):
        for key in ('file','siteRoot','fov','phase','exposure'):
            assert a[key]==b[key],key
        for key,tol in [('siteCameraCm',.02),('rotation',.001)]:
            assert np.allclose(xyz(a[key]),xyz(b[key]),atol=tol,rtol=0),key
        name=a['file']
        paths=[p/name for p in (raw,folder)]
        hashes=[game.digest(p) for p in paths]
        assert hashes==[game.read(raw/'originals.json')[name],receipt['images'][name]]
        left,right=[Image.open(p).convert('RGB') for p in paths]
        assert left.size==right.size==(h*16//9,h)
        if name=='approach-near.png':
            continue
        far=name=='approach-far.png'
        types=np.array(regions+['none'])[np.load(work/(name[:-4]+'-hits.npz'))['patch']]
        yy,xx=np.where(types==('brow' if far else 'quarry'))
        px=np.floor((1+xx*3+.5)*h/720).astype(int)
        py=np.floor((1+yy*3+.5)*h/720).astype(int)
        old,new=[np.asarray(im,dtype=int)[py,px] for im in (left,right)]
        diff=np.max(abs(new-old),axis=-1)
        box=tuple(round(v*h/720) for v in ((505,110,718,249) if far else (134,0,916,202)))
        photos[name]=dict(before=hashes[0],after=hashes[1],geometrySamples=len(xx),
            deltaOver12=int((diff>12).sum()),medianDelta=float(np.median(diff)),
            note='Projected geometry samples include HUD/ship occlusion in the actual images.')
        board(left,right,box,'砾环北侧洞沿 · 约两公里进港' if far else '砾环北侧装载区 · 停靠回望',
            f'隔离客户端实拍　/　{h}p　/　同机位、同曝光　/　下排为对应区域的等比裁切',work/f'{name[:-4]}-review-{h}.jpg')
    game.write(folder/'review.json',dict(photos=photos,cameraMatched=True,route='北辰 → 砾环 → 北辰',installed=False))
    print(photos)


if __name__=='__main__':
    compare(int(sys.argv[1]))
