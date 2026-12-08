"""Encode the fixed-camera Shipping captures at their original simulation speed."""
from pathlib import Path
import json
import math
import re
import shutil
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01PortFire923.review import banner,font

ROOT=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01Attitude926'
STATES={'pitch-up':'抬头','pitch-down':'低头','roll-left':'向左轴滚','roll-right':'向右轴滚','barrel-left':'向左桶滚','barrel-right':'向右桶滚'}

def read(path):
    return json.loads(path.read_bytes())

def center(sample):
    def vec(key):
        return np.array(list(map(float,re.findall(r'=([-\d.]+)',sample[key]))))
    eye=vec('camera'); fwd=vec('aim')-eye; fwd/=np.linalg.norm(fwd)
    right=np.array([-fwd[1],fwd[0],0.]);right/=np.linalg.norm(right)
    up=np.cross(fwd,right);d=np.array(sample['shift'])-eye
    cx=sample['height']*8/9;cy=sample['height']/2
    f=cx/math.tan(math.radians(69/2))
    return (cx+f*(d@right)/(d@fwd),cy-f*(d@up)/(d@fwd))

def encode(path,size,frames):
    cmd=[shutil.which('ffmpeg'),'-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',size,'-framerate','25','-i','pipe:0','-an','-c:v','libx264','-crf','17','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
    count=0
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for frame in frames:
            p.stdin.write(frame.tobytes());count+=1
        p.stdin.close()
        if p.wait():raise RuntimeError(path)
    probe=subprocess.check_output([shutil.which('ffprobe'),'-v','error','-select_streams','v:0','-show_entries','stream=width,height,nb_frames','-of','json',str(path)])
    s=json.loads(probe)['streams'][0];assert int(s['nb_frames'])==count and f"{s['width']}x{s['height']}"==size

def run():
    directory=Path(read(ROOT/'result.json')['directory'])
    samples=read(directory/'phase-110.json')['presentationMetrics']['samples']
    review=ROOT/'review';review.mkdir(exist_ok=True)
    groups={k:[s for s in samples if s['file'].startswith(k+'-')] for k in STATES}
    raw_hd=Path(read(ROOT/'result-1080.json')['directory'])
    wide=Path(read(ROOT/'review-wide.json')['directory'])
    new=read(wide/'phase-110.json')['presentationMetrics']['samples']
    for k in groups:
        if not k.startswith('pitch'):
            replacements=[r for r in new if r['file'].startswith(k+'-')]
            for baseline,r in zip(groups[k],replacements,strict=True):
                assert all(baseline[key]==r[key] for key in ('active','step','shift','roll','pitch'))
            groups[k]=replacements
    old_src=read(ROOT/'observer/build.json')['sourceHashes']
    wide_src=read(ROOT/'observer-wide/build.json')['sourceHashes']
    assert old_src.keys()==wide_src.keys()
    changed_sources={Path(k).name for k in old_src if old_src[k]!=wide_src[k]}
    assert changed_sources <= {'WayfarerAssets382Audit.inl'},changed_sources
    def load_frame(s,folder=directory):
        with Image.open(folder/s['file']) as im:return im.convert('RGB')
    def movie():
        for k,rows in groups.items():
            for s in rows:
                yield banner(load_frame(s,raw_hd if k.startswith('pitch') else wide),STATES[k],f"实机  ·  点火 {len(s['active'])} 口")
    encode(review/'six-maneuvers.mp4','1920x1188',movie())
    paired=[groups['roll-right'],groups['barrel-right']]
    paths=[[center(s) for s in rows] for rows in paired]
    def compare():
        for i in range(max(map(len,paired))+10):
            page=Image.new('RGB',(1040,336),'#182127')
            for j,rows in enumerate(paired):
                n=min(i,len(rows)-1)
                im=load_frame(rows[n],wide);draw=ImageDraw.Draw(im)
                points=paths[j][:n+1]
                if len(points)>1:draw.line(points,fill='#75e5cd',width=5)
                x,y=points[-1];draw.ellipse((x-6,y-6,x+6,y+6),outline='#6ef4d5',width=4)
                scaled=im.resize((520,292),Image.Resampling.LANCZOS);page.paste(scaled,(j*520,44))
                ImageDraw.Draw(page).text((j*520+12,21),('右轴滚  ·  原地转身' if j==0 else '右桶滚  ·  向前绕行'),font=font(19),fill='#f4f6ee',anchor='lm')
            yield page
    comparison=review/'roll-comparison.mp4'
    encode(comparison,'1040x336',compare())
    gif=review/'roll-comparison.gif'
    subprocess.run([shutil.which('ffmpeg'),'-loglevel','error','-y','-i',str(comparison),'-filter_complex','fps=15,split[g][p];[p]palettegen=max_colors=192[pal];[g][pal]paletteuse=dither=bayer:bayer_scale=3','-loop','0',str(gif)],check=True)
    with Image.open(gif) as im:assert im.n_frames>=50
    # A complete, unannotated shot of the four-port pitch impulse, seen from the side.
    pitch_pair=Image.new('RGB',(1280,400),'#182127')
    for column,(key,title) in enumerate([('pitch-up','抬头'),('pitch-down','低头')]):
        state=next(r for r in groups[key] if len(r['active'])==4 and abs(r['momentPitch'])>.9 and r['step']>=10)
        im=load_frame(state,raw_hd).resize((640,360),Image.Resampling.LANCZOS)
        pitch_pair.paste(im,(column*640,40))
        ImageDraw.Draw(pitch_pair).text((column*640+12,20),title,font=font(21),fill='#f4f6ee',anchor='lm')
    pitch_pair.save(review/'pitch-pair.jpg',quality=94,subsampling=0)
    report={}
    for k,rs in groups.items():
        shifts=[r['shift'] for r in rs];spin=sum(math.remainder(b['roll']-a['roll'],math.tau) for a,b in zip(rs,rs[1:]))
        report[k]=dict(frames=len(rs),travelEndCm=shifts[-1],maxSideCm=max(abs(p[1]) for p in shifts),rollDeg=math.degrees(spin),pitchDeg=math.degrees(rs[-1]['pitch']),endLit=rs[-1]['active'])
    (review/'measurements.json').write_text(json.dumps(report,indent=2),'utf8')
if __name__=='__main__':run()

