"""Trace the hall observer's rays through the actual inner pane to the terminal shell."""
from collections import Counter
from pathlib import Path
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from counter_reach import lab,evidence,read,sha,unit,xyz
sys.path.insert(0,str(lab/'Tools/Outer561'))
from review import unpack

def first_hit(eye,rays,tri,min_t):
    depth=np.full(len(rays),np.inf)
    face=np.full(len(rays),-1)
    for i,(a,b,c) in enumerate(tri):
        ab,ac=b-a,c-a
        p=np.cross(rays,ac)
        det=p@ab
        valid=abs(det)>1.e-8
        det=np.where(valid,det,1.)
        q=np.cross(eye-a,ab)
        u=(p@(eye-a))/det
        v=(rays@q)/det
        t=(ac@q)/det
        take=valid&(u>=0)&(v>=0)&(u+v<=1)&(t>min_t)&(t<depth)
        depth[take]=t[take]
        face[take]=i
    return depth,face

def main():
    out=evidence/'Counter716/window'
    out.mkdir(exist_ok=True)
    art=lab.parent/'Starship-Interior/artifacts/gameplay-art'
    w06=art/'ART-WORLD-06-industrial-port-v1/candidate-window-p1'
    fbx=w06/'fbx/SM_W06_Industrial_TerminalWindow.fbx'
    shell=unpack(fbx)
    scene=read(lab/'Content/Industrial495/Data/assembly.json')
    window=next(r for r in scene['pieces'] if r['id'].endswith('/008'))
    pane_fbx=art/'ART-WORLD-05-station-interior-v1/staging-p0/fbx/SM_W05_Pane_View.fbx'
    assert sha(pane_fbx)==window['sourceSha256']
    assert sha(fbx) in (w06/'SHA256SUMS.txt').read_text('utf8')
    base=next(r for r in read(lab/'Content/World428/Data/assembly.json')['pieces'] if r['id']=='outer_hub/006')
    assert scene['shellAsset'].endswith('/'+fbx.stem) and base['scale']==1
    assert all(np.array_equal([r['xAxisUe'],r['yAxisUe'],r['zAxisUe']],np.eye(3)) for r in (window,base))
    pane=unpack(pane_fbx)['vertices'][:,[1,0,2]]+window['locationUeCm']
    low,high=pane.min(0),pane.max(0)
    shell_xyz=shell['tris'][:,:,[1,0,2]]+base['locationUeCm']
    assert len(shell_xyz)==312
    result=dict(shellSHA=sha(fbx),paneSHA=sha(pane_fbx),innerGlass=window['asset'],
                method='2-sided exterior terminal triangles after inner pane only; no lighting simulation',views={})
    for h in (720,1080):
        folder=evidence/'Counter716/normal/shipping'/str(h)
        name='industrial-hall-berth.png'
        receipt=read(folder/'captures.json')
        assert receipt['images'][name]==sha(folder/name)
        sample=next(s for s in receipt['samples'] if s['file']==name)
        assert sample['fixedObserver']
        photo=Image.open(folder/name).convert('RGB')
        eye,aim=xyz(sample['eye']),xyz(sample['target'])
        floor_shift=eye[2]-5
        pane_low=low+np.array([0,0,floor_shift])
        pane_high=high+np.array([0,0,floor_shift])
        fwd=unit(aim-eye);side=unit(np.cross([0,0,1],fwd));up=np.cross(fwd,side)
        width=photo.width
        focal=width/2/math.tan(math.radians(38))
        step=4 if h==720 else 6
        xs,ys=np.meshgrid(np.arange(step//2,width,step),np.arange(step//2,h,step))
        xs,ys=xs.ravel(),ys.ravel()
        rays=fwd+(xs[:,None]+.5-width/2)*side/focal-(ys[:,None]+.5-h/2)*up/focal
        plane=(pane_high[1]-eye[1])/rays[:,1]
        pts=eye+rays*plane[:,None]
        visible=(plane>0)&(pts[:,0]>low[0]+6)&(pts[:,0]<high[0]-6)&(pts[:,2]>pane_low[2]+6)&(pts[:,2]<pane_high[2]-6)
        xs,ys,rays,plane=xs[visible],ys[visible],rays[visible],plane[visible]
        dist,face=first_hit(eye,rays,shell_xyz,plane)
        hit=face>=0
        group=np.full(len(face),'clear',dtype=object)
        group[hit]=np.array(shell['names'])[shell['slots'][face[hit]]]
        center=eye+rays[hit]*dist[hit,None]
        luma=np.asarray(photo.convert('L'))[ys,xs]
        result['views'][str(h)]=dict(imageSHA=sha(folder/name),samplingStepPx=step,probes=len(face),
            shellFirstHit=dict(Counter(group.tolist())),hitXYZRangeCm=[center.min(0).tolist(),center.max(0).tolist()] if len(center) else [],
            mostFrequentHitFaces=Counter(map(int,face[hit])).most_common(6),
            medianPaneLuma8=float(np.median(luma)))
        if h==720:
            ink=ImageDraw.Draw(photo)
            font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
            for x,y,g in zip(xs[::6],ys[::6],group[::6]):
                ink.point((int(x),int(y)),fill='#ffbf60' if g!='clear' else '#41e8db')
            ink.text((22,62),'MAIN716 大厅回望 · 橙点射线穿过内窗后命中站壳',font=font,fill='white',stroke_width=2,stroke_fill='#26313b')
            photo.save(out/'hall-ray-overlay.png')
    # A separate on-foot photo documents whether the view through both windows ever reaches the berth.
    walk=evidence/'Review499/client/terminal/shipping/720'
    proof=read(walk/'phase-126.json')
    assert proof['actualPackagedClient'] and proof['passed']
    assert any(s['file']=='industrial-window.png' for s in proof['presentationMetrics']['samples'])
    name='industrial-window.png'
    assert sha(walk/name)==read(walk/'originals.json')[name]
    result['onFootReference']=dict(photo=str(walk/name),sha256=sha(walk/name),receipt=str(walk/'phase-126.json'))
    # At a documented eye height, trace the final transverse leg of the walking route to the berth centre.
    # Both apertures must admit the ray. Applying the inner-pane rectangle also excludes views via the passage.
    marks=[]
    for x in range(651):
        eye=np.array([float(x),10245.,-10.])
        ray=np.array([0.,0.,60.])-eye
        cross=eye+ray*((high[1]-eye[1])/ray[1])
        if not (low[0]<cross[0]<high[0] and low[2]<cross[2]<high[2]):continue
        t,_=first_hit(eye,ray[None,:],shell_xyz,0.)
        if t[0]>=1.:marks.append(x)
    intervals=[[int(a[0]),int(a[-1])] for a in np.split(marks,np.flatnonzero(np.diff(marks)>1)+1) if len(a)]
    result['walkToBench']=dict(eyeYcm=10245,eyeZcm=-10,targetCm=[0,0,60],insidePaneAndClearOfShellXcm=intervals,
        stepCm=1,scope='inner pane and terminal shell only; eye height is the authored bench reference')
    (out/'sightline.json').write_bytes(json.dumps(result,ensure_ascii=False,indent=2).encode())
    print(result['walkToBench'])

if __name__=='__main__':
    main()
