"""Screen rigid 001+002 moves against the north cut and existing bearing surfaces."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont

from left_face699 import evidence,read,site,ue_basis,xyz,unpack
from crusher_turn_study import rotation

out=evidence/'Bench706/north-pair'


def surface_height(x,y,terrain):
    """Vertical intersections with the walkable inner floor, natural terraces and deck."""
    h=np.full(x.shape,-np.inf)
    for name,mesh in terrain.items():
        for a,b,c in mesh:
            e,d=b-a,c-a
            det=e[0]*d[1]-e[1]*d[0]
            if abs(det)<1.e-8:continue
            box=np.stack([a,b,c])
            mask=(x>=box[:,0].min()-1.e-8)&(x<=box[:,0].max()+1.e-8)&(y>=box[:,1].min()-1.e-8)&(y<=box[:,1].max()+1.e-8)
            if not mask.any():continue
            dx,dy=x[mask]-a[0],y[mask]-a[1]
            u=(dx*d[1]-dy*d[0])/det; v=(e[0]*dy-e[1]*dx)/det
            z=a[2]+u*e[2]+v*d[2]
            valid=(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)
            if name=='floor':valid&=(z<=0)&(z>=-60)
            h[mask]=np.maximum(h[mask],np.where(valid,z,-np.inf))
    return h


def main(area):
    out.mkdir(exist_ok=True)
    scene=site()[0]
    photo=evidence/'Bench706/baseline/720/berth-wide.png'
    cap=read(photo.parent/'captures.json')
    sha=hashlib.sha256(photo.read_bytes()).hexdigest()
    assert cap['images'][photo.name]==sha
    pack=read(evidence/'YardBoom701/normal-r2/packaged-world/review.json')['actual']
    manifest=Path(pack['path'])
    assert hashlib.sha256(manifest.read_bytes()).hexdigest()==pack['sha256']
    installed={r['id']:r for r in read(manifest)['pieces']}
    for key,part in zip(('001','002'),read(evidence/'Surface577/connections/main-review.json')['parts'],strict=True):
        row=installed['belt_mine/'+key]; src=Path(part['source'])
        assert row['visualAsset']==part['candidate'] and hashlib.sha256(src.read_bytes()).hexdigest()==part['sourceSHA']
        basis=np.array([row[a+'AxisUe'] for a in 'xyz'])
        actual=(unpack(src)['tris'][...,[1,0,2]]@basis*row['scale']+row['locationUeCm'])/100
        np.testing.assert_allclose(actual,scene[key],atol=1.e-6)
    np.testing.assert_allclose(unpack(evidence/'Foreground660/SM_MineRock_Foreground.fbx')['tris'][...,[1,0,2]]*.01,scene['foundation574/rock00'],atol=1.e-6)
    shot=next(a for a in cap['samples'] if a['file']==photo.name)
    eye=xyz(shot['siteCameraCm'])/100
    axes=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    f=640/np.tan(np.deg2rad(shot['fov']/2))
    old=read(evidence/'Mouth624/workface-study/geometry.json')
    np.testing.assert_allclose(axes,old['camera']['basis'],atol=1e-7)
    np.testing.assert_allclose(eye,old['camera']['eye'],atol=.001)
    owner_file=evidence/'Mouth624/workface-study/owners.npz'
    assert hashlib.sha256(owner_file.read_bytes()).hexdigest()==old['sources'][str(owner_file.relative_to(evidence.parent.parent))]
    owners=np.load(owner_file)
    xs,ys=np.meshgrid(owners['xs'],owners['ys'])
    face=owners['wallFaces']
    src=Path(read(evidence/'Mouth624/admission.json')['fbx'])
    slots=read(src.parent.parent/'data/slot-face-table.json')['faces']
    mask=(xs>680)&(ys<=225)&(face>=0)&(np.array([s['slot'] for s in slots])[face]==1)
    triangles=scene['northWall'][face[mask]]
    normals=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    rays=axes[0]+((xs[mask]+.5-640)[:,None]*axes[1]-(ys[mask]+.5-360)[:,None]*axes[2])/f
    cuts=eye+rays*(np.sum((triangles[:,0]-eye)*normals,1)/np.sum(rays*normals,1))[:,None]
    pixels=np.stack([xs[mask],ys[mask]],axis=1)
    if area=='004':
        # Sample all three southern and lateral step rims, including portions presently hidden by 001/002.
        edges=[]
        for steps in scene['004'].reshape(3,12,3,3):
            low,high=steps.min((0,1)),steps.max((0,1))
            for x in np.arange(low[0],high[0]+.01,1.):
                edges.append([x,low[1],high[2]])
            for y in np.arange(low[1],high[1]+.01,1.):
                for x in (low[0],high[0]):
                    edges.append([x,y,high[2]])
        cuts=np.unique(edges,axis=0)
        camera=(cuts-eye)@axes.T
        pixels=np.rint(np.stack([640+f*camera[:,1]/camera[:,0],360-f*camera[:,2]/camera[:,0]],axis=1)).astype(int)
    feet=[]
    for name in ('001','002'):
        pts=np.unique(scene[name].reshape(-1,3),axis=0)
        feet.extend(pts[pts[:,2]<-2.05,:2])
    feet=np.unique(np.round(feet,5),axis=0)
    terrain={'floor':scene['foundation574/rock00'],'terrace':scene['northWall'],'deck':scene['009'],'004':scene['004']}
    # Quantize XY only for ranking. Final witnesses below use exact vertical triangle intersections.
    cell=.5
    x0,y0=(-307.,20.) if area=='north' else (-135.,35.)
    xx,yy=np.meshgrid(np.arange(x0,-60 if area=='north' else 135,cell),np.arange(y0,240,cell))
    # Eliminate triangles outside the whole search box before gridding.
    terrain={k:t[(t.min(1)[:,0]<=xx.max())&(t.max(1)[:,0]>=x0)&(t.min(1)[:,1]<=yy.max())&(t.max(1)[:,1]>=y0)] for k,t in terrain.items()}
    heights=surface_height(xx,yy,terrain)
    # The cap of 001 is inclined; its low/high corners bound the available vertical contact.
    ends={'conveyor':([0.,81.],31.0,35.0),'crusher':([0.,126.5],35.,35.),
          'conveyorLowFrameDiagnostic':([0.,106.55],23.,28.1)}
    results={}
    for label,(end,zlo,zhi) in ends.items():
        shortlist=[]
        grid_best=np.inf
        within_stock=0
        screened=0
        def residual(heights,cz):
            # A common deck plane under all feet reproduces their stock 0–16 cm embed.
            low=heights.min(axis=-1); high=heights.max(axis=-1)
            # Give gravity transfer the benefit of any vertical drop. Only an inlet
            # above the source is disallowed, even if a lower mouth would need a chute.
            best=np.minimum(.5*(low+high),cz-zlo-2.05)
            return np.maximum(high-best,best-low),best
        for yaw in range(-180,180,5):
            rot=rotation(yaw)[:2,:2]
            half_width={'conveyor':2.5,'crusher':7.,'conveyorLowFrameDiagnostic':3.2}[label]
            for across,gap in ((a,g) for a in (-half_width,0.,half_width) for g in (0.,1.5)):
                # At the conveyor south intake, the machine extends along local +Y;
                # at the north end of the crusher it extends along local -Y.
                off=(np.array([across,gap if label=='conveyor' else -gap])@rot)
                p=cuts[:,None,:2]+off+(feet-np.array(end))@rot
                i=np.rint((p[:,:,0]-x0)/cell).astype(int);j=np.rint((p[:,:,1]-y0)/cell).astype(int)
                assert i.min()>=0 and j.min()>=0 and i.max()<xx.shape[1] and j.max()<xx.shape[0]
                h=heights[j,i]; valid=np.all(np.isfinite(h),axis=1)
                score,_=residual(np.where(np.isfinite(h),h,-1000.),cuts[:,2])
                score[~valid]=np.inf
                screened+=len(score)
                grid_best=min(grid_best,float(score.min()))
                within_stock+=int((score<=.164).sum())
                for ix in np.argsort(score)[:3]:
                    shortlist.append((float(score[ix]),int(ix),yaw,gap,off))
        exact=[]
        for _,ix,yaw,gap,off in sorted(shortlist,key=lambda it:it[0])[:48]:
            p=cuts[ix,:2]+off+(feet-np.array(end))@rotation(yaw)[:2,:2]
            h=surface_height(p[:,0],p[:,1],terrain)
            if not np.isfinite(h).all():continue
            err,plane=residual(h,cuts[ix,2])
            exact.append(dict(worstBearingMismatchM=float(err),cutM=cuts[ix].tolist(),yaw=yaw,gapM=gap,
                deckPlaneM=float(plane),floorRangeM=[float(h.min()),float(h.max())],
                shotPixel=pixels[ix].tolist(),
                supportsAtFloorExtremes=p[[h.argmin(),h.argmax()]].round(3).tolist()))
        results[label]=dict(screened=screened,exact=len(exact),bestGridM=grid_best,
            gridWithinStockTolerance=within_stock,best=min(exact,key=lambda x:x['worstBearingMismatchM']))
    decision=dict(frameSHA=sha,camera='MAIN701 ordinary berth 720',scope='Rigid pair, no resize or changes to rock, floor, machinery, berth or light.',
        sampleCount=len(cuts),sampleHeightsM=[float(cuts[:,2].min()),float(cuts[:,2].max())],yawStepDegrees=5,
        bearingSamples=len(feet),footAllowanceReferenceM=float(-2.05-min(scene[k][:,:,2].min() for k in ('001','002'))),
        assemblySHA=pack['sha256'],area=area,results=results,
        sampling='Original north-wall visible cut samples on a 3-pixel grid' if area=='north' else 'South, west and east top rims on three installed steps, at 1 m intervals, including areas hidden in the stock view',
        method='Level machines with original relative transform. Mouth left/centre/right, longitudinal offsets 0/1.5 m, and any downward drop allowed; best attainable common support plane while the bottom of the mouth is no higher than the rock. Ranked on 0.5 m terrain grid, exact heights for 48 shortlisted poses per end. The low frame is an extra, optimistic check rather than a new feed opening. This is a sampled screen, not a continuous impossibility proof. No newly excavated ground, bridge, mine shaft or local levelling assumed.')
    (out/('screen-'+area+'.json')).write_text(json.dumps(decision,indent=2)+'\n',encoding='utf8')
    print(json.dumps(results))


if __name__=='__main__':
    main(sys.argv[1])
