"""Matched gameplay comparison, unmodified frames, and real-time motion."""
import json
from pathlib import Path
import shutil, subprocess
from PIL import Image, ImageDraw, ImageFont

out=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01BellyDoors916'
report=json.loads((out/'result.json').read_bytes())
review=out/'review'
review.mkdir(exist_ok=True)
old,new=Path(report['before']),Path(report['directory'])
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
def pair(images,labels,name):
    w,h=images[0].size
    sheet=Image.new('RGB',(w*2+8,h+44),(24,29,31))
    draw=ImageDraw.Draw(sheet)
    for n,(im,label) in enumerate(zip(images,labels,strict=True)):
        x=n*(w+8)
        draw.text((x+12,6),label,font=font,fill='#efefea')
        sheet.paste(im,(x,44))
    sheet.save(review/name,quality=94,subsampling=0)
for phase,name,box in [(50,'closed-pair.jpg',(365,120,1005,390)),(0,'open-pair.jpg',(395,148,1025,475))]:
    images=[]
    for folder in (old,new):
        with Image.open(folder/f'cycle-{phase:03}.png') as im:
            images.append(im.convert('RGB').crop(box))
    pair(images,['MAIN915 · 改前','MAIN916 · 改后'],name)
pair([Image.open(review/('clay-'+i+'.png')).convert('RGB') for i in ('outer','inner')],
     ['灰模 · 关门外表面','灰模 · 朝舱内的加强筋'],'clay-pair.jpg')

# Consecutive Shipping screenshots run at 35 samples/s, with a hold only at the end poses.
ffmpeg=shutil.which('ffmpeg')
movie=review/'doors-cycle-720.mp4'
args=[ffmpeg,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
      '-s','1280x720','-r','35','-i','pipe:0','-an','-c:v','libx264','-crf','17','-preset','fast',
      '-pix_fmt','yuv420p','-movflags','+faststart',str(movie)]
with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
    for i in range(101):
        with Image.open(new/f'cycle-{i:03}.png') as frame:
            buf=frame.convert('RGB').tobytes()
        for _ in range({0:16,50:24,100:24}.get(i,1)):
            proc.stdin.write(buf)
    proc.stdin.close()
    assert proc.wait()==0
