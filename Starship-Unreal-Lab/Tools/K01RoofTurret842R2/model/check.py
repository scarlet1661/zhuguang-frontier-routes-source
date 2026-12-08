"""Measure the installed-shape sources and the original roof framing from the exported FBX."""
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01RoofTurret842R1.model import clearance as fit
BASE=fit.BASE
OUT=TOOLS.parent/'Automation/Evidence/K01RoofTurret842R2/geometry'
KEY=fit.KEY


def foot(tris,cap,z):
    low = tris[:,:,2].min()
    sole=np.unique(tris[np.isclose(tris[:,:,2],low,atol=1.e-4)][:,:2].round(4),axis=0)
    edges=np.roll(cap,-1,axis=0)-cap
    delta=sole[:,None,:]-cap[None,:,:]
    margin=((edges[None,:,0]*delta[:,:,1]-edges[None,:,1]*delta[:,:,0])
            /np.linalg.norm(edges,axis=1)).min()
    return dict(heightEmbedCm=round(float(z+382.5-low-403),3),
                edgeClearanceCm=round(float(margin),3),
                soleCentreCm=((sole.min(0)+sole.max(0))*.5).round(3).tolist())


def scan(tris):
    image=Image.new('1',(650,480))
    paint=ImageDraw.Draw(image)
    for tri in tris:
        paint.polygon([tuple(p) for p in fit.project(tri)],fill=1)
    arr=np.asarray(image)
    rows={}
    for y in (217,245,273,300,308,325):
        x=np.flatnonzero(arr[y])
        rows[y]=[int(x[0]),int(x[-1]),int(x[-1]-x[0]+1)]
    return rows


def front_normal(mesh,near_count):
    exported=fit.original.k1_fbx.batch_models(mesh,{KEY})[KEY]
    corners=fit.original.k1_fbx.triangles(exported)[:near_count]
    xyz=(exported['V']*[100.,-100.,100.])[exported['corners'][corners]]
    normals=exported['N'][corners]*[1,-1,1]
    outward=np.array([-.07,1.,-.275])
    outward/=np.linalg.norm(outward)
    dy=xyz[:,:,1]-(34.8+.07*xyz[:,:,0]+.275*(xyz[:,:,2]-70.))
    measured={}
    for label,depth in [('visibleCheek',0.),('accessCover',-.23)]:
        take=(abs(dy-depth)<1.e-4).all(axis=1)
        selected=normals[take].reshape(-1,3)
        assert len(selected)>9
        angle=np.rad2deg(np.arccos(np.clip((selected@outward)/np.linalg.norm(selected,axis=1),-1,1)))
        assert angle.max()<.03,angle.max()
        measured[label]={'triangles':int(take.sum()),'maxNormalDeviationDeg':round(float(angle.max()),5)}
    return measured


def go():
    meta=fit.read(HERE/'manifest.json')
    tri,_=fit.triangles(HERE,KEY)
    near=tri[:meta['broadTriangles']]
    far=tri[len(near):len(near)+meta['farTriangles']]
    original,oldattrs=fit.triangles(TOOLS/'K01RoofTurret842R1/model',KEY)
    newattrs=fit.triangles(HERE,KEY)[1]
    deck,_=fit.triangles(BASE,'SM_K01Def_yaw')
    z=deck[:,:,2].max()
    cap=np.unique(deck[np.isclose(deck[:,:,2],z)].round(4),axis=0)
    cap=cap[np.linalg.norm(cap[:,:2],axis=1)>20,:2]
    cap=cap[np.argsort(np.arctan2(cap[:,1],cap[:,0]))]
    feet={k:foot(v,cap,z) for k,v in [('broad',near),('far',far)]}
    head,_=fit.triangles(BASE,'SM_K01Def_carrier')
    head=head[np.abs(head[:,:,1]).max(1)<21.41]
    tubes=fit.original.turret()[0]['barrels']-[-300.,0.,473.]
    moving=np.ascontiguousarray(np.concatenate([head,tubes]))
    static=np.ascontiguousarray(np.concatenate([near,far])-[0,0,70])
    calc=fit.native_function()
    samples=[]
    angles=np.r_[-7.2,np.arange(-7.,76.,1.)]
    for angle in angles:
        c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
        m=np.array([[c,0,s],[0,1,0],[-s,0,c]])
        samples.append(calc(np.ascontiguousarray(static@m.T),moving)[0])
    loss=2*np.linalg.norm(static[:,:,[0,2]],axis=2).max()*np.sin(np.deg2rad(1.)/4.)
    out=dict(fbxSHA256=meta['parts'][KEY]['sha256'],
             matchedParentTrianglesAtAllCorners=sum((newattrs&oldattrs).values()),
             feet=feet,roofBroadOpaqueSpanPx=scan(near),farSolid=fit.closed_shell(far),
             surface=front_normal(HERE/meta['parts'][KEY]['fbx'],len(near)),
             meshSweep=dict(closestCm=round(float(min(samples)),3),angle=float(angles[np.argmin(samples)]),
                        boundCm=round(float(min(samples)-loss),3)))
    print(json.dumps(out),flush=True)
    assert all(f['edgeClearanceCm']>0 and .19<f['heightEmbedCm']<.21 for f in feet.values())
    assert out['meshSweep']['boundCm']>0
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'proportion-fit.json').write_text(json.dumps(out,indent=2),encoding='utf-8')


if __name__=='__main__':
    go()
