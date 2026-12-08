"""Check whether a flush replaceable tread and its support can read at the Haven berth."""
from collections import Counter
import sys

import numpy as np
from PIL import Image, ImageDraw

from canopy636 import L, manifest, parser, read, ref, write, xyz, ue_basis

sys.path.insert(0,str(L/'Tools/RockStation613'))
from left_face699 import first_hits

out=L/'Automation/Evidence/Feeder711/kestrel-landing/insert'


def model():
    p=manifest['part_00281']
    source=L/'SourceData/FBX'/p['fbx']
    mesh=parser.model_mesh(source,p['id'])
    v=np.array(mesh['vertices'])*[100,-100,100]+p['origin']
    assert p['triangles']==12 and mesh['materials']==['mat_0031']
    bounds=np.array([v.min(0),v.max(0)])
    (left,front,base),(right,back,top)=bounds
    faces=[];roles=[]
    def rect(x0,x1,y0,y1,z):
        return np.array([[x0,y0,z],[x1,y0,z],[x1,y1,z],[x0,y1,z]])
    def quad(v,role):
        faces.extend((v[[0,1,2]],v[[0,2,3]]));roles.extend([role]*2)
    for x0,x1 in ((left,0),(0,right)):
        rim=rect(x0,x1,front,back,top)
        x0in=x0+(12 if x0==left else 4)
        x1in=x1-(12 if x1==right else 4)
        mouth=rect(x0in,x1in,front+12,back-12,top)
        floor=rect(x0in+.8,x1in-.8,front+12.8,back-12.8,top-1.2)
        lip=rect(x0in+1.6,x1in-1.6,front+13.6,back-13.6,top)
        bottom=rect(x0,x1,front,back,base)
        for i in range(4):
            j=(i+1)%4
            for outer,inner,role in ((rim,mouth,'frame'),(mouth,floor,'groove'),(floor,lip,'groove')):
                quad(np.array([outer[i],outer[j],inner[j],inner[i]]),role)
            if not (rim[i,0]==rim[j,0]==0):
                quad(np.array([rim[i],bottom[i],bottom[j],rim[j]]),'shell')
        quad(lip,'tread')
        quad(bottom[::-1],'shell')
    tris=np.array(faces)
    points,idx=np.unique(tris.reshape(-1,3),axis=0,return_inverse=True)
    indices=idx.reshape(-1,3)
    edges=Counter((int(a),int(b)) for f in indices for a,b in zip(f,np.roll(f,-1)))
    assert all(n==1 and edges[b,a]==1 for (a,b),n in edges.items())
    np.testing.assert_allclose([points.min(0),points.max(0)],bounds,rtol=0,atol=1.e-8)
    assert np.all(np.linalg.norm(np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]),axis=1)>0)
    # OBJ is in ship-local UE centimetres; the frozen source uses a mesh-local pivot.
    obj=['# study only, ship space, centimetres']+['v %.7f %.7f %.7f'%tuple(row) for row in points]
    for face,role in zip(indices,roles):
        obj.extend(['g '+role,'usemtl '+('mat_0032' if role=='frame' else 'mat_0031'),
                    'f %d %d %d'%tuple(face+1)])
    (out/'landing-study.obj').write_text('\n'.join(obj)+'\n',encoding='ascii')
    return tris,np.asarray(roles),v[np.array(mesh['polygons'])],ref(source)


def inspect(h,tris,roles,stock):
    folder=L/f'Automation/Evidence/Access698/normal/shipping/{h}/haven'
    receipt=read(folder/'captures.json')
    cam,=receipt['samples']
    img=folder/cam['file'];assert receipt['images'][img.name]==ref(img)['sha256'] and not receipt['testOnly']
    eye=xyz(cam['eye']);axes=ue_basis(xyz(cam['rotation']));f=h*8/9/np.tan(np.deg2rad(cam['fov']/2))
    pts=(tris.reshape(-1,3)-eye)@axes.T
    uv=[h*8/9,h/2]+pts[:,1:]*[f,-f]/pts[:,0,None]
    x0,y0=np.floor(uv.min(0)-4).astype(int);x1,y1=np.ceil(uv.max(0)+4).astype(int)
    ss=4
    xs=np.arange(x0*ss,x1*ss)/ss+.5/ss;ys=np.arange(y0*ss,y1*ss)/ss+.5/ss
    depth,_,face=first_hits({'landing':tris},eye,axes,f,xs,ys,h)
    old,_,_=first_hits({'stock':stock},eye,axes,f,xs,ys,h)
    mask=np.isfinite(depth)
    assert np.array_equal(mask,np.isfinite(old))
    coverage=mask & (roles[face]=='groove')
    # The imported box ends are skewed by up to 0.00002 cm from an axial rectangle.
    unchanged=mask & ~coverage
    depthError=float(np.max(np.abs(depth[unchanged]-old[unchanged])))
    assert depthError<.001  # ship-space cm, along camera depth
    weights=coverage.reshape(y1-y0,ss,x1-x0,ss).mean((1,3))
    def shade(kind):
        rgb=np.full((*face.shape,3),27,np.uint8)
        ns=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]);ns/=np.linalg.norm(ns,axis=1,keepdims=True)
        if kind=='flat':ns[roles=='groove']=[0,0,1]
        light=np.array([.28,.55,.79]);light/=np.linalg.norm(light)
        val=(.40+.60*np.maximum(0,ns@light))*155
        if kind=='slots':val[roles=='frame']*=1.36
        rgb[mask]=val[face[mask],None]
        return Image.fromarray(rgb).resize((x1-x0,y1-y0),Image.Resampling.BOX)
    original=Image.open(img).convert('RGB').crop((x0,y0,x1,y1))
    flat,relief,slots=[shade(k) for k in ('flat','neutral','slots')]
    delta=np.abs(np.asarray(relief,dtype=int)[:,:,0]-np.asarray(flat,dtype=int)[:,:,0])
    panes=[original,flat,relief,slots]
    w,bh=original.size
    sheet=Image.new('RGB',(len(panes)*(w+12),bh+28),(27,31,35));d=ImageDraw.Draw(sheet)
    for i,(im,label) in enumerate(zip(panes,('Shipping','CPU flat','CPU grooves','CPU slot contrast'))):
        sheet.paste(im,(i*(w+12)+4,3));d.text((i*(w+12)+4,bh+7),label,fill='white')
    sheet.save(out/f'plate-{h}.png')
    return dict(height=h,frame=ref(img),crop=[int(a) for a in (x0,y0,x1,y1)],
                projectedGrooveAreaPx=float(weights.sum()),pixelsAtLeastHalfGroove=int((weights>=.5).sum()),
                neutralChangeMax=int(delta.max()),neutralChangeOver8=int((delta>8).sum()),
                maxUnchangedDepthErrorCm=depthError,
                projectedFrameAreaPx=float((mask&(roles[face]=='frame')).sum()/ss**2),
                projectedTreadAreaPx=float((mask&(roles[face]=='tread')).sum()/ss**2))


if __name__=='__main__':
    out.mkdir(exist_ok=True,parents=True)
    tris,roles,stock,source=model()
    results=[inspect(h,tris,roles,stock) for h in (720,1080)]
    write(out/'projection.json',dict(source=source,stockTriangles=len(stock),candidateTriangles=len(tris),
          views=results,grooveDepthCm=1.2,grooveWidthCm=1.6,closed=True,
          scope='Upper bound with platform alone. First pane is a native photograph, others are CPU diagnostic lighting. Slot contrast is illustrative. No hardware acceptance.'))
    print(results)
