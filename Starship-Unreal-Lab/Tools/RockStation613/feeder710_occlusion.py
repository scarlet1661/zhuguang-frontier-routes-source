"""Check the author's sight lines against the two rock meshes actually shipped at the north wall."""
from pathlib import Path
import hashlib
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from left_face699 import evidence, lab, read, ue_basis, unpack, xyz


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def trace(origin, direction, triangles, normals):
    direction=np.asarray(direction,dtype=float)
    direction/=np.linalg.norm(direction)
    a,b,c=triangles.transpose(1,0,2)
    e=b-a
    g=c-a
    p=np.cross(direction,g)
    det=(e*p).sum(1)
    den=np.where(abs(det)>1e-10,det,1)
    delta=origin-a
    u=(delta*p).sum(1)/den
    q=np.cross(delta,e)
    v=q@direction/den
    d=(g*q).sum(1)/den
    mask=(abs(det)>1e-10)&(u>=0)&(v>=0)&(u+v<=1)&(d>0)
    if not mask.any():return None
    k=np.argmin(np.where(mask,d,np.inf))
    n=(1-u[k]-v[k])*normals[k,0]+u[k]*normals[k,1]+v[k]*normals[k,2]
    n/=np.linalg.norm(n)
    return dict(point=(origin+direction*d[k]).tolist(),distance=float(d[k]),face=int(k),
                normal=n.tolist(),facesObserver=float(-n@direction))


def main():
    family=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1'
    package=family/'analysis-feeder-composition-scale-p0'
    spec=read(package/'data/plan.json')['configs']['recommended']
    assembly=lab/'Content/World428/Data/assembly.json'
    release=read(evidence/'YardBoom701/normal-r2/packaged-world/review.json')['actual']
    assert sha(assembly)==release['sha256']
    rows={r['id']:r for r in read(assembly)['pieces']}
    wall=evidence/'Mouth624'
    rock=evidence/'Foreground660'
    surfaces={}
    ref={}
    for name,directory,fbx in [('north-wall624',wall,Path(read(wall/'admission.json')['fbx'])),
                               ('foundation574/rock00',rock,rock/'SM_MineRock_Foreground.fbx')]:
        rec=read(directory/'reopen.json')
        row=rows['belt_mine/'+name]
        assert sha(fbx)==rec['fbxSHA'] and row.get('visualAsset',row['asset'])==rec['asset']
        assert row['locationUeCm']==[0,0,0] and row['xAxisUe']==[1,0,0] and row['zAxisUe']==[0,0,1] and row['scale']==1
        mesh=unpack(fbx)
        t=mesh['tris'][...,[1,0,2]]*.01
        assert np.allclose([t.min((0,1)),t.max((0,1))],np.array(row['boundsUeCm'])/100,atol=.001)
        surfaces[name]=(t,mesh['normals'][...,[1,0,2]])
        ref[name]=dict(asset=rec['asset'],file=str(fbx),sha256=rec['fbxSHA'])
    cams={}
    for h in (720,1080):
        folder=evidence/f'Bench706/baseline/{h}'
        capture=read(folder/'captures.json')
        s=next(x for x in capture['samples'] if x['file']=='berth-wide.png')
        assert sha(folder/s['file'])==capture['images'][s['file']]
        cams[h]={k:s[k] for k in ('siteCameraCm','siteRoot','rotation','fov','exposure')}
    assert cams[720]==cams[1080]
    s=cams[720]
    eye=xyz(s['siteCameraCm'])/100
    axes=ue_basis(xyz(s['rotation']))@ue_basis(xyz(s['siteRoot'].split('|')[1])).T
    focal=640/np.tan(np.deg2rad(s['fov']/2))
    anchors={}
    for key,row in spec['keyPoints'].items():
        dst=np.array(row['siteM'])
        delta=dst-eye
        f,r,z=axes@delta
        px=np.array([640+focal*r/f,360-focal*z/f])
        assert np.max(abs(px-row['px']))<.12
        hit=trace(eye,delta.copy(),*surfaces['north-wall624'])
        gap=np.linalg.norm(dst-eye)-hit['distance']
        assert gap>0 and hit['facesObserver']>0
        anchors[key]=dict(originalSiteM=row['siteM'],px720=px.tolist(),px1080=(px*1.5).tolist(),
                          galleryHit=hit,behindGalleryM=float(gap))
    feet=[]
    for group,members in spec['feet'].items():
        for m in members:
            x,y,z0=m['siteM']
            hit=trace(np.array([x,y,3.]),[0,0,-1],*surfaces['foundation574/rock00'])
            feet.append(dict(group=group,siteXY=[x,y],originalFloorZ=m['floorZ'],currentFloorZ=hit['point'][2]))
    assert max(abs(m['originalFloorZ']-m['currentFloorZ']) for m in feet)<.002
    def hit_surfaces(start,direction):
        hits={k:trace(start,direction,*values) for k,values in surfaces.items()}
        return sorted([(v['distance'],k,v) for k,v in hits.items() if v],key=lambda e:e[0])
    seed=anchors['drumCentre']['galleryHit']
    base=np.array(seed['point'])
    outward=np.array(seed['normal'])[:2]
    outward/=np.linalg.norm(outward)
    toe=[]
    for offset in (2,4,6):
        xy=base[:2]+offset*outward
        _,owner,first=hit_surfaces(np.r_[xy,base[2]], [0,0,-1])[0]
        pt=np.array(first['point'])
        distance,k,firstView=hit_surfaces(eye,pt-eye)[0]
        toe.append(dict(outwardM=offset,siteM=pt.tolist(),surface=owner,normal=first['normal'],
                        viewFirst=k,behindFirstM=float(np.linalg.norm(pt-eye)-distance)))
    out=evidence/'Bench706'
    report=dict(shaAssembly=release['sha256'],basis=ref,rawToSiteMetres='rawCm[y,x,z] / 100; identity row axes, origin zero',
                camera=cams,authorPlanSHA=sha(package/'data/plan.json'),points=anchors,feet=feet,toeSamples=toe,
                scope='CPU on installed display geometry. Seven authored point rays. Front-facing interpolated normals. Toe samples include these two rocks only; not full equipment fit, support extent or gameplay collision.')
    (out/'north-wall710-review.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    img=Image.open(out/'baseline/720/berth-wide.png').convert('RGB')
    d=ImageDraw.Draw(img)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
    for k,p in anchors.items():
        x,y=p['px720'];d.ellipse((x-3,y-3,x+3,y+3),fill='#ffba62')
    d.rectangle((748,147,835,191),outline='#ffba62',width=2)
    d.line((835,147,890,108,922,108),fill='#ffba62',width=2)
    d.rounded_rectangle((919,59,1265,135),radius=5,fill='#1e252a')
    d.text((930,67),'7 个目标点都在所见切岩面后方',font=font,fill='white')
    gaps=[p['behindGalleryM'] for p in anchors.values()]
    d.text((930,96),'沿视线相隔 %.1f–%.1f m'%(min(gaps),max(gaps)),font=font,fill='#ffce87')
    img.save(out/'north-wall710-sightlines.png')
    print([(k,round(p['behindGalleryM'],2),round(p['galleryHit']['facesObserver'],3)) for k,p in anchors.items()])
    print(toe)


if __name__=='__main__':
    main()
