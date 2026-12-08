"""Make same-angle visual comparisons from both runs of the same Shipping observer."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Nozzle832 import review as pictures

case=pictures.EVIDENCE/HERE.name
selection=pictures.read(case/'selected-assets.json')
old=pictures.EVIDENCE/'K01RoofTurret842R6/shipping'/Path(selection['previous']).name/'yaw-clear/1080'
new=case/'shipping'/Path(selection['directory']).name/'yaw-clear/1080'
out=case/'review'
pictures.OUT=out
crop=(448,558,1248,1022)
frames=[]
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
rect=(530,307)
def paired(i):
    name=f'yaw-{i:02d}.png'
    imgs=[pictures.picture(d/name).crop(crop).resize(rect,Image.Resampling.LANCZOS) for d in (old,new)]
    result=Image.new('RGB',(1072,343),'#192022')
    pen=ImageDraw.Draw(result)
    for x,label,im in zip((0,542),('改前','改后'),imgs):
        pen.text((x+8,3),label,font=font,fill='#efefed')
        result.paste(im,(x,36))
    return result

for i in range(48):
    frames.append(paired(i))
sheet=Image.new('RGB',(536,172*5))
for row,i in enumerate((0,6,12,30,36)):
    sheet.paste(frames[i].resize((536,172)),(0,row*172))
palette=sheet.quantize(256)
gif=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
gif[0].save(out/'rim-before-after.gif',save_all=True,append_images=gif[1:],loop=0,
            duration=[300 if i in (12,36) else 80 for i in range(48)],optimize=False)
panels=[]
for i,label in ((12,'左转 52°'),(36,'右转 52°')):
    for d,rev in ((old,'改前'),(new,'改后')):
        panels.append((label+' · '+rev,pictures.picture(d/f'yaw-{i:02d}.png').crop(crop)))
pictures.board('two-turns.jpg',panels,545,316,2)
pictures.board('clay-views.jpg',[(label,pictures.picture(out/'clay'/(name+'.png'))) for name,label in
        [('overhead','俯视'),('side','侧视 · 装配'),('separated','斜视 · 分件展示')]],412,275,3)
subprocess.run([shutil.which('ffmpeg'),'-hide_banner','-loglevel','error','-y','-framerate','12',
                '-i',str(new/'yaw-%02d.png'),'-an','-c:v','libx264','-crf','17','-pix_fmt','yuv420p',
                '-movflags','+faststart',str(out/'turn-1080p.mp4')],check=True)
with Image.open(out/'rim-before-after.gif') as im:
    assert im.n_frames==48
info=pictures.read(new/'captures.json')
assert info['clientSha256']==pictures.read(old/'captures.json')['clientSha256']
report=dict(before=str(old),after=str(new),camera=info['samples'][0]['camera'],frameCount=len(info['samples']),
            yaw=[0,-52,0,52,0],meshCheck=pictures.read(case/'rim-check.json'),
            launcher=pictures.read(case/'playable.json')['launcher'])
(out/'review.json').write_text(json.dumps(report,indent=2),encoding='utf8')
