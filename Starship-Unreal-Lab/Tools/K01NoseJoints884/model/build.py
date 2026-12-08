"""Form one wrap from the cheek sill around the nose and into the lower casting."""
from pathlib import Path
import sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from sections import BASE,KEY,TOOLS,source,prior,site,meshes
from census import retained
from press import inset, CHEEK, ARMOR
from rail import append_join
import importlib.util
spec=importlib.util.spec_from_file_location('cheek883',TOOLS/BASE/'model/build.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
OUT=TOOLS.parent/'Automation/Evidence'/HERE.parent.name
WHITE,SEAL,GRAPHITE,STEEL=0,1,3,6
def ease(v):
    t=np.clip(v,0,1)
    return t*t*(3-2*t)
def curve(u,stations):
    return np.interp(u,*np.array(stations).T)

# Each station is a vertical section. The last stations continue around the
# radius onto the front bulkhead, so the side and front share actual vertices.
plan=np.array([[655,321,0],[676,318,0],[780,302.5,0],[880,283.7,0],[913,277.3,0],
               [918,276.4,0],[923,273.9,0],[930,267.6,0],[1030,181.4,0],
               [1044,169.4,15],[1053,161.9,32],[1060,155.5,49],
               [1065.3,150.2,62],[1067.7,142.3,83],[1067.8,135,90],
               [1067.8,118,90],[1067.8,78,90],[1067.8,0,90]],float)
dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(plan[:,:2],axis=0),axis=1))]
def station(u,side):
    x,y,ang=[np.interp(u,dist,col) for col in plan.T]
    rad=np.radians(ang)
    return np.array([x,side*y,0]),np.array([np.sin(rad),side*np.cos(rad),0])
class Section:
    def __init__(self,tree):
        self.tree=tree
    def hit(self,u,z,side):
        base,n=station(u,side);base[2]=z
        def probe(v):
            h=self.tree.ray_cast(base+n*650+[0,0,v],-n,1120)[0]
            return np.dot(np.array(h)-base,n) if h else -1000
        h=probe(0)
        if h < -100:
            other=[d for v in (-1.,-.35,.35,1.,-2.,2.) if (d:=probe(v))>-100]
            if not other:
                for dx in (-1.6,1.6,-3.2,3.2):
                    q=self.tree.ray_cast(base+n*650+[dx,0,0],-n,1120)[0]
                    if q and (d:=np.dot(np.array(q)-base,n))>-100:other.append(d)
            if not other:raise ValueError(('no skin',round(u,1),base.round(1),h))
            h=np.median(other)
        return h
def row_heights(x,turn):
    top=curve(x,[(655,224),(675,217),(706,209),(731,198),(743,184),(750,179),(770,167),
                 (795,152),(830,130),(850,117),(870,104),(882,96),(892,95),(902,99),(912,103),
                 (918,102),(932,98),(960,87),(1000,73),(1030,63),(1055,53),(1068,49)])
    bottom=curve(x,[(655,-47),(890,-47),(923,-45),(985,-37),(1030,-31),(1068,-24)])
    black=curve(x,[(655,32),(839,32),(860,23),(875,6),(882,17),(901,47),(918,70),
                   (924,77),(938,74),(976,62),(1010,51),(1040,40),(1068,32)])-turn*1.2
    # Adjacent paint fields meet along one formed arris. Only the service
    # pressing has a separate perimeter.
    h=[bottom,bottom+2,bottom+5, bottom*.55-3,-10.,-5.,1.,
       1.+(black-2.2)*.39,1.+(black-2.2)*.78,black-1.2,black-.25,black+.65,
       black+2.5,black+(top-black)*.26,black+(top-black)*.53,
       black+(top-black)*.76,black+(top-black)*.90,top-1.0,top]
    return np.array(h)
def triangle(mesh,a,b,c,slot,n,vertex_normals=None):
    points=np.array([a,b,c]);cross=np.cross(b-a,c-a)
    if np.linalg.norm(cross)<1e-8:return
    if np.dot(cross,n)<0:
        points=points[[0,2,1]];cross=-cross
        if vertex_normals is not None:vertex_normals=vertex_normals[[0,2,1]]
    normal=prior.unit(cross)
    uv=points[:,[i for i in range(3) if i!=np.argmax(abs(normal))]]/70.
    norms=vertex_normals if vertex_normals is not None else np.tile(normal,(3,1))
    mesh.add(np.column_stack((points,norms,uv,uv)),slot)
