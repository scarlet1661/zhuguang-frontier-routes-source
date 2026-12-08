"""Review up to four genuine working frames. Copy only accepted inputs to a scratch compositor."""
import os,sys,subprocess,tempfile,shutil,json,math
from pathlib import Path
from PIL import Image
from builds import LAB,OUT,load,write,digest
from resource_budget import sample,GIB
for n in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[n]='1'
import numpy as np
from frame_cache import install
from render_brief import A
assert min(sample())>4*GIB
src=A/'source';work=A/'work';fp=install(src)
import fm_lane
P=load(src/'fm_params.json');t=load(work/'data/track.json');cam=load(work/'data/chase.json')['frames'];clip='C_exit_to_arrival'
d={k:np.asarray(v) for k,v in t['destinationFrame'].items()}
planner=fp.Planner(P,t,cam,LAB.parent,work,[v['pos'] for v in fm_lane.lane_points(P['proposal']['approachLane'],d)])
k0=round(P['clips'][clip]['t0']*t['fps'])
with tempfile.TemporaryDirectory(prefix='wayfarer-quick-composite-') as name:
    temp=Path(name).resolve()
    assert temp.parent==Path(tempfile.gettempdir()).resolve() and temp.name.startswith('wayfarer-quick-composite-')
    def copy(rel):
        dest=temp/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(work/rel,dest);return dest
    for rel in ['data/track.json','data/chase.json','overlay/window_mask.npy','overlay/glass_linear.npy','fl01-geometry/geometry.npz']+[x.relative_to(work) for x in (work/'overlay').glob('plate_*_linear.npy')]:copy(rel)
    rows=[]
    for k in (2220,2300,2730,3192,3304,3320):
        layers=[]
        for v in ('chase','chase-lane'):
            plan=planner.plan(v,k)
            if not plan['needed']:continue
            loc=Path('objects')/v/f'k{k:05d}.npz';f=work/loc
            if not f.is_file() or fp.stored_fingerprint(f)!=fp.fingerprint(plan):break
            layers.append(loc)
        else:
            for loc in layers:copy(loc)
            rows.append((k,[x.as_posix() for x in layers]))
        if len(rows)==4:break
    assert rows,'No complete matching views; refuse stale composite'
    ids=temp/'frames.json';write(ids,[k-k0 for k,_ in rows])
    r=subprocess.run([sys.executable,'-B',str(src/'fm_chase_render.py'),str(src),str(LAB.parent),str(temp),clip,str(ids)],cwd=temp,creationflags=subprocess.CREATE_NO_WINDOW,capture_output=True)
    if r.returncode:raise RuntimeError(r.stderr.decode('utf-8','replace')[-2500:])
    images=[]
    for k,layers in rows:
        f=temp/'frames'/(clip+'-chase')/f'{k-k0:04d}.png'
        with Image.open(f) as im:
            im=im.convert('RGB');im.thumbnail((1080,430));images.append(im.copy())
    path=OUT/'claude-current-comparison.webp'
    images[0].save(path,'WEBP',save_all=True,append_images=images[1:],duration=1600,loop=0,quality=90)
    images[0].save(OUT/'claude-current-comparison.jpg',quality=88)
    write(OUT/'early-review.json',dict(passed=True,source='original CPU compositor, same camera and exposure; separate scratch; no Blender or GPU',frames=rows,notContinuous=True,sha=digest(path)))
    print('accepted current frames:',[k for k,_ in rows])
