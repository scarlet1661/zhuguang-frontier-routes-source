"""Compare the two production cameras at their original framing and exposure."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import numpy as np


HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
EVIDENCE = LAB / 'Automation/Evidence'
CASE = EVIDENCE / 'K01Nozzle832'
OUT = CASE / 'review'
REF = EVIDENCE / 'K01HullShellStudy/whole-assembly-study/no-exposed-hinges/boarding-side-clean.png'
BASE = EVIDENCE / 'K01Windshield831/shipping/after'
SIDE, REAR = 'haven-glass.png', 'stern-whole.png'
SIDE_ALL = (345, 375, 1600, 800)
SIDE_CLOSE = (365, 420, 633, 660)
TAIL_ALL = (324, 365, 1300, 890)
TAIL_CLOSE = (365, 435, 879, 838)
GEOMETRY_VIEW = LAB / 'Tools/K01Nozzle832/model/manifest.json'


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def picture(p):
    with Image.open(p) as im:
        return im.convert('RGB')


def shipping(folder, name):
    captures = read(folder / 'captures.json')
    p = folder / name
    digest = sha(p)
    assert captures['images'][name] == digest, p
    sample = next(s for s in captures['samples'] if s['file'] == name)
    loc = {k: sample[k] for k in ('camera','rotation','fov','external','exposure')}
    assert loc['external']
    return picture(p), loc, dict(path=str(p),sha256=digest)


def board(name, panels, w, h, columns):
    padding, header, gutter = 14, 43, 12
    rows = (len(panels)+columns-1)//columns
    out = Image.new('RGB',(padding*2+(w+gutter)*columns-gutter,
                           padding*2+(h+header+gutter)*rows-gutter),'#192022')
    pen = ImageDraw.Draw(out)
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)
    for i,(label, im) in enumerate(panels):
        x=padding+i%columns*(w+gutter)
        y=padding+i//columns*(h+header+gutter)
        pen.text((x+1,y+1),label,font=font,fill='#eaece7')
        ratio=min(w/im.width,h/im.height)
        im=im.resize((round(im.width*ratio),round(im.height*ratio)),Image.Resampling.LANCZOS)
        out.paste(im,(x+(w-im.width)//2,y+header+(h-im.height)//2))
    out.save(OUT/name,quality=95,subsampling=0)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    assert sha(REF)=='05ca4769ea0d7b1f1ff4948447e1f37ceb545d2ce36933ca4ded3eeeb4810f56'
    ref=picture(REF).resize((1920,1080),Image.Resampling.LANCZOS)
    receipt={}
    for height in (720,1080):
        for name,box in ((SIDE,SIDE_CLOSE),(REAR,TAIL_CLOSE)):
            before=(BASE if name==SIDE else CASE/'shipping/before')/str(height)
            after=CASE/'shipping/after'/str(height)
            a,cam,src=shipping(before,name)
            b,new_cam,dst=shipping(after,name)
            assert a.size==b.size==(height*16//9,height) and cam==new_cam
            small=tuple(round(v*height/1080) for v in box)
            delta=np.abs(np.asarray(a.crop(small),dtype=np.int16)-np.asarray(b.crop(small),dtype=np.int16)).max(axis=2)
            receipt[f'{height}/{name}']=dict(before=src,after=dst,camera=cam,crop=small,
                                                changedPixelsOver12=int((delta>12).sum()))
            if height!=1080:
                continue
            before_label='改前   ·   MAIN831 实拍'
            after_label='改后   ·   MAIN832 实拍'
            if name==SIDE:
                for suffix,region,w,h,columns in [('boarding-detail',SIDE_CLOSE,466,418,3),
                                                   ('boarding-whole',SIDE_ALL,1150,389,1)]:
                    panels=[('选定原图   ·   设计参考',ref.crop(region)),
                            (before_label,a.crop(region)),(after_label,b.crop(region))]
                    board(suffix+'.jpg',panels,w,h,columns)
            else:
                board('stern-before-after.jpg',[(before_label,a.crop(TAIL_ALL)),(after_label,b.crop(TAIL_ALL))],900,484,2)
                board('stern-detail.jpg',[(before_label,a.crop(TAIL_CLOSE)),(after_label,b.crop(TAIL_CLOSE))],644,505,2)
    (OUT/'camera-comparison.json').write_text(json.dumps({'reference':str(REF),'referenceSHA256':sha(REF),'views':receipt},indent=2,ensure_ascii=False),encoding='utf8')


if __name__=='__main__':
    main()
