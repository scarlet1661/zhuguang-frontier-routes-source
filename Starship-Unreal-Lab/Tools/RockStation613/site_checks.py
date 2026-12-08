"""Measure the blockout against recorded player cameras and both installed berth bases."""
import json
import re
import numpy as np
from greybox import LAB, OUT, mesh, in_solid, load
from views import equipment


def hits(tris, origin, direction):
    a,b,c=tris.transpose(1,0,2)
    e1,e2=b-a,c-a
    h=np.cross(direction,e2)
    det=np.einsum('ij,ij->i',e1,h)
    active=abs(det)>1e-9
    inv=np.divide(1.,det,out=np.zeros_like(det),where=active)
    offset=origin-a
    u=np.einsum('ij,ij->i',offset,h)*inv
    q=np.cross(offset,e1)
    v=(q@direction)*inv
    t=np.einsum('ij,ij->i',e2,q)*inv
    return t[active&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(t>1e-6)]


def main():
    _,vertices,faces,groups=mesh()
    tris=vertices[faces]
    baseline=LAB/'Automation/Evidence'
    cameras=load(baseline/'Foundation574/actual-views.json')['cameras']
    camera_rows=[(c['image']['path'].split(chr(92))[-1],c['siteCameraCm']) for c in cameras if c['height']==720]
    samples=load(baseline/'Surface577/cut-tile/native-probe/720/phase-108.json')['presentationMetrics']['samples']
    camera_rows.extend((s['file'],s['siteCameraCm']) for s in samples if s['file'].endswith('before.png'))
    views=[]
    for name,coords in camera_rows:
        eye=np.array([float(v) for v in re.findall(r'=([-0-9.]+)',coords)])/100
        end=np.array([0.,0.,2.])
        offset=end-eye
        sight=hits(tris,eye,offset)
        views.append(dict(reference=name,eyeSiteM=eye.tolist(),insideRock=bool(in_solid(tris,eye)),rockBlocksSegmentToBerth=bool((sight<1).any())))
    assert all(not v['insideRock'] and not v['rockBlocksSegmentToBerth'] for v in views)
    floor=tris[groups=='floor']
    bearings={}
    for name,geom,_ in equipment():
        if '/pad577/base' not in name:continue
        sign=1 if name.endswith('N') else -1
        embed=[]
        for x in (-63.,-32.,0.,32.,63.):
            for side in (48.,53.,58.):
                origin=np.array([x,sign*side,-20.])
                ray=np.array([0.,0.,1.])
                bed=hits(floor,origin,ray).min()
                foot=hits(geom,origin,ray).min()
                assert 0 < bed-foot < 1 and origin[2]+bed < -4.7
                embed.append(bed-foot)
        bearings[name]=dict(samples=len(embed),minimumEmbedM=round(min(embed),3),maximumEmbedM=round(max(embed),3))
    assert len(bearings)==2
    report=dict(designOnly=True,referenceCameraChecks=views,berthFootings=bearings,
                limits='Static segments to berth, not visibility inside actual camera frame or visibility through retained props. Vertical bearing samples, not structural analysis.')
    (OUT/'site-checks.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+chr(10),'utf8')
    print(report)


if __name__=='__main__':main()
