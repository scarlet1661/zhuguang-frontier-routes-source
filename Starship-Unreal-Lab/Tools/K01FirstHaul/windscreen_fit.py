"""Seat-view glass retainers, measured on the actual rolled bow and pillars.
Only the liner module is derived. Neither the original R34 nor the source
seal is changed. All work in centimetres. D, width and inside glass normal.
"""
import json, struct
from types import SimpleNamespace
import numpy as np
import eye_sweep as e
from brow import components, crown, reduced
from rib_loft import object_mesh, STOCK, f, frames

NAME='SM_Cabin_lining_side_services_and_windo_243387d'
MODEL='SM_KestrelLiner'
BLANK=STOCK/'FBX/batch_010.fbx'
T=np.array([799.018,0,243.964])
D=np.array([907.623,0,152.067])-T
D/=np.linalg.norm(D)
Y=np.array([0,1,0])
b=np.array([D,Y,-np.cross(D,Y)])

def surfaces():
    raw=f.batch_models(BLANK,{'part_01838'})['part_01838']
    base=object_mesh('part_01838',[0,0,0],raw)
    # The visible inner trim is carried on 829, inside 1838 and 2463.
    # An interference-free fit to 1838 alone still cuts the inner sill.
    pillars=reduced(frames()['SM_K01_ForwardShell829'])
    base,top,edge=((piece.xyz-T)@b.T for piece in (base,crown(),pillars))
    return base,top,edge[(edge[:,:,2].min(1)<31.)&(edge[:,:,2].max(1)>-10.)]
def height(v,p):
    r=np.full(len(p),-np.inf)
    for A,B,C in v:
        x=B-A;y=C-A
        det=x[0]*y[1]-x[1]*y[0]
        if abs(det)<1.e-8:continue
        sel=np.flatnonzero((p[:,0]>=min(A[0],B[0],C[0])-.001)&(p[:,0]<=max(A[0],B[0],C[0])+.001)&(p[:,1]>=min(A[1],B[1],C[1])-.001)&(p[:,1]<=max(A[1],B[1],C[1])+.001))
        if len(sel):
            m=p[sel]-A
            a=(m[:,0]*y[1]-m[:,1]*y[0])/det;f=(m[:,1]*x[0]-m[:,0]*x[1])/det
            on=(a>=-1.e-5)&(f>=-1.e-5)&(a+f<=1.00001)
            h=A[2]+a*x[2]+f*y[2]
            si=sel[on];r[si]=np.maximum(r[si],h[on])
    return r

def reproject(p,upper):
    # The crown relief closes faster than the glazing. Stop short of
    # the two curved returns, on the pressed land, clear of the headliner.
    q=p.copy()
    d,y=p[:,0],p[:,1]
    if upper:
        q[:,1]=.819*y
        q[:,0]=.56*(d+5.10)-7.54-.000158*q[:,1]**2
    else:
        # Register to the centre of the inner land. The two original
        # blanks share a -5.5 mm offset in the old co-ordinate system.
        k=np.sign(y)
        q[:,1]=k*(186.95-.114*d)+.78*(y+.55-k*(188.10-.114*d))
    return q

def overlap(u,v):
    """Smallest depth between two triangle sets along the glass normal.
    Both projected triangle corners and ALL edge crossings are tested.
    Edge-on folded sides are included via the crossing test."""
    a=u[:,:,:2]
    c=v[:,:,:2]
    lo=a.min(1);hi=a.max(1)
    pivots=[]
    for j,(l,h) in enumerate(zip(c.min(1),c.max(1))):
        rows=np.flatnonzero((lo[:,0]<=h[0])&(lo[:,1]<=h[1])&(hi[:,0]>=l[0])&(hi[:,1]>=l[1]))
        if len(rows):pivots.append(np.stack([rows,np.full_like(rows,j)]))
    out=np.full(len(u),np.inf)
    if not pivots:return out
    ii,jj=np.hstack(pivots)
    A=u[ii];B=v[jj]
    def cross(x,y):return x[:,0]*y[:,1]-x[:,1]*y[:,0]
    def ratio(num,den):
        return np.divide(num,den,out=np.full(len(den),-2.),where=np.abs(den)>1.e-12)
    def inside(points,walls,sign):
        U,V,W=walls.transpose(1,0,2)
        m=V-U;n=W-U
        det=cross(m,n)
        for p in points.transpose(1,0,2):
            h=p-U
            k=ratio(cross(h,n),det);l=ratio(cross(m,h),det)
            ok=(k>=-1e-8)&(l>=-1e-8)&(k+l<=1.00000001)
            dist=sign*(h[:,2]-k*m[:,2]-l*n[:,2])
            np.minimum.at(out,ii[ok],dist[ok])
    inside(A,B,1.)
    inside(B,A,-1.)
    for i in range(3):
        p=A[:,i];x=A[:,i-1]-p
        for j in range(3):
            q=B[:,j];y=B[:,j-1]-q
            det=cross(x,y)
            k=ratio(cross(q-p,y),det);l=ratio(cross(q-p,x),det)
            hit=(k>=0.)&(l>=0.)&(k<=1.)&(l<=1.)
            dist=p[:,2]+k*x[:,2]-q[:,2]-l*y[:,2]
            np.minimum.at(out,ii[hit],dist[hit])
    return out

