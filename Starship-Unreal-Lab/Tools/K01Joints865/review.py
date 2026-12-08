"""Keep Shipping crops on the original pixel grid and reuse the MAIN864 photograph."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Outer862.review import frame, plate

if __name__ == '__main__':
    cases = ('K01Rim864', HERE.name)
    frames = [frame(case) for case in cases]
    keys = ('camera','rotation','fov','exposure','vpWidth','vpHeight')
    assert all(frames[0][1][k] == frames[1][1][k] for k in keys)
    assert frames[0][2] == frames[1][2]
    names = ('MAIN864 · 改前', 'MAIN865 · 改后')
    plate.OUT = plate.EVIDENCE / HERE.name / 'review'
    joint_boxes = ((1523,518,1767,706),(404,640,648,828),(844,704,1088,892))
    labels = ('窗脚接机鼻','侧框接舷板','窗柱接下槛')
    w,h=252,234
    details = Image.new('RGB',(3*w+12,2*h+12),plate.BG)
    draw = ImageDraw.Draw(details)
    for i, (name, shot) in enumerate(zip(names, frames)):
        for j, (label,box) in enumerate(zip(labels,joint_boxes)):
            x, y = 8+j*w, 8+i*h
            draw.text((x,y),name.replace('MAIN','')+' · '+label,font=plate.FONT,fill=(238,236,227))
            details.paste(shot[0].crop(box),(x,y+35))
    details.save(plate.OUT/'joints-native.png')
    oblique=(410,222,1700,934)
    plate.board('oblique-pair.jpg',[(n,s[0].crop(oblique)) for n,s in zip(names,frames)],(780,430),2)
    plate.board('three-views.jpg',[(label+' · 灰模',plate.original(plate.OUT/('assembly-'+view+'.png')))
                  for view,label in [('quarter','斜前'),('front','正前'),('overhead','俯斜')]],(450,307),3)
    sources=[]
    for case in cases:
        root=plate.EVIDENCE/case
        asset=Path(plate.read(root/'selected-assets.json')['directory'])
        path=root/'detail'/('after-'+asset.name)
        sources.append(dict(file=str((path/'windshield-close.png').relative_to(plate.EVIDENCE)),
                            sha256=plate.read(path/'captures.json')['images']['windshield-close.png']))
    (plate.OUT/'capture-review.json').write_text(json.dumps(dict(
        raw=sources,crops=joint_boxes,camera={k:frames[0][1][k] for k in keys},
        clientSha256=frames[0][2],sight=plate.read(plate.OUT/'geometry.json')),indent=2),encoding='utf8')
