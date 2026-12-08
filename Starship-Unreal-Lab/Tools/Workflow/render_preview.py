"""Read a second of completed, fingerprint-matched FLIGHT-02 samples. Never write to artist work."""
import json,os,statistics,sys,time
from pathlib import Path
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[key]='1'
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from builds import LAB,OUT,load,write,digest
from render_brief import A
from frame_cache import install
src=A/'source';work=A/'work';fp=install(src)
import fm_lane
P=load(src/'fm_params.json');t=load(work/'data/track.json');cam=load(work/'data/chase.json')['frames']
d={k:np.asarray(v) for k,v in t['destinationFrame'].items()}
planner=fp.Planner(P,t,cam,LAB.parent,work,[v['pos'] for v in fm_lane.lane_points(P['proposal']['approachLane'],d)])
root=work/'objects/chase'; fps=t['fps']
stamp=sorted(((p.stat().st_mtime,int(p.stem[1:])) for p in root.glob('k*.npz') if p.stem[1:].isdigit()),reverse=True)
sample=[(a[0]-b[0])/(a[1]-b[1]) for a,b in zip(stamp[:15],stamp[1:16]) if a[1]==b[1]+1 and 0<a[0]-b[0]<120]
last=stamp[0][1];wanted=list(range(last-int(fps),last+1,2)); frames=[]
for k in wanted:
    f=root/f'k{k:05d}.npz';spec=planner.plan('chase',k);key=fp.fingerprint(spec)
    if not f.is_file() or fp.stored_fingerprint(f)!=key:continue
    with np.load(f,allow_pickle=False) as z:
        rgba=np.asarray(z['rgba'],dtype=np.float32)
    if not np.all(np.isfinite(rgba)):raise ValueError('invalid RGBA')
    alpha=np.clip(rgba[:,:,3:],0,1)
    rgb=np.maximum(rgba[:,:,:3],0)+(1-alpha)*np.array([.016,.023,.03],dtype=np.float32)
    rgb=np.where(rgb<=.0031308,12.92*rgb,1.055*np.power(rgb,1/2.4)-.055)
    im=Image.fromarray(np.uint8(np.clip(rgb,0,1)*255)).resize((640,360),Image.Resampling.LANCZOS)
    frame=Image.new('RGB',(640,394),(17,24,31));frame.paste(im,(0,34))
    label=ImageDraw.Draw(frame);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
    label.text((12,7),f'制作中 · 已核实的追尾物体层  |  {t["frames"][k]["t"]:.2f} 秒  |  未合成天空、航道或 HUD',font=font,fill=(225,233,240))
    frames.append((k,frame))
assert len(frames)>=8 and all(y[0]-x[0]==2 for x,y in zip(frames,frames[1:])), 'Not enough current contiguous samples; no preview written'
target=OUT/'render-now.webp'
frames[0][1].save(target,'WEBP',save_all=True,append_images=[v for _,v in frames[1:]],duration=round(2000/fps),loop=0,quality=84,method=2)
with Image.open(target) as z:assert z.n_frames==len(frames)
write(OUT/'render-now.json',dict(scope='current artist objects layer only; not Unreal, not final composite',passed=True,sourceFrames=[k for k,_ in frames],phase=t['frames'][last]['phase'],fpsOfSource=fps,displayFps=fps/2,latestAdjacentSamples=len(sample),recentMedianSecondsPerFrame=statistics.median(sample) if sample else None,secondsRepresented=(frames[-1][0]-frames[0][0])/fps,sha=digest(target)))
print(len(frames),frames[0][0],last,statistics.median(sample) if sample else None)
