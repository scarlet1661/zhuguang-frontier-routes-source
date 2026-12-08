"""Paired crops from synchronized Shipping frames. Both cameras and exposure verified by client.py."""
from pathlib import Path
import json,subprocess
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent;ev=here.parents[1]/'Automation/Evidence';out=ev/here.name;rev=out/'review'
def directory(root):return Path(json.loads((root/'result.json').read_bytes())['directory'])
before=directory(ev/'K01LadderRim933');after=directory(out)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22);small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
def pair(i,region=(840,185,1120,735),size=(320,628)):
 w,h=size
 dst=Image.new('RGB',(2*w,h+58),'#192226');d=ImageDraw.Draw(dst)
 for n,(src,title) in enumerate([(before,'改前 · MAIN933'),(after,'修后 · MAIN934')]):
  with Image.open(src/f'cycle-{i:03}.png') as im:
   dst.paste(im.crop(region).resize(size,Image.Resampling.LANCZOS),(w*n,58))
  d.text((w*n+13,5),title,font=font,fill='#f2f2ea')
 d.text((13,33),f'同机位 1080p 实拍 · 帧 {i:03}',font=small,fill='#b6c8c7')
 return dst
pair(94,(888,221,1096,520),(374,538)).save(rev/'same-pose.jpg',quality=96)
pair(84,(888,221,1096,520),(374,538)).save(rev/'fold-in.jpg',quality=96)
mov=rev/'retraction-compare.mp4'
proc=subprocess.Popen(['ffmpeg','-y','-hide_banner','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size','640x686','-framerate','12','-i','-','-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(mov)],stdin=subprocess.PIPE)
for j in range(62,121):proc.stdin.write(pair(j).tobytes())
proc.stdin.close();assert proc.wait()==0
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate','12','-start_number','62','-i',str(after/'cycle-%03d.png'),'-frames:v','59','-c:v','libx264','-crf','17','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',str(rev/'port-retraction-1080.mp4')],check=True)
