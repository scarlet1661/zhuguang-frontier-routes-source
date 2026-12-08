"""Dress the outboard heel of the MAIN870 removable lid and its white receiving skin."""
from pathlib import Path
import sys,json
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils import Vector
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01ShoulderLanding870.model.build import boarding,islands,smooth
io=boarding.io
EVIDENCE=TOOLS.parent/'Automation/Evidence'/HERE.parent.name
DRIVE='part_02488'
BODY='part_02484'

def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-12)

def softpos(x,width):
    return np.where(x<=0,0,np.where(x<width,x*x/(2*width),x-width/2))

def curve(x,xs,ys):
    """Continuous slopes for each surveyed rail, including the two flat end extensions."""
    xs,ys=np.array(xs),np.array(ys)
    t=np.clip(x,xs[0],xs[-1])
    i=np.clip(np.searchsorted(xs,t)-1,0,len(xs)-2)
    w=xs[i+1]-xs[i];u=(t-xs[i])/w
    tangent=np.gradient(ys,xs)
    return ys[i]*(1-3*u*u+2*u**3)+ys[i+1]*(3*u*u-2*u**3)+w*u*(1-u)*(tangent[i]*(1-u)-tangent[i+1]*u)

def round_heel(points):
    x,y,z=points.T
    # Coordinates along the end and along the already angled lower rail.
    u=np.maximum(x+842.,0)/73.
    v=np.maximum(641.7-.375*(x+842.)-y,0)/58.
    fillet=.205*np.maximum(1-u,0)**2*np.maximum(1-v,0)**2
    dx=73.*fillet
    dy=-58.*fillet-.375*dx
    support=curve(y,[420,478,512,542,566,585,607,627,646],[336.,324.,314.,299.,279.,268.,257.,252.,247.])
    relief=softpos(z-support,7.)*.52*smooth((y-462.)/88.)*smooth((-692.-x)/122.)
    return np.column_stack((x+dx,y+dy,z-relief))

def transform(faces,warp):
    result=faces.copy()
    p=faces[:,:,:3].reshape(-1,3).copy()
    q=warp(p)
    idx=np.flatnonzero(np.max(abs(p-q),axis=1)>.00002)
    normals=faces[:,:,3:6].reshape(-1,3).copy()
    if len(idx):
        b=p[idx]
        j=np.stack([(warp(b+d)-warp(b-d))/.06 for d in np.eye(3)*.03],axis=2)
        assert np.min(np.linalg.det(j))>.08,np.min(np.linalg.det(j))
        normals[idx]=unit(np.linalg.solve(j.transpose(0,2,1),normals[idx,:,None])[:,:,0])
    result[:,:,:3]=q.reshape(-1,3,3)
    result[:,:,3:6]=normals.reshape(-1,3,3)
    return result

def tree(f):
    p=f[:,:,:3].reshape(-1,3)
    return BVHTree.FromPolygons(p.tolist(),np.arange(len(p)).reshape(-1,3).tolist(),all_triangles=True)

def load(case,key):
    folder=TOOLS/case/'model'
    row=json.loads((folder/'manifest.json').read_bytes())['parts'][key]
    return boarding.load_mesh(folder,key,np.array(row['pivotCm']))[:3]

