"""Loft the bezel and nozzle hem from measured sections of the assembled skins."""
from pathlib import Path
import sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from sections import split_groups,prior,BODY,OUT,ease
from K01EngineShell872.model.build import divide

def refine(tri,planes,s):
    polys=[tri]
    for axis,level in planes:
        mult=s if axis==1 else 1.
        a=mult*tri[:,axis]
        if a.min()>=level or a.max()<=level:continue
        cut=[]
        for poly in polys:
            cut.extend(v for v in divide(poly,mult*poly[:,axis]-level) if v is not None)
        polys=cut
    for poly in polys:
        for j in range(1,len(poly)-1):
            t=poly[[0,j,j+1]]
            if np.linalg.norm(np.cross(t[1,:3]-t[0,:3],t[2,:3]-t[0,:3]))>.0008:yield t

def bezel_island(f,slots,seeds):
    # Follow welded geometric edges across UV seams on the ivory bezel.
    # Include the short outside wall where front-facing rays miss the rim.
    xyz=f[:,:,:3];x,y,z=xyz.transpose(2,0,1)
    allowed=np.flatnonzero((slots==slots[seeds[0]])&(x.min(1)<-1095.)&
              (x.max(1)>-1190.)&(abs(y).min(1)<315.)&(abs(y).max(1)>222.)&
              (z.min(1)<267.)&(z.max(1)>152.))
    adjacency={}
    def edges(t):
        a,b,c=map(tuple,np.round(t,3))
        return [tuple(sorted(pair)) for pair in ((a,b),(b,c),(c,a))]
    for i in allowed:
        for e in edges(xyz[i]):adjacency.setdefault(e,[]).append(i)
    used=set(map(int,seeds));work=list(used)
    while work:
        for e in edges(xyz[work.pop()]):
            for j in adjacency.get(e,()):
                if j not in used:
                    used.add(j);work.append(j)
    return np.array(sorted(used),int)

def spline(rows,v):
    a=np.asarray(rows);i=min(int(v),len(a)-2);u=v-i
    left=(a[min(i+1,len(a)-1)]-a[max(i-1,0)])/(2 if i else 1)
    right=(a[min(i+2,len(a)-1)]-a[i])/(2 if i+2<len(a) else 1)
    return (2*u**3-3*u*u+1)*a[i]+(u**3-2*u*u+u)*left+(-2*u**3+3*u*u)*a[i+1]+(u**3-u*u)*right

def cast(tree,start,d,s):
    flip=np.array([1,s,1])
    h=tree.ray_cast(np.array(start)*flip,np.array(d)*flip)[0]
    return None if h is None else np.asarray(h)*flip

def sections(frame,hood,body,s):
    a=[];b=[]
    for y,z in [(240,234),(243.5,221),(247.5,207),(251.5,194),(255.5,185),(258.4,180),(260.2,178),(261.7,178)]:
        a.append(cast(frame,[-1250,y,z],[1,0,0],s))
    for x,z in [(-1149.,178),(-1146.,178),(-1142,180),(-1137,184),(-1132,189),(-1125,196)]:
        hit=cast(frame,[x,315,z],[0,-1,0],s)
        if hit is None:hit=cast(body,[x,306,z],[0,-1,0],s)
        assert hit is not None,(x,z)
        a.append(hit)
    for x,y in [(-1131,282),(-1135,289),(-1139,296),(-1141.5,302)]:
        b.append(cast(hood,[x,y,315],[0,0,-1],s))
    for y,z in [(305,237),(307,234),(308,231),(308.5,227)]:
        b.append(cast(hood,[-1250,y,z],[1,0,0],s))
    for x,y in [(-1143.2,309),(-1141,309),(-1138,309),(-1134,309),(-1129,309),(-1123,309)]:
        b.append(cast(hood,[x,y,160],[0,0,1],s))
    assert all(v is not None for v in a+b),(a,b)
    return a,b

