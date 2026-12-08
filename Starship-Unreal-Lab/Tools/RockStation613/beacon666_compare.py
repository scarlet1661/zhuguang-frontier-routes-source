"""Measure the actual orange signal inside each projected lamp window, keeping AA edges."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from beacon664_compare import project, unpack, lab, evidence
sys.path.insert(0,str(lab/'Tools'))
from Workflow.builds import load, write, digest


def main(height, folder=None):
    out=evidence/'Beacon666'
    folder=folder or out/f'terminal/shipping/{height}'
    states=load(folder/'phase-108.json')['presentationMetrics']['samples']
    source=next((lab.parent/'Starship-Interior/artifacts/gameplay-art').glob(
        'ART-WORLD-02-*/staging-p1/fbx/SM_W02_Relay_MastBeacons_C0_LOD2.fbx'))
    mesh=unpack(source)
    lens=mesh['tris'][mesh['slots']==1]
    rows=[r for r in load(out/'assembly-candidate.json')['pieces'] if r.get('nearVisualAsset')]
    measured=[]
    for new,stock in zip(states[::2],states[1::2],strict=True):
        assert all(new[k]==stock[k] for k in new if k!='file')
        files=[folder/s['file'] for s in (stock,new)]
        images=[Image.open(f).convert('RGB') for f in files]
        for row in rows:
            xy=project(lens,row,new,images[0].size).reshape(-1,2)
            box=tuple(np.r_[np.floor(xy.min(0))-3,np.ceil(xy.max(0))+4].astype(int))
            rgb=[np.asarray(im.crop(box),dtype='int16') for im in images]
            warm=[(v[:,:,0]>175)&(v[:,:,0]-v[:,:,1]>45) for v in rgb]
            width=warm[0].shape[1]
            # Consecutive lit spans at the centre of the old lens. A dark rim splits the new spans.
            spans=[]
            for w in warm:
                col=np.r_[False,w[:,width//2],False]
                starts,ends=np.where(~col[:-1]&col[1:])[0],np.where(col[:-1]&~col[1:])[0]
                spans.append([[int(s+box[1]),int(e+box[1]-1)] for s,e in zip(starts,ends)])
            delta=np.abs(rgb[1]-rgb[0])
            measured.append(dict(frame=new['file'],lamp=row['id'],rect=list(map(int,box)),originals=[digest(f) for f in files],
                orangePixels=[int(w.sum()) for w in warm],centreOrangeSpans=spans,
                changedOrangeMaskPixels=int((warm[0]!=warm[1]).sum()),meanChannelDifference=float(delta.mean())))
    write(folder/'lamp-review.json',measured)
    print([(v['frame'],v['lamp'],v['orangePixels'],v['centreOrangeSpans']) for v in measured])


def board():
    out=evidence/'Beacon666'
    sheet=Image.new('RGB',(970,700),'#20272b')
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
    draw.text((18,9),'雪鸮驾驶座 · 距港 180 m　　实拍原像素裁切',font=font,fill='white')
    for x,title in ((18,'现装'),(495,'近景候选')):
        draw.text((x,47),title,font=font,fill='#d8e3e3')
    y=82
    for height in (720,1080):
        folder=out/f'terminal/shipping/{height}'
        regions=[v['rect'] for v in load(folder/'lamp-review.json') if v['frame']=='mouth.png']
        box=(min(r[0] for r in regions)-18,min(r[1] for r in regions)-12,
             max(r[2] for r in regions)+18,max(r[3] for r in regions)+23)
        draw.text((18,y),f'{height}p',font=font,fill='#b9ccce')
        for col,suffix in enumerate(('-stock','')):
            with Image.open(folder/f'mouth{suffix}.png') as im:
                sheet.paste(im.crop(box),(18+col*477,y+32))
        y+=box[3]-box[1]+45
    if y>sheet.height:
        raise ValueError('Contact sheet clips a panel')
    sheet.crop((0,0,sheet.width,y)).save(out/'cockpit-stock-candidate.png')


if __name__=='__main__':
    if sys.argv[1]=='board':
        board()
    else:
        main(int(sys.argv[1]))
