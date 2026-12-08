"""R3c shoulder with a single continuous cap above the actual corridor ceiling and pressure liner."""
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import mesh_r3
import mesh
from check_mesh import Roof

mesh.OUT=mesh.OUT.with_name('model-r3d')
STATIONS=[
    # x, start of upper bend, depth, clearance used to fade at the ends.
    (-851,157,0,120),(-827,157,12,6),(-786,161,31,0),
    (-625,165,33,0),(-440,168,33,0),(-408,169,32,0),
    (-350,169,32,0),(-300,168,32,0),(-250,168,32,0),
    (-211,169,32,0),(-177,171,32,0),(-120,173,32,0),
    (0,174,32,0),(200,175,32,0),(335,175,32,0),
    (412,173,32,0),(472,165,31,0),(535,155,28,0),
    (595,142,22,0),(630,135,14,2),(656,127,0,55),
]


# Z values from the installed parts' actual shipping boxes: CorridorSample
# Ceiling_n00959 max Z302 through x195, ContinuousPressureLiner max Z298
# through x428. Shallow shoulder returns clear both, including the existing
# 1.6% outboard fall to the hull wall. Only the shoulder above that corridor
# receives the local shallower forming depth.
CLEARANCE_STATIONS=[(-340,265.),(-270,288.),(-230,299.),(-194,306.5),
                    (0,306.5),(200,306.5),(225,305.5),(285,303.),
                    (430,303.),(455,300.),(485,292.),(520,280.),(565,260.)]
raw=np.asarray(STATIONS,dtype=float)
for xx,_ in CLEARANCE_STATIONS:
    if not np.any(raw[:,0]==xx):
        STATIONS.append(tuple([xx]+[float(np.interp(xx,raw[:,0],raw[:,i])) for i in (1,2,3)]))
STATIONS.sort()
# Keep the substrate which underlies this fold above its interior. A die can
# press it down from the donor; it must not begin below a finished ceiling.
for index,(x,scale,values) in enumerate(mesh.STATIONS):
    keep=np.interp(x,[-270,-190,428,555],[1.,.25,.25,1.])
    mesh.STATIONS[index]=(x,scale,[v*keep if v<0 else v for v in values])

