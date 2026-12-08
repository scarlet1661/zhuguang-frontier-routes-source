"""Measure the visible left outer face from ordinary near-arrival photographs."""
import hashlib
import itertools
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from transfer659_sight import evidence, lab, mine_rows, read, site
sys.path[:0] = [str(lab/'Tools/Outer561'), str(lab/'Tools/Foundation574')]
from review import unpack
from check_views import xyz, ue_basis

out = evidence/'LeftFace699'
out.mkdir(exist_ok=True)
roi = (111, 121, 311, 441)  # Away from the HUD, silhouettes, ship and cavern opening.


def first_hits(scene, eye, axes, f, xs, ys, height):
    """Nearest two-sided scene triangle, at pixel centres, with perspective-correct depth."""
    depth = np.full((len(ys), len(xs)), np.inf)
    owner = np.full(depth.shape, -1)
    face = np.full(depth.shape, -1)
    for number, tris in enumerate(scene.values()):
        camera = (tris-eye) @ axes.T
        if np.all(camera[:,:,0]<=0):continue
        if np.any(camera[:,:,0]<=0):
            raise ValueError('Scene intersects camera plane; clip before projecting.')
        px = height*8/9+f*camera[:,:,1]/camera[:,:,0]
        py = height/2-f*camera[:,:,2]/camera[:,:,0]
        visible = (px.max(1)>=xs[0]) & (px.min(1)<=xs[-1]) & (py.max(1)>=ys[0]) & (py.min(1)<=ys[-1])
        for i in np.flatnonzero(visible):
            x,y=px[i],py[i]
            left,right=np.searchsorted(xs,[x.min(),x.max()],side='left')
            top,bottom=np.searchsorted(ys,[y.min(),y.max()],side='left')
            region=np.s_[top:bottom+1,left:right+1]
            u,v=xs[None,left:right+1]-x[0],ys[top:bottom+1,None]-y[0]
            determinant=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0])
            if abs(determinant)<1e-9:continue
            a=(u*(y[2]-y[0])-v*(x[2]-x[0]))/determinant
            b=((x[1]-x[0])*v-(y[1]-y[0])*u)/determinant
            z=1/((1-a-b)/camera[i,0,0]+a/camera[i,1,0]+b/camera[i,2,0])
            nearer=(a>=0)&(b>=0)&(a+b<=1)&(z<depth[region])
            depth[region][nearer]=z[nearer]
            owner[region][nearer]=number
            face[region][nearer]=i
    return depth,owner,face