def save(key,new,old,row,uv,warp):
    n0=np.cross(old[:,1,:3]-old[:,0,:3],old[:,2,:3]-old[:,0,:3])
    n1=np.cross(new[:,1,:3]-new[:,0,:3],new[:,2,:3]-new[:,0,:3])
    changed=np.max(abs(new[:,:,:3]-old[:,:,:3]),axis=(1,2))>.00001
    moving=np.flatnonzero(changed&(np.linalg.norm(n0,axis=1)>.002))
    centers=old[moving,:,:3].mean(1)
    # The end wall really turns around the heel. Compare winding against its
    # transported orientation, not against the former direction of the end wall.
    jac=np.stack([(warp(centers+d)-warp(centers-d))/.06 for d in np.eye(3)*.03],axis=2)
    assert np.linalg.det(jac).min()>.08
    expected=np.linalg.solve(jac.transpose(0,2,1),n0[moving,:,None])[:,:,0]
    flip=moving[np.sum(expected*n1[moving],axis=1)<=0]
    assert not len(flip),(key,len(flip),old[flip[:4],:,:3].mean(1).round(2))
    mesh=io.Surface();mesh.faces=list(new);mesh.slots=row.pop('_slots')
    io.HERE=HERE;io.ASSET=row['asset'].split('/Meshes/')[0];io.ORIGINS[key]=np.array(row['pivotCm'])
    return io.register(key,mesh,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm']))

def leading_edge(faces,y):
    """Forwardmost x on upward facing ivory skin at a true transverse cut."""
    p=faces[:,:,:3]
    f=p[(p[:,:,1].min(1)<y)&(p[:,:,1].max(1)>=y)]
    pts=[]
    for j in range(3):
        a,b=f[:,j],f[:,(j+1)%3]
        mask=(a[:,1]<y)!=(b[:,1]<y)
        a,b=a[mask],b[mask]
        pts.extend(a+(b-a)*((y-a[:,1])/(b[:,1]-a[:,1]))[:,None])
    return max(pts,key=lambda p:p[0])

def fit_white(white,mask,green):
    # Measure the actual painted toe. The stock shade/rolled underside follows the
    # same deformation so it never becomes a second ledge outside the toe.
    yseries=np.array([448,465,485,505,522,538,551,563,575,585,594,602,610,616,621,624.5])
    gtree=tree(green)
    oldedge=[]; shift=[]; lift=[]; sideways=[]
    for y in yseries:
        p=leading_edge(white[mask],y)
        x0=p[0]
        # Trace the physical cover at its aft return, then conceal the last
        # three centimetres of the fixed white skin underneath the rolled lip.
        yc=y+1.1*smooth((y-520.)/87.)
        hits=[xx for xx in np.arange(-857.,-778.,.5) if gtree.ray_cast((xx,yc,430.),(0,0,-1))[0] is not None]
        assert hits and hits[-1]-hits[0]>4.,(y,yc,hits)
        hi=hits[0];lo=hi-.5
        for _ in range(16):
            mid=(lo+hi)*.5
            if gtree.ray_cast((mid,yc,430.),(0,0,-1))[0] is None:lo=mid
            else:hi=mid
        target=gtree.ray_cast((hi+3.,yc,430.),(0,0,-1))[0]
        assert target is not None,(y,yc,hi)
        # The toe is supported over the original rail for its entire width.
        # A uniform reveal separates the removable cover from the white receiver.
        w=float(smooth((y-448.)/48.))
        dz=target.z-2.6-p[2]-3.*smooth((y-609.)/12.)
        oldedge.append(x0);shift.append((hi+3.-x0)*w);lift.append(dz*w);sideways.append((yc-y)*w)
    def warp(points):
        x,y,z=points.T
        sx=curve(y,yseries,oldedge)
        reach=smooth((x+991.)/(sx+991.))*smooth((y-438.)/23.)*smooth((z-188.)/48.)
        return points+reach[:,None]*np.column_stack([curve(y,yseries,v) for v in [shift,sideways,lift]])
    return warp,dict(stationsY=yseries.tolist(),oldLeadingX=np.round(oldedge,2).tolist(),shiftX=np.round(shift,2).tolist(),shiftY=np.round(sideways,2).tolist(),shiftZ=np.round(lift,2).tolist())

def finish_paint(faces,names):
    """Use the fitted skin on both sides of each triangulation edge for its highlight."""
    xyz=faces[:,:,:3]
    centers=xyz.mean(1)
    cross=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    area=np.linalg.norm(cross,axis=1)
    normal=unit(cross)*np.where(np.sum(cross*faces[:,:,3:6].mean(1),axis=1)>0,1.,-1.)[:,None]
    x,y,z=centers.T
    ids=np.flatnonzero((names=='K01_Ivory')&(x>-1065)&(x<-776)&(y>423)&(y<655)&(z>215)&(normal[:,2]>.28)&(area>.01))
    kd=KDTree(len(ids))
    for i in ids:kd.insert(Vector(centers[i]),int(i))
    kd.balance()
    cache={}
    for i in ids:
        for v in faces[i]:
            x,y,z=v[:3]
            mix=smooth((x+1010.)/53.)*smooth((y-449.)/65.)*smooth((632.-y)/9.)
            if mix<=0:continue
            key=tuple(v[:3].round(3))
            if key not in cache:
                near=kd.find_range(Vector(v[:3]),22.)
                ix=np.array([j for _,j,d in near],dtype=int)
                d=np.array([d for _,j,d in near])
                if not len(ix):continue
                weights=np.exp(-.5*(d/11.)**2)*np.minimum(area[ix],100.)
                cache[key]=unit(np.average(normal[ix],axis=0,weights=weights))
            target=cache[key]
            # Keep the vertical edge return and the underside on their own normal fields.
            t=mix*smooth((target@v[3:6]-.56)/.34)
            v[3:6]=unit((1-t)*v[3:6]+t*target)

def main():
    dm,dr,du=load('K01ShoulderLanding870',DRIVE)
    df=np.array(dm.faces);slots=np.array(list(dr['slotAssets']))[dm.slots]
    oi=islands(df[:,:,:3])
    lid=np.isin(oi,np.unique(oi[(slots=='K01_Sage')&(df[:,:,2].max(1)>330)]))
    assert lid.sum()==5699
    newd=df.copy();newd[lid]=transform(df[lid],round_heel)
    wm,wr,wu=load('K01HullArcs867',BODY)
    wf=np.array(wm.faces);wslots=np.array(list(wr['slotAssets']))[wm.slots]
    pc=wf[:,:,:3].mean(1)
    area=(pc[:,0]<-735)&(pc[:,0]>-1125)&(pc[:,1]>392)&(pc[:,2]>192)
    top=area&(wslots=='K01_Ivory')&(wf[:,:,5].mean(1)>.20)
    wwarp,report=fit_white(wf,top,newd[lid])
    # Identify all triangle owners touched by the continuous deformation.
    xyz=wf[:,:,:3]
    zone=(xyz[:,:,0].max(1)>-995)&(xyz[:,:,0].min(1)<-796)&(xyz[:,:,1].max(1)>430)&(xyz[:,:,1].min(1)<660)&(xyz[:,:,2].max(1)>188)
    eligible=zone & np.isin(wslots,['K01_Ivory','K01_Graphite'])
    neww=wf.copy();neww[eligible]=transform(wf[eligible],wwarp)
    finish_paint(neww,wslots)
    records={}
    for key,old,new,m,row,uv in [(DRIVE,df,newd,dm,dr,du),(BODY,wf,neww,wm,wr,wu)]:
        changed=np.max(abs(old[:,:,:3]-new[:,:,:3]),axis=(1,2))>.0001
        print(key,'changed',changed.sum(),'of',len(old),flush=True)
        row['_slots']=m.slots
        records[key]=save(key,new,old,row,uv,round_heel if key==DRIVE else wwarp)
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=records),indent=2))
    EVIDENCE.mkdir(parents=True,exist_ok=True)
    (EVIDENCE/'fit-design.json').write_text(json.dumps(report,indent=2))
    print(report)
if __name__=='__main__':main()
