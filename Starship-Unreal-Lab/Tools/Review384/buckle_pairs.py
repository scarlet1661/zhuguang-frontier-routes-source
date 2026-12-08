"""Pair unscaled Shipping originals for review. Retain the complete source frames."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont


def review(folder):
    report = {}
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 20)
    for height in (720,1080):
        run = folder/str(height)
        receipts = json.loads((run/'captures.json').read_bytes())
        for view, label in [('aisle','货舱通道'),('close','走近斜视')]:
            names = [f'{view}-{side}.png' for side in ('stock','sample')]
            images = [Image.open(run/name).convert('RGB') for name in names]
            w,h = images[0].size
            assert h==height and images[1].size==(w,h)
            pair = Image.new('RGB',(2*w,h+36),(22,24,27))
            draw = ImageDraw.Draw(pair)
            for i,(img,side) in enumerate(zip(images,('现装','单箱样件'))):
                pair.paste(img,(i*w,36))
                draw.text((i*w+8,3),f'{label} · {side} · {h}p',font=font,fill='white')
            pair.save(run/(view+'-pair.png'))
            # Side-by-side detail at native pixel size, without magnification.
            cx,cy=(1037.46,538.56) if view=='aisle' else (640,360)
            k=h/720
            bounds=tuple(round(v*k) for v in (cx-115,cy-105,cx+115,cy+105))
            crops=[img.crop(bounds) for img in images]
            x,y=crops[0].size
            detail=Image.new('RGB',(2*x,y))
            for i,img in enumerate(crops):
                detail.paste(img,(i*x,0))
            detail.save(run/(view+'-detail.png'))
            report[f'{view}-{h}']={'crop':bounds,'cropDifferenceBounds':ImageChops.difference(*crops).getbbox(),
                'originals':{n:receipts['images'][n] for n in names}}
    (folder/'pairs.json').write_text(json.dumps(report,indent=2),encoding='utf8')


if __name__=='__main__':
    review(Path(sys.argv[1]))
