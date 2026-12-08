"""Rasterise the GLB readback over an existing berth photo and in a product view."""
import hashlib
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from bridge_tread_art import LAB, OUT
sys.path.insert(0,str(LAB/'Tools/Foundation574'))
from check_views import ue_basis, xyz


def load_mesh():
    path=OUT/'SM_MineBridge_TreadCassette.glb'
    buf=path.read_bytes()
    magic,version,length=struct.unpack_from('<4sII',buf)
    assert (magic,version,length)==(b'glTF',2,len(buf))
    count=struct.unpack_from('<I',buf,12)[0]
    gltf=json.loads(buf[20:20+count])
    start=28+count
    def read(index,width):
        acc=gltf['accessors'][index]
        offset=gltf['bufferViews'][acc['bufferView']]['byteOffset']
        return np.frombuffer(buf,'<f4',count=width*acc['count'],offset=start+offset).reshape(-1,width)
    faces,slots=[],[]
    for prim in gltf['meshes'][0]['primitives']:
        attrs=prim['attributes']
        points=read(attrs['POSITION'],3).astype(float)
        normals=read(attrs['NORMAL'],3)
        assert np.isfinite(read(attrs['TEXCOORD_0'],2)).all()
        norm=np.cross(points[1::3]-points[::3],points[2::3]-points[::3])
        assert np.all(np.sum(norm*normals[::3],axis=1)>0)
        points=points[:,[0,2,1]]
        points[:,1]*=-1
        faces.extend(points.reshape(-1,3,3))
        slots.extend([prim['material']]*len(norm))
    return np.array(faces),np.array(slots)


def raster(tris, values, eye, basis, fov, shape, crop, depth, color):
    # Inputs in site metres. Larger reciprocal depth wins.
    w,h=shape
    x0,y0,x1,y1=crop
    scale=depth.shape[1]/(x1-x0)
    focal=w*.5/np.tan(np.deg2rad(fov*.5))
    view=(tris-eye)@basis.T
    for vs,value in zip(view,values):
        if min(vs[:,0])<=.01: continue
        p=(vs[:,1:]/vs[:,:1]*[focal,-focal]+[w/2-x0,h/2-y0])*scale
        lo=np.maximum(0,np.floor(p.min(0)).astype(int))
        hi=np.minimum(depth.shape[::-1],np.ceil(p.max(0)).astype(int))
        if np.any(hi<=lo):continue
        a,b,c=p
        ab,ac=b-a,c-a
        den=ab[0]*ac[1]-ab[1]*ac[0]
        if abs(den)<1e-10:continue
        xx,yy=lo
        X,Y=hi
        y,x=np.ogrid[yy:Y,xx:X]
        x=x+.5-a[0]
        y=y+.5-a[1]
        u=(x*ac[1]-y*ac[0])/den
        v=(y*ab[0]-x*ab[1])/den
        z=(1-u-v)/vs[0,0]+u/vs[1,0]+v/vs[2,0]
        region=depth[yy:Y,xx:X]
        mask=(u>=0)&(v>=0)&(u+v<=1)&(z>region)
        region[mask]=z[mask]
        color[yy:Y,xx:X][mask]=value


def normed(v):
    v=np.array(v)
    return v/np.linalg.norm(v,axis=-1,keepdims=True)


