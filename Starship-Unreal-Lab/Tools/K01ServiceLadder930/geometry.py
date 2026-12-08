"""Ship centimetres; form surfaces around their own pivots for native rigid parts."""
import json,sys
from pathlib import Path
import numpy as np
from math import sin,cos,pi
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Nozzle832.model import build as io
from Exterior748.model import clip
from K01Transom920.model.inspect import base
OUT=HERE.parents[1]/'Automation/Evidence/K01ServiceLadder930/model'
OUT.mkdir(parents=True,exist_ok=True)
io.HERE=OUT
parts={}
MATERIALS={'Ivory':'/Game/K01ShellMatch830/Materials/MI_K01_Ivory','Shadow':'/Game/K01Cowl833/Materials/MI_K01_SocketMatte','Frame':'/Game/K01ShellMatch830/Materials/MI_K01_Graphite','Metal':'/Game/Wayfarer/Materials/Instances/MI_mat_0238','Sage':'/Game/K01ShellMatch830/Materials/MI_K01_Sage','Key':'/Game/Wayfarer/Materials/Instances/MI_mat_0254'}
PAINT,DARK,FRAME,METAL,SAGE,KEY=range(6)
def face(m,pts,n,slot):
    k=len(m.slots);m.facet(pts,n);m.slots[k:]=[slot]*(len(m.slots)-k)
def outline(a,b,c,d,r):
    pts=[]
    for x,z,start in [(b-r,d-r,0),(a+r,d-r,90),(a+r,c+r,180),(b-r,c+r,270)]:
        for t in np.linspace(start,start+90,5,endpoint=True)*pi/180:pts.append([x+r*cos(t),z+r*sin(t)])
    return np.asarray(pts)
def band(m,A,B,slot,inward=False):
    mid=(A.mean(0)+B.mean(0))/2
    for i,j in zip(range(len(A)),np.roll(np.arange(len(A)),-1)):
        q=np.array([A[i],A[j],B[j],B[i]])
        n=q.mean(0)-mid
        face(m,q,-n if inward else n,slot)
def ring(coords,dist,axis):
    return np.insert(coords,axis,dist,axis=1)
def slab(m,c,size,slot,r=1,bev=.45,axis=1):
    c=np.array(c,float);size=np.array(size,float);u,v=[i for i in range(3) if i!=axis]; a,b=c[u]+np.array([-.5,.5])*size[u];e,f=c[v]+np.array([-.5,.5])*size[v]
    r=min(r,size[u]*.43,size[v]*.43);bev=min(bev,r*.55,size[axis]*.28)
    lo,hi=c[axis]+np.array([-.5,.5])*size[axis];rings=[]
    for inset,at in [(bev,lo),(0,lo+bev),(0,hi-bev),(bev,hi)]:
        rings.append(ring(outline(a+inset,b-inset,e+inset,f-inset,r-inset),at,axis))
    for h,k in zip(rings,rings[1:]):band(m,h,k,slot)
    ax=np.eye(3)[axis]
    for h,n in [(rings[0],-ax),(rings[-1],ax)]:
        for i in range(len(h)):face(m,[h.mean(0),h[i],h[(i+1)%len(h)]],n,slot)
def tube(m,a,b,r,slot,steps=24,r2=None):
    a=np.array(a,float);b=np.array(b,float);d=b-a;d/=np.linalg.norm(d)
    e=np.cross(d,np.eye(3)[np.argmin(abs(d))]);e/=np.linalg.norm(e);f=np.cross(d,e)
    th=np.arange(steps)*2*pi/steps; v=np.cos(th)[:,None]*e+np.sin(th)[:,None]*f
    A=a+r*v;B=b+(r if r2 is None else r2)*v
    for i in range(steps):
        j=(i+1)%steps
        pts=np.array([A[i],A[j],B[j],B[i]])
        normals=np.array([v[i],v[j],v[j],v[i]])
        uv=np.array([[i/steps,0],[j/steps,0],[j/steps,1],[i/steps,1]])
        m.add(np.column_stack([pts,normals,uv,uv]),slot)
        face(m,[a,A[i],A[j]],-d,slot);face(m,[b,B[j],B[i]],d,slot)