def shape(t,old,upper,frame):
    p=(t.reshape(-1,3).astype('f8')-T)@b.T
    z=p[:,2]-height(old,p)
    assert z.min()>.013 and z.max()<1.331
    q=reproject(p,upper)
    q[:,2]=z+height(frame,q)
    assert np.isfinite(q).all()
    return q.reshape(-1,3,3)

def mould(t):
    base,top,side=surfaces()
    all_seats=np.concatenate((top,side))
    cs=components(SimpleNamespace(xyz=t,idx=np.arange(len(t))))
    change=np.zeros(len(t),bool)
    new=t.copy()
    checks=[]
    for i,count in zip((5,6,7,8,9,11,12),(4424,2300,2270,2150,2150,2060,2060)):
        pick=cs[i]
        assert len(pick)==count
        change[pick]=True
        header=i<8
        old=t[pick]
        q=shape(old,base,header,top if header else side)
        # Compensate the short high spots between fasteners in the
        # original pressing. Move whole seal cross-sections, not individual
        # faces. The peak correction fades over 60 mm along the blank.
        dist=overlap(q,all_seats)
        shift=np.zeros(q.shape[:2])
        station=q[:,:,int(header)]
        for j in np.flatnonzero(dist<.004):
            d=np.maximum(np.maximum(station[j].min()-station,station-station[j].max()),0.)
            w=np.minimum(d/6.,1.)
            shift=np.maximum(shift,(.008-dist[j])*(1.-w*w*(3.-2.*w)))
        assert shift.max()<.21
        q[:,:,2]+=shift
        new[pick]=((q@b+T)/100.).astype('f4')*100.
        true=(new[pick]-T)@b.T
        gap=overlap(true,all_seats)
        if not np.isfinite(gap).all() or gap.min()<.0025 or gap.min()>.017:
            raise ValueError((i,gap.min(),gap.max()))
        checks.append(dict(upper=header,t=int(count),lateral=float(old[:,:,1].mean()),
            seatMM=float(10.*gap.min()),compensationMM=float(10.*shift.max()),
            displacementCM=float(np.linalg.norm(old-new[pick],axis=2).max())))
    assert np.array_equal(t[~change],new[~change])
    return new,change,checks

def transport(points,new,idx,normals):
    # Rigidly carry split normals in their local frame, including the
    # chamfers, without allowing finish boundaries to introduce new seams.
    def face(v):
        tri=v[idx].astype('f8')
        areas=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        out=np.zeros_like(v,dtype='f8')
        for j in range(3):np.add.at(out,idx[:,j],areas)
        return out/np.maximum(np.linalg.norm(out,axis=1,keepdims=True),1.e-17)
    a=face(points);c=face(new)
    w=np.cross(a,c);v=np.cross(w,normals)
    cos=(a*c).sum(1,keepdims=True)
    if cos.min()<-.999:raise ValueError('Reversed face normal')
    out=normals+v+np.cross(w,v)/(1.+cos)
    return out/np.linalg.norm(out,axis=1,keepdims=True)

