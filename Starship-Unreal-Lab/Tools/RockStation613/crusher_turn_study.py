"""Can rotating the installed machine around the existing conveyor joint reveal its inlet side?"""
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from left_face699 import evidence, read, site, ue_basis, xyz


def rotation(degrees):
    a=np.deg2rad(degrees)
    return np.array([[np.cos(a),np.sin(a),0],[-np.sin(a),np.cos(a),0],[0,0,1]])


def ray_hits(origin, points, tris, ids):
    """Nearest displayed triangle between camera and each sample; exclude the target surface itself."""
    a,b,c=np.moveaxis(tris,1,0)
    ab,ac=b-a,c-a
    offset=origin-a
    q=np.cross(offset,ab)
    numerator=np.sum(ac*q,axis=1)
    result=[]
    for direction in points-origin:
        p=np.cross(direction,ac)
        det=np.sum(ab*p,axis=1)
        usable=abs(det)>1e-10
        denom=np.where(usable,det,1)
        u=np.sum(offset*p,axis=1)/denom
        v=(q@direction)/denom
        t=numerator/denom
        mask=usable&(u>=0)&(v>=0)&(u+v<=1)&(t>0)&(t<1-.001/np.linalg.norm(direction))
        result.append(str(ids[np.argmin(np.where(mask,t,np.inf))]) if np.any(mask) else 'clear')
    return result


def first_crossing(moving, fixed):
    """Return a witness strictly inside both a segment and a triangle; shared edges do not count."""
    lo,hi=fixed.min(1),fixed.max(1)
    for i,tri in enumerate(moving):
        nearby=np.flatnonzero((lo<=tri.max(0)).all(1)&(hi>=tri.min(0)).all(1))
        if not len(nearby):
            continue
        targets=fixed[nearby]
        for swapped in (False,True):
            origins=targets if swapped else np.broadcast_to(tri,targets.shape)
            faces=np.broadcast_to(tri,targets.shape) if swapped else targets
            a,b,c=np.moveaxis(faces,1,0)
            for k in range(3):
                start=origins[:,k]
                d=origins[:,(k+1)%3]-start
                h=np.cross(d,c-a);det=((b-a)*h).sum(1)
                usable=abs(det)>1e-9
                inv=np.divide(1.,det,out=np.zeros_like(det),where=usable)
                s=start-a;q=np.cross(s,b-a)
                u=(s*h).sum(1)*inv;v=(q*d).sum(1)*inv;t=(q*(c-a)).sum(1)*inv
                ok=usable&(u>1e-7)&(v>1e-7)&(u+v<1-1e-7)&(t>1e-7)&(t<1-1e-7)
                if np.any(ok):
                    n=np.flatnonzero(ok)[0]
                    return dict(crusherFace=i,staticFace=int(nearby[n]),siteM=(start[n]+d[n]*t[n]).round(4).tolist())
    return None


