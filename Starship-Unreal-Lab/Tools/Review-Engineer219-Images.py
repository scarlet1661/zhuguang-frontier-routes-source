"""Make labelled review sheets from the fixed r3 screenshots; preserve originals."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
L=Path(__file__).resolve().parents[1];O=L/'Automation/Evidence/EngineerCharacterR3-20261028'
read=lambda p:json.loads(p.read_text('utf-8-sig'))
a=read(L/'Automation/shipping-acceptance-authorization.json');assert a['task'] in ('MAIN219','MAIN222') and a['consumed']
if a['task']=='MAIN222':O=L/'Automation/Evidence/EngineerLOD222-20261029'
e=Path(a['evidence']);s=read(e/'status.json');assert s['pid'] is None
p=read(O/'runtime-package-verification.json');assert p['host']==read(O/'plan.json')['host']
out=O/'gpu-sheets'/e.name;out.mkdir(parents=True,exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19)
def sheet(name,ids,cols=4,crop=True):
    canvas=Image.new('RGB',(cols*440,((len(ids)+cols-1)//cols)*570),(27,30,33));d=ImageDraw.Draw(canvas)
    for i,n in enumerate(ids):
        src=e/f'engineer-22-{n:02d}.png';assert src.exists(),src
        im=Image.open(src).convert('RGB');w,h=im.size
        if crop:im=im.crop((w*.30,h*.035,w*.70,h*.96))
        im.thumbnail((436,536));x=(i%cols)*440;y=(i//cols)*570
        canvas.paste(im,(x+(440-im.width)//2,y+30));d.text((x+8,y+5),f'{n:02d}  {name}',font=font,fill=(245,245,245))
    canvas.save(out/(name+'.jpg'),quality=93)
for lod in range(3):
    for clip in range(3):
        k=(lod*3+clip)*8;sheet(f'LOD{lod}-'+['idle','walk','wait'][clip],list(range(k,k+8)))
sheet('wait-front',list(range(72,84)))
sheet('automatic-back',list(range(84,93)),3,False)
if all((e/f'engineer-22-{n:02d}.png').exists() for n in range(93,99)):
    sheet('actual-movement',list(range(93,99)),3,False)
else:print('Movement screenshots incomplete; static sheets are partial evidence only.')
print(out)
