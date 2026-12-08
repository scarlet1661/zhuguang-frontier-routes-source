"""Try measured rock relief on a previously untouched part of the frontal rock, in the published view."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from left_face699 import evidence, first_hits, read, ue_basis, unpack, xyz


out=evidence/'RockFront703'
source=out/'rock_face_01'


def orthographic(tris, xs, ys):
    """Frontmost height along the third coordinate over a regular (x,y) chart."""
    field=np.full((len(ys),len(xs)),-np.inf)
    for t in tris:
        (x0,y0,_),(x1,y1,_),(x2,y2,_)=t
        det=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(det)<1e-10:continue
        l,r=xs.searchsorted([t[:,0].min(),t[:,0].max()],side='left')
        b,h=ys.searchsorted([t[:,1].min(),t[:,1].max()],side='left')
        if l>=len(xs) or b>=len(ys):continue
        region=np.s_[b:h+1,l:r+1]
        u,v=xs[None,l:r+1]-x0,ys[b:h+1,None]-y0
        p=(u*(y2-y0)-v*(x2-x0))/det
        q=((x1-x0)*v-(y1-y0)*u)/det
        z=t[0,2]+p*(t[1,2]-t[0,2])+q*(t[2,2]-t[0,2])
        np.maximum(field[region],np.where((p>=-1e-7)&(q>=-1e-7)&(p+q<=1+1e-7),z,-np.inf),out=field[region])
    return field


def relief():
    gltf=source/'rock_face_01_1k.gltf'
    block=source/'rock_face_01.bin'
    raw=block.read_bytes()
    assert hashlib.md5(raw).hexdigest()=='06caed23e725af568b64f8cbee210c1c'
    assert hashlib.md5(gltf.read_bytes()).hexdigest()=='b4855bc7e841a17a94332561a9b301c0'
    g=read(gltf)
    prim,=g['meshes'][0]['primitives']
    def values(n,dtype,k):
        a=g['accessors'][n]
        view=g['bufferViews'][a['bufferView']]
        return np.frombuffer(raw,dtype,a['count']*k,view['byteOffset']+a.get('byteOffset',0)).reshape(-1,k)
    vertices=values(prim['attributes']['POSITION'],'<f4',3)
    faces=values(prim['indices'],'<u2',1).reshape(-1,3)
    tri=vertices[faces].astype(float)
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]).sum(0)
    normal/=np.linalg.norm(normal)
    across=np.array([1.,0.,0.])-normal*normal[0]
    across/=np.linalg.norm(across)
    up=np.cross(normal,across)
    chart=(tri-vertices.mean(0))@np.array([across,up,normal]).T
    return chart,gltf,block


def grid_faces(n):
    idx=np.arange(n*n).reshape(n,n)
    a,b,c,d=(idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1])
    return np.concatenate([np.stack((a,b,c),axis=-1).reshape(-1,3),np.stack((a,c,d),axis=-1).reshape(-1,3)])


def main():
    source_mesh=evidence/'Foreground660/SM_MineRock_Foreground.fbx'
    mesh=unpack(source_mesh)
    terrain=mesh['tris'][:,:,[1,0,2]]*.01
    chart,gltf,block=relief()
    n=29
    u=np.linspace(-1.25,1.25,n)
    z=orthographic(chart,u,u)
    assert np.isfinite(z).all(), 'The selected scan section must come entirely from measured triangles.'
    Y,Z=np.meshgrid(np.linspace(148,196,n),np.linspace(-140,-92,n))
    # Place relief inside the silhouette. The surrounding original display supplies the base shape.
    original=orthographic(terrain[:,:,[1,2,0]],Y[0],Z[:,0])
    assert np.isfinite(original).all()
    tx,ty=np.meshgrid(u,u)
    plane=np.stack((tx,ty,np.ones_like(tx)),axis=-1)
    z-=plane@np.linalg.lstsq(plane.reshape(-1,3),z.ravel(),rcond=None)[0]
    edge=np.hypot(tx,ty)/u[-1]
    w=np.clip((1-edge)/.55,0,1);w=w*w*(3-2*w)
    # Cut only measured valleys. A constant recess over the whole ROI printed
    # the four edges of the study onto the rock in the first composition.
    valley=np.maximum(np.percentile(z,60)-z,0)**1.25
    retreat=valley*w
    retreat*=4.8/retreat.max()
    points=np.stack([original,Y,Z],axis=-1).reshape(-1,3)
    faces=grid_faces(n)
    base=points[faces]
    displaced=points.copy()
    displaced[:,0]-=retreat.ravel()
    art=displaced[faces]
    assert np.max(abs((art-base)[:,:,[1,2]]))==0 and (retreat[[0,-1]]==0).all() and (retreat[:,[0,-1]]==0).all()
    sun=np.array([.878,-.252,.407]);sun/=np.linalg.norm(sun)
    def grey(tris):
        normal=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
        normal/=np.linalg.norm(normal,axis=1)[:,None]
        return .20+.80*np.maximum(0,normal@sun)
    gb,ga=grey(base),grey(art)
    observations={}
    for height in (720,1080):
        folder=evidence/f'Access698/normal/shipping/{height}/mine'
        capture=read(folder/'captures.json')
        shot,=[v for v in capture['samples'] if v['file']=='approach-near.png']
        photo=folder/shot['file']
        assert hashlib.sha256(photo.read_bytes()).hexdigest()==capture['images'][photo.name]
        eye=xyz(shot['siteCameraCm'])/100
        axes=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
        focal=height*8/9/np.tan(np.deg2rad(shot['fov']/2))
        camera=(points-eye)@axes.T
        x=height*8/9+focal*camera[:,1]/camera[:,0]
        y=height/2-focal*camera[:,2]/camera[:,0]
        l,r=int(x.min())-3,int(x.max())+4
        t,b=int(y.min())-3,int(y.max())+4
        xs,ys=np.arange(l,r)+.5,np.arange(t,b)+.5
        d0,_,i0=first_hits({'base':base},eye,axes,focal,xs,ys,height)
        d1,_,i1=first_hits({'sample':art},eye,axes,focal,xs,ys,height)
        _,_,it=first_hits({'terrain':terrain},eye,axes,focal,xs,ys,height)
        mask=np.isfinite(d0)&np.isfinite(d1)&(it>=0)
        source_ids=np.unique(it[mask])
        prior=set(read(evidence/'LeftFace699/face-scope.json')['editableFaces'])
        assert not prior.intersection(source_ids) and np.all(mesh['slots'][source_ids]==0)
        # Ratio in approximate scene-linear light, then re-encode the photo. No fake dark outline.
        with Image.open(photo) as im: before=np.array(im.convert('RGB'))
        after=before.copy()
        roi=after[t:b,l:r]
        ratio=ga[i1[mask]]/gb[i0[mask]]
        rgb=roi[mask].astype(float)/255
        linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)*ratio[:,None]
        roi[mask]=np.clip(np.where(linear<=.0031308,linear*12.92,1.055*linear**(1/2.4)-.055)*255+.5,0,255).astype('uint8')
        Image.fromarray(after).save(out/f'geometry-estimate-{height}.png')
        pair=Image.new('RGB',(r-l,(b-t)*2+4),(50,56,58))
        pair.paste(Image.fromarray(before[t:b,l:r]),(0,0))
        pair.paste(Image.fromarray(roi),(0,b-t+4))
        pair.save(out/f'geometry-pair-{height}.png')
        change=roi.astype(int)-before[t:b,l:r].astype(int)
        observations[height]=dict(photo=str(photo),sha=capture['images'][photo.name],bounds=[l,t,r,b],pixels=int(mask.sum()),
            darkenedBy12=int((change.max(2)<-12).sum()),brightenedBy12=int((change.min(2)>12).sum()),sourceFaces=list(map(int,source_ids)))
    np.savez_compressed(out/'sample-geometry.npz',siteMetres=displaced,baseMetres=points,faces=faces)
    record=dict(source='https://polyhaven.com/a/rock_face_01',licence='CC0',fileSHA256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (gltf,block,source_mesh)},measuredCropMetres=2.5,
        siteSpanM=48,peakRetreatAlongXM=float(retreat.max()),gridTriangles=len(faces),views=observations,
        method='Stand-alone relief chart, from measured triangles. Real capture and camera, fitted directional illumination; no cast shadows, material parallax, native shading or gameplay verification. No change to the installed mesh.')
    (out/'study.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    print([(k,v['bounds'],v['darkenedBy12'],v['brightenedBy12']) for k,v in observations.items()])


if __name__=='__main__':
    main()
