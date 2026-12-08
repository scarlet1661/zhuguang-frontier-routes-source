"""Frame-for-frame presentation of the ordinary 1080p Shipping capture, using the MAIN932 camera."""
from pathlib import Path
import json,subprocess
import numpy as np
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent
evidence=here.parents[1]/'Automation/Evidence'
out=evidence/here.name
old=Path(json.loads((evidence/'K01FlushLadder932/result.json').read_bytes())['directory'])
new=Path(json.loads((out/'result.json').read_bytes())['directory'])
rev=out/'review'
rev.mkdir(exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
def at(p,i):
    with Image.open(p/f'cycle-{i:03}.png') as im:return im.convert('RGB')
def sheet(frames,region,size,name):
    w,h=size
    dst=Image.new('RGB',(len(frames)*w,h+39),'#182024')
    d=ImageDraw.Draw(dst)
    for i,(im,txt) in enumerate(frames):
        dst.paste(im.crop(region).resize(size,Image.Resampling.LANCZOS),(i*w,39))
        d.text((i*w+10,5),txt,font=font,fill='#eae9df')
    dst.save(rev/name,quality=95,subsampling=0)
sheet([(at(old,120),'MAIN932 · 原齐平舱盖'),(at(new,120),'MAIN933 · 金属收边 B')],(778,246,1174,519),(594,410),'closed-comparison.jpg')
sheet([(at(new,n),lab) for n,lab in [(0,'收妥'),(18,'盖板侧滑'),(60,'完全展开'),(109,'盖板回滑')]],(864,250,1152,737),(272,460),'cycle.jpg')
for name,filters in [('port-cycle.mp4','setsar=1'),('rim-cycle.mp4','crop=1024:576:513:197,setsar=1')]:
    dest=rev/name
    subprocess.run(['ffmpeg','-y','-hide_banner','-loglevel','error','-framerate','12','-i',str(new/'cycle-%03d.png'),'-vf',filters,'-c:v','libx264','-crf','17','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],check=True)
    n=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',str(dest)])
    assert int(n.strip())==121
# Independent visibility check on the raw original resolution. Windows include the original perimeter and inset band.
before=np.asarray(at(old,120),dtype=float)
after=np.asarray(at(new,120),dtype=float)
diff=np.max(np.abs(before-after),axis=2)
regions={'left':(940,325,954,465),'right':(989,330,1003,465),'top':(922,273,1002,314),'bottom':(944,467,1002,485)}
res={}
for key,(x,y,X,Y) in regions.items():
    d=diff[y:Y,x:X];res[key]=int((d>12).sum())
assert min(res.values())>6,res
(rev/'edge-readback.json').write_text(json.dumps(res,indent=2))
print('original 1080p pixels changed more than 12/255',res)

