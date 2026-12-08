"""Compare visual and query surfaces on the two actual belt-mine arrival sightlines."""
import hashlib
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from shoulder_transit import art, evidence, lab, scene


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def nearest_surface(tris, point):
    """Closest point on the triangle soup, including edge and vertex regions."""
    a,b,c = tris.transpose(1,0,2)
    n=np.cross(b-a,c-a)
    n2=(n*n).sum(axis=1)
    plane=point-n*((n*(point-a)).sum(axis=1)/np.maximum(n2,1e-30))[:,None]
    inside=n2>1e-20
    edges=[]
    for start,end in ((a,b),(b,c),(c,a)):
        e=end-start
        inside &= (np.cross(e,plane-start)*n).sum(axis=1)>=0
        t=np.clip(((point-start)*e).sum(axis=1)/np.maximum((e*e).sum(axis=1),1e-30),0,1)
        edges.append(start+t[:,None]*e)
    plane[~inside]=np.inf
    candidates=np.stack([plane,*edges])
    d2=((candidates-point)**2).sum(axis=2)
    mode,i=np.unravel_index(d2.argmin(),d2.shape)
    return dict(distanceM=float(np.sqrt(d2[mode,i])),siteM=candidates[mode,i].tolist(),queryTriangle=int(i))


def main():
    pkg=art/'ART-WORLD-11-belt-mine-worksite-v1/candidate-right-wall-shoulder-p0'
    manifest=pkg/'SHA256SUMS.txt'
    listed=manifest.read_text('utf8').splitlines()
    for line in listed:
        expected,rel=line.split(maxsplit=1)
        assert sha(pkg/rel.lstrip('*'))==expected,rel
    bind=read(pkg/'data/binding.json')
    launch=evidence/'RockStation613/author-p0/launch-channel'
    qsha=read(launch/'change.json')['localFBX']
    asset=read(launch/'asset.json')
    row,=[r for r in read(lab/'Content/World428/Data/assembly.json')['pieces'] if r['id']=='belt_mine/foundation574/rock00']
    assert row['visualAsset']==bind['current']['visualAsset'] and row['asset']==asset['asset']
    query=scene.loadfbx(launch/'SM_W14_MotherRock.fbx',qsha)
    assert len(query)==sum(asset['renderTriangles'])
    current=scene.loadfbx(lab.parent/bind['current']['fbx'], bind['current']['sha256'])
    candidate=scene.loadfbx(pkg/bind['proposed']['fbx'],bind['proposed']['sha256'])
    qlow,qhigh=query.min(axis=1),query.max(axis=1)
    out=evidence/'DriftCut719/whole-motherrock/right-wall-query'
    out.mkdir(parents=True,exist_ok=True)
    report=dict(querySHA=qsha,stockSHA=bind['current']['sha256'],candidateSHA=bind['proposed']['sha256'],
                manifestSHA=sha(manifest),verifiedEntries=len(listed),views={},
                method='First two-sided FBX surface on each pixel ray. Candidate-only cut excludes inherited visual/query differences. No props, HUD or ship masks. Ray length and shortest surface distance are distinct. No Chaos body sweep.')
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
    for name,cam in scene.cameras().items():
        q,_,_=scene.raster(cam,[query])
        s,_,_=scene.raster(cam,[current])
        v,_,_=scene.raster(cam,[candidate])
        finite=np.isfinite(q)&np.isfinite(s)&np.isfinite(v)
        delta=np.zeros_like(q)
        delta[finite]=v[finite]-s[finite]
        changed=finite&(delta>.05)
        assert changed.any()
        y,x=np.indices(q.shape)
        f=640/np.tan(np.deg2rad(cam['fov']/2))
        dx=(x+.5-640)/f
        dy=(360-y-.5)/f
        factor=np.sqrt(1+dx**2+dy**2)
        gap=np.zeros_like(q)
        gap[changed]=(v[changed]-q[changed])*factor[changed]
        assert gap[changed].max()>0
        yy,xx=np.unravel_index(np.argmax(np.where(changed,gap,-np.inf)),q.shape)
        ray=cam['basis'][0]+dx[yy,xx]*cam['basis'][1]+dy[yy,xx]*cam['basis'][2]
        visual_point=cam['eye']+ray*v[yy,xx]
        measurement=dict(samplePixels=int(changed.sum()),
                         rayGapM_p50_p95_max=np.percentile(gap[changed],[50,95,100]).tolist(),
                         witnessPixel=[int(xx),int(yy)],visualSiteM=visual_point.tolist(),
                         queryFirstHitM=(cam['eye']+ray*q[yy,xx]).tolist(),
                         nearestSurfaceFromWitness=nearest_surface(query,visual_point))
        # Sparse independent samples measure physical separation from the closest
        # query surface. The first query hit gives a safe radius for box pruning.
        deepest=None
        tests=0
        for sy,sx in zip(*np.where(changed & (gap>0) & (x%4==0) & (y%4==0))):
            direction=cam['basis'][0]+dx[sy,sx]*cam['basis'][1]+dy[sy,sx]*cam['basis'][2]
            point=cam['eye']+direction*v[sy,sx]
            radius=gap[sy,sx]+1e-6
            indices=np.flatnonzero(np.all((qhigh>=point-radius)&(qlow<=point+radius),axis=1))
            contact=nearest_surface(query[indices],point)
            tests+=1
            if deepest is None or contact['distanceM']>deepest['distanceM']:
                contact['queryTriangle']=int(indices[contact['queryTriangle']])
                deepest=dict(contact,visualSiteM=point.tolist(),pixel=[int(sx),int(sy)])
        if deepest:
            a,b,c=(query-np.array(deepest['visualSiteM'])).transpose(1,0,2)
            la,lb,lc=(np.linalg.norm(t,axis=1) for t in (a,b,c))
            numerator=np.einsum('ij,ij->i',a,np.cross(b,c))
            denominator=la*lb*lc+(a*b).sum(1)*lc+(b*c).sum(1)*la+(c*a).sum(1)*lb
            deepest['absoluteWindingInQuery']=float(abs(np.arctan2(numerator,denominator).sum()/(2*np.pi)))
        measurement.update(sampleStridePixels=4,sampledNearestCount=tests,largestSampledShortestGap=deepest)
        report['views'][name]=measurement
        img=Image.open(cam['image']).convert('RGB')
        # The overlay deliberately shows raw rays; the CPU rock-only view can see behind the ship.
        rgb=np.array(img)
        t=np.clip(gap[changed]/25,0,1)
        rgb[changed]=np.stack((225+30*t,207-145*t,82-32*t),axis=1).astype(np.uint8)
        marked=Image.fromarray(rgb)
        draw=ImageDraw.Draw(marked)
        draw.ellipse((xx-5,yy-5,xx+5,yy+5),outline='white',width=2)
        if deepest:
            sx,sy=deepest['pixel']
            draw.line((sx-6,sy,sx+6,sy),fill='#00fbff',width=2)
            draw.line((sx,sy-6,sx,sy+6),fill='#00fbff',width=2)
        draw.rectangle((14,657,915,707),fill='#141c22')
        draw.text((23,662),'旧碰撞至新岩面沿视线的距离   黄 0 m → 橙红 ≥25 m   白圈为本机位最大处',font=font,fill='white')
        draw.text((23,684),'青十字为抽样中离旧碰撞面最深处。实拍底图＋几何测线，测线穿透飞船及设备。',font=font,fill='white')
        marked.save(out/(name+'.png'))
    (out/'comparison.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report['views'],indent=1))


if __name__=='__main__':
    main()
