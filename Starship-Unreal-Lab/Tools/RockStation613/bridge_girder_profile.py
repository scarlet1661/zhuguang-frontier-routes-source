"""Trial of rolled I-sections inside the two existing roof-bridge girder envelopes."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab/'Tools/Foundation574'))
from check_views import ue_basis, xyz

evidence = lab/'Automation/Evidence'
source = evidence/'BinBridge637/ore-bin-bridge.obj'
out = evidence/'BinBridge637/girder-profile'
resolution = 4


def read_obj():
    vertices, parts = [], []
    for line in source.read_text('ascii').splitlines():
        fields = line.split()
        if fields[0] == 'v':
            vertices.append(list(map(float, fields[1:])))
        elif fields[0] == 'g':
            name = fields[1]
        elif fields[0] == 'f':
            parts.append((name, np.array([vertices[int(k)-1] for k in fields[1:]])))
    return parts


def girder(center):
    # Cross section in (y, z), counterclockwise viewed from +X.
    section = [(-.08,0),(.08,0),(.08,.04),(.02,.04),(.02,.24),(.08,.24),
               (.08,.28),(-.08,.28),(-.08,.24),(-.02,.24),(-.02,.04),(-.08,.04)]
    pieces = []
    def point(x,p):
        return [x,center+p[0],26.85+p[1]]
    def quad(name,a,b,c,d):
        pieces.extend([(name,np.array([a,b,c])),(name,np.array([a,c,d]))])
    for i,p in enumerate(section):
        q=section[(i+1)%len(section)]
        name='web' if i in (3,9) else ('shelf' if p[1]==q[1] and p[1] in (.04,.24) else 'flange')
        quad(name,point(77,p),point(77,q),point(93,q),point(93,p))
    for x in (77,93):
        for w,z1,z2 in ((.08,0,.04),(.02,.04,.24),(.08,.24,.28)):
            corners=[point(x,p) for p in ((-w,z1),(w,z1),(w,z2),(-w,z2))]
            quad('end',*(corners if x==93 else corners[::-1]))
    return pieces


def measure(parts, height):
    folder=evidence/f'Notch713/normal/shipping/{height}'
    receipt=json.loads((folder/'captures.json').read_bytes())
    frame=folder/'berth-wide.png'
    assert hashlib.sha256(frame.read_bytes()).hexdigest()==receipt['images'][frame.name]
    camera=next(s for s in receipt['samples'] if s['file']==frame.name)
    basis=ue_basis(xyz(camera['rotation'])) @ ue_basis(xyz(camera['siteRoot'].split('|')[1])).T
    factor=height/720
    # Midspan only: clear of both bin roofs, ladders, HUD and ship.
    roi=np.array([565,453,752,587])*factor
    x0,y0,x1,y1=map(int,np.rint(roi))
    size=((y1-y0)*resolution,(x1-x0)*resolution)
    depth=np.full(size,np.inf)
    labels=np.zeros(size,np.uint8)
    for name,tri in parts:
        view=(tri-xyz(camera['siteCameraCm'])/100)@basis.T
        focal=640*factor/np.tan(np.deg2rad(camera['fov']/2))
        uv=((view[:,1:]/view[:,:1]*[1,-1]*focal+[640*factor,360*factor])-[x0,y0])*resolution
        xmin,ymin=np.maximum(0,np.floor(uv.min(0)).astype(int))
        xmax,ymax=np.minimum(size[::-1],np.ceil(uv.max(0)).astype(int))
        if xmax<=xmin or ymax<=ymin: continue
        a,b,c=uv
        def cross(p,q):return p[...,0]*q[...,1]-p[...,1]*q[...,0]
        denom=cross(b-a,c-a)
        if abs(denom)<1e-8: continue
        yy,xx=np.mgrid[ymin:ymax,xmin:xmax]+.5
        off=np.stack([xx,yy],axis=-1)-a
        u,v=cross(off,c-a)/denom,cross(b-a,off)/denom
        z=1/np.maximum((1-u-v)/view[0,0]+u/view[1,0]+v/view[2,0],1e-10)
        sl=np.s_[ymin:ymax,xmin:xmax]
        use=(u>=0)&(v>=0)&(u+v<=1)&(z<depth[sl])
        depth[sl][use]=z[use]
        labels[sl][use]={'web':1,'shelf':2,'flange':3}.get(name,0)
    photo=Image.open(frame).convert('RGB')
    crop=np.array(photo.crop((x0,y0,x1,y1))).astype(float)
    stats={}
    for code,name,color in ((1,'web',[59,169,224]),(2,'shelf',[255,151,37]),(3,'flange',[162,199,139])):
        weights=(labels==code).reshape(y1-y0,resolution,x1-x0,resolution).mean(axis=(1,3))
        stats[name]=dict(pixelEquivalent=round(weights.sum(),1), halfCovered=int((weights>=.5).sum()),
                         maxVerticalPixelEquivalent=round(weights.sum(axis=0).max(),2))
        crop=crop*(1-weights[:,:,None])+weights[:,:,None]*color
    photo.paste(Image.fromarray(crop.round().astype('uint8')),(x0,y0))
    photo.save(out/f'location-{height}.png')
    return dict(originalSHA=receipt['images'][frame.name],crop=[x0,y0,x1,y1],coverage=stats)


def main():
    out.mkdir(exist_ok=True)
    checksum=hashlib.sha256(source.read_bytes()).hexdigest()
    assert checksum==json.loads((evidence/'BinBridge637/ends/reopen.json').read_bytes())['objSHA']
    original=read_obj()
    parts=[]
    new_beams=[]
    removed=0
    for i in range(0,len(original),12):
        box=original[i:i+12]
        xyzs=np.concatenate([tri for _,tri in box])
        if box[0][0]=='girder' and np.allclose(xyzs.max(0)-xyzs.min(0),[16,.16,.28]):
            new_beams.extend(girder((xyzs[:,1].max()+xyzs[:,1].min())/2))
            removed+=len(box)
        else: parts.extend(box)
    parts.extend(new_beams)
    assert removed==24 and len(parts)==468
    with (out/'bridge-profile.obj').open('w', encoding='ascii', newline='\n') as obj:
        for _,tri in parts:
            for vertex in tri:
                obj.write('v %.6f %.6f %.6f\n' % tuple(vertex))
        last=None
        for index,(group,_) in enumerate(parts):
            slot='girder' if group in ('web','shelf','end','flange') else group
            if slot!=last:
                obj.write(f'g {slot}\n')
                last=slot
            obj.write('f %d %d %d\n' % (index*3+1,index*3+2,index*3+3))
    report=dict(sourceSHA=checksum,removedTriangles=removed,totalTriangles=len(parts),scale='site metres',
                scope='CPU subpixel first-hit study of girder sections including occlusion by bridge, midspan only. '
                      'Diagnostic colours do not represent materials, lighting, shadows or player readability.',
                views={h:measure(parts,h) for h in (720,1080)})
    (out/'screen.json').write_text(json.dumps(report,indent=2),'utf8')
    print(report['views'])


if __name__=='__main__':main()
