"""Derived contact sheets for inspection only; delivery index retains original captures."""
from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageChops
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review388';O=E/'inspection';O.mkdir(exist_ok=True)
sys.path.insert(0,str(Path(__file__).parent));import publish
rows=[]
for h in tuple(map(int,sys.argv[1:])) or (720,1080):
 root=E/f'terminal/shipping/{h}'
 names=[n for p in (113,112) for n in publish.SHOTS[p]]
 for start in range(0,len(names),8):
  sheet=Image.new('RGB',(2560,4*286),'#333333');draw=ImageDraw.Draw(sheet)
  for i,name in enumerate(names[start:start+8]):
   im=Image.open(root/(name+'.png')).convert('RGB');w=im.width
   strip=im.crop((0,h-round(h*0.36),w,h)).resize((1280,259))
   x=(i%2)*1280;y=(i//2)*286;sheet.paste(strip,(x,y+27));draw.text((x+8,y+6),f'{h}p {name} [HUD crop / inspection only]',fill='white')
  p=O/f'hud-{h}-{start//8}.png';sheet.save(p);print(p)
 a=Image.open(root/'motion-rapid-end.png').convert('RGB');b=Image.open(root/'motion-reduced.png').convert('RGB')
 # Opaque fixed status/action interiors, same Permission state in both probes.
 scale=h/720
 boxes=[(17,594,332,703),(483,674,609,702)]
 for box in boxes:
  q=tuple(round(v*scale) for v in box);diff=ImageChops.difference(a.crop(q),b.crop(q));bounds=diff.getbbox()
  rows.append(dict(height=h,box=q,identical=bounds is None,maxChannelError=max(x[1] for x in diff.getextrema())))
(O/'reduced-terminal-pixels.json').write_text(json.dumps(rows,indent=2),'utf8')
print(json.dumps(rows))
