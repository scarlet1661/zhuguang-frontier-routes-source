"""Present the untouched native capture at 1:1 as well as the complete windshield."""
from pathlib import Path
import json
import sys
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Outer862.review import plate,frame

if __name__=='__main__':
    cases=('K01Heel863',HERE.name)
    shots=[frame(k) for k in cases]
    keys=('camera','rotation','fov','exposure','vpWidth','vpHeight')
    assert all(shots[0][1][k]==shots[1][1][k] for k in keys)
    assert shots[0][2]==shots[1][2]
    review=plate.EVIDENCE/HERE.name/'review'
    plate.OUT=review
    labels=('MAIN863 · 改前','MAIN864 · 改后')
    # Lossless, native sampling for the edge. Put captions in a separate band.
    box=(433,485,842,916)
    w,h=box[2]-box[0],box[3]-box[1]
    board=Image.new('RGB',(2*w+30,h+52),plate.BG)
    draw=ImageDraw.Draw(board)
    for i,(label,shot) in enumerate(zip(labels,shots)):
        x=10+i*(w+10)
        draw.text((x,5),label,font=plate.FONT,fill=(238,236,227))
        board.paste(shot[0].crop(box),(x,40))
    board.save(review/'rim-native-pair.png')
    far=(1430,401,1740,704)
    plate.board('far-jamb.png',[(label,shot[0].crop(far)) for label,shot in zip(labels,shots)],
                (far[2]-far[0],far[3]-far[1]),2)
    oblique=(410,222,1700,934)
    plate.board('oblique-pair.jpg',[(label,shot[0].crop(oblique)) for label,shot in zip(labels,shots)],(780,430),2)
    plate.board('three-views.jpg',[(label+' · 灰模',plate.original(review/('assembly-'+view+'.png')))
                  for view,label in [('quarter','斜前'),('front','正前'),('overhead','俯斜')]],(450,307),3)
    raw=[]
    for case in cases:
        root=plate.EVIDENCE/case
        asset=Path(plate.read(root/'selected-assets.json')['directory']).name
        source=root/'detail'/('after-'+asset)
        raw.append(dict(file=str((source/'windshield-close.png').relative_to(plate.EVIDENCE)),
                        sha256=plate.read(source/'captures.json')['images']['windshield-close.png']))
    record=dict(camera={k:shots[0][1][k] for k in keys},rawFrames=raw,clientSha256=shots[0][2],
                nativeCrop=list(box),geometry=plate.read(review/'geometry.json'),
                lowerSeal=plate.read(review/'lower-edge-check.json'))
    (review/'capture-review.json').write_text(json.dumps(record,indent=2),encoding='utf8')