def shell(mesh,section,frame,side):
    U=np.unique(np.r_[dist,np.arange(0.,dist[-1],3.),dist[-1]])
    points=[];bases=[];orient=[];zs=[]
    for u in U:
        pos,n=station(u,side);x=pos[0];turn=ease((u-dist[-5])/(dist[-1]-dist[-5]))
        hh=row_heights(x,turn);zs.append(hh);orient.append(n);bases.append(pos)
        points.append([section.hit(u,z,side) for z in hh])
    D=np.array(points);H=np.array(zs);orient=np.array(orient)
    # Fair the measured casting across its overlapping individual source
    # sheets. Preserve its true corners, leaving enough bearing above the high spots.
    sm=D.copy()
    for j in range(D.shape[1]):
        interpolated=np.interp(np.arange(0,np.ceil(U[-1])+1),U,D[:,j])
        pad=np.pad(interpolated,9,mode='edge')
        weights=np.exp(-.5*(np.arange(-9,10)/3.5)**2);weights/=weights.sum()
        sm[:,j]=np.interp(U,np.arange(len(interpolated)),np.convolve(pad,weights,mode='valid'))
    outer=np.maximum(sm,D-.55)
    point=[]
    for i,u in enumerate(U):
        pos,n=bases[i],orient[i];x=pos[0];row=[]
        strength=ease((x-655)/18.)
        # Enough travel at the bottom to land behind the original bevel.
        rises=[1.65,2.15,2.5,3.1,3.5,3.4,3.2,3.15,3.1,3.0,2.65,2.72,
               3.0,3.3,3.05,2.45,1.55,.12,-.85]
        for j,(z,rise) in enumerate(zip(H[i],rises)):
            depth=outer[i,j]+rise
            if x<919 and z>85:
                # The bottom edge of the installed frame is often less than
                # 1 cm outside the stock. Seat the return on that actual frame.
                fh=frame.ray_cast(pos+[0,0,z]+650*n,-n,1100)[0]
                if fh:
                    fd=np.dot(np.array(fh)-pos,n)
                    if fd>=D[i,j]-.5:depth=min(depth,fd-.46)
            depth=D[i,j]-.67+strength*(depth-D[i,j]+.67)
            if 878<x<922:
                guard=np.interp(x,[878,884,892,900,912,922],[97,91,92,95,99,101])
                depth-=1.65*ease((z-guard+5.)/4.)*ease((x-878)/9.)*ease((922-x)/8.)
            row.append(pos+n*depth+[0,0,z])
        point.append(row)
    P=np.array(point)
    # At the ship centre the two mirrored halves meet on the centre plane.
    P[-1,:,1]=0.
    slots=[1,1,1,1,1,1,GRAPHITE,GRAPHITE,GRAPHITE,GRAPHITE,WHITE,WHITE,WHITE,WHITE,WHITE,WHITE,WHITE,WHITE]
    normals=np.cross(np.gradient(P,U,axis=0),np.gradient(P,axis=1))
    normals*=np.where(np.sum(normals*orient[:,None,:],axis=2)>0,1.,-1.)[:,:,None]
    normals=prior.unit(normals)
    for i in range(len(U)-1):
        for j,sl in enumerate(slots):
            for pair in [[(i,j),(i+1,j),(i+1,j+1)],[(i,j),(i+1,j+1),(i,j+1)]]:
                q=[P[a,b] for a,b in pair];ns=np.array([normals[a,b] for a,b in pair])
                triangle(mesh,*q,sl,orient[i],ns)
    skirt=[]
    for i,edge in enumerate(P[:,0]):
        x,y,z=edge
        xyz=[edge];stock_z=z
        for t in (.012,.03,.055,.085,.12,.165,.215,.26):
            xy=edge[:2]+t*(np.array([min(x,884.),0])-edge[:2])
            hit=section.tree.ray_cast((*xy,-180),(0,0,1),213)[0]
            if hit is not None and abs(hit.z-z)<60:stock_z=hit.z
            blend=ease(t/.06); under=1.80*(1-ease((t-.19)/.06))-.85*ease((t-.19)/.06)
            xyz.append(np.r_[xy,(1-blend)*z+blend*(stock_z-under)])
        skirt.append(xyz)
    Q=np.array(skirt)
    N=prior.unit(np.cross(np.gradient(Q,U,axis=0),np.gradient(Q,axis=1)))
    N*=np.where(N[:,:,2]<0,1.,-1.)[:,:,None]
    for i in range(len(U)-1):
        for j in range(Q.shape[1]-1):
            for ids in ([(i,j),(i+1,j),(i+1,j+1)],[(i,j),(i+1,j+1),(i,j+1)]):
                triangle(mesh,*[Q[a,b] for a,b in ids],1,np.array([0,0,-1.]),np.array([N[a,b] for a,b in ids]))
    return U,P
class Fitted(old.Skin):
    def point(self,uv,h):
        x,z=uv
        hit=self.tree.ray_cast((x,self.side*650,z),(0,-self.side,0))[0]
        if hit is None:raise ValueError(('landing',x,z))
        return [x,hit.y+self.side*h,z]
