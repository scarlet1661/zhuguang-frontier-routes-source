"""Separate screen coverage from scene occlusion at the actual feed-link discharge."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from transfer659_sight import lab, evidence, read, site
sys.path.insert(0,str(lab/'Tools/Foundation574'))
from check_views import xyz,ue_basis

def main():
    family=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1'
    hand=read(family/'handoff-main659-feed-link-r2.json')['deliver']
    pack=lab.parent/hand['package']
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    manifest=pack/'SHA256SUMS.txt'
    assert digest(manifest)==hand['sha256sums']
    files=set()
    for line in manifest.read_text('utf-8-sig').splitlines():
        want,name=line.split(maxsplit=1)
        path=(pack/name.lstrip('*')).resolve()
        assert path.is_relative_to(pack) and path not in files and digest(path)==want
        files.add(path)
    assert files|{manifest}=={p for p in pack.rglob('*') if p.is_file()}
    assert len(files)+1==hand['files']
    folder=evidence/'BerthContact641/terminal/shipping/720'
    photo=folder/'berth-wide.png'
    assert digest(photo)==read(folder/'originals.json')[photo.name]
    shot=next(s for s in read(folder/'phase-108.json')['presentationMetrics']['samples'] if s['file']==photo.name)
    eye=xyz(shot['siteCameraCm'])/100
    basis=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    def project(p):
        q=(p-eye)@basis.T
        return np.array([640,360])+640/np.tan(np.deg2rad(shot['fov']/2))*np.array([q[1],-q[2]])/q[0]
    scene,lo,hi=site()
    names=np.repeat(list(scene),[len(t) for t in scene.values()])
    a,b,c=np.moveaxis(np.concatenate(list(scene.values())),1,0)
    ab,ac=b-a,c-a
    def blocker(p):
        # All tested segments stay north of the added south service bridge.
        assert np.any(np.minimum(eye,p)>hi) or np.any(np.maximum(eye,p)<lo)
        d=p-eye
        pv=np.cross(d,ac);det=(ab*pv).sum(1)
        den=np.where(abs(det)>1e-8,det,1)
        delta=eye-a;q=np.cross(delta,ab)
        u=(delta*pv).sum(1)/den;v=(q*d).sum(1)/den;t=(ac*q).sum(1)/den
        idx=np.where((abs(det)>1e-8)&(u>=0)&(v>=0)&(u+v<=1)&(t>0)&(t<1-.02/np.linalg.norm(d)))[0]
        return names[idx[t[idx].argmin()]] if len(idx) else 'clear'
    dest=evidence/'Transfer659'
    im=Image.open(photo).convert('RGB');draw=ImageDraw.Draw(im)
    rows={}
    for key,z in [('hopper',35.),('chute',35.6),('belt',38.6)]:
        center=np.array([0.,126.5,z])
        projections=[];hits=Counter();covered=0
        for dx in np.linspace(-1,1,5):
            for dy in np.linspace(-1,1,5):
                p=center+[dx,dy,0];px=project(p);projections.append(px)
                covered+=int(18<=px[0]<=295 and 14<=px[1]<=50)
                hits[blocker(p)]+=1
        xy=project(center)
        draw.ellipse((xy[0]-3,xy[1]-3,xy[0]+3,xy[1]+3),outline={'hopper':'lime','chute':'cyan','belt':'orange'}[key],width=2)
        rows[key]=dict(centerPx=xy.round(2).tolist(),firstBlocker=blocker(center),hudSamples=covered,sceneHits=dict(hits),
                       pixelRange=np.round([np.min(projections,axis=0),np.max(projections,axis=0)],2).tolist())
    im.save(dest/'r2-hopper-sightline.png')
    check=read(pack/'data/check.json')
    data=dict(commit='c759a5c1',manifestSHA=digest(manifest),files=len(files)+1,sourceImageSHA=digest(photo),
              points=rows,context='25 samples over the 2 m chute footprint at each height. Scene hits use installed geometry only.',clearance=check['narrowest'][:6],
              decision='Close E659-01 on installed gantry occlusion at the hopper and chute; E659-02 is conditional and not triggered.',
              authorRevision='Shared-log correction only.',installed=False,unrealVerified=False,gpuVerified=False)
    (dest/'r2-review.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf-8')
    print(rows,check['narrowest'][:3])

if __name__=='__main__':
    main()