def handle(m,x,y,z,width,slot=METAL):
    for dx in [-width/2,width/2]:
        tube(m,(x+dx,y,z),(x+dx,y-6,z),1.9,slot)
    tube(m,(x-width/2-1.7,y-6,z),(x+width/2+1.7,y-6,z),2,slot)
def part(name,pivot,build):
    m=io.Surface();build(m)
    used=sorted(set(m.slots));m.slots=[used.index(x) for x in m.slots]; mat={list(MATERIALS)[i]:list(MATERIALS.values())[i] for i in used}
    key='SM_K01_Service'+name;io.ORIGINS[key]=np.array(pivot,float);io.ASSET='/Game/K01Service930'
    parts[key]=io.register(key,m,mat,['UVMap','UV1'],None,{'sourcePivotCm':list(pivot)})
def main():
    src=OUT.parents[1]/'K01Port18Study/client-model-r1'
    body,row,uv=base(src);assert row['sha256'].startswith('480c3bad')
    orig=np.array(body.faces);slots=np.array(body.slots);p=orig[:,:,:3]
    aperture=outline(91,327,169,255,6)
    sel=(p[:,:,0].max(1)>91)&(p[:,:,0].min(1)<327)&(p[:,:,2].max(1)>169)&(p[:,:,2].min(1)<255)&(p[:,:,1].min(1)<-338)&(p[:,:,1].max(1)>-390)
    additions=io.Surface();keep=np.ones(len(orig),bool)
    for i in np.flatnonzero(sel):
        inside,strips=clip(orig[i],aperture,True)
        if inside is not None and len(inside)>2:
            keep[i]=False
            for strip in strips:additions.add(strip,slots[i])
    assert not keep.all()
    body.faces=list(orig[keep])+additions.faces;body.slots=list(slots[keep])+additions.slots
    key='part_02484';io.ORIGINS[key]=np.array(row['pivotCm']);io.ASSET=row['asset'].split('/Meshes')[0]
    parts[key]=io.register(key,body,row['slotAssets'],uv,row['sha256'],{'sourcePivotCm':row['pivotCm']})
    def surround(m,outer,inner,slot):
        for i in range(len(outer)):
            j=(i+1)%len(outer);face(m,[outer[i],outer[j],inner[j],inner[i]],[0,-1,0],slot)
    def cabinet(m):
        outer=ring(outline(87,331,165,259,9),-363.6,1)
        lips=ring(outline(94,324,172,252,6),-364.4,1)
        surround(m,outer,lips,PAINT);band(m,outer,ring(outline(87,331,165,259,9),-354,1),PAINT)
        end=ring(outline(97,321,175,249,5),-340.7,1);band(m,lips,end,FRAME,True)
        slab(m,(209,-341.5,212),(225,1.6,74),DARK,4)
        for x in [144,215]:
            for dx in [-23,23]:slab(m,(x+dx,-351.6,187.3),(3.1,19.5,3.4),METAL)
            slab(m,(x,-343.1,212),(27,3,20),FRAME)
        for x in [344,402]:
            tube(m,(x,-355,192),(x,-367,192),3,FRAME);tube(m,(x,-355,225),(x,-367,225),3,FRAME)
            tube(m,(x,-367,192),(x,-367,225),2.6,FRAME)
        for x in [124,266,395]:
            slab(m,(x,-374,71),(13,33,10),FRAME)
            tube(m,(x-8,-388,72),(x+8,-388,72),4.1,METAL)
        # Folded pump socket with ears and the two rear bulkhead fittings.
        tube(m,(281,-342,211),(281,-347,211),24,FRAME)
        for x in [255,307]:slab(m,(x,-351,193),(4,18,24),SAGE,1.4)
    part('Bay',(0,0,0),cabinet)
    def lid(m):
        slab(m,(209,-365.8,212),(231,3.6,84),PAINT,6,1)
        for z in [178,246]:slab(m,(209,-362.2,z),(202,3,3.4),FRAME)
        for x in [104,314]:
            tube(m,(x,-368,180),(x,-369,180),3.3,FRAME)
            slab(m,(x,-369.4,180),(4,.8,.9),METAL,.3,.1)
        for x in [112,303]:tube(m,(x-8,-365,254),(x+8,-365,254),2.6,METAL)
    part('Lid',(209,-365,254),lid)
    def controller(m):
        slab(m,(0,8.8,0),(43,17.6,34),FRAME,2,1)
        slab(m,(0,-.4,0),(46,2.6,36),SAGE,2)
        for x in [-15,15]:handle(m,x,-2,0,10)
        for z in [-11,11]:
            for x in [-18,18]:tube(m,(x,-1.5,z),(x,-2.5,z),1.7,METAL,12)
        for z in [9,11.8,14.6]:slab(m,(0,-1.92,z),(18,1.1,.95),DARK,.35,.13)
        slab(m,(0,-2.2,-9),(9,1.2,2.7),KEY,1)
        for x in [-18,18]:slab(m,(x,8.5,-16.5),(2.1,16.5,3.2),METAL)
    part('Controller',(0,0,0),controller)
    def pump(m):
        for y0,y1,r,slot in [(0,18,20,METAL),(-2,2,23.2,FRAME),(-4,-2,19,METAL),(-6,-4,11.7,SAGE),(-6.8,-6,5,FRAME)]:
            tube(m,(0,y0,0),(0,y1,0),r,slot,44)
        for a in np.arange(8)*pi/4:
            x,z=20.9*cos(a),20.9*sin(a)
            tube(m,(x,-2,z),(x,-3.2,z),1.2,METAL,12)
        handle(m,0,-4,-9,25);slab(m,(0,-3,19.2),(3,1.5,4),KEY,.7)
    part('Pump',(0,0,0),pump)
    def deck(m):
        slab(m,(0,-51,-2.5),(317,102,5),PAINT,4,1,2)
        slab(m,(0,-51,.25),(308,96,1.2),FRAME,3,.4,2)
        for y in np.arange(-94,-2,5):
            slab(m,(0,y,1),(302,1.3,.9),METAL,.45,.17,2)
        for x in [-151,0,151]:slab(m,(x,-51,-5.8),(4,95,6),FRAME)
    part('Platform',(0,0,0),deck)
    # Three nested flights. The last two are successively narrower; every flight uses its own depth channel.
    for j in range(3):
        def flight(m,j=j):
            width=62-6*j
            for sign in [-1,1]:
                x=sign*width/2
                slab(m,(x,41,0),(4.5,82,4.2),SAGE,1,.4,2)
                if j==2:slab(m,(x,81,0),(6.4,3,6.5),FRAME,.9)
            for y in [8,35,62]:
                slab(m,(0,y,0),(width-1,5.7,6),METAL,.9,.3,2)
                slab(m,(0,y-1.2,2.9),(width-5,2.5,.7),FRAME,.3,.15,2)
        part('Flight'+str(j),(0,0,0),flight)
    # Straight telescopic props, scaled on their own local X axis between their two real pins.
    for name,r,slot in [('Barrel',2.8,FRAME),('Rod',1.7,METAL)]:
        part(name,(0,0,0),lambda m,r=r,slot=slot:tube(m,(0,0,0),(1,0,0),r,slot,20))
    (OUT/'manifest.json').write_text(json.dumps({'parts':parts},indent=2))
    print('Port cut faces',int((~keep).sum()),'mesh triangles',[(k,v['triangles']) for k,v in parts.items()],flush=True)
if __name__=='__main__':main()