def main():
    scene,_,_=site()
    crusher=scene.pop('002')
    shot,=[s for s in read(evidence/'Access698/normal/shipping/720/mine/captures.json')['samples'] if s['file']=='berth-wide.png']
    eye=xyz(shot['siteCameraCm'])/100
    axes=ue_basis(xyz(shot['rotation']))
    f=640/np.tan(np.deg2rad(shot['fov']/2))
    # South side of the main casing where the current conveyor ends.
    pivot=np.array([0.,108.,0.])
    face=crusher[162:164]
    assert np.allclose(face[:,:,1],130) and np.isclose(face[:,:,0].min(),-7)
    samples=np.array([[x,130,z] for x in np.linspace(-6.6,6.6,13) for z in np.linspace(29.1,34.7,7)])
    # Finite segments to the witnesses stay entirely within this bounding box.
    # Reject triangles only when their bounding boxes cannot intersect that volume.
    angles=range(-180,180,5)
    matrices=[rotation(d) for d in angles]
    poses=np.concatenate([(samples-pivot)@m+pivot for m in matrices])
    lo=np.minimum(eye,poses.min(0))-.01
    hi=np.maximum(eye,poses.max(0))+.01
    kept={k:t[(t.min(1)<=hi).all(1)&(t.max(1)>=lo).all(1)] for k,t in scene.items()}
    static=np.concatenate(list(kept.values()))
    names=np.repeat(list(kept),[len(t) for t in kept.values()])
    result=[]
    for deg,m in zip(angles,matrices):
        target=(samples-pivot)@m+pivot
        normal=np.array([0.,1.,0.])@m
        facing=bool((eye-target.mean(0))@normal>0)
        cam=(target-eye)@axes.T
        px=np.stack((640+f*cam[:,1]/cam[:,0],360-f*cam[:,2]/cam[:,0]),axis=1)
        frame=(cam[:,0]>0)&(px[:,0]>=0)&(px[:,0]<1280)&(px[:,1]>=52)&(px[:,1]<612)
        visible=np.zeros(len(samples),bool)
        if facing and np.any(frame):
            movable=(crusher-pivot)@m+pivot
            hits=ray_hits(eye,target[frame],np.concatenate([static,movable]),np.r_[names,np.repeat('002',len(movable))])
            visible[frame]=np.array(hits)=='clear'
        seen=px[visible]
        result.append(dict(yawDeg=deg,frontFacing=facing,inFrame=int(frame.sum()),clear=int(visible.sum()),
                           visibleBounds=np.round([*seen.min(0),*seen.max(0)],1).tolist() if len(seen) else None,
                           portDepartureM=round(float(3.2*abs(m[0,1])),3)))
    # Lateral half-span of the real end frame in the records is about 3.2 m.
    # Port departure is the normal displacement at an ideal former joint edge,
    # a measure of lost alignment, not a measured crack or an interference test.
    out=evidence/'Crusher703'
    visible=[r for r in result if r['clear']]
    best=max(result,key=lambda r:(r['clear'],-abs(r['yawDeg'])))
    record=dict(points=len(samples),pivotSiteM=pivot.tolist(),source=evidence.joinpath('Crusher703/review.json').name,
                fixed='Conveyor, berth camera, exposure, site geometry and machinery. Math-only yaw about the original south interface.',
                controls=dict(zero=next(r for r in result if r['yawDeg']==0)),
                closestVisible=min(visible,key=lambda r:abs(r['yawDeg'])) if visible else None,best=best,
                limitation='5-degree samples of the physical head north wall only. No new receiving opening; original site geometry, no HUD in upper 52 px. No collision/ground/route admission. Port departure describes orientation, not a physical clearance.',
                scenarios=result)
    for r in [record['controls']['zero'],*visible]:
        moving=(crusher-pivot)@rotation(r['yawDeg'])+pivot
        r['surfaceCrossingWitnesses']={k:first_crossing(moving,scene[k]) for k in ('001','004')}
        upstream=np.flatnonzero(scene['001'][:,:,1].max(1)<crusher[:,:,1].min())
        w=first_crossing(moving,scene['001'][upstream])
        if w: w['staticFace']=int(upstream[w['staticFace']])
        r['upstreamOfOriginalCrusher']=w
    record['visiblePoseCount']=len(visible)
    record['visiblePosesCrossingCutFace']=sum(r['surfaceCrossingWitnesses']['004'] is not None for r in visible)
    record['visiblePosesCrossingConveyor']=sum(r['surfaceCrossingWitnesses']['001'] is not None for r in visible)
    record['visiblePosesHittingUpstreamConveyor']=sum(r['upstreamOfOriginalCrusher'] is not None for r in visible)
    (out/'fixed-conveyor-turn.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    sheet=Image.new('RGB',(940,389),'#17212b')
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
    draw.text((18,14),'固定泊位 720p · 破碎机绕南侧输送接口转向的几何推演',font=font,fill='white')
    draw.text((18,49),'纵轴为头部原北壁 91 个采样点中朝向相机且可见的数量。',font=font,fill='white')
    def pos(d,n):return (72+(d+180)*2.27,302-n*2.28)
    for n in [0,30,60,91]:
        y=pos(0,n)[1];draw.line((72,y,890,y),fill='#3c4a57');draw.text((20,y-12),str(n),font=font,fill='white')
    for d in [-180,-120,-60,0,60,120,180]:
        x=pos(d,0)[0];draw.line((x,92,x,304),fill='#35404a');draw.text((x-18,307),str(d)+'°',font=font,fill='white')
    draw.line([pos(r['yawDeg'],r['clear']) for r in result],fill='#7ad3bc',width=3)
    for r in [record['controls']['zero'],best]:
        x,y=pos(r['yawDeg'],r['clear']);draw.ellipse((x-4,y-4,x+4,y+4),fill='#ffcb76')
    draw.text((19,353),'角度 0° 为现装。该图不含碰撞放行、运料能力或新材质亮度判断。',font=font,fill='#dae4ec')
    sheet.save(out/'fixed-conveyor-turn.png')
    plan=Image.new('RGB',(990,460),'#17212b')
    p=ImageDraw.Draw(plan)
    p.text((20,10),'俯视 · 输送机与接点固定，两图同一比例',font=font,fill='white')
    for i,r in enumerate((record['controls']['zero'],best)):
        def xy(v):
            return (int(242+i*490+4.1*v[0]),int(407-4.1*(v[1]-76)))
        def footprint(tris,color):
            for tri in tris: p.polygon([xy(v) for v in tri],fill=color)
        footprint(scene['004'],'#655b50')
        footprint(scene['001'],'#70afaf')
        footprint((crusher-pivot)@rotation(r['yawDeg'])+pivot,'#b6975d')
        # Expose the conveyor outline even where the plant would cover it.
        for tri in scene['001']:
            if tri[:,2].max()>21:
                p.line([xy(v) for v in [*tri,tri[0]]],fill='#8ad1ce',width=1)
        x,y=xy(pivot)
        p.ellipse((x-3,y-3,x+3,y+3),fill='white')
        if r['upstreamOfOriginalCrusher']:
            x,y=xy(r['upstreamOfOriginalCrusher']['siteM'])
            p.ellipse((x-7,y-7,x+7,y+7),outline='#ff7b71',width=3)
            p.line((x+7,y,x+40,y+18),fill='#ff7b71',width=2)
            p.text((x+40,y+5),'新增穿插',font=font,fill='#ffada6')
        p.text((20+i*490,46),'现装 · 0°' if not i else f"原接料侧可见采样最多 · {r['yawDeg']}°",font=font,fill='white')
    p.text((18,424),'棕金为破碎机，青为输送机，灰褐为采面。红圈标出两件真实三角面穿插的位置。',font=font,fill='#dae4ec')
    plan.save(out/'fixed-conveyor-plan.png')
    print('visible',len(visible),'new crossings upstream',record['visiblePosesHittingUpstreamConveyor'],'angles without witness',[r['yawDeg'] for r in visible if not r['upstreamOfOriginalCrusher']])


if __name__=='__main__':
    main()