def main():
    tris,slots=load_mesh()
    layout=json.loads((OUT/'layout.json').read_bytes())
    assert len(tris)==layout['trianglesPerUnit'] and len(layout['placementsSiteMetres'])==8
    normal=normed(np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]))
    light=normed([-.42,-.73,.54])
    intensity=.44+.80*np.maximum(normal@light,0)
    intensity/= .44+.80*light[2]
    intensity*=np.where(slots==1,.61,1)

    ev=LAB/'Automation/Evidence'
    folder=ev/'Notch713/normal/shipping/720'
    frame=folder/'berth-wide.png'
    receipt=json.loads((folder/'captures.json').read_bytes())
    sha=hashlib.sha256(frame.read_bytes()).hexdigest()
    assert receipt['images'][frame.name]==sha
    cam=next(c for c in receipt['samples'] if c['file']==frame.name)
    eye=xyz(cam['siteCameraCm'])/100
    basis=ue_basis(xyz(cam['rotation']))@ue_basis(xyz(cam['siteRoot'].split('|')[1])).T
    photo=np.asarray(Image.open(frame).convert('RGB'))
    h,w=photo.shape[:2]
    original=ev/'BinBridge637/ore-bin-bridge.obj'
    verts,base,face_values=[],[],[]
    for line in original.read_text().splitlines():
        bits=line.split()
        if bits[:1]==['v']: verts.append(list(map(float,bits[1:])))
        elif bits[:1]==['g']: group=bits[1]
        elif bits[:1]==['f']:
            tri=np.array([verts[int(i)-1] for i in bits[1:]])
            slab=group=='walk' and np.isclose(tri[:,2],27.25).all() and np.ptp(tri[:,0])>15
            base.append(tri)
            face_values.append(.60 if slab else 1)
    assert face_values.count(.60)==2
    centres=np.array(layout['placementsSiteMetres'])
    all_points=((tris.reshape(-1,3)[None]+centres[:,None,:]-eye)@basis.T).reshape(-1,3)
    uv=all_points[:,1:]/all_points[:,:1]*[1,-1]*(w/2/np.tan(np.deg2rad(cam['fov']/2)))+[w/2,h/2]
    x0,y0=np.maximum(0,np.floor(uv.min(0)-2)).astype(int)
    x1,y1=np.minimum([w,h],np.ceil(uv.max(0)+2)).astype(int)
    S=3
    args=(eye,basis,cam['fov'],(w,h),(x0,y0,x1,y1))
    depth=np.zeros(((y1-y0)*S,(x1-x0)*S)); colors=np.ones_like(depth)
    # First rasterise baseline and rails. Lower just the removed slab's top in
    # the depth pass so recessed details are visible and handrails occlude them.
    base=np.array(base)
    base[np.array(face_values)==.60,:,2]-=.121
    raster(base,face_values,*args,depth,colors)
    for center in centres:
        raster(tris+center,intensity,*args,depth,colors)
    ratios=colors.reshape(y1-y0,S,x1-x0,S).mean((1,3))
    result=photo.copy()
    result[y0:y1,x0:x1]=np.clip(photo[y0:y1,x0:x1]*ratios[:,:,None],0,255).round().astype('uint8')
    Image.fromarray(result).save(OUT/'berth-candidate-CPU.png')
    margin=18
    box=(max(0,x0-margin),max(0,y0-60),min(w,x1+margin),min(h,y1+margin))
    left=Image.fromarray(photo).crop(box)
    right=Image.fromarray(result).crop(box)
    pair=Image.new('RGB',(left.width*2+6,left.height),(33,36,37))
    pair.paste(left,(0,0))
    pair.paste(right,(left.width+6,0))
    pair.save(OUT/'berth-pair-native-scale.png')
    # Isolated two-cassette close-up, physically placed directly beside each other.
    w,h=1000,620
    eye=np.array([2.85,-3.85,3.16])
    forward=normed(-eye)
    right=normed(np.cross(forward,[0,0,1]))
    basis=np.array([forward,right,np.cross(right,forward)])
    depth=np.zeros((h*2,w*2));color=np.zeros_like(depth)+.19
    for x in (-1,1):
        raster(tris+[x,0,0],intensity*.62,eye,basis,46,(w,h),(0,0,w,h),depth,color)
    img=color.reshape(h,2,w,2).mean((1,3))[:,:,None]*[211,219,221]
    Image.fromarray(np.clip(img,0,255).round().astype('uint8')).save(OUT/'cassette-detail-CPU.png')
    delta=np.max(abs(result.astype(int)-photo.astype(int)),axis=2)
    (OUT/'preview.json').write_text(json.dumps(dict(baseline=str(frame),baselineSHA256=sha,
        sourceMeshSHA256=hashlib.sha256(original.read_bytes()).hexdigest(),overlayBox=[int(v) for v in (x0,y0,x1,y1)],
        changedPixelsOver6=int((delta>6).sum()),camera=cam['rotation'],
        method='GLB readback with CPU depth and local normal-based shading on the original photo; new material lighting and shadow are estimates.'),indent=2))
    print('contrast pixels',int((delta>6).sum()),'of',delta.size)


if __name__=='__main__': main()
