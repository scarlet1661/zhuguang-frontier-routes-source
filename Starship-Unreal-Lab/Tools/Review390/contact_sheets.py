"""Offline inspection sheets; the release index always references untouched originals."""
import json,sys
from pathlib import Path
from PIL import Image,ImageDraw
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review390'
sys.path.insert(0,str(Path(__file__).parent));import publish
h=int(sys.argv[1]);root=E/f'terminal/shipping/{h}';r=json.loads((root/'status.json').read_bytes())
assert r['passed'] and r['pid'] is None
dest=E/'inspection';dest.mkdir(exist_ok=True)
for phase,names in publish.SHOTS.items():
 for start in range(0,len(names),4):
  grid=Image.new('RGB',(1920,1140),(22,22,22));draw=ImageDraw.Draw(grid)
  for i,name in enumerate(names[start:start+4]):
   p=root/(name+'.png');im=Image.open(p).convert('RGB');im.thumbnail((960,540))
   x=(i%2)*960;y=(i//2)*570
   grid.paste(im,(x,y+30));draw.text((x+8,y+7),f'MAIN390 / {h}p / {name}',fill=(255,255,255))
  grid.save(dest/f'{h}-{phase}-{start//4}.jpg',quality=94)
print(str(dest))
