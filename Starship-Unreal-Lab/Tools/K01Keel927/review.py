"""Pair uncropped game images from the exact before/after vessel poses."""
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01Keel927'
DEST=ROOT/'review'
def sheet(pairs,name,width):
    pages=[]
    for p in pairs:
        with Image.open(p[1]) as original:
            im=original.convert('RGB');height=round(im.height*width/im.width)
            im=im.resize((width,height),Image.Resampling.LANCZOS)
        tile=Image.new('RGB',(width,height+44),'#172127')
        tile.paste(im,(0,44))
        ImageDraw.Draw(tile).text((15,20),p[0],font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20),fill='#f5f4ee',anchor='lm')
        pages.append(tile)
    result=Image.new('RGB',(len(pages)*width+(len(pages)-1)*4,pages[0].height),'#172127')
    for i,im in enumerate(pages):result.paste(im,(i*(width+4),0))
    result.save(DEST/name,quality=96,subsampling=0)

def main():
    measures={}
    for height in (720,1080):
        reply=json.loads((ROOT/f'result-{height}.json').read_bytes());old=Path(reply['before']);new=Path(reply['directory'])
        for view,label in [('fore','船腹斜前'),('aft','尾下斜视')]:
            name=view+'-092.png'
            sources=[old/name,new/name]
            a,b=[np.asarray(Image.open(p).convert('RGB'),dtype='int16') for p in sources]
            change=abs(a-b).max(2)
            ys,xs=np.where(change>15)
            assert len(xs)>200,(height,view)
            measures[f'{height}-{view}']=dict(pixelsOver15=len(xs),box=list(map(int,[xs.min(),ys.min(),xs.max(),ys.max()])))
            if height==1080:
                sheet([(label+'  ·  改前',sources[0]),(label+'  ·  浅折面龙骨',sources[1])],view+'-pair.jpg',960)
    sheet([('独立龙骨  ·  船腹面',DEST/'clay-isolated.png'),('尾框下沿  ·  局部装配',DEST/'clay-aft-junction.png'),
           ('机鼻下护板  ·  局部装配',DEST/'clay-nose-junction.png')],'clay-views.jpg',600)
    (DEST/'image-check.json').write_text(json.dumps(measures,indent=2))
if __name__=='__main__':main()