def dress_edge(tris,s):
    # Set the original hem down into the formed radius. Both end stations
    # stay locked transversely, including the buried end previously approved.
    p=tris[:,:,:3];x,y,z=p.transpose(2,0,1);y=y*s;d=315.-y
    xf=-1144.-.018*d-.00162*d*d-3.2*ease((305.-y)/48.)
    crown=239.-.394*d+.004*d*d+.68*(x-xf)+6.5*ease((300.-y)/48.)
    R=ease((307.-y)/48.)*ease((-1098.-x)/30.)*ease((y-242.)/11.)
    lower=ease((crown+1.5-z)/12.)
    p[:,:,0]+=4.8*R*lower
    p[:,:,2]-=20.*R*lower

def blend_front(out,regions):
    # Refine the common front normal along the actual joined outline. The
    # leading face of the frame and the white arch use the same fair surface.
    for s,ix in regions:
        v=np.array([out.faces[i] for i in ix])
        t=prior.tree(v)
        y0,z0,step=235.,166.,1.
        a=np.full((82,93),np.nan)
        for j,k in np.ndindex(a.shape):
            h=t.ray_cast((-1230,s*(y0+j*step),z0+k*step),(1.,0.,0.))[0]
            if h:a[j,k]=h.x
        valid=np.isfinite(a)
        a=np.where(valid,a,-1150.)
        # Normalized convolution can end at a silhouette without averaging
        # its depth with the empty space beyond it.
        grid=np.pad(a,9,mode='edge');mask=np.pad(valid,9)
        total=np.zeros_like(a);mass=np.zeros_like(a)
        for j in range(-8,9):
            for k in range(-8,9):
                sl=(slice(9+j,9+j+a.shape[0]),slice(9+k,9+k+a.shape[1]))
                g=np.exp(-(j*j+k*k)/38.)*mask[sl]*np.exp(-np.maximum(abs(grid[sl]-a)-8.,0.)**2/48.)
                total+=grid[sl]*g;mass+=g
        fair=total/np.maximum(mass,.00001)
        grad=np.gradient(fair,step)
        p=v.reshape(-1,10);x,y,z=p[:,:3].T;y=y*s
        j=np.clip((y-y0)/step,0.,a.shape[0]-1.001);k=np.clip((z-z0)/step,0.,a.shape[1]-1.001)
        ii,kk=j.astype(int),k.astype(int);u,w=j-ii,k-kk
        def sample(arr):
            return (1-u)*((1-w)*arr[ii,kk]+w*arr[ii,kk+1])+u*((1-w)*arr[ii+1,kk]+w*arr[ii+1,kk+1])
        hit=sample(a);avg=sample(fair)
        wt=(ease((y-238.)/12.)*ease((309.-y)/16.)*ease((z-171.)/13.)*ease((249.-z)/12.)*
            ease((5.-abs(x-hit))/4.)*ease((-p[:,3]-.02)/.35)*ease((mass[ii,kk]-10.)/23.))
        target=prior.unit(np.column_stack((-np.ones(len(x)),s*sample(grad[0]),sample(grad[1]))))
        p[:,3:6]=prior.unit((1.-wt[:,None])*p[:,3:6]+wt[:,None]*target)
        for i,tr in zip(ix,v):out.faces[i]=tr

