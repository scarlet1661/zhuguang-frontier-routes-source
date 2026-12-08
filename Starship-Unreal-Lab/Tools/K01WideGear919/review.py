"""Encode one complete retraction per view using actual Shipping frames in order."""
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
from PIL import Image,ImageDraw,ImageFont
import numpy as np

ROOT=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01WideGear919'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)

def sheet(folder,name):
    frames=(0,42,60,81,92)
    labels=('四脚落地','离地，四脚展开','收架中','舱门合拢中','舱门闭合')
    page=Image.new('RGB',(5*360,2*235),(24,30,32));draw=ImageDraw.Draw(page)
    for r,(view,title) in enumerate([('fore','斜前'),('aft','尾斜')]):
        for i,(f,label) in enumerate(zip(frames,labels)):
            x,y=i*360,r*235
            draw.text((x+6,y+2),title+' · '+label,font=font,fill='white')
            with Image.open(folder/f'{view}-{f:03d}.png') as im:
                page.paste(im.convert('RGB').resize((360,202),Image.Resampling.LANCZOS),(x,y+33))
    page.save(name,quality=94,subsampling=0)

def movies(folder,dest):
    assert json.loads((folder/'result.json').read_bytes())['frames']==186
    ffmpeg,probe=shutil.which('ffmpeg'),shutil.which('ffprobe')
    clips=[]
    for view in ('fore','aft'):
        path=dest/(view+'-1080.mp4')
        cmd=[ffmpeg,'-hide_banner','-loglevel','error','-y','-framerate','20','-start_number','0','-i',str(folder/(view+'-%03d.png')),
             '-vf','tpad=start_mode=clone:start=14:stop_mode=clone:stop=25','-an','-c:v','libx264','-crf','16',
             '-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
        subprocess.run(cmd,check=True)
        desc=json.loads(subprocess.check_output([probe,'-v','error','-select_streams','v:0','-show_entries','stream=width,height,nb_frames','-of','json',str(path)]))['streams'][0]
        assert (desc['width'],desc['height'],int(desc['nb_frames']))==(1920,1080,132)
        clips.append(path)
    sync=dest/'two-views.mp4'
    subprocess.run([ffmpeg,'-hide_banner','-loglevel','error','-y','-i',str(clips[0]),'-i',str(clips[1]),
            '-filter_complex','[0:v]scale=1280:720[a];[1:v]scale=1280:720[b];[a][b]vstack=inputs=2',
            '-an','-c:v','libx264','-crf','17','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',str(sync)],check=True)
    assert subprocess.check_output([probe,'-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',str(sync)]).strip()==b'132'

def check_visibility(folder,dest):
    samples=json.loads((folder/'phase-110.json').read_bytes())['presentationMetrics']['samples']
    checks={}
    for v in ('fore','aft'):
        still=[next(row for row in samples if row['file']==f'{v}-{i:03}.png') for i in (42,74,92)]
        assert all([s[k] for k in ('camera','rotation','fov','exposure')]==[still[0][k] for k in ('camera','rotation','fov','exposure')] for s in still)
        s=still[0];eye=np.array([float(n) for n in re.findall(r'=([-\d.]+)',s['camera'])])
        pitch,yaw,_=np.radians([float(n) for n in re.findall(r'=([-\d.]+)',s['rotation'])])
        cp,sp,cy,sy=np.cos(pitch),np.sin(pitch),np.cos(yaw),np.sin(yaw)
        fwd=np.array([cp*cy,cp*sy,sp]);right=np.array([-sy,cy,0]);up=np.cross(fwd,right)
        with Image.open(folder/still[0]['file']) as im:w,h=im.size
        frames=[np.asarray(Image.open(folder / r['file']).convert('RGB'),dtype=np.int16) for r in still]
        focal=w*.5/math.tan(math.radians(s['fov']*.5));regions={}
        for x,y,roof,n in [(561,180,-38.5,'starboard-front'),(561,-180,-38.5,'port-front'),(-802,340,-95.5,'starboard-aft'),(-802,-340,-95.5,'port-aft')]:
            corners=np.array([[x+dx,y+dy,z] for dx in (-53,65) for dy in (-45,45) for z in (-163.5,roof)])-eye
            dep=corners@fwd
            xy=np.column_stack((w*.5+focal*(corners@right)/dep,h*.5-focal*(corners@up)/dep))
            x0,y0=np.floor(xy.min(0)).astype(int);x1,y1=np.ceil(xy.max(0)).astype(int)
            assert 0<x0<x1<w and 0<y0<y1<h
            a,b,c=(f[y0:y1,x0:x1] for f in frames)
            delta=[int(np.count_nonzero(np.abs(u-t).max(2)>12)) for u,t in ((b,a),(c,b))]
            assert min(delta)>0,(v,n,delta)
            regions[n]=dict(bounds=[int(k) for k in (x0,y0,x1,y1)],legAndDoorChangedPixels=delta)
        for i,p in enumerate(regions.values()):
            for q in list(regions.values())[i+1:]:
                a,b,c,d=p['bounds'];e,f,g,h=q['bounds']
                assert c<=e or g<=a or d<=f or h<=b
        checks[v]=regions
    (dest/'visibility.json').write_text(json.dumps(checks,indent=2))

if __name__=='__main__':
    take,mode=sys.argv[1:];folder=ROOT/'shipping'/take/mode
    if mode=='scout':sheet(folder,folder/'framing.jpg')
    else:
        dest=ROOT/'review';dest.mkdir(exist_ok=True)
        movies(folder,dest);sheet(folder,dest/'stages.jpg');check_visibility(folder,dest)