def run():
    model=evidence/'Foreground660/SM_MineRock_Foreground.fbx'
    assert hashlib.sha256(model.read_bytes()).hexdigest()==read(evidence/'Foreground660/reopen.json')['fbxSHA']
    mesh=unpack(model)
    scene,_,_=site()
    name='foundation574/rock00'
    triangles=scene[name]
    np.testing.assert_allclose(triangles,mesh['tris'][:,:,[1,0,2]]*.01,atol=1e-6)
    current=mine_rows('Access698')
    previous=mine_rows('Mouth624')
    added=current.keys()-previous.keys()
    assert added=={'belt_mine/bridge637','belt_mine/ladder691'} and not previous.keys()-current.keys()
    assert all(current[k]==v for k,v in previous.items() if k!='belt_mine/'+name)
    row=current['belt_mine/'+name]
    assert row['visualAsset']==read(evidence/'Foreground660/reopen.json')['asset']
    image_sets={}
    for height in (720,1080):
        folder=evidence/'Access698/normal/shipping'/str(height)/'mine'
        photo=folder/'approach-near.png'
        signature=hashlib.sha256(photo.read_bytes()).hexdigest()
        assert signature==read(folder/'captures.json')['images'][photo.name]
        shot=next(s for s in read(folder/'phase-108.json')['presentationMetrics']['samples'] if s['file']==photo.name)
        eye=xyz(shot['siteCameraCm'])/100
        axes=ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
        f=height*8/9/np.tan(np.deg2rad(shot['fov']/2))
        l,t,r,b=np.rint(np.asarray(roi)*height/720).astype(int)
        for key in added:
            extra=current[key]
            assert extra['scale']==1 and extra['locationUeCm']==[0,0,0]
            corners=np.array(list(itertools.product(*zip(*extra['boundsUeCm']))))/100
            basis=np.array([extra[k] for k in ('xAxisUe','yAxisUe','zAxisUe')])
            # Enclose both the recorded bounds and their oriented placement.
            camera=(np.vstack((corners,corners@basis))-eye)@axes.T
            assert np.min(camera[:,0])>0
            x=height*8/9+f*camera[:,1]/camera[:,0]
            y=height/2-f*camera[:,2]/camera[:,0]
            assert x.max()<l or x.min()>=r or y.max()<t or y.min()>=b
        xs=np.arange(l,r)+.5
        ys=np.arange(t,b)+.5
        depth,owner,face=first_hits(scene,eye,axes,f,xs,ys,height)
        mask=owner==list(scene).index(name)
        ids,counts=np.unique(face[mask],return_counts=True)
        if height==720:
            from collections import Counter
            assert mask.all() and np.all(mesh['slots'][ids]==0)
            cam=(triangles[ids]-eye)@axes.T
            sx=height*8/9+f*cam[:,:,1]/cam[:,:,0]
            sy=height/2-f*cam[:,:,2]/cam[:,:,0]
            contained=((sx>=l)&(sx<r)&(sy>=t)&(sy<b)).all(1)
            editable=ids[contained]
            topology=mesh['indices'][editable]
            edges=Counter(tuple(sorted((a,b))) for corners in topology for a,b in zip(corners,np.roll(corners,-1)))
            boundary=[[int(v) for v in edge] for edge,n in edges.items() if n==1]
            scope=dict(source=str(model),sha256=read(evidence/'Foreground660/reopen.json')['fbxSHA'],
                triangleIndexBase=0,editableFaces=editable.tolist(),lockedBoundaryEdges=boundary,
                material='MI_CavernNaturalPhoto',roi720=list(roi),siteRow=row,originalPhoto=str(photo),
                restriction='Keep perimeter, silhouette, cavern opening and query mesh. No protrusion beyond the installed rock. Report maximum deviation from the query mesh.')
            (out/'face-scope.json').write_text(json.dumps(scope,ensure_ascii=False,indent=2),encoding='utf-8')
        edges=triangles[ids,1:]-triangles[ids,:1]
        normal=np.cross(edges[:,0],edges[:,1])
        normal/=np.linalg.norm(normal,axis=1)[:,None]
        avg=np.average(normal,axis=0,weights=counts)
        avg/=np.linalg.norm(avg)
        angles=np.rad2deg(np.arccos(np.clip(normal@avg,-1,1)))
        uv=mesh['uv'][ids,1:]-mesh['uv'][ids,:1]
        s=np.linalg.svd(np.linalg.pinv(edges)@uv,compute_uv=False)
        ratio=s[:,0]/s[:,1]
        def percentiles(values):
            return np.percentile(np.repeat(values,counts),[10,50,90]).round(3).tolist()
        rays=axes[0]+(xs[None,:,None]-height*8/9)/f*axes[1]-(ys[:,None,None]-height/2)/f*axes[2]
        points=eye+depth[mask,None]*rays[mask]
        points-=points.mean(0)
        _,_,vt=np.linalg.svd(points,full_matrices=False)
        departures=points@vt[-1]
        base=Image.open(photo).convert('RGB')
        marked=base.copy()
        ImageDraw.Draw(marked).rectangle((l,t,r-1,b-1),outline='#ffb749',width=2)
        marked.save(out/f'left-face-{height}.png')
        image_sets[height]=dict(photo=str(photo),sha256=signature,roi=[int(x) for x in (l,t,r,b)],
            bodyPixelShare=float(mask.mean()),faces=len(ids),coverageBySlot={mesh['names'][k]:int(counts[mesh['slots'][ids]==k].sum()) for k in set(mesh['slots'][ids])},
            depthM=[float(depth[mask].min()),float(depth[mask].max())],
            planeNormalDeviationDegP10P50P90=percentiles(angles),localUVStretchP10P50P90=percentiles(ratio),
            planeResidualP10P90M=np.percentile(departures,[10,90]).round(2).tolist(),
            siteBoundsM=np.round([np.min(eye+depth[mask,None]*rays[mask],axis=0),np.max(eye+depth[mask,None]*rays[mask],axis=0)],2).tolist())
    (out/'measure.json').write_text(json.dumps(image_sets,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(image_sets,ensure_ascii=False))


if __name__=='__main__':run()
