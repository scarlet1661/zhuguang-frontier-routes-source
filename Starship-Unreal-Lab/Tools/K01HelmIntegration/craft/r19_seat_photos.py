"""Compare the same first-hit cloth samples in two real 1080p client captures."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont

LAB=Path(__file__).resolve().parents[3]
EV=LAB/'Automation/Evidence/K01HelmIntegration'
CUTS={'seat-back-clean':((575,400,1265,745),'迎座 · 头枕正面'),
      'over-shoulder-clean':((30,672,855,1005),'椅后 · 头枕冠部与回边')}


def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('after',type=Path)
    arg.add_argument('--before',type=Path,default=EV/'craft-r18/r18/haven/1080')
    args=arg.parse_args()
    out=EV/'craft-r19/seat-materials'
    rays=json.loads((out/'head-pad-camera-rays.json').read_bytes())
    full=Image.new('RGB',(1380,750),(22,27,30));dr=ImageDraw.Draw(full)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
    result={}
    for j,(camera,(box,title)) in enumerate(CUTS.items()):
        result[camera]={}
        for i,(rev,folder) in enumerate((('r18',args.before),('r19',args.after))):
            info=json.loads((folder/'installation.json').read_bytes())
            path=folder/(camera+'.png');sha=hashlib.sha256(path.read_bytes()).hexdigest()
            if info['package']!='native-'+rev or info['views'][path.name]!=sha:
                raise ValueError(('Wrong client photograph',path))
            im=Image.open(path).convert('RGB')
            if im.size!=(1920,1080):raise ValueError('Expected 1080p native view')
            data=np.asarray(im,dtype=np.float32);record={}
            for name,pts in rays[camera]['pixelsByFirstHitCut'].items():
                pos=np.asarray(pts);rgb=data[pos[:,1],pos[:,0]]
                luma=rgb@np.array([.2126,.7152,.0722])
                record[name]={'count':len(pts),'medianRGBsrgb255':np.round(np.median(rgb,axis=0),2).tolist(),
                              'lumaPercentiles10_50_90':np.round(np.percentile(luma,[10,50,90]),2).tolist()}
            result[camera][rev]={'sha256':sha,'cloth':record}
            crop=im.crop(box)
            crop.thumbnail((690,335),Image.Resampling.LANCZOS)
            x=i*690+(690-crop.width)//2;y=j*375+32+(335-crop.height)//2
            dr.text((i*690+12,j*375+5),f'{title}　{rev.upper()}　普通客户端实拍',font=font,fill=(224,225,220))
            full.paste(crop,(x,y))
    full.save(out/'seat-cuts-shipping.jpg',quality=96)
    (out/'seat-cuts-measured.json').write_text(json.dumps(result,indent=1),encoding='utf8')
    print(json.dumps(result,ensure_ascii=True))


if __name__=='__main__':
    main()
