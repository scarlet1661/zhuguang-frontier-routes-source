"""Assemble the inspected render frames; keep the old A design as the comparison."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/K01ForeFootA896'
OLD=OUT.parent/'K01ForeShoe895'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)
def board(path,items):
    canvas=Image.new('RGB',(1298,433),(25,32,33))
    pen=ImageDraw.Draw(canvas)
    for i,(caption,p) in enumerate(items):
        x=5+648*i
        pen.text((x+6,5),caption,font=font,fill='#f0eee5')
        with Image.open(p) as im:
            canvas.paste(im.convert('RGB').resize((638,382),Image.Resampling.LANCZOS),(x,44))
    canvas.save(OUT/path,quality=94)

report=json.loads((OUT/'measurement.json').read_bytes())
assert not any(report[k] for k in ['intersections','movingGroupIntersections','fixedDoorHits'])
assert report['monotonic'] and len(report['mountContacts'])==2
assert report['deployedStopFaceCentreGapCm']<.001 and report['stopAfterFirstStepCm']>.05
board('design-comparison.jpg',[('A 原灰模',OLD/'A-oblique.png'),('A1 带止挡的平行连杆',OUT/'cut-00.png')])
board('mount-and-stop.jpg',[('登船侧装配近景',OUT/'mounted.png'),('抬开船壳看上铰座与止挡',OUT/'pin-detail.png')])
seq=[]
for i in range(21):
    with Image.open(OUT/f'motion-{i:02}.png') as im:seq.append(im.convert('RGB'))
s=Image.new('RGB',(360,645))
for j,k in enumerate([0,10,20]):s.paste(seq[k].resize((360,215)),(0,215*j))
pal=s.quantize(256)
frames=[im.quantize(palette=pal,dither=Image.Dither.NONE) for im in seq]
ids=[*range(21),*range(19,0,-1)]
frames[0].save(OUT/'a1-motion.gif',save_all=True,append_images=[frames[i] for i in ids[1:]],
               duration=[850 if i in (0,20) else 85 for i in ids],loop=0,optimize=False)
with Image.open(OUT/'a1-motion.gif') as im:assert im.n_frames==40
print('A1 contact checks and presentation verified.')
