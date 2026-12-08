"""Compose the three new stations from unaltered packaged-client frames."""
import json
from pathlib import Path
import shutil
import subprocess
from PIL import Image,ImageDraw,ImageFont

root=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01FourGear918'
dest=root/'review';dest.mkdir(exist_ok=True)
folder=Path(json.loads((root/'result-1080.json').read_bytes())['directory'])
tile=(480,270)
page=Image.new('RGB',(3*tile[0],3*(tile[1]+35)),(24,30,32))
draw=ImageDraw.Draw(page);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
for r,(view,name) in enumerate([('fore-port','左前'),('aft-port','左后'),('aft-starboard','右后')]):
    for c,(frame,label) in enumerate([(0,'脚掌落地'),(40,'脚掌已收，舱门半开'),(50,'关门')]):
        x,y=c*tile[0],r*(tile[1]+35)
        draw.text((x+10,y+3),name+' · '+label,font=font,fill='#eeeeea')
        with Image.open(folder/f'{view}-{frame:03d}.png') as im:
            page.paste(im.convert('RGB').resize(tile,Image.Resampling.LANCZOS),(x,y+35))
page.save(dest/'three-stations.jpg',quality=94,subsampling=0)
movie=dest/'aft-gear-cycle-1080.mp4'
cmd=[shutil.which('ffmpeg'),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','35',
     '-i','pipe:0','-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)]
holds={0:30,18:12,36:22,40:38,50:35,100:22}
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
    for i in range(101):
        with Image.open(folder/f'aft-starboard-{i:03}.png') as im:data=im.convert('RGB').tobytes()
        for _ in range(holds.get(i,1)):proc.stdin.write(data)
    proc.stdin.close()
    assert proc.wait()==0
meta=subprocess.check_output([shutil.which('ffprobe'),'-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',str(movie)])
assert int(meta)==101+sum(n-1 for n in holds.values())
