"""One service bridge between the two foreground ore-bin roofs, in site metres."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab/'Tools/Foundation574'))
from check_views import ue_basis, xyz

ev = lab/'Automation/Evidence'
out = ev/'BinBridge637'
photos = ev/'Mouth624/terminal/shipping/720'
out.mkdir(exist_ok=True)
read = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assembly = lab/'Content/World428/Data/assembly.json'
assert sha(assembly) == read(ev/'Mouth624/desktop-installation.json')['installedAssemblySHA']
spec = read(ev/'Transfer622/clear/blockout.json')
with np.load(spec['siteFile']) as store:
    scene = {k: store[k] for k in store}
scene['foundation574/rock00'] = np.load(ev/'Rim621/candidate-rim.npy')
scene['northWall'] = np.asarray(spec['vertices'])[spec['faces']]
scene['berth'][:,:,2] = -1.655

def cross(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]

def roof(x,y):
    tri = scene['011' if x<85 else '012']
    ab, ac = tri[:,1]-tri[:,0], tri[:,2]-tri[:,0]
    den = cross(ab,ac)
    den[abs(den)<1e-9] = np.nan
    d = np.array([x,y])-tri[:,0,:2]
    u, v = cross(d,ac)/den, cross(ab,d)/den
    use = (u>=0)&(v>=0)&(u+v<=1)
    return float(np.max((tri[:,0,2]+u*ab[:,2]+v*ac[:,2])[use]))

faces, groups, bearings = [], [], []
def plate(group, lower, upper):
    def quad(a,b,c,d):
        faces.extend([[a,b,c],[a,c,d]])
        groups.extend([group]*2)
    quad(*lower[::-1]); quad(*upper)
    for i in range(4):
        j=(i+1)%4
        quad(lower[i],lower[j],upper[j],upper[i])

def block(group,x1,x2,y1,y2,bottom,top):
    xy=[(x1,y1),(x2,y1),(x2,y2),(x1,y2)]
    def corners(level):
        return [(x,y,level(x,y) if callable(level) else level) for x,y in xy]
    plate(group,corners(bottom),corners(top))

deck=27.25
y0,y1=-87.85,-86.15
block('walk',77,93,y0,y1,deck-.12,deck)
for x,sign in [(77,-1),(93,1)]:
    tip=x+sign*.85
    def slope(xx,yy):
        t=(xx-x)/(tip-x)
        return (1-t)*deck+t*(roof(tip,yy)+.025)
    block('walk',min(tip,x),max(tip,x),y0,y1,lambda xx,yy:slope(xx,yy)-.055,slope)
for y in [y0+.05,y1-.05]:
    block('girder',77,93,y-.08,y+.08,deck-.40,deck-.12)
    for x in [78.1,91.9]:
        rect=(x-.26,x+.26,y-.21,y+.21)
        z=max(roof(xx,yy) for xx in rect[:2] for yy in rect[2:])+.09
        block('foot',*rect,lambda xx,yy:roof(xx,yy)-.012,z)
        block('girder',x-.105,x+.105,y-.09,y+.09,z,deck-.40)
        bearings.append(dict(x=x,y=y,seatZ=round(roof(x,y),3),legTopZ=deck-.40))
    for x in np.linspace(77,93,9):
        block('rail',x-.035,x+.035,y-.035,y+.035,deck,deck+1.10)
    for h in [.54,1.10]:
        block('rail',76.97,93.03,y-.035,y+.035,deck+h-.055,deck+h)

mesh=np.array(faces)
with (out/'ore-bin-bridge.obj').open('w',encoding='ascii') as obj:
    obj.write('# Display study. Site metres; +Z up.\n')
    for p in mesh.reshape(-1,3): obj.write('v %.6f %.6f %.6f\n'%tuple(p))
    for i,g in enumerate(groups):
        if i==0 or groups[i-1]!=g: obj.write('g '+g+'\n')
        obj.write('f %d %d %d\n'%(3*i+1,3*i+2,3*i+3))

colors={'walk':[112,116,116],'girder':[61,68,70],'foot':[69,70,68],'rail':[178,153,100]}
light=np.array([.64,.40,.65])
def render(cam):
    source=photos/cam['file']
    assert sha(source)==read(photos/'originals.json')[source.name]
    im=Image.open(source).convert('RGB')
    eye=xyz(cam['siteCameraCm'])/100
    basis=ue_basis(xyz(cam['rotation']))@ue_basis(xyz(cam['siteRoot'].split('|')[1])).T
    focal=640/np.tan(np.deg2rad(cam['fov']/2))
    def to_cam(tris): return (tris-eye)@basis.T
    def project(c): return c[...,1:] / c[...,:1]*[focal,-focal]+[640,360]
    coords=to_cam(mesh)
    assert coords[...,0].min()>0
    pp=project(coords).reshape(-1,2)
    lo=np.clip(np.floor(pp.min(0)-1).astype(int),[0,0],[1280,720])
    hi=np.clip(np.ceil(pp.max(0)+1).astype(int),[0,0],[1280,720])
    S=2
    width,height=(hi-lo)*S
    depth=np.full((height,width),np.inf)
    rgb=np.zeros((height,width,4),dtype=np.uint8)
    def paint(tris,labels=None):
        c=to_cam(tris)
        # Clip triangles crossing the camera plane before perspective division.
        front=c[...,0]>.01
        projected=project(np.where(front[...,None],c,[.01,0,0]))
        keep=front.any(1)&((~front.all(1))|((projected.max(1)>=lo)&(projected.min(1)<=hi)).all(1))
        for i in np.flatnonzero(keep):
            outline=c[i]
            if not front[i].all():
                poly=[]
                for a,b in zip(outline,np.roll(outline,-1,axis=0)):
                    if a[0]>.01:poly.append(a)
                    if (a[0]>.01)!=(b[0]>.01):poly.append(a+(b-a)*((.01-a[0])/(b[0]-a[0])))
                outline=np.array(poly)
            for j in range(1,len(outline)-1):
                cc=outline[[0,j,j+1]]
                a,b,d=(project(cc)-lo)*S
                low=np.maximum(np.floor(np.minimum(np.minimum(a,b),d)).astype(int),0)
                high=np.minimum(np.ceil(np.maximum(np.maximum(a,b),d)).astype(int),[width,height])
                if (high<=low).any():continue
                x,y=low; X,Y=high
                v,u=np.mgrid[y:Y,x:X]; offset=np.stack([u+.5-a[0],v+.5-a[1]],axis=-1)
                den=cross(b-a,d-a)
                if abs(den)<1e-10:continue
                w1=cross(offset,d-a)/den;w2=cross(b-a,offset)/den;w0=1-w1-w2
                zz=1/np.maximum(w0/cc[0,0]+w1/cc[1,0]+w2/cc[2,0],1e-12)
                target=depth[y:Y,x:X]
                use=(w0>=0)&(w1>=0)&(w2>=0)&(zz<target)
                target[use]=zz[use]
                if labels is not None:
                    n=np.cross(tris[i,1]-tris[i,0],tris[i,2]-tris[i,0])
                    n/=np.linalg.norm(n)
                    shade=.66+.32*max(0,n@light)
                    rgb[y:Y,x:X][use]=[*np.rint(np.array(colors[labels[i]])*shade),255]
    paint(np.concatenate(list(scene.values())))
    paint(mesh,groups)
    # The HUD and ship were not reconstructed; exclude both from the composite.
    if source.stem=='berth-wide':
        for x,y,X,Y in [(0,0,1280,72),(0,610,1280,720),(530,313,770,407)]:
            a=np.maximum(([x,y]-lo)*S,0);b=np.minimum(([X,Y]-lo)*S,[width,height])
            if (b>a).all():rgb[a[1]:b[1],a[0]:b[0],3]=0
    coverage=float(np.count_nonzero(rgb[:,:,3])/S**2)
    layer=Image.fromarray(rgb).resize(tuple(hi-lo),Image.Resampling.BOX)
    im.paste(layer,tuple(lo),layer)
    im.save(out/source.name)
    return dict(file=source.name,baselineSHA=sha(source),compositeSHA=sha(out/source.name),
                projectedBox=[*lo.tolist(),*hi.tolist()],visiblePixelEquivalent=coverage)

poses=read(photos/'phase-108.json')['presentationMetrics']['samples']
report=dict(task='MAIN637',assemblySHA=sha(assembly),siteMetres=True,installed=False,
    purpose='Display-only proposal between bins 011 and 012. Existing hatches, roof shape and berth untouched.',
    clearWidthM=y1-y0-.17,railHeightM=1.1,bearings=bearings,triangles=len(mesh),
    shots=[render(p) for p in poses if p['file'] in ('berth-wide.png','approach-near.png')],
    limits='Two-sample-per-axis CPU geometry composite with approximate shading; no UE material/shadows, physical load, traversal or collision acceptance.')
(out/'study.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(report['shots'])
