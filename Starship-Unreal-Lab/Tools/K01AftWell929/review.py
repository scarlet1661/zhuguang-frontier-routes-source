"""Use the original pixel crop to inspect the aft-port silhouette and both operating doors."""
import json,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]/'Automation/Evidence'/HERE.name
sys.path.insert(0,str(HERE.parent))
from K01Keel927 import review as layout

def main():
    dest=ROOT/'review'
    dest.mkdir(exist_ok=True)
    layout.DEST=dest
    for height in (720,1080):
        pack=json.loads((ROOT/f'result-{height}.json').read_bytes())
        old,new=(Path(pack[k]) for k in ('before','directory'))
        if height!=1080:continue
        for v,title in [('aft','尾下'),('fore','船腹斜前')]:
            layout.sheet([(title+' · MAIN928',old/(v+'-092.png')),(title+' · 拆下旧罩',new/(v+'-092.png'))],v+'-pair.jpg',860)
        for tag,box in [('port',(486,536,846,793)),('starboard',(801,330,1236,598))]:
            images=[]
            for path,label,filename in [(old,'MAIN928 · 收架关门','before'),(new,'MAIN929 · 收架关门','after')]:
                with Image.open(path/'aft-092.png') as im:
                    part=im.crop(box)
                    name=dest/(tag+'-'+filename+'.png');part.save(name);images.append((label,name))
            layout.sheet(images,tag+'-pair.jpg',box[2]-box[0])
        # Aft camera is stationary after lift-off. Frames 42, 60 and 92 share an exact pose.
        path=new; images=[]
        for frame,label in [(42,'脚掌放下'),(60,'正在收架'),(92,'舱门关闭')]:
            with Image.open(path/f'aft-{frame:03}.png') as im:
                part=im.crop((475,510,855,816))
                name=dest/f'cycle-{frame}.png';part.save(name);images.append((label,name))
        layout.sheet(images,'cycle.jpg',380)
if __name__=='__main__':main()