def install(mesh):
    skin,frame,F,S,row,uv=source()
    mask=retained(F,S)
    assert int(mask.sum())==26452
    G=F[mask].copy();M=S[mask]
    shells=prior.io.Surface();edges=[]
    for side in [-1,1]:
        u,p=shell(shells,Section(skin),frame,side)
        edges.append(p)
    for side in (-1,1):
        shells=inset(shells,None,side,[(0,0,1),(.65,-.32,1),(1.15,-.30,0),(2.40,1.05,0),(3.,1.12,0)],CHEEK,4.5)
        shells=inset(shells,None,side,[(0,0,1),(.65,-.30,1),(1.5,-.28,3),(3.25,1.22,3),(4.1,1.45,3)],ARMOR,4.)
    carrier=prior.tree(np.asarray(shells.faces))
    grp=prior.islands(G[:,:,:3]);groups=[]
    for k in np.unique(grp):
        sel=grp==k;q=G[sel,:,:3];low=q.min((0,1));up=q.max((0,1))
        if low[0]<650 and 910<=up[0]<=918 and 40<up[2]<75:
            groups.append((k,1 if up[1]>0 else -1))
    assert len(groups)==4,groups
    unchanged=~np.isin(grp,[k for k,_ in groups])
    mesh.faces=list(G[unchanged]);mesh.slots=list(M[unchanged]);joints=[]
    for k,side in groups:
        sel=grp==k;joints.append(append_join(mesh,G[sel],M[sel],carrier,side))
    mesh.faces.extend(shells.faces);mesh.slots.extend(shells.slots)
    for side in [-1,1]:
        f=Fitted(mesh,carrier,side)
        f.panel([(697.8,92),(701.8,92),(701.8,117),(697.8,117)],[(1,1,-.12,1),(.71,.94,.55,3)],1.,5)
        for x,z in [(700,67),(701,159),(862,68),(862,89)]:f.fixing(x,z,.03,1.33)
        for x,z in [(873,-23),(927,59),(1016,27),(986,-9)]:f.fixing(x,z,.03,1.75)
        shoe(mesh,side,carrier)
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'joints.json').write_text(json.dumps(dict(retainedStockTriangles=int(unchanged.sum()),railSectionAndLandingCm=joints),indent=2))
    return row,uv,edges
def shoe(mesh,side,tree):
    # The corner saddle is laid out by arc length on the new (curved) casting.
    # Each section of the back reaches behind the skin, including the two ends.
    grid=np.linspace(dist[-7]-6.,dist[-5]+11.,19)
    w=grid[-1]-grid[0]
    last=None
    for cut,lo,hi,h,mat in [(0,-12,31,-1.7,1),(.4,-12,31,1.25,3),
                              (1.7,-10.8,30.,2.1,3),(2.9,-9.7,29.,2.2,1),
                              (4.4,-8.3,27.6,3.2,4),(5.9,-6.7,26.0,3.7,6)]:
        rows=[];Ns=[]
        for t in np.linspace(0,1,len(grid)):
            u=grid[0]+cut+t*(w-2*cut);base,n=station(u,side)
            b=3.6*max(0,1-min(t,1-t)*(w-2*cut)/3.5)
            pts=[]
            for z in [lo+b,(lo+hi)/2,hi-b]:
                hit=tree.ray_cast(base+650*n+[0,0,z],-n)[0]
                assert hit is not None
                pts.append(np.array(hit)+h*n)
            rows.append(pts);Ns.append(n)
        if last:
            for j in range(len(grid)-1):
                for k in [0,2]:
                    q=[last[j][k],rows[j][k],rows[j+1][k],last[j+1][k]]
                    n=Ns[j]*.3+np.array([0,0,1. if k==2 else -1.])
                    triangle(mesh,*q[:3],mat,n);triangle(mesh,q[0],q[2],q[3],mat,n)
            for j in [0,-1]:
                for k in [0,1]:
                    q=[last[j][k],rows[j][k],rows[j][k+1],last[j][k+1]]
                    normal=(rows[0][0]-rows[1][0]) if j==0 else (rows[-1][0]-rows[-2][0])
                    triangle(mesh,*q[:3],mat,normal);triangle(mesh,q[0],q[2],q[3],mat,normal)
        last=rows
    for j in range(len(grid)-1):
        for k in [0,1]:
            q=[last[j][k],last[j+1][k],last[j+1][k+1],last[j][k+1]]
            ns=np.array([Ns[j],Ns[j+1],Ns[j+1],Ns[j]])
            triangle(mesh,*q[:3],6,Ns[j],ns[:3]);triangle(mesh,q[0],q[2],q[3],6,Ns[j],ns[[0,2,3]])
def main():
    mesh=prior.io.Surface();row,uv,edges=install(mesh)
    prior.io.HERE=HERE;prior.io.ASSET=row['asset'].split('/Meshes/')[0];prior.io.ORIGINS[KEY]=np.array(row['pivotCm'])
    result=prior.io.register(KEY,mesh,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps({'parts':{KEY:result}},indent=2))
    OUT.mkdir(parents=True,exist_ok=True)
    compare=abs(edges[0][-1]-edges[1][-1]).max()
    assert compare<.02,compare
    print('triangles',result['triangles'],'centre joint',compare)
if __name__=='__main__':main()