def append(doc,plan):
    t=next(v for k,v in e.model() if k==NAME)
    new,changed,checks=mould(t)
    import quarterlight as edge
    wall,roll=edge.lining(t)
    if changed[wall].any() or changed[roll].any():raise ValueError('shared quarterlight fastener')
    # The released R34 glass return already excludes its degenerate end
    # faces. Move the sound surface only. Require identical exclusions below.
    sound=np.abs(t[wall]-np.roll(t[wall],1,axis=1)).max(axis=2).min(axis=1)>2.e-5
    new[wall[sound]]=edge.turn(t[wall[sound]])
    changed[wall[sound]]=True
    held,fitted=edge.linkage(t,new,b,T)
    if changed[held].any():raise ValueError('catch on a split surface')
    new[held]=fitted
    changed[held]=True
    reshaped=np.zeros(len(t),bool)
    reshaped[roll]=True
    record,=[i for i in e.load(e.ROOT/'native-reopened.json')['modules'] if i['asset'].endswith('.'+NAME)]
    raw=e.GLB.read_bytes()
    jn=struct.unpack_from('<I',raw,12)[0]
    g=json.loads(raw[20:20+jn])
    node,=[i for i in g['nodes'] if i['name']==NAME]
    prims=g['meshes'][node['mesh']]['primitives']
    def array(a):
        i=g['accessors'][a];v=g['bufferViews'][i['bufferView']]
        size={'SCALAR':1,'VEC3':3,'VEC2':2}[i['type']]
        offset=v.get('byteOffset',0)+i.get('byteOffset',0)+jn+28
        return np.frombuffer(raw,{5125:'<u4',5126:'<f4'}[i['componentType']],size*i['count'],offset).reshape(-1,size)
    names=[];parts=[];uvs=[];corners=[]
    start=0;lost=0;replaced=0;folded=0;joined=0
    for prim in prims:
        attr=prim['attributes']
        assert set(attr)=={'POSITION','NORMAL','TEXCOORD_0','TEXCOORD_1'}
        col=g['materials'][prim['material']]
        slot=doc.add('materials',{'name':col['name']})
        names.append(col['name'])
        idx=array(prim['indices']).reshape(-1,3)
        prev=array(attr['POSITION'])
        orig=array(attr['NORMAL'])
        points=prev.copy();normals=orig.copy()
        end=start+len(idx)
        ch=changed[start:end]
        cap=reshaped[start:end]
        assert np.array_equal(t[start:end],prev[idx][:,:,[0,2,1]]*100.)
        if np.any(ch):
            ids=np.unique(idx[ch])
            original=prev[idx]*100.
            live=np.abs(original-np.roll(original,1,axis=1)).max(axis=2).min(axis=1)>2.e-5
            assert not np.intersect1d(ids,idx[(~ch)&live]).size
            points[idx[ch]]=new[start:end][ch][:,:,[0,2,1]]/100.
            normals[ids]=transport(prev,points,idx[ch],orig)[ids]
            assert np.max(np.abs(points[idx[live]]*100.-new[start:end][live][:,:,[0,2,1]]))<.0001
        start=end
        cm=points[idx]*100.
        valid=np.abs(cm-np.roll(cm,1,axis=1)).max(axis=2).min(axis=1)>2.e-5
        original=prev[idx]*100.
        prior=np.abs(original-np.roll(original,1,axis=1)).max(axis=2).min(axis=1)>2.e-5
        if not np.array_equal(prior,valid):raise ValueError((col['name'],int(prior.sum()),int(valid.sum())))
        lost+=int((~valid).sum())
        assert not np.any((~valid)&(cap|ch))
        valid&=~cap
        kept=idx[valid]
        used=np.unique(kept)
        remap=np.zeros(len(points),dtype=np.uint32)
        remap[used]=np.arange(len(used))
        assert np.isfinite(normals[used]).all()
        uv0=array(attr['TEXCOORD_0']);uv1=array(attr['TEXCOORD_1'])
        verts=np.hstack((points[used],normals[used],uv0[used],uv1[used]))
        ind=remap[kept].reshape(-1)
        if np.any(cap) or col['name']==edge.FINISH:
            if np.any(cap):
                extra=edge.sweep(np.hstack((prev,orig,uv0,uv1))[idx[cap]])
                replaced+=int(cap.sum());folded+=len(extra)
            else:
                extra=edge.import_posts(g,array)
                joined+=len(extra)
            ind=np.concatenate((ind,np.arange(len(verts),len(verts)+extra.size//10,dtype=np.uint32)))
            verts=np.vstack((verts,extra.reshape(-1,10)))
        parts.append((slot,verts[:,:8].copy(),ind))
        uvs.append(verts[:,8:].copy())
        corners.append(verts[:,:3])
    assert start==len(t) and len(t)-lost==record['triangles'] and record['uvChannels']==2
    assert sorted('MI_'+x[2:] for x in names)==sorted(record['materials'])
    # The editor imports the slots in its own order. Bind the actor's
    # original MI instances by the names reported by the actual import.
    mesh=doc.mesh(MODEL,parts)
    for p,uv in zip(doc.g['meshes'][mesh]['primitives'],uvs):
        p['attributes']['TEXCOORD_1']=doc.access(uv)
    doc.attach(MODEL,mesh=mesh)
    v=np.concatenate(corners)[:,[0,2,1]]*100.
    assert replaced==152 and joined>=26 and folded>=replaced
    actual=sum(len(indices)//3 for _,_,indices in parts)
    assert actual==len(t)-lost-replaced+folded+joined
    plan[MODEL]=dict(triangles=actual,bounds=[v.min(0).tolist(),v.max(0).tolist()],
        materials=names,pivotCm=[0,0,0],importCollapse=lost,uvChannels=2)
    return dict(retainers=checks,original=NAME,liner=MODEL,source=e.digest(e.GLB),
                steppedReturn=dict(base=len(wall),pressed=folded,posts=edge.POSTS,joined=joined))

if __name__=='__main__':
    import lookout
    plan={}
    print(json.dumps(append(lookout.File([]),plan),indent=1))
    print('native triangles',plan[MODEL]['triangles'])