def one_pass(surface):
    base=mesh.source.batch_models(mesh.DONOR)[mesh.KEY]
    import json
    rows=json.loads((mesh.LAB/'SourceData/import-manifest.json').read_bytes())['parts']
    origin=next(p['origin'] for p in rows if p['id']==mesh.KEY)
    roof=Roof(base,origin)
    # Allow the existing white upper facet to arrive naturally at the high
    # side of the die; it only trims metal where the actual sheet intersects.
    def rim(x,e,depth,end):
        before=roof.hit(x,e)
        # R3's rear top is raised while the front rail optical cone stays low.
        up=np.interp(x,[-851,-806,-450,-389,-213,-177,656],[0,16,16,12,10,0,0])
        crest=before+up+end
        cx,cz=np.array(CLEARANCE_STATIONS).T
        minimum=np.interp(x,cx,cz,left=200.,right=200.)
        depth=min(depth,max(0.,crest-minimum))
        ys=np.array([0.,e-2,e,e+2.4,e+31,e+34.5,420.])
        zs=np.array([crest+e*1.2,crest+2.4,crest,crest-depth*.050,
                     crest-depth*.96,crest-depth,crest-depth-(420-e-34.5)*.016])
        return ys,zs

    cells=[]
    for left,right in zip(STATIONS,STATIONS[1:]):
        x,ex,*_=left;x1,ex1,*_=right
        y,z=rim(*left);y1,z1=rim(*right)
        tiles=[]
        for sign in (-1,1):
            a=np.c_[np.full(len(y),x),y*sign];b=np.c_[np.full(len(y1),x1),y1*sign]
            for j in range(len(y)-1):
                for tri,top in [(np.array([a[j],b[j],b[j+1]]),[z[j],z1[j],z1[j+1]]),
                                (np.array([a[j],b[j+1],a[j+1]]),[z[j],z1[j+1],z[j+1]])]:
                    if sign<0:tri=tri[::-1];top=top[::-1]
                    plane=np.linalg.solve(np.c_[tri,np.ones(3)],top)
                    tiles.append((j,plane,tri,tri.min(0),tri.max(0)))
        cells.append((x,x1,tiles))
    result=mesh.Surface();trimmed=0;maxcut=0.
    for f,slot in zip(surface.faces,surface.slots):
        v=f[:,:3];n=mesh.norm(np.cross(v[1]-v[0],v[2]-v[0]))
        if v[:,0].max()<=STATIONS[0][0] or v[:,0].min()>=STATIONS[-1][0] or max(v[:,2])<239 or slot not in (1,2,3,4):
            result.add(f,slot);continue
        xlo,xhi=v[:,0].min(),v[:,0].max()
        # No upper crown relief changes inside the rail mounting/optical land.
        if np.abs(v[:,1]).max()<123:
            result.add(f,slot);continue
        start,back=mesh.halves(f,v[:,0]-STATIONS[0][0])
        pieces=[]
        if back is not None:pieces.append((back,slot))
        done=False
        for x,x1,tiles in cells:
            if start is None:break
            if x1<xlo or x>xhi:continue
            slab,start=mesh.halves(start,x1-start[:,0])
            if slab is None:continue
            lo,hi=slab[:,:2].min(0),slab[:,:2].max(0)
            for j,plane,tri,tlo,thi in tiles:
                if np.any(tlo>hi) or np.any(thi<lo):continue
                p=slab
                for a,b in zip(tri,np.roll(tri,-1,axis=0)):
                    p,_=mesh.halves(p,mesh.signed(p,a,b))
                    if p is None:break
                if p is None:continue
                top=p[:,:2]@plane[:2]+plane[2]
                depth=p[:,2]-top
                if depth.max()<1.e-5:
                    pieces.append((p,slot));continue
                change,orig=mesh.halves(p,depth)
                if orig is not None:pieces.append((orig,slot))
                if change is not None:
                    change=change.copy()
                    ht=change[:,:2]@plane[:2]+plane[2]
                    # The source has a reverse-fold with three intersections
                    # along Z near |Y|=335. Use a monotonic form for ALL leaf
                    # orientations: the exposed skin, returned underside and
                    # the lower skin remain distinct and meet on their original
                    # shared seams. Their previous 15 cm stock relief compresses
                    # to 6 mm; it cannot stand above or co-plane with the shelf.
                    fraction=.04
                    actual=ht+fraction*(change[:,2]-ht)
                    maxcut=max(maxcut,float((change[:,2]-actual).max()))
                    change[:,2]=actual
                    fixed=np.r_[fraction*n[:2]-(1-fraction)*plane[:2]*n[2],n[2]]
                    change[:,3:6]=mesh.norm(fixed)
                    # The painted upper skin rolls into an exposed fitted
                    # return; keep the contrasting finish on this physical
                    # wall only. The ledge and crest retain their donor paint.
                    dest=2 if j==3 else (1 if j<=2 and slot in (1,2) else slot)
                    pieces.append((change,dest));done=True
        if start is not None:pieces.append((start,slot))
        if done:
            trimmed+=1
            for part,dest in pieces:result.add(part,dest)
        else:result.add(f,slot)
    return result,dict(sideShoulderHem=dict(stations=STATIONS,pressedSourceTriangles=trimmed,corridorClearanceDieCm=CLEARANCE_STATIONS,
        stockToFormedMaximumCutCm=round(maxcut,4),foldedWallFinish='mat_0241 HullModule on the exposed return only'))


def finish(surface):
    surface,back=mesh_r3.broad_stern(surface)
    surface,side=one_pass(surface)
    return surface,dict(**back,**side)

if __name__=='__main__':
    mesh.main(hard_faces=True,finish=finish)
