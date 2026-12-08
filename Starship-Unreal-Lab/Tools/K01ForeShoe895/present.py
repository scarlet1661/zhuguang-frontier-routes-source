"""Present both isolated CPU prototypes with a shared camera, palette and timeline."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/K01ForeShoe895'
FONT='C:/Windows/Fonts/msyh.ttc'
def card(names, captions, width):
    w,h=width,round(width*430/720)
    img=Image.new('RGB',(2*w+18,h+45),'#202829')
    draw=ImageDraw.Draw(img)
    font=ImageFont.truetype(FONT,round(width*.038))
    for i,(name,caption) in enumerate(zip(names,captions)):
        x=i*(w+10)+4
        draw.text((x+8,5),caption,font=font,fill='#f0eee6')
        with Image.open(OUT/name) as src:
            img.paste(src.convert('RGB').resize((w,h),Image.Resampling.LANCZOS),(x,40))
    return img

labels=('A  平行连杆','B  双柱直收')
card(['A-assembled.png','B-assembled.png'],labels,650).save(OUT/'mounted-pair.jpg',quality=93)
card(['A-oblique.png','B-oblique.png'],labels,650).save(OUT/'mechanism-pair.jpg',quality=93)
frames=[card([f'A-{i:02}.png',f'B-{i:02}.png'],labels,485) for i in range(21)]
palette=Image.new('RGB',(360,3*120))
for j,i in enumerate([0,10,20]):palette.paste(frames[i].resize((360,120)),(0,120*j))
palette=palette.quantize(256)
seq=[*range(21),*range(19,0,-1)]
animated=[frames[i].quantize(palette=palette,dither=Image.Dither.NONE) for i in seq]
animated[0].save(OUT/'landing-foot-options.gif',save_all=True,append_images=animated[1:],duration=[900 if i in (0,20) else 80 for i in seq],loop=0,optimize=False,disposal=1)
with Image.open(OUT/'landing-foot-options.gif') as saved:
    assert saved.n_frames==len(seq) and saved.info['loop']==0
report=json.loads((OUT/'motion-study.json').read_bytes())
for v,r in report.items():
    assert len(r['poses'])==21 and len(r['flangeContacts'])==2
    assert not r['movingVsLocalShellOrShutters'] and not r['mountVsShutters']
    assert abs(r['minFloorCm'])<.01
    lifts=[entry['soleLiftCm'] for entry in r['poses']]
    assert lifts==sorted(lifts)
print('Verified 40 playback frames, both anchor pairs, 21 poses per variant.')