def make():
    f,slots,spec,uv,fr,hd=split_groups();fr=bezel_island(f,slots,fr)
    body=prior.tree(f);out=prior.io.Surface();report={}
    ivory=list(spec['slotAssets']).index('K01_Ivory')
    keep=np.ones(len(f),bool);regions=[]
    for s in (1,-1):
        ids=[g[s*f[g,:,1].mean(1)>0] for g in (fr,hd)]
        frame,hood=[prior.tree(f[g]) for g in ids]
        a,b=sections(frame,hood,body,s)
        rows=[];nq=45;nt=30;flip=np.array([1,s,1])
        for q in np.linspace(0,len(a)-1,nq):
            A=spline(a,q);B=spline(b,q)
            # Plant both tangencies just inside their source surface. On the
            # service-frame side the return runs vertically out of the upright;
            # at the other end it follows the rake of the original hood hem.
            A=A+np.array([.32,-.44,0.]);B=B+np.array([.30,0.,.56 if q>=7.5 else -.65])
            dy=B[1]-A[1];dz=B[2]-A[2]
            p1=A+[0,0,.57*dz];p2=B-np.array([.135*dy,.58*dy,.12*dy])
            rr=[]
            for t in np.linspace(0.,1.,nt):
                u=1.-t
                p=u**3*A+3*u*u*t*p1+3*u*t*t*p2+t**3*B
                mid=np.sin(np.pi*t)**1.4
                # Let the front face run flush into existing paint. Its inner
                # boundary and its hidden reverse disappear into solid metal.
                p[0]+=(3.6*(1.-ease(q/2.8)) - 2.7*ease(q/3.)*(1.-ease((q-8.)/3.)))*mid
                p[2]-=3.6*(1.-ease((q-1.)/3.2))*mid
                back=ease((q-9.)/4.)*mid
                p[1]-=20.*back;p[2]+=22.*back
                rr.append(p)
            rows.append(rr)
        pts=np.array(rows)
        normal=prior.unit(np.cross(np.gradient(pts,axis=0),np.gradient(pts,axis=1)).reshape(-1,3)).reshape(pts.shape)
        if normal[nq//2,nt//2,0]>0:normal=-normal
        # Match the measured skin normal at the roots. Keep the middle of the
        # bend geometric so its specular highlight follows the formed radius.
        for k,target in [(0,frame),(nt-1,hood)]:
            for j in range(nq):
                h,n,ix,d=target.find_nearest((pts[j,k]*flip).tolist())
                if n is None:continue
                tr=f[ids[0 if k==0 else 1][ix]]
                w=np.linalg.lstsq((tr[1:,:3]-tr[0,:3]).T,np.array(h)-tr[0,:3],rcond=None)[0]
                want=prior.unit(tr[0,3:6]+w@(tr[1:,3:6]-tr[0,3:6]))*flip
                if np.dot(want,normal[j,k])<.05:continue
                for a0 in range(6):
                    ix0=a0 if k==0 else nt-1-a0
                    wt=ease(1.-a0/6.)
                    normal[j,ix0]=prior.unit((1.-wt)*normal[j,ix0]+wt*want)
        verts=np.concatenate((pts*flip,normal*flip,pts[:,:,1:]/70,pts[:,:,1:]/70),axis=2)
        first=len(out.faces)
        faces=[]
        for j in range(nq-1):
            for k in range(nt-1):
                quad=verts[[j,j+1,j+1,j],[k,k,k+1,k+1]]
                for t in (quad[[0,1,2]],quad[[0,2,3]]):
                    faces.append(t);out.add(t,ivory)
        formed=prior.tree(np.array(faces))
        for name,g in zip(('frame','hood'),ids):
            dropped=0
            for i in g:
                tr=f[i]
                if name=='frame' and not any(formed.find_nearest(v[:3].tolist(),22.)[0] is not None for v in np.vstack((tr,tr.mean(0)))):continue
                if name=='hood' and (abs(tr[:,1]).min()>310. or tr[:,2].min()>251.):continue
                planes=[(2,k) for k in range(175,252,5)]
                if name=='frame':planes+=[(1,k) for k in range(239,280,4)]
                keep[i]=False
                fragments=np.array(list(refine(tr,planes,s)))
                if not len(fragments):continue
                if name=='hood':dress_edge(fragments,s)
                for t in fragments:
                    # Remove only paint fully buried behind the common skin.
                    ds=[formed.ray_cast(v[:3].tolist(),[-1.,0.,0.],12.)[3] for v in t]
                    if all(d is not None and d>1.1 for d in ds):dropped+=1
                    else:out.add(t,slots[i])
            report[name+str(s)]=dropped
        regions.append((s,range(first,len(out.faces))))
        report['profile'+str(s)]=[np.round(pts[26,ix],2).tolist() for ix in [0,7,15,22,nt-1]]
    blend_front(out,regions)
    out.faces.extend(f[keep]);out.slots.extend(slots[keep])
    prior.io.HERE=HERE;prior.io.ASSET=spec['asset'].split('/Meshes/')[0];prior.io.ORIGINS[BODY]=np.array(spec['pivotCm'])
    row=prior.io.register(BODY,out,spec['slotAssets'],uv,spec['sha256'],dict(sourcePivotCm=spec['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps({'parts':{BODY:row}},indent=2))
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'forming.json').write_text(json.dumps(report,indent=2))
    print(report,row['triangles'],flush=True)
if __name__=='__main__':make()
