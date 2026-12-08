"""Take a normal-lens look around the saved seated panorama, with no camera translation."""
from pathlib import Path
import math
import argparse
import shutil
import subprocess
import numpy as np
from PIL import Image

parser=argparse.ArgumentParser()
parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01HelmClayOptions/full-cabin")
root=parser.parse_args().root
fps=24
# Time, head yaw, head pitch. Pause just long enough to inspect each object.
keys=[(0,0,-14),(1.3,0,-14),(3.6,-87,2),(4.4,-87,2),
      (6.8,-148,22),(7.5,-148,22),(9.6,-179,1),(10.4,-179,1),
      (12.8,-267,-5),(13.6,-267,-5),(16.1,-340,-42),(17,-340,-42),(19,-360,-14)]
def orientation(t):
    for (a,x,y),(b,xx,yy) in zip(keys,keys[1:]):
        if t<=b:
            u=(t-a)/(b-a);u=u*u*(3-2*u)
            return ((x+(xx-x)*u+180)%360-180,y+(yy-y)*u)
    return (0,-14)
src=np.asarray(Image.open(root/"seated-360.png").convert("RGB"))
ih,iw=src.shape[:2];w,h=1152,648
tan=math.tan(math.radians(79)/2)
x=((np.arange(w,dtype=np.float32)+.5)/w*2-1)[None,:]*tan
y=(1-(np.arange(h,dtype=np.float32)+.5)/h*2)[:,None]*(tan*h/w)
inverse_length=1/np.sqrt(1+x*x+y*y)
def rgb(yaw,pitch):
    # Absolute world yaw and pitch, retaining the horizon at zero roll.
    # Sampling every view directly also removes any Euler-increment drift.
    yaw,pitch=np.radians([yaw,pitch])
    cp,sp=float(np.cos(pitch)),float(np.sin(pitch))
    lon=yaw+np.arctan2(x,cp-y*sp)
    lat=np.arcsin(np.clip((sp+y*cp)*inverse_length,-1,1))
    u=np.mod((lon/(2*math.pi)+.5)*iw-.5,iw)
    v=np.clip((.5-lat/math.pi)*ih-.5,0,ih-1)
    i=u.astype(np.int32);j=v.astype(np.int32)
    ii=(i+1)%iw;jj=np.minimum(j+1,ih-1)
    dx=(u-i).astype(np.float32)[:,:,None];dy=(v-j).astype(np.float32)[:,:,None]
    first=src[j,i]*(1-dx)+src[j,ii]*dx
    second=src[jj,i]*(1-dx)+src[jj,ii]*dx
    return np.uint8(first*(1-dy)+second*dy+.5).tobytes()
output=root/"seated-look-around.mp4"
temporary=root/"seated-look-around.part.mp4"
process=subprocess.Popen([shutil.which("ffmpeg"),"-hide_banner","-loglevel","error","-y","-f","rawvideo",
    "-pix_fmt","rgb24","-s",f"{w}x{h}","-r",str(fps),"-i","-","-an","-c:v","libx264",
    "-preset","fast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(temporary)],stdin=subprocess.PIPE)
try:
    last=None;pixels=None
    for i in range(round(fps*keys[-1][0])):
        angles=orientation(i/fps)
        if angles!=last:pixels=rgb(*angles);last=angles
        process.stdin.write(pixels)
finally:
    process.stdin.close()
if process.wait()!=0:raise RuntimeError("Could not encode the cockpit look-around")
temporary.replace(output)
